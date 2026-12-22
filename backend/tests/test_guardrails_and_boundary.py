"""Boundary validation, B3 regulatory guardrails, and conservation-of-mass enforcement tests."""

import pytest
import httpx


@pytest.mark.asyncio
async def test_rejects_invalid_batch_weights_and_percentages(async_client: httpx.AsyncClient):
    orgs = (await async_client.get("/api/organizations?org_type=waste_generator")).json()
    gen_id = orgs[0]["id"]

    # Zero weight must fail
    r_zero = await async_client.post(
        "/api/batches",
        json={
            "generator_id": gen_id,
            "material_type": "HDPE",
            "weight_kg": 0,
            "contamination_pct": 5.0,
            "moisture_pct": 5.0,
            "physical_form": "Utuh_Press",
        },
    )
    assert r_zero.status_code == 422

    # Negative weight must fail
    r_neg = await async_client.post(
        "/api/batches",
        json={
            "generator_id": gen_id,
            "material_type": "PP",
            "weight_kg": -50.0,
            "contamination_pct": 5.0,
            "moisture_pct": 5.0,
            "physical_form": "Utuh_Press",
        },
    )
    assert r_neg.status_code == 422

    # Contamination > 100% must fail
    r_contam = await async_client.post(
        "/api/batches",
        json={
            "generator_id": gen_id,
            "material_type": "PP",
            "weight_kg": 250.0,
            "contamination_pct": 105.0,
            "moisture_pct": 5.0,
            "physical_form": "Utuh_Press",
        },
    )
    assert r_contam.status_code == 422

    # Moisture < 0% must fail
    r_moist = await async_client.post(
        "/api/batches",
        json={
            "generator_id": gen_id,
            "material_type": "PP",
            "weight_kg": 250.0,
            "contamination_pct": 5.0,
            "moisture_pct": -2.0,
            "physical_form": "Utuh_Press",
        },
    )
    assert r_moist.status_code == 422


@pytest.mark.asyncio
async def test_b3_guardrail_blocks_marketplace_matching_and_dpp(async_client: httpx.AsyncClient):
    gens = (await async_client.get("/api/organizations?org_type=waste_generator")).json()
    procs = (await async_client.get("/api/organizations?org_type=recycler_processor")).json()

    # Create batch with chemical hazard note triggering B3 detection automatically even when flag is false
    b3_resp = await async_client.post(
        "/api/batches",
        json={
            "generator_id": gens[0]["id"],
            "material_type": "HDPE",
            "weight_kg": 400.0,
            "contamination_pct": 12.0,
            "moisture_pct": 6.0,
            "physical_form": "Campuran_Kotor",
            "is_b3_flagged": False,
            "chemical_hazard_note": "Jerigen bekas oli bekas dan pelarut korosif ruang maintenance",
        },
    )
    assert b3_resp.status_code == 201
    b3_batch = b3_resp.json()
    assert b3_batch["is_b3_flagged"] is True
    assert b3_batch["marketplace_eligible"] is False
    assert b3_batch["potential_co2e_avoided_kg"] == 0.0

    # Must block AI symbiosis marketplace matching
    match_attempt = await async_client.post(f"/api/matching/recommend/{b3_batch['id']}")
    assert match_attempt.status_code == 400
    assert "B3" in match_attempt.json()["detail"]

    # Must block advancing B3 batch to Terolah
    status_attempt = await async_client.patch(f"/api/batches/{b3_batch['id']}/status?status=Terolah")
    assert status_attempt.status_code == 400

    # Must block DPP allocation from B3 batch
    dpp_attempt = await async_client.post(
        "/api/dpp",
        json={
            "product_name": "Produk Ilegal B3",
            "product_sku": "BLK-B3-01",
            "processor_id": procs[0]["id"],
            "total_product_weight_kg": 300.0,
            "allocations": [{"batch_id": b3_batch["id"], "allocated_weight_kg": 200.0}],
        },
    )
    assert dpp_attempt.status_code == 400
    assert "B3" in dpp_attempt.json()["detail"]


@pytest.mark.asyncio
async def test_mass_conservation_blocks_over_allocation_in_dpp(async_client: httpx.AsyncClient):
    gens = (await async_client.get("/api/organizations?org_type=waste_generator")).json()
    procs = (await async_client.get("/api/organizations?org_type=recycler_processor")).json()

    # Create a 500 kg PP batch with 10% contamination -> 50 kg residue, 450 kg max clean allocatable mass
    b_resp = await async_client.post(
        "/api/batches",
        json={
            "generator_id": gens[0]["id"],
            "material_type": "PP",
            "weight_kg": 500.0,
            "contamination_pct": 10.0,
            "moisture_pct": 5.0,
            "physical_form": "Cacahan_Flake",
            "is_b3_flagged": False,
        },
    )
    assert b_resp.status_code == 201
    batch = b_resp.json()
    assert batch["residual_weight_kg"] == 50.0
    assert batch["available_weight_kg"] == 450.0

    # Advance to Dicocokkan via AI match + lock
    matches = (await async_client.post(f"/api/matching/recommend/{batch['id']}")).json()
    lockable = next(m for m in matches if m["suitability_class"] != "Tidak_Sesuai_Risiko_Kontaminasi")
    await async_client.post("/api/matching/lock", json={"match_id": lockable["id"]})

    # Attempt to allocate 460 kg (> 450 kg clean recoverable mass) must fail conservation of mass
    over_batch_resp = await async_client.post(
        "/api/dpp",
        json={
            "product_name": "Palet Polimer Uji Massa",
            "product_sku": "PLT-MASS-FAIL",
            "processor_id": procs[0]["id"],
            "total_product_weight_kg": 500.0,
            "allocations": [{"batch_id": batch["id"], "allocated_weight_kg": 460.0}],
        },
    )
    assert over_batch_resp.status_code == 400
    assert "Kekekalan Massa" in over_batch_resp.json()["detail"]

    # Allocate 300 kg validly -> leaves 150 kg available
    ok_resp = await async_client.post(
        "/api/dpp",
        json={
            "product_name": "Palet Polimer Uji Massa Tahap 1",
            "product_sku": "PLT-MASS-OK1",
            "processor_id": procs[0]["id"],
            "total_product_weight_kg": 350.0,
            "allocations": [{"batch_id": batch["id"], "allocated_weight_kg": 300.0}],
        },
    )
    assert ok_resp.status_code == 201

    # Second DPP trying to allocate 200 kg (> remaining 150 kg) must also be blocked
    second_over_resp = await async_client.post(
        "/api/dpp",
        json={
            "product_name": "Palet Polimer Uji Massa Tahap 2",
            "product_sku": "PLT-MASS-FAIL2",
            "processor_id": procs[0]["id"],
            "total_product_weight_kg": 250.0,
            "allocations": [{"batch_id": batch["id"], "allocated_weight_kg": 200.0}],
        },
    )
    assert second_over_resp.status_code == 400
    assert "150.00 kg" in second_over_resp.json()["detail"]
