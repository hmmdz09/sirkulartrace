"""Executive dashboard KPIs and organization endpoints."""

import json
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import (
    BatchStatus,
    DPPBatchLink,
    DigitalProductPassport,
    IoTTelemetryLog,
    LabTestRun,
    MaterialType,
    OrgType,
    Organization,
    ProcessorDemand,
    SymbiosisMatch,
    WasteBatch,
)
from app.schemas import OrganizationCreate, OrganizationOut
from app.services.carbon_calculator import (
    calculate_batch_potential_co2e,
    calculate_co2e_avoided_for_clean_mass,
    compute_batch_mass_balance,
)
from app.services.event_bus import event_broker

router = APIRouter(prefix="/api", tags=["Dashboard & Organizations"])


@router.get("/organizations", response_model=list[OrganizationOut])
def list_organizations(
    org_type: OrgType | None = Query(default=None),
    db: Session = Depends(get_db),
):
    q = db.query(Organization)
    if org_type is not None:
        q = q.filter(Organization.org_type == org_type)
    return q.order_by(Organization.id.asc()).all()


@router.post("/organizations", response_model=OrganizationOut, status_code=201)
def create_organization(payload: OrganizationCreate, db: Session = Depends(get_db)):
    org = Organization(**payload.model_dump())
    db.add(org)
    db.commit()
    db.refresh(org)
    event_broker.publish_event(
        event_type="organization_created",
        source_pov=org.org_type.value,
        target_povs=["waste_generator", "recycler_processor", "environmental_auditor"],
        title=f"Organisasi baru: {org.name}",
        detail=f"Entitas {org.org_type.value} ({org.city}) ditambahkan ke jaringan.",
        payload={"org_id": org.id, "org_type": org.org_type.value, "name": org.name},
    )
    return org


@router.get("/dashboard/summary")
def get_dashboard_summary(
    org_id: int | None = Query(default=None),
    role: OrgType | None = Query(default=None),
    db: Session = Depends(get_db),
):
    all_batches = db.query(WasteBatch).order_by(WasteBatch.id.desc()).all()
    all_dpps = db.query(DigitalProductPassport).order_by(DigitalProductPassport.id.desc()).all()
    all_locked_matches = (
        db.query(SymbiosisMatch).filter(SymbiosisMatch.is_locked.is_(True)).all()
    )
    demands_query = db.query(ProcessorDemand).filter(ProcessorDemand.is_active.is_(True))
    if org_id is not None and role == OrgType.recycler_processor:
        demands_query = demands_query.filter(ProcessorDemand.processor_id == org_id)
    active_demands = demands_query.order_by(ProcessorDemand.id.asc()).all()

    accepted_materials_for_proc = {d.accepted_material_type for d in active_demands}

    alloc_rows = (
        db.query(
            DPPBatchLink.batch_id,
            func.coalesce(func.sum(DPPBatchLink.allocated_weight_kg), 0.0),
        )
        .group_by(DPPBatchLink.batch_id)
        .all()
    )
    alloc_by_batch = {r[0]: float(r[1]) for r in alloc_rows}

    # Apply strict entity filtering when org_id is specified for generator or processor POV.
    if org_id is not None and role == OrgType.waste_generator:
        batches = [b for b in all_batches if b.generator_id == org_id]
        batch_id_set = {b.id for b in batches}
        locked_matches = [m for m in all_locked_matches if m.batch_id in batch_id_set]
        dpps = [
            d
            for d in all_dpps
            if any(link.batch_id in batch_id_set for link in d.batch_links)
        ]
    elif org_id is not None and role == OrgType.recycler_processor:
        demand_id_set = {d.id for d in active_demands}
        locked_matches = [m for m in all_locked_matches if m.demand_id in demand_id_set]
        matched_batch_ids = {m.batch_id for m in locked_matches}
        dpps = [d for d in all_dpps if d.processor_id == org_id]
        batches = [
            b
            for b in all_batches
            if (not b.is_b3_flagged)
            and (
                b.id in matched_batch_ids
                or b.material_type in accepted_materials_for_proc
            )
        ]
    else:
        batches = all_batches
        locked_matches = all_locked_matches
        dpps = all_dpps

    total_diverted_kg = 0.0
    total_recorded_non_b3_kg = 0.0
    total_available_clean_kg = 0.0
    total_residual_kg = 0.0
    total_allocated_dpp_kg = 0.0
    b3_blocked_count = 0
    b3_blocked_kg = 0.0
    potential_co2e_kg = 0.0

    material_stats: dict[str, dict[str, float | str]] = {
        m.value: {
            "material_type": m.value,
            "recorded_kg": 0.0,
            "diverted_kg": 0.0,
            "allocated_dpp_kg": 0.0,
            "available_kg": 0.0,
            "co2e_avoided_kg": 0.0,
        }
        for m in MaterialType
    }

    status_counts: dict[str, dict[str, float | int | str]] = {
        "Tercatat": {"status": "Tercatat", "count": 0, "weight_kg": 0.0},
        "Dicocokkan": {"status": "Dicocokkan", "count": 0, "weight_kg": 0.0},
        "Dalam_Pengiriman": {"status": "Dalam_Pengiriman", "count": 0, "weight_kg": 0.0},
        "Terolah": {"status": "Terolah", "count": 0, "weight_kg": 0.0},
        "Diblokir_B3": {"status": "Diblokir_B3", "count": 0, "weight_kg": 0.0},
    }

    for b in batches:
        if b.is_b3_flagged:
            b3_blocked_count += 1
            b3_blocked_kg += b.weight_kg
            status_counts["Diblokir_B3"]["count"] = (
                int(status_counts["Diblokir_B3"]["count"]) + 1
            )
            status_counts["Diblokir_B3"]["weight_kg"] = round(
                float(status_counts["Diblokir_B3"]["weight_kg"]) + b.weight_kg, 2
            )
            continue

        total_recorded_non_b3_kg += b.weight_kg
        mb = compute_batch_mass_balance(
            weight_kg=b.weight_kg,
            contamination_pct=b.contamination_pct,
            already_allocated_kg=alloc_by_batch.get(b.id, 0.0),
        )
        total_residual_kg += mb["residual_weight_kg"]
        total_allocated_dpp_kg += mb["allocated_weight_kg"]
        total_available_clean_kg += mb["available_weight_kg"]

        batch_co2 = calculate_batch_potential_co2e(
            material_type=b.material_type,
            weight_kg=b.weight_kg,
            contamination_pct=b.contamination_pct,
            is_b3_flagged=False,
        )
        potential_co2e_kg += batch_co2

        st_key = b.status.value
        status_counts[st_key]["count"] = int(status_counts[st_key]["count"]) + 1
        status_counts[st_key]["weight_kg"] = round(
            float(status_counts[st_key]["weight_kg"]) + b.weight_kg, 2
        )

        m_entry = material_stats[b.material_type.value]
        m_entry["recorded_kg"] = round(float(m_entry["recorded_kg"]) + b.weight_kg, 2)
        m_entry["allocated_dpp_kg"] = round(
            float(m_entry["allocated_dpp_kg"]) + mb["allocated_weight_kg"], 2
        )
        m_entry["available_kg"] = round(
            float(m_entry["available_kg"]) + mb["available_weight_kg"], 2
        )

        if b.status in {
            BatchStatus.Dicocokkan,
            BatchStatus.Dalam_Pengiriman,
            BatchStatus.Terolah,
        }:
            total_diverted_kg += mb["clean_recoverable_kg"]
            m_entry["diverted_kg"] = round(
                float(m_entry["diverted_kg"]) + mb["clean_recoverable_kg"], 2
            )
            m_entry["co2e_avoided_kg"] = round(
                float(m_entry["co2e_avoided_kg"]) + batch_co2, 2
            )

    net_economic_idr = round(sum(m.net_economic_value_idr for m in locked_matches), 2)
    diverted_co2e_kg = round(sum(m.co2e_avoided_kg for m in locked_matches), 2)
    verified_dpp_co2e_kg = round(sum(d.total_co2e_avoided_kg for d in dpps), 2)
    has_sim = any(b.is_simulation_data for b in batches) or any(
        d.is_simulation_data for d in dpps
    )

    active_materials = [
        v
        for v in material_stats.values()
        if float(v["recorded_kg"]) > 0 or float(v["allocated_dpp_kg"]) > 0
    ]

    total_monthly_capacity_kg = round(
        sum(d.monthly_capacity_kg for d in active_demands), 2
    )
    avg_recycled_pct = (
        round(sum(d.recycled_content_pct for d in dpps) / len(dpps), 1) if dpps else 0.0
    )

    demands_summary = [
        {
            "id": d.id,
            "processor_id": d.processor_id,
            "processor_name": d.processor.name if d.processor else "-",
            "processor_city": d.processor.city if d.processor else "-",
            "accepted_material_type": d.accepted_material_type.value,
            "max_contamination_pct": d.max_contamination_pct,
            "max_moisture_pct": d.max_moisture_pct,
            "monthly_capacity_kg": d.monthly_capacity_kg,
            "unit_value_idr_per_kg": d.unit_value_idr_per_kg,
        }
        for d in active_demands
    ]

    recent_iot = (
        db.query(IoTTelemetryLog).order_by(IoTTelemetryLog.id.desc()).limit(6).all()
    )
    recent_iot_summary = [
        {
            "id": log.id,
            "device_id": log.device_id,
            "measured_weight_kg": log.measured_weight_kg,
            "calibration_error_pct": log.calibration_error_pct,
            "ingest_latency_ms": log.ingest_latency_ms,
            "converted_batch_id": log.converted_batch_id,
            "created_at": log.created_at.isoformat(),
        }
        for log in recent_iot
    ]

    lab_rows = db.query(LabTestRun).order_by(LabTestRun.id.desc()).all()
    seen_suites: set[str] = set()
    latest_lab_runs_summary = []
    for lr in lab_rows:
        if lr.test_suite_name not in seen_suites:
            seen_suites.add(lr.test_suite_name)
            parsed_m = json.loads(lr.summary_metrics_json)
            latest_lab_runs_summary.append(
                {
                    "run_code": lr.run_code,
                    "test_suite_name": lr.test_suite_name,
                    "status": lr.status.value,
                    "executed_at": lr.executed_at.isoformat(),
                    "headline": (
                        f"Akurasi {parsed_m['accuracy'] * 100:.2f}%"
                        if "accuracy" in parsed_m
                        else f"Eror {parsed_m['mean_relative_error_pct']:.4f}%"
                        if "mean_relative_error_pct" in parsed_m
                        else f"Ingest {parsed_m['mean_ingest_latency_ms']} ms"
                        if "mean_ingest_latency_ms" in parsed_m
                        else f"Sukses {parsed_m['success_rate_pct']}%"
                        if "success_rate_pct" in parsed_m
                        else lr.status.value
                    ),
                }
            )
    latest_lab_runs_summary.sort(key=lambda item: item["test_suite_name"])

    # Global ecosystem summary connecting all 3 POVs regardless of single-entity filter
    all_orgs = db.query(Organization).all()
    eco_non_b3_kg = 0.0
    eco_b3_count = 0
    eco_pending_match_count = 0
    eco_matched_ready_dpp_count = 0
    eco_allocated_dpp_kg = 0.0
    eco_residual_kg = 0.0
    for b in all_batches:
        if b.is_b3_flagged:
            eco_b3_count += 1
            continue
        eco_non_b3_kg += b.weight_kg
        b_mb = compute_batch_mass_balance(
            weight_kg=b.weight_kg,
            contamination_pct=b.contamination_pct,
            already_allocated_kg=alloc_by_batch.get(b.id, 0.0),
        )
        eco_residual_kg += b_mb["residual_weight_kg"]
        eco_allocated_dpp_kg += b_mb["allocated_weight_kg"]
        if b.status == BatchStatus.Tercatat:
            eco_pending_match_count += 1
        elif b.status in {BatchStatus.Dicocokkan, BatchStatus.Dalam_Pengiriman} and b_mb["available_weight_kg"] > 0.01:
            eco_matched_ready_dpp_count += 1

    eco_verified_co2e_kg = round(sum(d.total_co2e_avoided_kg for d in all_dpps), 2)
    eco_lab_pass_count = sum(1 for item in latest_lab_runs_summary if item["status"] == "PASS")

    # End-to-end 3-POV ledger for currently scoped batches
    locked_by_batch: dict[int, SymbiosisMatch] = {}
    for lm in all_locked_matches:
        if lm.batch_id not in locked_by_batch or lm.id > locked_by_batch[lm.batch_id].id:
            locked_by_batch[lm.batch_id] = lm

    chain_ledger = []
    for b in batches:
        mb = compute_batch_mass_balance(
            weight_kg=b.weight_kg,
            contamination_pct=b.contamination_pct,
            already_allocated_kg=alloc_by_batch.get(b.id, 0.0),
        )
        batch_co2_potential = calculate_batch_potential_co2e(
            material_type=b.material_type,
            weight_kg=b.weight_kg,
            contamination_pct=b.contamination_pct,
            is_b3_flagged=b.is_b3_flagged,
        )
        locked_m = locked_by_batch.get(b.id)
        linked_dpps = []
        verified_batch_co2e = 0.0
        for link in b.dpp_links:
            dpp_obj = link.dpp
            if dpp_obj is None:
                continue
            link_co2 = calculate_co2e_avoided_for_clean_mass(
                material_type=b.material_type,
                clean_mass_kg=link.allocated_weight_kg,
                is_b3_flagged=b.is_b3_flagged,
            )
            verified_batch_co2e += link_co2
            linked_dpps.append(
                {
                    "dpp_id": dpp_obj.id,
                    "dpp_code": dpp_obj.dpp_code,
                    "product_name": dpp_obj.product_name,
                    "allocated_weight_kg": round(link.allocated_weight_kg, 2),
                    "verification_hash": dpp_obj.verification_hash,
                }
            )

        if b.is_b3_flagged:
            stage_code = "B3_BLOCKED"
        elif linked_dpps:
            stage_code = "DPP_VERIFIED"
        elif locked_m is not None or b.status in {BatchStatus.Dicocokkan, BatchStatus.Dalam_Pengiriman, BatchStatus.Terolah}:
            stage_code = "MATCHED_PENDING_DPP"
        else:
            stage_code = "RECORDED_PENDING_MATCH"

        chain_ledger.append(
            {
                "batch_id": b.id,
                "batch_code": b.batch_code,
                "generator_id": b.generator_id,
                "generator_name": b.generator.name if b.generator else "-",
                "material_type": b.material_type.value,
                "weight_kg": round(b.weight_kg, 2),
                "available_clean_kg": round(mb["available_weight_kg"], 2),
                "residual_kg": round(mb["residual_weight_kg"], 2),
                "allocated_dpp_kg": round(mb["allocated_weight_kg"], 2),
                "intake_source": b.intake_source.value,
                "status": b.status.value,
                "is_b3_flagged": b.is_b3_flagged,
                "b3_block_reason": b.b3_Block_reason,
                "matched_processor_name": (
                    locked_m.demand.processor.name
                    if locked_m and locked_m.demand and locked_m.demand.processor
                    else None
                ),
                "distance_km": round(locked_m.distance_km, 1) if locked_m else None,
                "net_economic_value_idr": round(locked_m.net_economic_value_idr, 0) if locked_m else None,
                "linked_dpps": linked_dpps,
                "verified_co2e_kg": round(verified_batch_co2e, 2),
                "potential_co2e_kg": round(batch_co2_potential, 2),
                "mass_balance_valid": bool(
                    b.is_b3_flagged
                    or (mb["allocated_weight_kg"] + mb["residual_weight_kg"] <= b.weight_kg + 1e-6)
                ),
                "stage_code": stage_code,
            }
        )

    return {
        "kpis": {
            "total_diverted_weight_kg": round(total_diverted_kg, 2),
            "total_recorded_non_b3_kg": round(total_recorded_non_b3_kg, 2),
            "total_available_clean_kg": round(total_available_clean_kg, 2),
            "total_residual_kg": round(total_residual_kg, 2),
            "total_allocated_dpp_kg": round(total_allocated_dpp_kg, 2),
            "net_circular_economic_value_idr": net_economic_idr,
            "total_co2e_avoided_kg": diverted_co2e_kg,
            "potential_all_batches_co2e_kg": round(potential_co2e_kg, 2),
            "verified_dpp_co2e_avoided_kg": verified_dpp_co2e_kg,
            "total_batches_count": len(batches),
            "b3_blocked_count": b3_blocked_count,
            "b3_blocked_weight_kg": round(b3_blocked_kg, 2),
            "total_dpp_issued_count": len(dpps),
            "avg_dpp_recycled_pct": avg_recycled_pct,
            "total_monthly_capacity_kg": total_monthly_capacity_kg,
            "locked_symbiosis_contracts_count": len(locked_matches),
            "mass_conservation_valid": round(
                total_allocated_dpp_kg + total_residual_kg - total_recorded_non_b3_kg, 4
            )
            <= 1e-6,
        },
        "ecosystem_flow": {
            "generator_orgs_count": sum(1 for o in all_orgs if o.org_type == OrgType.waste_generator),
            "processor_orgs_count": sum(1 for o in all_orgs if o.org_type == OrgType.recycler_processor),
            "auditor_orgs_count": sum(1 for o in all_orgs if o.org_type == OrgType.environmental_auditor),
            "batches_total_count": len(all_batches),
            "non_b3_recorded_kg": round(eco_non_b3_kg, 2),
            "pending_match_count": eco_pending_match_count,
            "b3_blocked_count": eco_b3_count,
            "locked_contracts_count": len(all_locked_matches),
            "matched_ready_dpp_count": eco_matched_ready_dpp_count,
            "dpps_issued_count": len(all_dpps),
            "allocated_dpp_kg": round(eco_allocated_dpp_kg, 2),
            "mass_conservation_valid": round(
                eco_allocated_dpp_kg + eco_residual_kg - eco_non_b3_kg, 4
            )
            <= 1e-6,
            "verified_co2e_kg": eco_verified_co2e_kg,
            "lab_passed_count": eco_lab_pass_count,
            "lab_total_count": 4,
        },
        "chain_ledger": chain_ledger,
        "material_allocation_trends": active_materials,
        "status_breakdown": list(status_counts.values()),
        "demands_summary": demands_summary,
        "recent_iot_summary": recent_iot_summary,
        "latest_lab_runs_summary": latest_lab_runs_summary,
        "has_simulation_data": has_sim,
        "simulation_label": "Data Simulasi Laboratorium (TKT 3-4)" if has_sim else None,
    }
