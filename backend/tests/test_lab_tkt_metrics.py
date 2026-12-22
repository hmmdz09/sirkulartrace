"""Automated verification of TKT 3-4 laboratory metrics (ML >= 85%, CO2e math error == 0, IoT & load benchmarks)."""

import pytest
import httpx


@pytest.mark.asyncio
async def test_tkt_lab_ml_holdout_accuracy_and_artifacts(async_client: httpx.AsyncClient):
    resp = await async_client.post("/api/lab/run-ml-eval")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "PASS"

    metrics = data["summary_metrics"]
    assert metrics["holdout_test_samples"] >= 160
    assert metrics["accuracy"] >= 0.85
    assert metrics["accuracy"] < 1.0  # Realistic boundary noise ensures non-trivial generalization
    assert metrics["macro_f1"] >= 0.84
    assert metrics["roc_auc_ovr"] >= 0.90

    cm = metrics["confusion_matrix"]
    assert len(cm) == 3 and all(len(row) == 3 for row in cm)
    total_cm = sum(sum(row) for row in cm)
    assert total_cm == metrics["holdout_test_samples"]
    assert len(metrics["feature_importances"]) >= 10


@pytest.mark.asyncio
async def test_tkt_lab_math_validation_zero_error(async_client: httpx.AsyncClient):
    resp = await async_client.post("/api/lab/run-math-validation")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "PASS"

    metrics = data["summary_metrics"]
    assert metrics["total_scenarios"] == 20
    assert metrics["mass_conservation_passed"] == 20
    assert metrics["max_absolute_error"] == 0.0
    assert metrics["mean_relative_error_pct"] == 0.0


@pytest.mark.asyncio
async def test_tkt_lab_iot_benchmark_and_concurrency_load_and_exports(async_client: httpx.AsyncClient):
    iot_resp = await async_client.post("/api/lab/run-iot-benchmark")
    assert iot_resp.status_code == 200
    iot_data = iot_resp.json()
    assert iot_data["status"] == "PASS"
    assert iot_data["summary_metrics"]["payloads_tested"] == 25
    assert 0.3 <= iot_data["summary_metrics"]["mean_calibration_error_pct"] <= 1.8

    load_resp = await async_client.post("/api/lab/run-load-test")
    assert load_resp.status_code == 200
    load_data = load_resp.json()
    assert load_data["status"] == "PASS"
    assert load_data["summary_metrics"]["total_requests"] == 100
    assert load_data["summary_metrics"]["success_rate_pct"] == 100.0
    assert load_data["summary_metrics"]["latency_p95_ms"] > 0

    # Verify seeded DPPs are publicly verifiable
    dpps = (await async_client.get("/api/dpp")).json()
    assert len(dpps) >= 2
    pub = await async_client.get(f"/api/verify/{dpps[0]['verification_hash']}")
    assert pub.status_code == 200
    assert pub.json()["verified"] is True

    # Verify TKT 3-4 Proposal Dossier PDF & Markdown exports
    md_export = await async_client.get("/api/lab/export/markdown")
    assert md_export.status_code == 200
    assert "Paket Bukti Pengujian Laboratorium TKT 3-4" in md_export.text

    pdf_export = await async_client.get("/api/lab/export/pdf")
    assert pdf_export.status_code == 200
    assert pdf_export.content.startswith(b"%PDF-")
