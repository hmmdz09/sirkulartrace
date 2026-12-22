"""IoT weighbridge webhook ingestion and instant batch conversion."""

import json
import time
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import BatchStatus, IntakeSource, IoTTelemetryLog, OrgType, Organization, WasteBatch
from app.routers.batches import generate_next_batch_code, serialize_batch
from app.schemas import IoTConvertBatchRequest, IoTIngestPayload, IoTTelemetryOut, WasteBatchOut
from app.services.event_bus import event_broker

router = APIRouter(prefix="/api/iot", tags=["IoT Weighing Webhook"])


@router.post("/ingest", response_model=IoTTelemetryOut, status_code=201)
def ingest_iot_weighing_payload(
    payload: IoTIngestPayload,
    request: Request,
    db: Session = Depends(get_db),
):
    t_start = time.perf_counter()
    arrival_epoch_ms = time.time() * 1000.0

    cal_error_pct: float | None = None
    if payload.reference_weight_kg is not None and payload.reference_weight_kg > 0:
        cal_error_pct = round(
            abs(payload.measured_weight_kg - payload.reference_weight_kg) / payload.reference_weight_kg * 100.0,
            4,
        )

    raw_str = json.dumps(payload.model_dump(), ensure_ascii=False)
    log_entry = IoTTelemetryLog(
        device_id=payload.device_id,
        reference_weight_kg=payload.reference_weight_kg,
        measured_weight_kg=round(payload.measured_weight_kg, 4),
        calibration_error_pct=cal_error_pct,
        ingest_latency_ms=0.0,
        raw_payload_json=raw_str,
    )
    db.add(log_entry)
    db.flush()

    processing_ms = (time.perf_counter() - t_start) * 1000.0
    transit_ms = 0.0
    if payload.sent_timestamp_ms is not None:
        delta = arrival_epoch_ms - payload.sent_timestamp_ms
        if 0.0 <= delta <= 60_000.0:
            transit_ms = delta

    log_entry.ingest_latency_ms = round(max(0.05, transit_ms + processing_ms), 3)
    db.commit()
    db.refresh(log_entry)
    if request.headers.get("x-benchmark-run") != "1":
        event_broker.publish_event(
            event_type="iot_ingested",
            source_pov="waste_generator",
            target_povs=["waste_generator", "recycler_processor", "environmental_auditor"],
            title=f"Telemetri IoT {log_entry.device_id}",
            detail=f"Timbangan masuk {log_entry.measured_weight_kg:,.2f} kg (latensi {log_entry.ingest_latency_ms:.2f} ms).",
            payload={
                "log_id": log_entry.id,
                "device_id": log_entry.device_id,
                "measured_weight_kg": log_entry.measured_weight_kg,
                "ingest_latency_ms": log_entry.ingest_latency_ms,
            },
        )
    return log_entry


@router.get("/logs", response_model=list[IoTTelemetryOut])
def list_iot_telemetry_logs(
    limit: int = Query(default=30, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return db.query(IoTTelemetryLog).order_by(IoTTelemetryLog.id.desc()).limit(limit).all()


@router.post("/logs/{log_id}/convert-batch", response_model=WasteBatchOut, status_code=201)
def convert_iot_log_to_waste_batch(
    log_id: int,
    req: IoTConvertBatchRequest,
    db: Session = Depends(get_db),
):
    log_entry = db.query(IoTTelemetryLog).filter(IoTTelemetryLog.id == log_id).first()
    if log_entry is None:
        raise HTTPException(status_code=404, detail="Log telemetri IoT tidak ditemukan.")
    if log_entry.converted_batch_id is not None:
        raise HTTPException(status_code=400, detail="Data timbangan IoT ini sudah dikonversi menjadi batch limbah.")

    gen = db.query(Organization).filter(Organization.id == req.generator_id).first()
    if gen is None or gen.org_type != OrgType.waste_generator:
        raise HTTPException(status_code=400, detail="Organisasi penghasil limbah tidak valid.")

    batch_code = generate_next_batch_code(db)
    b3_reason = (
        "Diblokir Guardrail K3/B3: Ditandai sebagai limbah B3 saat konversi timbangan IoT; wajib dikelola pihak berizin B3 KLHK."
        if req.is_b3_flagged
        else None
    )
    batch = WasteBatch(
        batch_code=batch_code,
        generator_id=req.generator_id,
        material_type=req.material_type,
        weight_kg=round(log_entry.measured_weight_kg, 3),
        contamination_pct=round(req.contamination_pct, 2),
        moisture_pct=round(req.moisture_pct, 2),
        physical_form=req.physical_form,
        is_b3_flagged=req.is_b3_flagged,
        b3_Block_reason=b3_reason,
        intake_source=IntakeSource.IoT_Weighing_Webhook,
        status=BatchStatus.Tercatat,
        qr_token=f"ST-{batch_code}-{uuid.uuid4().hex[:8].upper()}",
        is_simulation_data=False,
    )
    db.add(batch)
    db.flush()

    log_entry.converted_batch_id = batch.id
    db.commit()
    db.refresh(batch)

    event_broker.publish_event(
        event_type="batch_created",
        source_pov="waste_generator",
        target_povs=["recycler_processor", "environmental_auditor"],
        title=(
            f"Peringatan B3 IoT: {batch.batch_code}"
            if batch.is_b3_flagged
            else f"Batch IoT {batch.batch_code} masuk"
        ),
        detail=(
            f"{gen.name} mengonversi data {log_entry.device_id} ({batch.material_type.value}, "
            f"{batch.weight_kg:,.1f} kg) dan langsung tersedia di POV Mitra & Auditor."
        ),
        payload={
            "batch_id": batch.id,
            "batch_code": batch.batch_code,
            "generator_name": gen.name,
            "material_type": batch.material_type.value,
            "weight_kg": batch.weight_kg,
            "is_b3_flagged": batch.is_b3_flagged,
            "status": batch.status.value,
        },
    )
    return serialize_batch(batch, 0.0)
