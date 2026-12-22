"""End-to-end integration test from organization setup to DPP public verification and PDF/CSV export."""

import pytest
import httpx


@pytest.mark.asyncio
async def test_complete_circular_economy_e2e_workflow(async_client: httpx.AsyncClient):
    # 1. Create a waste generator factory and a recycling processor in East Java
    gen_resp = await async_client.post(
        "/api/organizations",
        json={
            "name": "PT Kemasan Pangan Sidoarjo",
            "org_type": "waste_generator",
            "industry_sector": "Kemasan Polimer Makanan",
            "city": "Sidoarjo",
            "latitude": -7.4478,
            "longitude": 112.7183,
            "pertek_license_no": "PERTEK-TEST/SDA-2026/101",
            "is_simulation_data": False,
        },
    )
    assert gen_resp.status_code == 201
    generator = gen_resp.json()

    proc_resp = await async_client.post(
        "/api/organizations",
        json={
            "name": "PT Ekstrusi Panel Gresik",
            "org_type": "recycler_processor",
            "industry_sector": "Manufaktur Papan HDPE Sekunder",
            "city": "Gresik",
            "latitude": -7.1620,
            "longitude": 112.6510,
            "pertek_license_no": "PERTEK-TEST/GRS-2026/202",
            "is_simulation_data": False,
        },
    )
    assert proc_resp.status_code == 201
    processor = proc_resp.json()

    # 2. Register processor demand for HDPE
    demand_resp = await async_client.post(
        "/api/demands",
        json={
            "processor_id": processor["id"],
            "accepted_material_type": "HDPE",
            "max_contamination_pct": 6.0,
            "max_moisture_pct": 8.0,
            "monthly_capacity_kg": 50000.0,
            "unit_value_idr_per_kg": 7100.0,
            "processing_cost_idr_per_kg": 1300.0,
            "is_active": True,
        },
    )
    assert demand_resp.status_code == 201
    demand = demand_resp.json()

    # 3. Ingest IoT load-cell weighing payload and convert directly to waste batch
    iot_resp = await async_client.post(
        "/api/iot/ingest",
        json={
            "device_id": "ESP32-E2E-SCALE01",
            "measured_weight_kg": 1000.0,
            "reference_weight_kg": 1005.0,
            "moisture_pct": 3.5,
            "contamination_est_pct": 2.0,
            "material_type": "HDPE",
        },
    )
    assert iot_resp.status_code == 201
    iot_log = iot_resp.json()
    assert iot_log["ingest_latency_ms"] > 0

    batch_resp = await async_client.post(
        f"/api/iot/logs/{iot_log['id']}/convert-batch",
        json={
            "generator_id": generator["id"],
            "material_type": "HDPE",
            "contamination_pct": 2.0,
            "moisture_pct": 3.5,
            "physical_form": "Cacahan_Flake",
            "is_b3_flagged": False,
        },
    )
    assert batch_resp.status_code == 201
    batch = batch_resp.json()
    assert batch["intake_source"] == "IoT_Weighing_Webhook"
    assert batch["available_weight_kg"] == 980.0
    assert batch["marketplace_eligible"] is True

    # Verify batch QR PNG and SVG endpoints
    qr_png = await async_client.get(f"/api/batches/{batch['id']}/qr?format=png")
    assert qr_png.status_code == 200
    assert qr_png.headers["content-type"] == "image/png"
    assert qr_png.content.startswith(b"\x89PNG")

    qr_svg = await async_client.get(f"/api/batches/{batch['id']}/qr?format=svg")
    assert qr_svg.status_code == 200
    assert "image/svg+xml" in qr_svg.headers["content-type"]

    # 4. Run AI Suitability & Haversine Symbiosis Matching
    match_resp = await async_client.post(f"/api/matching/recommend/{batch['id']}")
    assert match_resp.status_code == 200
    matches = match_resp.json()
    assert len(matches) >= 1

    target_match = next(m for m in matches if m["demand_id"] == demand["id"])
    assert target_match["suitability_class"] == "Layak_Langsung_Olah"
    assert 0.0 < target_match["ml_confidence"] <= 1.0
    assert target_match["distance_km"] > 20.0
    assert target_match["net_economic_value_idr"] > 0
    assert "feature_drivers" in target_match["explanation"]

    # 5. Lock Symbiosis Contract
    lock_resp = await async_client.post(
        "/api/matching/lock",
        json={"match_id": target_match["id"], "advance_to_status": "Dicocokkan"},
    )
    assert lock_resp.status_code == 200
    assert lock_resp.json()["is_locked"] is True

    # 6. Issue Digital Product Passport allocating 800 kg of clean HDPE into a 1000 kg finished panel lot
    dpp_resp = await async_client.post(
        "/api/dpp",
        json={
            "product_name": "Panel Konstruksi Polimer Daur Ulang 120x240cm",
            "product_sku": "PNL-HDPE-E2E-01",
            "processor_id": processor["id"],
            "total_product_weight_kg": 1000.0,
            "allocations": [{"batch_id": batch["id"], "allocated_weight_kg": 800.0}],
            "is_simulation_data": False,
        },
    )
    assert dpp_resp.status_code == 201
    dpp = dpp_resp.json()
    assert dpp["recycled_content_pct"] == 80.0
    # 800 kg * (2.15 - 0.57) = 800 * 1.58 = 1264.0 kg CO2e
    assert dpp["total_co2e_avoided_kg"] == pytest.approx(1264.0, abs=1e-4)
    assert len(dpp["verification_hash"]) == 64

    # 7. Public QR & Public Hash Verification
    dpp_qr = await async_client.get(f"/api/dpp/{dpp['id']}/qr?format=png")
    assert dpp_qr.status_code == 200
    assert dpp_qr.content.startswith(b"\x89PNG")

    verify_resp = await async_client.get(f"/api/verify/{dpp['verification_hash']}")
    assert verify_resp.status_code == 200
    v_data = verify_resp.json()
    assert v_data["verified"] is True
    assert v_data["passport"]["dpp_code"] == dpp["dpp_code"]
    assert len(v_data["co2e_calculation_proof"]) == 1

    # 8. Export Compliance PDF & Audit CSV
    pdf_resp = await async_client.get("/api/compliance/export/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")
    assert len(pdf_resp.content) > 1500

    csv_resp = await async_client.get("/api/compliance/export/csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert batch["batch_code"] in csv_resp.text

    # 9. Verify role & entity-scoped dashboard summaries for all 3 POVs
    gen_dash = await async_client.get(
        f"/api/dashboard/summary?role=waste_generator&org_id={generator['id']}"
    )
    assert gen_dash.status_code == 200
    assert gen_dash.json()["kpis"]["total_batches_count"] == 1
    assert gen_dash.json()["kpis"]["total_recorded_non_b3_kg"] == 1000.0

    proc_dash = await async_client.get(
        f"/api/dashboard/summary?role=recycler_processor&org_id={processor['id']}"
    )
    assert proc_dash.status_code == 200
    assert proc_dash.json()["kpis"]["total_dpp_issued_count"] == 1
    assert proc_dash.json()["kpis"]["total_monthly_capacity_kg"] == 50000.0

    aud_dash = await async_client.get("/api/dashboard/summary?role=environmental_auditor")
    assert aud_dash.status_code == 200
    assert aud_dash.json()["kpis"]["mass_conservation_valid"] is True
