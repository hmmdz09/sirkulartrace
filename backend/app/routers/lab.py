"""TKT 3-4 Laboratory testing endpoints and proposal dossier exporters."""

from datetime import datetime, timezone
import json
from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import LabTestRun
from app.schemas import LabRunOut
from app.services.lab_runner import (
    compile_markdown_dossier,
    execute_iot_benchmark_suite,
    execute_load_test_suite,
    execute_math_validation_suite,
    execute_ml_evaluation_suite,
    serialize_lab_run,
)
from app.services.event_bus import event_broker
from app.services.pdf_exporter import generate_tkt_lab_dossier_pdf

router = APIRouter(prefix="/api/lab", tags=["TKT 3-4 Laboratory Verification"])


@router.get("/runs", response_model=list[LabRunOut])
def list_lab_test_runs(db: Session = Depends(get_db)):
    runs = db.query(LabTestRun).order_by(LabTestRun.id.desc()).limit(25).all()
    return [serialize_lab_run(r) for r in runs]


@router.post("/run-ml-eval", response_model=LabRunOut)
def run_ml_evaluation_endpoint(db: Session = Depends(get_db)):
    run = execute_ml_evaluation_suite(db)
    event_broker.publish_event(
        event_type="lab_run_completed",
        source_pov="environmental_auditor",
        target_povs=["environmental_auditor"],
        title=f"Uji Lab {run.run_code}: {run.status.value}",
        detail=run.test_suite_name,
        payload={"run_code": run.run_code, "status": run.status.value},
    )
    return run


@router.post("/run-math-validation", response_model=LabRunOut)
def run_math_validation_endpoint(db: Session = Depends(get_db)):
    run = execute_math_validation_suite(db)
    event_broker.publish_event(
        event_type="lab_run_completed",
        source_pov="environmental_auditor",
        target_povs=["environmental_auditor"],
        title=f"Uji Lab {run.run_code}: {run.status.value}",
        detail=run.test_suite_name,
        payload={"run_code": run.run_code, "status": run.status.value},
    )
    return run


@router.post("/run-iot-benchmark", response_model=LabRunOut)
async def run_iot_benchmark_endpoint(request: Request, db: Session = Depends(get_db)):
    run = await execute_iot_benchmark_suite(request.app, db)
    event_broker.publish_event(
        event_type="lab_run_completed",
        source_pov="environmental_auditor",
        target_povs=["environmental_auditor"],
        title=f"Uji Lab {run.run_code}: {run.status.value}",
        detail=run.test_suite_name,
        payload={"run_code": run.run_code, "status": run.status.value},
    )
    return run


@router.post("/run-load-test", response_model=LabRunOut)
async def run_load_test_endpoint(request: Request, db: Session = Depends(get_db)):
    run = await execute_load_test_suite(request.app, db, total_requests=100)
    event_broker.publish_event(
        event_type="lab_run_completed",
        source_pov="environmental_auditor",
        target_povs=["environmental_auditor"],
        title=f"Uji Lab {run.run_code}: {run.status.value}",
        detail=run.test_suite_name,
        payload={"run_code": run.run_code, "status": run.status.value},
    )
    return run


@router.post("/run-all", response_model=list[LabRunOut])
async def run_all_lab_suites_endpoint(request: Request, db: Session = Depends(get_db)):
    r1 = execute_ml_evaluation_suite(db)
    r2 = execute_math_validation_suite(db)
    r3 = await execute_iot_benchmark_suite(request.app, db)
    r4 = await execute_load_test_suite(request.app, db, total_requests=100)
    event_broker.publish_event(
        event_type="lab_run_completed",
        source_pov="environmental_auditor",
        target_povs=["environmental_auditor"],
        title="4 Uji Lab TKT 3-4 selesai",
        detail=f"{r1.run_code}, {r2.run_code}, {r3.run_code}, {r4.run_code} diperbarui.",
        payload={"runs": [r1.run_code, r2.run_code, r3.run_code, r4.run_code]},
    )
    return [r1, r2, r3, r4]


def _collect_latest_four_suites(db: Session) -> list[dict]:
    runs = db.query(LabTestRun).order_by(LabTestRun.id.desc()).all()
    seen_suites: set[str] = set()
    selected: list[dict] = []
    for r in runs:
        if r.test_suite_name not in seen_suites:
            seen_suites.add(r.test_suite_name)
            selected.append(
                {
                    "id": r.id,
                    "run_code": r.run_code,
                    "test_suite_name": r.test_suite_name,
                    "status": r.status.value,
                    "summary_metrics": json.loads(r.summary_metrics_json),
                    "executed_at": r.executed_at.isoformat(),
                }
            )
    selected.sort(key=lambda item: item["test_suite_name"])
    return selected


@router.get("/export/markdown")
async def export_lab_dossier_markdown(request: Request, db: Session = Depends(get_db)):
    suites = _collect_latest_four_suites(db)
    if len(suites) < 4:
        await run_all_lab_suites_endpoint(request, db)
        suites = _collect_latest_four_suites(db)

    compiled_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    md_text = compile_markdown_dossier(suites, compiled_at)
    return Response(
        content=md_text.encode("utf-8"),
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="Laporan_Hasil_Uji_TKT3-4_SirkularTrace.md"',
        },
    )


@router.get("/export/pdf")
async def export_lab_dossier_pdf(request: Request, db: Session = Depends(get_db)):
    suites = _collect_latest_four_suites(db)
    if len(suites) < 4:
        await run_all_lab_suites_endpoint(request, db)
        suites = _collect_latest_four_suites(db)

    compiled_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    pdf_bytes = generate_tkt_lab_dossier_pdf(suites, compiled_at)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="Laporan_Hasil_Uji_TKT3-4_SirkularTrace.pdf"',
        },
    )
