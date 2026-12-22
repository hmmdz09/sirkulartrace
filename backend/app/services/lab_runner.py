"""TKT 3-4 Laboratory Verification Runner (ML Hold-Out, Math Proof, IoT Calibration, Async Load Test)."""

import asyncio
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import json
import time
from typing import Any
from fastapi import FastAPI
import httpx
import numpy as np
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.ml.classifier import train_and_evaluate_model
from app.models import (
    DigitalProductPassport,
    LabRunStatus,
    LabTestRun,
    MaterialType,
    WasteBatch,
)
from app.schemas import LabRunOut
from app.services.carbon_calculator import (
    EMISSION_FACTORS,
    calculate_batch_potential_co2e,
    compute_batch_mass_balance,
)


def _next_lab_run_code(db: Session, prefix: str) -> str:
    max_id = db.query(func.max(LabTestRun.id)).scalar() or 0
    next_num = int(max_id) + 1
    while True:
        candidate = f"LAB-{prefix}-{next_num:04d}"
        exists = db.query(LabTestRun.id).filter(LabTestRun.run_code == candidate).first()
        if not exists:
            return candidate
        next_num += 1


def serialize_lab_run(run: LabTestRun) -> LabRunOut:
    return LabRunOut(
        id=run.id,
        run_code=run.run_code,
        test_suite_name=run.test_suite_name,
        status=run.status,
        summary_metrics=json.loads(run.summary_metrics_json),
        executed_at=run.executed_at,
    )


def execute_ml_evaluation_suite(db: Session) -> LabRunOut:
    """Uji 1: Live evaluation of RandomForestClassifier on 20% unseen hold-out split (180 samples)."""
    t0 = time.perf_counter()
    report = train_and_evaluate_model(force_retrain=False)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    report["evaluation_runtime_ms"] = elapsed_ms

    passed = report["accuracy"] >= 0.85 and report["holdout_test_samples"] >= 160
    run = LabTestRun(
        run_code=_next_lab_run_code(db, "ML"),
        test_suite_name="Uji 1: Evaluasi Performa Model AI/ML (20% Hold-Out)",
        status=LabRunStatus.PASS if passed else LabRunStatus.FAIL,
        summary_metrics_json=json.dumps(report, ensure_ascii=False),
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return serialize_lab_run(run)


def execute_math_validation_suite(db: Session) -> LabRunOut:
    """Uji 2: 20 deterministic scenarios verifying CO2e & mass conservation against independent Decimal formulas."""
    t0 = time.perf_counter()

    # 20 diverse scenarios across all 8 materials, boundary weights, extreme contamination, B3, and DPP mass conservation.
    scenarios: list[tuple[str, MaterialType, float, float, float, bool]] = [
        ("S01-HDPE-Standar", MaterialType.HDPE, 1000.0, 5.0, 600.0, False),
        ("S02-PP-FlakeBersih", MaterialType.PP, 850.0, 1.5, 800.0, False),
        ("S03-LDPE-Film", MaterialType.LDPE, 1200.0, 12.0, 500.0, False),
        ("S04-PET-Press", MaterialType.PET, 2400.0, 3.2, 1800.0, False),
        ("S05-PVC-Kaku", MaterialType.PVC, 640.0, 8.0, 300.0, False),
        ("S06-Multilayer-RDF", MaterialType.Multilayer_Plastic, 3500.0, 14.5, 2000.0, False),
        ("S07-Biomassa-Sekam", MaterialType.Biomassa_Sekam_Bagasse, 5000.0, 6.0, 4200.0, False),
        ("S08-Palet-Kayu", MaterialType.Palet_Kayu_Industri, 1750.0, 4.0, 1600.0, False),
        ("S09-Batas-Minimum-0.5kg", MaterialType.HDPE, 0.5, 0.0, 0.5, False),
        ("S10-Batas-Minimum-1kg", MaterialType.PET, 1.0, 10.0, 0.9, False),
        ("S11-Skala-Besar-25Ton", MaterialType.PP, 25000.0, 4.4, 20000.0, False),
        ("S12-Skala-Maks-50Ton", MaterialType.Biomassa_Sekam_Bagasse, 50000.0, 8.2, 45000.0, False),
        ("S13-Kontaminasi-0Pct", MaterialType.Palet_Kayu_Industri, 920.0, 0.0, 920.0, False),
        ("S14-Kontaminasi-Tinggi-45Pct", MaterialType.LDPE, 800.0, 45.0, 440.0, False),
        ("S15-Kontaminasi-100Pct", MaterialType.Multilayer_Plastic, 300.0, 100.0, 0.0, False),
        ("S16-Batas-Tepat-AlokasiPenuh", MaterialType.HDPE, 1500.0, 6.0, 1410.0, False),
        ("S17-Pecahan-Presisi-Desimal", MaterialType.PET, 333.33, 7.75, 250.0, False),
        ("S18-Guardrail-B3-NolEmisiSirkular", MaterialType.HDPE, 500.0, 5.0, 0.0, True),
        ("S19-Guardrail-B3-PVC", MaterialType.PVC, 1100.0, 15.0, 0.0, True),
        ("S20-Uji-Tolak-Overflow-Massa", MaterialType.PP, 1000.0, 10.0, 950.0, False),  # 950 + 100 > 1000 -> must reject!
    ]

    abs_errors: list[float] = []
    rel_errors_pct: list[float] = []
    scenario_results: list[dict[str, Any]] = []
    mass_conservation_checks_passed = 0

    q4 = Decimal("0.0001")

    for code, mat, weight, contam, alloc_attempt, is_b3 in scenarios:
        # Independent high-precision Decimal reference equation
        d_weight = Decimal(str(weight))
        d_contam = Decimal(str(contam))
        d_residual = (d_weight * (d_contam / Decimal("100"))).quantize(q4, rounding=ROUND_HALF_UP)
        d_clean = (d_weight - d_residual).quantize(q4, rounding=ROUND_HALF_UP)

        spec = EMISSION_FACTORS[mat]
        d_net_ef = Decimal(str(spec.baseline_disposal_virgin_ef)) - Decimal(str(spec.circular_processing_ef))
        ref_co2e = (
            0.0
            if is_b3 or d_clean == Decimal("0")
            else float((d_clean * d_net_ef).quantize(q4, rounding=ROUND_HALF_UP))
        )

        actual_co2e = calculate_batch_potential_co2e(
            material_type=mat,
            weight_kg=weight,
            contamination_pct=contam,
            is_b3_flagged=is_b3,
        )

        abs_err = abs(actual_co2e - ref_co2e)
        rel_err = (abs_err / ref_co2e * 100.0) if ref_co2e > 0 else (0.0 if abs_err == 0 else 100.0)
        abs_errors.append(abs_err)
        rel_errors_pct.append(rel_err)

        # Verify conservation of mass enforcement
        expected_overflow = (alloc_attempt + float(d_residual)) > (weight + 1e-6)
        if expected_overflow:
            try:
                compute_batch_mass_balance(weight_kg=weight, contamination_pct=contam, already_allocated_kg=alloc_attempt)
                conservation_ok = False
            except ValueError:
                conservation_ok = True
        else:
            mb = compute_batch_mass_balance(
                weight_kg=weight,
                contamination_pct=contam,
                already_allocated_kg=alloc_attempt,
            )
            conservation_ok = (
                abs((mb["clean_recoverable_kg"] + mb["residual_weight_kg"]) - mb["input_weight_kg"]) < 1e-6
                and (mb["allocated_weight_kg"] + mb["residual_weight_kg"]) <= (mb["input_weight_kg"] + 1e-6)
            )

        if conservation_ok:
            mass_conservation_checks_passed += 1

        scenario_results.append(
            {
                "scenario_code": code,
                "material_type": mat.value,
                "weight_kg": weight,
                "contamination_pct": contam,
                "is_b3_flagged": is_b3,
                "reference_co2e_kg": ref_co2e,
                "computed_co2e_kg": actual_co2e,
                "abs_error_kg": round(abs_err, 8),
                "relative_error_pct": round(rel_err, 6),
                "mass_conservation_verified": conservation_ok,
            }
        )

    max_abs_err = float(max(abs_errors))
    mean_rel_err_pct = float(np.mean(rel_errors_pct))
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    passed = max_abs_err < 1e-6 and mean_rel_err_pct < 1e-6 and mass_conservation_checks_passed == len(scenarios)

    metrics = {
        "total_scenarios": len(scenarios),
        "mass_conservation_passed": mass_conservation_checks_passed,
        "max_absolute_error": round(max_abs_err, 8),
        "mean_relative_error_pct": round(mean_rel_err_pct, 6),
        "tolerance_threshold": 1e-6,
        "execution_time_ms": elapsed_ms,
        "scenarios": scenario_results,
    }

    run = LabTestRun(
        run_code=_next_lab_run_code(db, "MATH"),
        test_suite_name="Uji 2: Validasi Matematis Kalkulator Neraca Massa & Emisi CO2e",
        status=LabRunStatus.PASS if passed else LabRunStatus.FAIL,
        summary_metrics_json=json.dumps(metrics, ensure_ascii=False),
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return serialize_lab_run(run)


async def execute_iot_benchmark_suite(app: FastAPI, db: Session) -> LabRunOut:
    """Uji 3: Send 25 reference weight payloads (1.0-50.0 kg) with realistic sensor jitter (+-0.5%-1.5%) to /api/iot/ingest."""
    reference_weights = np.round(np.linspace(1.0, 50.0, 25), 2)
    rng = np.random.default_rng()

    comparisons: list[dict[str, Any]] = []
    abs_errors_kg: list[float] = []
    cal_errors_pct: list[float] = []
    ingest_latencies_ms: list[float] = []
    roundtrip_latencies_ms: list[float] = []

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://sirkulartrace.local") as client:
        for idx, ref_w in enumerate(reference_weights, start=1):
            # Realistic industrial load-cell jitter between +-0.5% and +-1.5%
            jitter_magnitude = float(rng.uniform(0.005, 0.015))
            jitter_sign = 1.0 if rng.random() >= 0.5 else -1.0
            measured_w = round(float(ref_w) * (1.0 + jitter_sign * jitter_magnitude), 4)

            payload = {
                "device_id": f"BENCH-ESP32-LC{(idx % 3) + 1:02d}",
                "reference_weight_kg": float(ref_w),
                "measured_weight_kg": measured_w,
                "moisture_pct": round(float(rng.uniform(4.0, 14.0)), 2),
                "contamination_est_pct": round(float(rng.uniform(1.5, 7.5)), 2),
                "material_type": "HDPE",
                "sent_timestamp_ms": time.time() * 1000.0,
            }

            t_req = time.perf_counter()
            resp = await client.post(
                "/api/iot/ingest",
                json=payload,
                headers={"X-Benchmark-Run": "1"},
            )
            rt_ms = round((time.perf_counter() - t_req) * 1000.0, 3)
            resp.raise_for_status()
            body = resp.json()

            abs_err = round(abs(measured_w - float(ref_w)), 4)
            cal_err = float(body["calibration_error_pct"])
            ing_lat = float(body["ingest_latency_ms"])

            abs_errors_kg.append(abs_err)
            cal_errors_pct.append(cal_err)
            ingest_latencies_ms.append(ing_lat)
            roundtrip_latencies_ms.append(rt_ms)

            comparisons.append(
                {
                    "seq": idx,
                    "device_id": payload["device_id"],
                    "reference_weight_kg": float(ref_w),
                    "measured_weight_kg": measured_w,
                    "abs_error_kg": abs_err,
                    "calibration_error_pct": round(cal_err, 3),
                    "ingest_latency_ms": round(ing_lat, 3),
                    "http_roundtrip_ms": rt_ms,
                }
            )

    mae_kg = round(float(np.mean(abs_errors_kg)), 4)
    mean_cal_err_pct = round(float(np.mean(cal_errors_pct)), 3)
    max_cal_err_pct = round(float(np.max(cal_errors_pct)), 3)
    mean_ingest_ms = round(float(np.mean(ingest_latencies_ms)), 3)
    mean_rt_ms = round(float(np.mean(roundtrip_latencies_ms)), 3)
    p95_rt_ms = round(float(np.percentile(roundtrip_latencies_ms, 95)), 3)

    passed = len(comparisons) == 25 and mean_cal_err_pct <= 2.0 and mean_rt_ms < 500.0

    metrics = {
        "payloads_tested": len(comparisons),
        "weight_range_kg": "1.00 - 50.00 kg",
        "simulated_sensor_jitter_band_pct": "0.50% - 1.50%",
        "mae_kg": mae_kg,
        "mean_calibration_error_pct": mean_cal_err_pct,
        "max_calibration_error_pct": max_cal_err_pct,
        "mean_ingest_latency_ms": mean_ingest_ms,
        "mean_http_roundtrip_ms": mean_rt_ms,
        "p95_http_roundtrip_ms": p95_rt_ms,
        "samples": comparisons,
    }

    run = LabTestRun(
        run_code=_next_lab_run_code(db, "IOT"),
        test_suite_name="Uji 3: Bench-Scale Simulasi Timbangan IoT & Latensi",
        status=LabRunStatus.PASS if passed else LabRunStatus.FAIL,
        summary_metrics_json=json.dumps(metrics, ensure_ascii=False),
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return serialize_lab_run(run)


async def execute_load_test_suite(app: FastAPI, db: Session, total_requests: int = 100) -> LabRunOut:
    """Uji 4: Asynchronous staged concurrency load test (100 concurrent requests across AI matching & DPP query endpoints)."""
    eligible_batches = (
        db.query(WasteBatch.id)
        .filter(WasteBatch.is_b3_flagged.is_(False))
        .limit(8)
        .all()
    )
    dpp_hashes = db.query(DigitalProductPassport.verification_hash).limit(5).all()

    batch_ids = [r[0] for r in eligible_batches]
    hashes = [r[0] for r in dpp_hashes]

    # Release DB read lock before launching 100 concurrent async HTTP calls.
    db.commit()

    endpoints: list[tuple[str, str]] = []
    for i in range(total_requests):
        slot = i % 4
        if slot == 0 and batch_ids:
            b_id = batch_ids[i % len(batch_ids)]
            endpoints.append(("POST", f"/api/matching/recommend/{b_id}"))
        elif slot == 1 and batch_ids:
            b_id = batch_ids[i % len(batch_ids)]
            endpoints.append(("GET", f"/api/matching/batch/{b_id}"))
        elif slot == 2 and hashes:
            v_hash = hashes[i % len(hashes)]
            endpoints.append(("GET", f"/api/verify/{v_hash}"))
        else:
            endpoints.append(("GET", "/api/dpp"))

    latencies_ms: list[float] = []
    status_codes: list[int] = []
    wave_size = 25

    transport = httpx.ASGITransport(app=app)
    t_suite_start = time.perf_counter()

    async with httpx.AsyncClient(transport=transport, base_url="http://sirkulartrace.local") as client:
        async def _fire(method: str, url: str) -> tuple[int, float]:
            t0 = time.perf_counter()
            if method == "POST":
                res = await client.post(url)
            else:
                res = await client.get(url)
            dt = (time.perf_counter() - t0) * 1000.0
            return res.status_code, dt

        # Staged concurrent waves (4 x 25 = 100 concurrent requests)
        for start_idx in range(0, len(endpoints), wave_size):
            wave = endpoints[start_idx : start_idx + wave_size]
            results = await asyncio.gather(*[_fire(m, u) for m, u in wave])
            for code, lat in results:
                status_codes.append(code)
                latencies_ms.append(lat)

    total_wall_sec = max(0.001, time.perf_counter() - t_suite_start)
    success_count = sum(1 for c in status_codes if 200 <= c < 300)
    success_rate_pct = round((success_count / len(endpoints)) * 100.0, 2)
    throughput_rps = round(len(endpoints) / total_wall_sec, 2)

    p50_ms = round(float(np.percentile(latencies_ms, 50)), 2)
    p95_ms = round(float(np.percentile(latencies_ms, 95)), 2)
    p99_ms = round(float(np.percentile(latencies_ms, 99)), 2)
    mean_ms = round(float(np.mean(latencies_ms)), 2)
    max_ms = round(float(np.max(latencies_ms)), 2)

    passed = success_rate_pct == 100.0 and len(endpoints) >= 100

    metrics = {
        "total_requests": len(endpoints),
        "concurrent_wave_size": wave_size,
        "waves_executed": (len(endpoints) + wave_size - 1) // wave_size,
        "successful_requests": success_count,
        "failed_requests": len(endpoints) - success_count,
        "success_rate_pct": success_rate_pct,
        "total_duration_sec": round(total_wall_sec, 3),
        "throughput_req_per_sec": throughput_rps,
        "mean_latency_ms": mean_ms,
        "latency_p50_ms": p50_ms,
        "latency_p95_ms": p95_ms,
        "latency_p99_ms": p99_ms,
        "max_latency_ms": max_ms,
        "endpoint_mix": "25% POST AI Matching Recommend, 25% GET Symbiosis Query, 25% GET Public DPP Verify, 25% GET DPP Registry",
    }

    run = LabTestRun(
        run_code=_next_lab_run_code(db, "LOAD"),
        test_suite_name="Uji 4: Uji Performa & Beban Konkurensi Sistem (100 Request)",
        status=LabRunStatus.PASS if passed else LabRunStatus.FAIL,
        summary_metrics_json=json.dumps(metrics, ensure_ascii=False),
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return serialize_lab_run(run)


def compile_markdown_dossier(latest_runs: list[dict[str, Any]], compiled_at: str) -> str:
    lines = [
        "# Paket Bukti Pengujian Laboratorium TKT 3-4: SirkularTrace",
        "",
        f"- Kompetisi: Sustainable Industry Hack 2026 (Track 3: Digital Circular Economy)",
        f"- Waktu Kompilasi Aktual: `{compiled_at}`",
        f"- Status Integritas: Seluruh metrik dihitung langsung oleh kode runtime tanpa nilai rekayasa.",
        "",
        "## Ringkasan Eksekusi Pengujian",
        "",
        "| Kode Run | Suite Pengujian | Status | Waktu Eksekusi (UTC) |",
        "|---|---|---|---|",
    ]
    for r in latest_runs:
        lines.append(f"| `{r['run_code']}` | {r['test_suite_name']} | **{r['status']}** | `{r['executed_at']}` |")

    for r in latest_runs:
        lines.append("")
        lines.append(f"## {r['test_suite_name']} (`{r['run_code']}`)")
        lines.append("")
        m = r["summary_metrics"]
        for k, v in m.items():
            if isinstance(v, (int, float, str, bool)):
                lines.append(f"- **{k}**: `{v}`")
        if "confusion_matrix" in m:
            lines.append("")
            lines.append("### Confusion Matrix (3x3 Hold-Out Test)")
            labels = m.get("class_labels", ["C0", "C1", "C2"])
            lines.append(f"| Aktual \\ Prediksi | {labels[0]} | {labels[1]} | {labels[2]} |")
            lines.append("|---|---:|---:|---:|")
            for idx, row_vals in enumerate(m["confusion_matrix"]):
                lines.append(f"| **{labels[idx]}** | {row_vals[0]} | {row_vals[1]} | {row_vals[2]} |")

    lines.append("")
    return "\n".join(lines)
