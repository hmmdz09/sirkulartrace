"""Waste batch intake, K3/B3 regulatory guardrail, and QR badge generation."""

import json
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import BatchStatus, DPPBatchLink, OrgType, Organization, WasteBatch
from app.schemas import WasteBatchCreate, WasteBatchOut
from app.services.carbon_calculator import calculate_batch_potential_co2e, compute_batch_mass_balance
from app.services.event_bus import event_broker
from app.services.qr_service import generate_qr_png_bytes, generate_qr_svg_bytes

router = APIRouter(prefix="/api/batches", tags=["Waste Batches & B3 Guardrail"])

B3_HAZARD_KEYWORDS = (
    "b3",
    "oli bekas",
    "pelarut",
    "solvent",
    "asam kuat",
    "korosif",
    "beracun",
    "limbah medis",
    "sludge b3",
    "pestisida",
    "logam berat",
)


def detect_b3_guardrail(payload: WasteBatchCreate) -> tuple[bool, str | None]:
    note_lower = (payload.chemical_hazard_note or "").lower()
    matched_kw = next((kw for kw in B3_HAZARD_KEYWORDS if kw in note_lower), None)
    if payload.is_b3_flagged or matched_kw is not None:
        detail = (
            f"Terdeteksi kata kunci risiko B3 ('{matched_kw}')"
            if matched_kw and not payload.is_b3_flagged
            else "Ditandai mengandung kontaminan/residu Bahan Berbahaya dan Beracun (B3)"
        )
        reason = (
            f"Diblokir Guardrail K3/B3: {detail}. Batch ini dilarang masuk marketplace sirkular non-B3 "
            "dan wajib dilaporkan serta diserahkan ke pengelola limbah B3 berizin KLHK (PP No. 22/2021)."
        )
        return True, reason
    return False, None


def serialize_batch(batch: WasteBatch, allocated_kg: float) -> WasteBatchOut:
    mb = compute_batch_mass_balance(
        weight_kg=batch.weight_kg,
        contamination_pct=batch.contamination_pct,
        already_allocated_kg=allocated_kg,
    )
    co2e = calculate_batch_potential_co2e(
        material_type=batch.material_type,
        weight_kg=batch.weight_kg,
        contamination_pct=batch.contamination_pct,
        is_b3_flagged=batch.is_b3_flagged,
    )
    return WasteBatchOut(
        id=batch.id,
        batch_code=batch.batch_code,
        generator_id=batch.generator_id,
        generator_name=batch.generator.name if batch.generator else "-",
        generator_city=batch.generator.city if batch.generator else "-",
        material_type=batch.material_type,
        weight_kg=batch.weight_kg,
        contamination_pct=batch.contamination_pct,
        moisture_pct=batch.moisture_pct,
        physical_form=batch.physical_form,
        is_b3_flagged=batch.is_b3_flagged,
        b3_block_reason=batch.b3_Block_reason,
        intake_source=batch.intake_source,
        status=batch.status,
        qr_token=batch.qr_token,
        is_simulation_data=batch.is_simulation_data,
        residual_weight_kg=mb["residual_weight_kg"],
        allocated_weight_kg=mb["allocated_weight_kg"],
        available_weight_kg=mb["available_weight_kg"],
        potential_co2e_avoided_kg=co2e,
        marketplace_eligible=(not batch.is_b3_flagged),
        created_at=batch.created_at,
    )


def generate_next_batch_code(db: Session) -> str:
    max_id = db.query(func.max(WasteBatch.id)).scalar() or 0
    next_num = int(max_id) + 1
    while True:
        candidate = f"BCH-2026-{next_num:04d}"
        exists = db.query(WasteBatch.id).filter(WasteBatch.batch_code == candidate).first()
        if not exists:
            return candidate
        next_num += 1


@router.get("", response_model=list[WasteBatchOut])
def list_waste_batches(
    generator_id: int | None = Query(default=None),
    marketplace_only: bool = Query(default=False),
    dpp_eligible_only: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    q = db.query(WasteBatch)
    if generator_id is not None:
        q = q.filter(WasteBatch.generator_id == generator_id)
    if marketplace_only:
        q = q.filter(WasteBatch.is_b3_flagged.is_(False))
    if dpp_eligible_only:
        q = q.filter(
            WasteBatch.is_b3_flagged.is_(False),
            WasteBatch.status.in_([BatchStatus.Dicocokkan, BatchStatus.Dalam_Pengiriman, BatchStatus.Terolah]),
        )

    batches = q.order_by(WasteBatch.id.desc()).all()
    alloc_rows = (
        db.query(DPPBatchLink.batch_id, func.coalesce(func.sum(DPPBatchLink.allocated_weight_kg), 0.0))
        .group_by(DPPBatchLink.batch_id)
        .all()
    )
    alloc_map = {r[0]: float(r[1]) for r in alloc_rows}
    return [serialize_batch(b, alloc_map.get(b.id, 0.0)) for b in batches]


@router.post("", response_model=WasteBatchOut, status_code=201)
def create_waste_batch(payload: WasteBatchCreate, db: Session = Depends(get_db)):
    gen = db.query(Organization).filter(Organization.id == payload.generator_id).first()
    if gen is None:
        raise HTTPException(status_code=404, detail="Organisasi penghasil limbah tidak ditemukan.")
    if gen.org_type != OrgType.waste_generator:
        raise HTTPException(
            status_code=400,
            detail="Hanya organisasi bertipe pabrik penghasil limbah (waste_generator) yang dapat mencatat batch.",
        )

    is_b3, b3_reason = detect_b3_guardrail(payload)
    batch_code = generate_next_batch_code(db)
    qr_token = f"ST-{batch_code}-{uuid.uuid4().hex[:8].upper()}"

    batch = WasteBatch(
        batch_code=batch_code,
        generator_id=payload.generator_id,
        material_type=payload.material_type,
        weight_kg=round(payload.weight_kg, 3),
        contamination_pct=round(payload.contamination_pct, 2),
        moisture_pct=round(payload.moisture_pct, 2),
        physical_form=payload.physical_form,
        is_b3_flagged=is_b3,
        b3_Block_reason=b3_reason,
        intake_source=payload.intake_source,
        status=BatchStatus.Tercatat,
        qr_token=qr_token,
        is_simulation_data=payload.is_simulation_data,
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)

    event_broker.publish_event(
        event_type="batch_created",
        source_pov="waste_generator",
        target_povs=["recycler_processor", "environmental_auditor"],
        title=(
            f"Peringatan B3: {batch.batch_code} diblokir"
            if batch.is_b3_flagged
            else f"Batch baru {batch.batch_code} masuk"
        ),
        detail=(
            f"{gen.name} mencatat {batch.material_type.value} {batch.weight_kg:,.1f} kg "
            + ("(diblokir jalur non-B3 untuk audit B3)." if batch.is_b3_flagged else "(siap dicocokkan & diaudit).")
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


@router.patch("/{batch_id}/status", response_model=WasteBatchOut)
def update_batch_status(
    batch_id: int,
    status: BatchStatus = Query(...),
    db: Session = Depends(get_db),
):
    batch = db.query(WasteBatch).filter(WasteBatch.id == batch_id).first()
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch limbah tidak ditemukan.")
    if batch.is_b3_flagged and status != BatchStatus.Tercatat:
        raise HTTPException(
            status_code=400,
            detail="Guardrail Regulasi B3: Batch limbah B3 tidak dapat diproses dalam alur sirkular non-B3.",
        )
    batch.status = status
    db.commit()
    db.refresh(batch)
    allocated = (
        db.query(func.coalesce(func.sum(DPPBatchLink.allocated_weight_kg), 0.0))
        .filter(DPPBatchLink.batch_id == batch.id)
        .scalar()
        or 0.0
    )
    event_broker.publish_event(
        event_type="batch_status_updated",
        source_pov="recycler_processor",
        target_povs=["waste_generator", "environmental_auditor"],
        title=f"Status {batch.batch_code} diperbarui",
        detail=f"Status batch berubah menjadi {batch.status.value}.",
        payload={
            "batch_id": batch.id,
            "batch_code": batch.batch_code,
            "status": batch.status.value,
        },
    )
    return serialize_batch(batch, float(allocated))


@router.get("/{batch_id}/qr")
def get_batch_qr_code(
    batch_id: int,
    format: str = Query(default="png", pattern="^(png|svg)$"),
    db: Session = Depends(get_db),
):
    batch = db.query(WasteBatch).filter(WasteBatch.id == batch_id).first()
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch limbah tidak ditemukan.")

    qr_payload = json.dumps(
        {
            "system": "SirkularTrace",
            "batch_code": batch.batch_code,
            "qr_token": batch.qr_token,
            "material": batch.material_type.value,
            "weight_kg": batch.weight_kg,
            "b3_flagged": batch.is_b3_flagged,
            "generator": batch.generator.name if batch.generator else "-",
        },
        ensure_ascii=False,
    )

    if format == "svg":
        svg_bytes = generate_qr_svg_bytes(qr_payload)
        return Response(
            content=svg_bytes,
            media_type="image/svg+xml",
            headers={"Content-Disposition": f'inline; filename="{batch.batch_code}_QR.svg"'},
        )

    png_bytes = generate_qr_png_bytes(qr_payload)
    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="{batch.batch_code}_QR.png"'},
    )
