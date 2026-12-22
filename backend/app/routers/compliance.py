"""Mass balance accounting, CO2e compliance ledger, and ReportLab PDF / CSV exports."""

import csv
import io
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import DPPBatchLink, DigitalProductPassport, WasteBatch
from app.services.carbon_calculator import (
    calculate_batch_potential_co2e,
    compute_batch_mass_balance,
    compute_carbon_equivalencies,
    list_emission_factor_specs,
)
from app.services.pdf_exporter import generate_compliance_esg_pdf

router = APIRouter(prefix="/api/compliance", tags=["Mass Balance & ESG/Pertek Compliance"])


def build_compliance_report_data(db: Session) -> dict:
    batches = db.query(WasteBatch).order_by(WasteBatch.id.asc()).all()
    dpps = db.query(DigitalProductPassport).order_by(DigitalProductPassport.id.asc()).all()
    alloc_rows = (
        db.query(DPPBatchLink.batch_id, func.coalesce(func.sum(DPPBatchLink.allocated_weight_kg), 0.0))
        .group_by(DPPBatchLink.batch_id)
        .all()
    )
    alloc_map = {r[0]: float(r[1]) for r in alloc_rows}

    batch_ledger = []
    non_b3_input_kg = 0.0
    non_b3_residual_kg = 0.0
    non_b3_allocated_kg = 0.0
    non_b3_available_kg = 0.0
    b3_flagged_batches = 0
    b3_flagged_weight_kg = 0.0
    potential_co2e_kg = 0.0
    all_mass_valid = True

    for b in batches:
        allocated_kg = alloc_map.get(b.id, 0.0)
        mb = compute_batch_mass_balance(
            weight_kg=b.weight_kg,
            contamination_pct=b.contamination_pct,
            already_allocated_kg=allocated_kg,
        )
        mass_ok = (mb["allocated_weight_kg"] + mb["residual_weight_kg"]) <= (mb["input_weight_kg"] + 1e-6)
        if not mass_ok:
            all_mass_valid = False

        co2e = calculate_batch_potential_co2e(
            material_type=b.material_type,
            weight_kg=b.weight_kg,
            contamination_pct=b.contamination_pct,
            is_b3_flagged=b.is_b3_flagged,
        )

        if b.is_b3_flagged:
            b3_flagged_batches += 1
            b3_flagged_weight_kg += b.weight_kg
        else:
            non_b3_input_kg += mb["input_weight_kg"]
            non_b3_residual_kg += mb["residual_weight_kg"]
            non_b3_allocated_kg += mb["allocated_weight_kg"]
            non_b3_available_kg += mb["available_weight_kg"]
            potential_co2e_kg += co2e

        batch_ledger.append(
            {
                "batch_id": b.id,
                "batch_code": b.batch_code,
                "generator_name": b.generator.name if b.generator else "-",
                "generator_pertek_no": b.generator.pertek_license_no if b.generator else "-",
                "material_type": b.material_type.value,
                "intake_source": b.intake_source.value,
                "status": b.status.value,
                "is_b3_flagged": b.is_b3_flagged,
                "b3_block_reason": b.b3_Block_reason,
                "is_simulation_data": b.is_simulation_data,
                "contamination_pct": b.contamination_pct,
                "moisture_pct": b.moisture_pct,
                "input_weight_kg": mb["input_weight_kg"],
                "residual_weight_kg": mb["residual_weight_kg"],
                "clean_recoverable_kg": mb["clean_recoverable_kg"],
                "allocated_weight_kg": mb["allocated_weight_kg"],
                "available_weight_kg": mb["available_weight_kg"],
                "mass_balance_valid": mass_ok,
                "potential_co2e_avoided_kg": co2e,
                "created_at": b.created_at.isoformat(),
            }
        )

    verified_dpp_co2e = round(sum(d.total_co2e_avoided_kg for d in dpps), 4)

    return {
        "totals": {
            "total_batches": len(batches),
            "non_b3_batches": len(batches) - b3_flagged_batches,
            "b3_flagged_batches": b3_flagged_batches,
            "b3_flagged_weight_kg": round(b3_flagged_weight_kg, 2),
            "non_b3_input_weight_kg": round(non_b3_input_kg, 2),
            "non_b3_residual_kg": round(non_b3_residual_kg, 2),
            "allocated_to_dpp_kg": round(non_b3_allocated_kg, 2),
            "non_b3_available_kg": round(non_b3_available_kg, 2),
            "mass_conservation_valid": all_mass_valid,
            "mass_conservation_equation": "Berat_Input_Batch >= Berat_Dialokasikan_DPP + Berat_Residu_Kontaminan",
            "potential_co2e_avoided_kg": round(potential_co2e_kg, 2),
            "verified_dpp_co2e_avoided_kg": round(verified_dpp_co2e, 2),
            "carbon_equivalencies": compute_carbon_equivalencies(verified_dpp_co2e),
        },
        "emission_factors": list_emission_factor_specs(),
        "batch_ledger": batch_ledger,
    }


@router.get("/summary")
def get_compliance_summary(db: Session = Depends(get_db)):
    return build_compliance_report_data(db)


@router.get("/export/pdf")
def export_compliance_pdf(db: Session = Depends(get_db)):
    data = build_compliance_report_data(db)
    pdf_bytes = generate_compliance_esg_pdf(data)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="Laporan_Neraca_Limbah_ESG_SirkularTrace.pdf"',
        },
    )


@router.get("/export/csv")
def export_compliance_csv(db: Session = Depends(get_db)):
    data = build_compliance_report_data(db)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(
        [
            "batch_code",
            "generator_name",
            "generator_pertek_no",
            "material_type",
            "intake_source",
            "status",
            "is_b3_flagged",
            "is_simulation_data",
            "input_weight_kg",
            "contamination_pct",
            "residual_weight_kg",
            "allocated_dpp_weight_kg",
            "available_clean_weight_kg",
            "mass_balance_valid",
            "potential_co2e_avoided_kg",
            "created_at",
        ]
    )
    for row in data["batch_ledger"]:
        writer.writerow(
            [
                row["batch_code"],
                row["generator_name"],
                row["generator_pertek_no"],
                row["material_type"],
                row["intake_source"],
                row["status"],
                row["is_b3_flagged"],
                row["is_simulation_data"],
                row["input_weight_kg"],
                row["contamination_pct"],
                row["residual_weight_kg"],
                row["allocated_weight_kg"],
                row["available_weight_kg"],
                row["mass_balance_valid"],
                row["potential_co2e_avoided_kg"],
                row["created_at"],
            ]
        )

    csv_bytes = out.getvalue().encode("utf-8-sig")
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="Audit_Neraca_Limbah_SirkularTrace.csv"',
        },
    )
