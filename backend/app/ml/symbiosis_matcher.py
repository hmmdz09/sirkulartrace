"""Haversine logistics, circular economics, and composite industrial symbiosis ranking engine."""

import math
from typing import Any
from app.ml.classifier import predict_batch_demand_suitability
from app.ml.dataset_generator import COMPATIBLE_FAMILIES
from app.models import Organization, ProcessorDemand, SuitabilityClass, WasteBatch
from app.services.carbon_calculator import calculate_batch_potential_co2e, compute_batch_mass_balance

EARTH_RADIUS_KM = 6371.0088
BASE_DISPATCH_COST_IDR = 145_000.0
TON_KM_FREIGHT_RATE_IDR = 4_200.0


def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in km between two WGS84 coordinates."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * (math.sin(d_lambda / 2.0) ** 2)
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return round(EARTH_RADIUS_KM * c, 3)


def evaluate_symbiosis_candidate(
    batch: WasteBatch,
    generator: Organization,
    demand: ProcessorDemand,
    processor: Organization,
) -> dict[str, Any]:
    """Evaluate ML suitability, Haversine logistics, net economic value, CO2e, and composite score."""
    ml_res = predict_batch_demand_suitability(
        batch_material=batch.material_type.value,
        demand_material=demand.accepted_material_type.value,
        physical_form=batch.physical_form.value,
        weight_kg=batch.weight_kg,
        contamination_pct=batch.contamination_pct,
        moisture_pct=batch.moisture_pct,
        demand_max_contamination_pct=demand.max_contamination_pct,
        demand_max_moisture_pct=demand.max_moisture_pct,
    )

    suitability_str = ml_res["suitability_class"]
    suitability_enum = SuitabilityClass(suitability_str)
    confidence = ml_res["ml_confidence"]

    dist_km = haversine_distance_km(
        generator.latitude,
        generator.longitude,
        processor.latitude,
        processor.longitude,
    )

    mass_info = compute_batch_mass_balance(
        weight_kg=batch.weight_kg,
        contamination_pct=batch.contamination_pct,
    )
    clean_mass_kg = mass_info["clean_recoverable_kg"]
    gross_value_idr = round(clean_mass_kg * demand.unit_value_idr_per_kg, 2)

    billable_tonnes = max(0.5, batch.weight_kg / 1000.0)
    logistics_cost_idr = round(BASE_DISPATCH_COST_IDR + dist_km * billable_tonnes * TON_KM_FREIGHT_RATE_IDR, 2)

    contam_excess = max(0.0, batch.contamination_pct - demand.max_contamination_pct)
    moist_excess = max(0.0, batch.moisture_pct - demand.max_moisture_pct)

    if suitability_enum == SuitabilityClass.Layak_Langsung_Olah:
        presorting_penalty_idr = 0.0
    elif suitability_enum == SuitabilityClass.Perlu_PreSorting_Cuci:
        presorting_penalty_idr = round(
            batch.weight_kg * (demand.processing_cost_idr_per_kg * 0.55 + (contam_excess * 55.0) + (moist_excess * 35.0)),
            2,
        )
    else:
        presorting_penalty_idr = round(
            batch.weight_kg * (demand.processing_cost_idr_per_kg * 1.35 + (contam_excess * 95.0)),
            2,
        )

    net_economic_value_idr = round(gross_value_idr - logistics_cost_idr - presorting_penalty_idr, 2)

    exact_mat = batch.material_type == demand.accepted_material_type
    compat_mat = exact_mat or (batch.material_type.value, demand.accepted_material_type.value) in COMPATIBLE_FAMILIES

    if suitability_enum != SuitabilityClass.Tidak_Sesuai_Risiko_Kontaminasi and compat_mat and not batch.is_b3_flagged:
        co2e_avoided = calculate_batch_potential_co2e(
            material_type=batch.material_type,
            weight_kg=batch.weight_kg,
            contamination_pct=batch.contamination_pct,
            is_b3_flagged=batch.is_b3_flagged,
        )
    else:
        co2e_avoided = 0.0

    # Composite Symbiosis Score (0-100) across 4 auditable sub-components:
    # 1. Material & AI Suitability (max 40)
    base_class_pts = {
        SuitabilityClass.Layak_Langsung_Olah: 40.0,
        SuitabilityClass.Perlu_PreSorting_Cuci: 26.0,
        SuitabilityClass.Tidak_Sesuai_Risiko_Kontaminasi: 4.0,
    }[suitability_enum]
    mat_multiplier = 1.0 if exact_mat else (0.78 if compat_mat else 0.25)
    suitability_pts = round(base_class_pts * mat_multiplier * (0.72 + 0.28 * confidence), 2)

    # 2. Purity & Moisture Margin (max 25)
    contam_score = max(0.0, min(13.0, 9.0 + (demand.max_contamination_pct - batch.contamination_pct) * 0.65))
    moist_score = max(0.0, min(12.0, 8.0 + (demand.max_moisture_pct - batch.moisture_pct) * 0.55))
    tolerance_pts = round(contam_score + moist_score, 2)

    # 3. Economic Viability (max 20)
    max_theoretical_gross = max(1.0, batch.weight_kg * max(demand.unit_value_idr_per_kg, 500.0))
    econ_ratio = net_economic_value_idr / max_theoretical_gross
    economic_pts = round(max(0.0, min(20.0, 20.0 * econ_ratio)), 2)

    # 4. Regional Logistics Proximity (max 15)
    proximity_pts = round(15.0 * math.exp(-dist_km / 65.0), 2)

    composite_score = round(min(100.0, max(0.0, suitability_pts + tolerance_pts + economic_pts + proximity_pts)), 2)

    if suitability_enum == SuitabilityClass.Layak_Langsung_Olah:
        headline = (
            f"Direkomendasikan langsung masuk lini olah {processor.name} ({dist_km:.1f} km) "
            f"tanpa penalti pre-sorting."
        )
    elif suitability_enum == SuitabilityClass.Perlu_PreSorting_Cuci:
        headline = (
            f"Layak diolah oleh {processor.name} ({dist_km:.1f} km) setelah tahap pre-sorting/pencucian "
            f"dengan estimasi biaya pra-olah Rp {presorting_penalty_idr:,.0f}."
        )
    else:
        headline = (
            f"Risiko kontaminasi atau ketidakcocokan spesifikasi tinggi untuk lini {processor.name}; "
            f"tidak disarankan dikunci tanpa pemilahan ulang di sumber."
        )

    explanation = {
        "summary_reason": headline,
        "feature_drivers": ml_res["feature_drivers"],
        "class_probabilities": ml_res["class_probabilities"],
        "economics_breakdown": {
            "clean_recoverable_mass_kg": clean_mass_kg,
            "unit_price_idr_per_kg": demand.unit_value_idr_per_kg,
            "gross_material_value_idr": gross_value_idr,
            "estimated_logistics_cost_idr": logistics_cost_idr,
            "presorting_washing_penalty_idr": presorting_penalty_idr,
            "net_economic_value_idr": net_economic_value_idr,
        },
        "score_components": {
            "suitability_and_material_pts": suitability_pts,
            "purity_moisture_tolerance_pts": tolerance_pts,
            "economic_viability_pts": economic_pts,
            "logistics_proximity_pts": proximity_pts,
            "total_symbiosis_score": composite_score,
        },
    }

    return {
        "demand_id": demand.id,
        "suitability_class": suitability_enum,
        "ml_confidence": confidence,
        "symbiosis_score": composite_score,
        "distance_km": dist_km,
        "estimated_logistics_cost_idr": logistics_cost_idr,
        "net_economic_value_idr": net_economic_value_idr,
        "co2e_avoided_kg": co2e_avoided,
        "explanation": explanation,
    }
