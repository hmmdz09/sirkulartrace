"""Digital Product Passport (DPP) issuance, QR generation, and public SHA-256 verification."""

import hashlib
import os
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import (
    BatchStatus,
    DPPBatchLink,
    DigitalProductPassport,
    OrgType,
    Organization,
    WasteBatch,
)
from app.schemas import DPPBatchTraceItem, DPPCreateRequest, DPPOut
from app.services.carbon_calculator import (
    EMISSION_FACTORS,
    calculate_co2e_avoided_for_clean_mass,
    compute_batch_mass_balance,
    compute_carbon_equivalencies,
)
from app.services.event_bus import event_broker
from app.services.qr_service import generate_qr_png_bytes, generate_qr_svg_bytes

router = APIRouter(prefix="/api", tags=["Digital Product Passport & Public Verification"])


def _generate_next_dpp_code(db: Session) -> str:
    max_id = db.query(func.max(DigitalProductPassport.id)).scalar() or 0
    next_num = int(max_id) + 1
    while True:
        candidate = f"DPP-2026-{next_num:04d}"
        exists = db.query(DigitalProductPassport.id).filter(DigitalProductPassport.dpp_code == candidate).first()
        if not exists:
            return candidate
        next_num += 1


def serialize_dpp(dpp: DigitalProductPassport) -> DPPOut:
    proc = dpp.processor
    traces: list[DPPBatchTraceItem] = []
    total_recycled_kg = 0.0

    for link in dpp.batch_links:
        batch = link.batch
        gen = batch.generator
        link_co2 = calculate_co2e_avoided_for_clean_mass(
            material_type=batch.material_type,
            clean_mass_kg=link.allocated_weight_kg,
            is_b3_flagged=batch.is_b3_flagged,
        )
        total_recycled_kg += link.allocated_weight_kg
        traces.append(
            DPPBatchTraceItem(
                batch_id=batch.id,
                batch_code=batch.batch_code,
                material_type=batch.material_type,
                allocated_weight_kg=round(link.allocated_weight_kg, 3),
                co2e_avoided_kg=link_co2,
                generator_name=gen.name if gen else "-",
                generator_city=gen.city if gen else "-",
                generator_sector=gen.industry_sector if gen else "-",
                pertek_license_no=gen.pertek_license_no if gen else "-",
                intake_source=batch.intake_source,
                is_simulation_data=batch.is_simulation_data,
            )
        )

    return DPPOut(
        id=dpp.id,
        dpp_code=dpp.dpp_code,
        product_name=dpp.product_name,
        product_sku=dpp.product_sku,
        processor_id=dpp.processor_id,
        processor_name=proc.name if proc else "-",
        processor_city=proc.city if proc else "-",
        processor_pertek_no=proc.pertek_license_no if proc else "-",
        total_product_weight_kg=dpp.total_product_weight_kg,
        total_recycled_allocated_kg=round(total_recycled_kg, 3),
        recycled_content_pct=dpp.recycled_content_pct,
        total_co2e_avoided_kg=dpp.total_co2e_avoided_kg,
        verification_hash=dpp.verification_hash,
        is_simulation_data=dpp.is_simulation_data,
        created_at=dpp.created_at,
        batch_traces=traces,
        carbon_equivalencies=compute_carbon_equivalencies(dpp.total_co2e_avoided_kg),
    )


@router.get("/dpp", response_model=list[DPPOut])
def list_digital_product_passports(db: Session = Depends(get_db)):
    dpps = db.query(DigitalProductPassport).order_by(DigitalProductPassport.id.desc()).all()
    return [serialize_dpp(d) for d in dpps]


@router.post("/dpp", response_model=DPPOut, status_code=201)
def create_digital_product_passport(payload: DPPCreateRequest, db: Session = Depends(get_db)):
    proc = db.query(Organization).filter(Organization.id == payload.processor_id).first()
    if proc is None or proc.org_type != OrgType.recycler_processor:
        raise HTTPException(
            status_code=400,
            detail="Penerbit DPP wajib merupakan mitra pengolah daur ulang (recycler_processor).",
        )

    seen_batch_ids: set[int] = set()
    total_allocated_kg = 0.0
    total_co2e_kg = 0.0
    validated_batches: list[tuple[WasteBatch, float]] = []

    for item in payload.allocations:
        if item.batch_id in seen_batch_ids:
            raise HTTPException(status_code=400, detail=f"Duplikasi batch ID {item.batch_id} dalam satu DPP.")
        seen_batch_ids.add(item.batch_id)

        batch = db.query(WasteBatch).filter(WasteBatch.id == item.batch_id).first()
        if batch is None:
            raise HTTPException(status_code=404, detail=f"Batch limbah ID {item.batch_id} tidak ditemukan.")
        if batch.is_b3_flagged:
            raise HTTPException(
                status_code=400,
                detail=f"Guardrail Regulasi B3: Batch {batch.batch_code} berstatus B3 dan dilarang dialokasikan ke DPP.",
            )
        if batch.status not in {BatchStatus.Dicocokkan, BatchStatus.Dalam_Pengiriman, BatchStatus.Terolah}:
            raise HTTPException(
                status_code=400,
                detail=f"Batch {batch.batch_code} belum melalui pencocokan/kontrak simbiosis (status saat ini: {batch.status.value}).",
            )

        existing_alloc = float(
            db.query(func.coalesce(func.sum(DPPBatchLink.allocated_weight_kg), 0.0))
            .filter(DPPBatchLink.batch_id == batch.id)
            .scalar()
            or 0.0
        )
        current_mb = compute_batch_mass_balance(
            weight_kg=batch.weight_kg,
            contamination_pct=batch.contamination_pct,
            already_allocated_kg=existing_alloc,
        )
        if item.allocated_weight_kg > current_mb["available_weight_kg"] + 1e-6:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Pelanggaran Kekekalan Massa pada {batch.batch_code}: permintaan alokasi "
                    f"{item.allocated_weight_kg:.2f} kg melebihi sisa stok bersih tersedia "
                    f"({current_mb['available_weight_kg']:.2f} kg dari input {batch.weight_kg:.2f} kg "
                    f"setelah residu kontaminan {current_mb['residual_weight_kg']:.2f} kg)."
                ),
            )

        total_allocated_kg += item.allocated_weight_kg
        total_co2e_kg += calculate_co2e_avoided_for_clean_mass(
            material_type=batch.material_type,
            clean_mass_kg=item.allocated_weight_kg,
            is_b3_flagged=False,
        )
        validated_batches.append((batch, round(item.allocated_weight_kg, 4)))

    if total_allocated_kg > payload.total_product_weight_kg + 1e-6:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Total massa daur ulang teralokasi ({total_allocated_kg:.2f} kg) tidak boleh melebihi "
                f"berat total produk jadi ({payload.total_product_weight_kg:.2f} kg)."
            ),
        )

    recycled_pct = round((total_allocated_kg / payload.total_product_weight_kg) * 100.0, 2)
    total_co2e_rounded = round(total_co2e_kg, 4)
    dpp_code = _generate_next_dpp_code(db)
    issued_ts = datetime.now(timezone.utc).isoformat()

    canonical_trace = ";".join(f"{b.batch_code}:{w:.4f}" for b, w in sorted(validated_batches, key=lambda x: x[0].batch_code))
    canonical_digest_input = (
        f"{dpp_code}|{payload.product_sku}|{proc.id}|{payload.total_product_weight_kg:.4f}|"
        f"{recycled_pct:.2f}|{total_co2e_rounded:.4f}|{canonical_trace}|{issued_ts}"
    )
    v_hash = hashlib.sha256(canonical_digest_input.encode("utf-8")).hexdigest()

    has_sim_source = payload.is_simulation_data or any(b.is_simulation_data for b, _ in validated_batches)
    dpp = DigitalProductPassport(
        dpp_code=dpp_code,
        product_name=payload.product_name,
        product_sku=payload.product_sku,
        processor_id=payload.processor_id,
        total_product_weight_kg=round(payload.total_product_weight_kg, 4),
        recycled_content_pct=recycled_pct,
        total_co2e_avoided_kg=total_co2e_rounded,
        verification_hash=v_hash,
        is_simulation_data=has_sim_source,
    )
    db.add(dpp)
    db.flush()

    for batch, alloc_w in validated_batches:
        db.add(
            DPPBatchLink(
                dpp_id=dpp.id,
                batch_id=batch.id,
                allocated_weight_kg=alloc_w,
            )
        )
        batch.status = BatchStatus.Terolah

    db.commit()
    db.refresh(dpp)
    event_broker.publish_event(
        event_type="dpp_issued",
        source_pov="recycler_processor",
        target_povs=["waste_generator", "environmental_auditor"],
        title=f"Paspor {dpp.dpp_code} terbit",
        detail=f"{proc.name} menerbitkan {dpp.product_name} ({dpp.recycled_content_pct:.1f}% daur ulang, {dpp.total_co2e_avoided_kg:,.1f} kg CO2e dicegah).",
        payload={
            "dpp_id": dpp.id,
            "dpp_code": dpp.dpp_code,
            "verification_hash": dpp.verification_hash,
            "processor_name": proc.name,
        },
    )
    return serialize_dpp(dpp)


@router.get("/dpp/{dpp_id}/qr")
def get_dpp_public_qr_code(
    dpp_id: int,
    format: str = Query(default="png", pattern="^(png|svg)$"),
    base_url: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    dpp = db.query(DigitalProductPassport).filter(DigitalProductPassport.id == dpp_id).first()
    if dpp is None:
        raise HTTPException(status_code=404, detail="Digital Product Passport tidak ditemukan.")

    frontend_origin = (base_url or os.environ.get("FRONTEND_BASE_URL", "http://localhost:3000")).rstrip("/")
    verify_url = f"{frontend_origin}/verify/{dpp.verification_hash}"

    if format == "svg":
        svg_bytes = generate_qr_svg_bytes(verify_url)
        return Response(
            content=svg_bytes,
            media_type="image/svg+xml",
            headers={"Content-Disposition": f'inline; filename="{dpp.dpp_code}_Verify_QR.svg"'},
        )

    png_bytes = generate_qr_png_bytes(verify_url)
    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="{dpp.dpp_code}_Verify_QR.png"'},
    )


@router.get("/verify/{verification_hash}")
def verify_public_digital_product_passport(
    verification_hash: str,
    db: Session = Depends(get_db),
):
    dpp = (
        db.query(DigitalProductPassport)
        .filter(DigitalProductPassport.verification_hash == verification_hash)
        .first()
    )
    if dpp is None:
        raise HTTPException(
            status_code=404,
            detail="Hash verifikasi Digital Product Passport tidak terdaftar atau tidak valid.",
        )

    serialized = serialize_dpp(dpp)
    formula_breakdown = []
    for trace in serialized.batch_traces:
        ef_spec = EMISSION_FACTORS[trace.material_type]
        formula_breakdown.append(
            {
                "batch_code": trace.batch_code,
                "material_type": trace.material_type.value,
                "allocated_weight_kg": trace.allocated_weight_kg,
                "net_avoided_ef": ef_spec.net_avoided_ef,
                "co2e_avoided_kg": trace.co2e_avoided_kg,
                "calculation_expression": (
                    f"{trace.allocated_weight_kg:.2f} kg x ({ef_spec.baseline_disposal_virgin_ef:.2f} - "
                    f"{ef_spec.circular_processing_ef:.2f}) kg CO2e/kg = {trace.co2e_avoided_kg:.2f} kg CO2e"
                ),
                "methodology_reference": ef_spec.methodology_reference,
            }
        )

    return {
        "verified": True,
        "hash_algorithm": "SHA-256",
        "verification_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "simulation_disclaimer": (
            "Data Simulasi Laboratorium (TKT 3-4)" if serialized.is_simulation_data else None
        ),
        "passport": serialized.model_dump(),
        "co2e_calculation_proof": formula_breakdown,
    }
