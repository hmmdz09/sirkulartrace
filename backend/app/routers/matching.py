"""AI Suitability Classifier and Industrial Symbiosis Partner Matching endpoints."""

import json
import threading
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.ml.symbiosis_matcher import evaluate_symbiosis_candidate
from app.services.event_bus import event_broker
from app.models import (
    OrgType,
    Organization,
    ProcessorDemand,
    SuitabilityClass,
    SymbiosisMatch,
    WasteBatch,
)
from app.schemas import (
    LockSymbiosisRequest,
    ProcessorDemandCreate,
    ProcessorDemandOut,
    SymbiosisMatchOut,
)

router = APIRouter(prefix="/api", tags=["AI Suitability & Symbiosis Matching"])

# Serializes only the brief SQLite write transaction after concurrent ML inference completes,
# preventing SQLITE_BUSY_SNAPSHOT when multiple requests evaluate the same batch simultaneously.
_MATCH_WRITE_LOCK = threading.Lock()


def _serialize_match(m: SymbiosisMatch) -> SymbiosisMatchOut:
    demand = m.demand
    proc = demand.processor
    batch = m.batch
    return SymbiosisMatchOut(
        id=m.id,
        batch_id=m.batch_id,
        batch_code=batch.batch_code,
        demand_id=m.demand_id,
        processor_id=proc.id,
        processor_name=proc.name,
        processor_city=proc.city,
        accepted_material_type=demand.accepted_material_type,
        suitability_class=m.suitability_class,
        ml_confidence=m.ml_confidence,
        symbiosis_score=m.symbiosis_score,
        distance_km=m.distance_km,
        estimated_logistics_cost_idr=m.estimated_logistics_cost_idr,
        net_economic_value_idr=m.net_economic_value_idr,
        co2e_avoided_kg=m.co2e_avoided_kg,
        explanation=json.loads(m.explanation_json),
        is_locked=m.is_locked,
        created_at=m.created_at,
    )


@router.get("/demands", response_model=list[ProcessorDemandOut])
def list_processor_demands(db: Session = Depends(get_db)):
    demands = db.query(ProcessorDemand).filter(ProcessorDemand.is_active.is_(True)).order_by(ProcessorDemand.id.asc()).all()
    return [
        ProcessorDemandOut(
            id=d.id,
            processor_id=d.processor_id,
            processor_name=d.processor.name,
            processor_city=d.processor.city,
            accepted_material_type=d.accepted_material_type,
            max_contamination_pct=d.max_contamination_pct,
            max_moisture_pct=d.max_moisture_pct,
            monthly_capacity_kg=d.monthly_capacity_kg,
            unit_value_idr_per_kg=d.unit_value_idr_per_kg,
            processing_cost_idr_per_kg=d.processing_cost_idr_per_kg,
            is_active=d.is_active,
        )
        for d in demands
    ]


@router.post("/demands", response_model=ProcessorDemandOut, status_code=201)
def create_processor_demand(payload: ProcessorDemandCreate, db: Session = Depends(get_db)):
    proc = db.query(Organization).filter(Organization.id == payload.processor_id).first()
    if proc is None or proc.org_type != OrgType.recycler_processor:
        raise HTTPException(status_code=400, detail="Organisasi pengolah daur ulang (recycler_processor) tidak valid.")

    d = ProcessorDemand(**payload.model_dump())
    db.add(d)
    db.commit()
    db.refresh(d)
    return ProcessorDemandOut(
        id=d.id,
        processor_id=d.processor_id,
        processor_name=proc.name,
        processor_city=proc.city,
        accepted_material_type=d.accepted_material_type,
        max_contamination_pct=d.max_contamination_pct,
        max_moisture_pct=d.max_moisture_pct,
        monthly_capacity_kg=d.monthly_capacity_kg,
        unit_value_idr_per_kg=d.unit_value_idr_per_kg,
        processing_cost_idr_per_kg=d.processing_cost_idr_per_kg,
        is_active=d.is_active,
    )


@router.post("/matching/recommend/{batch_id}", response_model=list[SymbiosisMatchOut])
def recommend_symbiosis_partners(batch_id: int, db: Session = Depends(get_db)):
    batch = db.query(WasteBatch).filter(WasteBatch.id == batch_id).first()
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch limbah tidak ditemukan.")
    if batch.is_b3_flagged:
        raise HTTPException(
            status_code=400,
            detail=(
                "Guardrail Regulasi B3: Batch limbah B3 diblokir dari jalur marketplace sirkular non-B3 "
                "dan wajib dikelola melalui pengelola limbah B3 berizin KLHK."
            ),
        )

    generator = batch.generator
    demands = db.query(ProcessorDemand).filter(ProcessorDemand.is_active.is_(True)).all()
    if not demands:
        return []

    locked_demand_ids = {
        row[0]
        for row in db.query(SymbiosisMatch.demand_id)
        .filter(SymbiosisMatch.batch_id == batch.id, SymbiosisMatch.is_locked.is_(True))
        .all()
    }

    computed_candidates = []
    for demand in demands:
        if demand.id in locked_demand_ids:
            continue
        res = evaluate_symbiosis_candidate(
            batch=batch,
            generator=generator,
            demand=demand,
            processor=demand.processor,
        )
        computed_candidates.append(res)

    # Release read snapshot before acquiring write lock so SQLite WAL commits cleanly under load.
    batch_pk = batch.id
    db.commit()

    with _MATCH_WRITE_LOCK:
        db.query(SymbiosisMatch).filter(
            SymbiosisMatch.batch_id == batch_pk,
            SymbiosisMatch.is_locked.is_(False),
        ).delete(synchronize_session=False)

        for res in computed_candidates:
            db.add(
                SymbiosisMatch(
                    batch_id=batch_pk,
                    demand_id=res["demand_id"],
                    suitability_class=res["suitability_class"],
                    ml_confidence=res["ml_confidence"],
                    symbiosis_score=res["symbiosis_score"],
                    distance_km=res["distance_km"],
                    estimated_logistics_cost_idr=res["estimated_logistics_cost_idr"],
                    net_economic_value_idr=res["net_economic_value_idr"],
                    co2e_avoided_kg=res["co2e_avoided_kg"],
                    explanation_json=json.dumps(res["explanation"], ensure_ascii=False),
                    is_locked=False,
                )
            )
        db.commit()

    matches = (
        db.query(SymbiosisMatch)
        .filter(SymbiosisMatch.batch_id == batch_pk)
        .order_by(SymbiosisMatch.is_locked.desc(), SymbiosisMatch.symbiosis_score.desc())
        .all()
    )
    return [_serialize_match(m) for m in matches]


@router.get("/matching/batch/{batch_id}", response_model=list[SymbiosisMatchOut])
def get_matches_for_batch(batch_id: int, db: Session = Depends(get_db)):
    batch = db.query(WasteBatch).filter(WasteBatch.id == batch_id).first()
    if batch is None:
        raise HTTPException(status_code=404, detail="Batch limbah tidak ditemukan.")
    matches = (
        db.query(SymbiosisMatch)
        .filter(SymbiosisMatch.batch_id == batch_id)
        .order_by(SymbiosisMatch.is_locked.desc(), SymbiosisMatch.symbiosis_score.desc())
        .all()
    )
    return [_serialize_match(m) for m in matches]


@router.post("/matching/lock", response_model=SymbiosisMatchOut)
def lock_symbiosis_contract(req: LockSymbiosisRequest, db: Session = Depends(get_db)):
    match = db.query(SymbiosisMatch).filter(SymbiosisMatch.id == req.match_id).first()
    if match is None:
        raise HTTPException(status_code=404, detail="Rekomendasi simbiosis tidak ditemukan.")

    batch = match.batch
    if batch.is_b3_flagged:
        raise HTTPException(status_code=400, detail="Batch limbah B3 dilarang dikunci pada kontrak sirkular non-B3.")
    if match.suitability_class == SuitabilityClass.Tidak_Sesuai_Risiko_Kontaminasi:
        raise HTTPException(
            status_code=400,
            detail="Kontrak ditolak: Hasil klasifikasi AI menunjukkan risiko kontaminasi tinggi / tidak sesuai spesifikasi.",
        )

    db.query(SymbiosisMatch).filter(SymbiosisMatch.batch_id == batch.id).update(
        {SymbiosisMatch.is_locked: False}, synchronize_session=False
    )
    match.is_locked = True
    batch.status = req.advance_to_status

    db.commit()
    db.refresh(match)
    serialized = _serialize_match(match)
    event_broker.publish_event(
        event_type="match_locked",
        source_pov="recycler_processor",
        target_povs=["waste_generator", "environmental_auditor"],
        title=f"Kontrak {serialized.batch_code} terkunci",
        detail=f"{serialized.processor_name} mengunci {serialized.batch_code} (skor {serialized.symbiosis_score:.1f}, status {batch.status.value}).",
        payload={
            "batch_id": batch.id,
            "batch_code": serialized.batch_code,
            "processor_name": serialized.processor_name,
            "status": batch.status.value,
        },
    )
    return serialized
