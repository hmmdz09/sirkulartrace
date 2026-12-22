"""Initial East Java (Surabaya-Gresik-Sidoarjo) laboratory simulation seeder."""

import hashlib
import json
import uuid
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.ml.symbiosis_matcher import evaluate_symbiosis_candidate
from app.models import (
    BatchStatus,
    DPPBatchLink,
    DigitalProductPassport,
    IntakeSource,
    IoTTelemetryLog,
    MaterialType,
    OrgType,
    Organization,
    PhysicalForm,
    ProcessorDemand,
    SymbiosisMatch,
    WasteBatch,
)
from app.services.carbon_calculator import calculate_co2e_avoided_for_clean_mass


def seed_initial_simulation_data(db: Session) -> bool:
    """Seed realistic East Java circular industrial data only if the database is empty."""
    existing_org = db.query(Organization).first()
    if existing_org is not None:
        return False

    # 4 Waste Generators + 3 Recycling Processors + 1 Environmental Auditor (Surabaya-Gresik-Sidoarjo)
    gen_amdk = Organization(
        name="PT Tirta Kemasan Nusantara (Simulasi Lab)",
        org_type=OrgType.waste_generator,
        industry_sector="Industri AMDK & Kemasan Plastik Rigid",
        city="Surabaya (Rungkut Industri)",
        latitude=-7.3268,
        longitude=112.7683,
        pertek_license_no="PERTEK-KLHK/SBY-2025/0114",
        is_simulation_data=True,
    )
    gen_mamin = Organization(
        name="PT Boga Sari Rasa Jatim (Simulasi Lab)",
        org_type=OrgType.waste_generator,
        industry_sector="Manufaktur Makanan & Minuman Olahan",
        city="Sidoarjo (Berbek Industri)",
        latitude=-7.3485,
        longitude=112.7562,
        pertek_license_no="PERTEK-KLHK/SDA-2025/0208",
        is_simulation_data=True,
    )
    gen_logistik = Organization(
        name="PT Pelabuhan Logistik Tanjung Perak (Simulasi Lab)",
        org_type=OrgType.waste_generator,
        industry_sector="Pergudangan & Konsolidasi Kargo Industri",
        city="Surabaya (Tanjung Perak)",
        latitude=-7.2096,
        longitude=112.7318,
        pertek_license_no="PERTEK-KLHK/SBY-2025/0319",
        is_simulation_data=True,
    )
    gen_agro = Organization(
        name="PT Agro Tebu & Padi Brantas (Simulasi Lab)",
        org_type=OrgType.waste_generator,
        industry_sector="Agroindustri Penggilingan Padi & Gula Tebu",
        city="Sidoarjo (Krian)",
        latitude=-7.4082,
        longitude=112.5854,
        pertek_license_no="PERTEK-KLHK/SDA-2025/0442",
        is_simulation_data=True,
    )

    proc_polimer = Organization(
        name="PT Polimer Sirkular Gresik (Simulasi Lab)",
        org_type=OrgType.recycler_processor,
        industry_sector="Daur Ulang Ekstrusi Lembaran & Panel Polimer HDPE/PP/PET",
        city="Gresik (Kawasan Industri Gresik)",
        latitude=-7.1566,
        longitude=112.6555,
        pertek_license_no="PERTEK-OLAH/GRS-2025/0801",
        is_simulation_data=True,
    )
    proc_komposit = Organization(
        name="PT Komposit Biomassa Jawa Timur (Simulasi Lab)",
        org_type=OrgType.recycler_processor,
        industry_sector="Manufaktur Papan Komposit Wood-Plastic & Serat Biomassa",
        city="Sidoarjo (Tarik Koridor Industri)",
        latitude=-7.4560,
        longitude=112.6620,
        pertek_license_no="PERTEK-OLAH/SDA-2025/0855",
        is_simulation_data=True,
    )
    proc_rdf = Organization(
        name="PT Energi Sirkular Kebomas (Simulasi Lab)",
        org_type=OrgType.recycler_processor,
        industry_sector="Pengolahan Bahan Bakar Alternatif RDF & Plastik Multilayer",
        city="Gresik (Kebomas)",
        latitude=-7.1725,
        longitude=112.6340,
        pertek_license_no="PERTEK-OLAH/GRS-2025/0912",
        is_simulation_data=True,
    )

    auditor_jatim = Organization(
        name="Unit Verifikasi Lingkungan & ESG Jatim (Simulasi Lab)",
        org_type=OrgType.environmental_auditor,
        industry_sector="Verifikasi Kepatuhan Pertek, Neraca Limbah & Audit Karbon",
        city="Surabaya (Gayungan)",
        latitude=-7.3340,
        longitude=112.7280,
        pertek_license_no="AUD-ESG/JATIM-2026/0001",
        is_simulation_data=True,
    )

    db.add_all([gen_amdk, gen_mamin, gen_logistik, gen_agro, proc_polimer, proc_komposit, proc_rdf, auditor_jatim])
    db.flush()

    demands = [
        ProcessorDemand(
            processor_id=proc_polimer.id,
            accepted_material_type=MaterialType.HDPE,
            max_contamination_pct=6.5,
            max_moisture_pct=9.0,
            monthly_capacity_kg=45_000.0,
            unit_value_idr_per_kg=6_800.0,
            processing_cost_idr_per_kg=1_400.0,
            is_active=True,
        ),
        ProcessorDemand(
            processor_id=proc_polimer.id,
            accepted_material_type=MaterialType.PP,
            max_contamination_pct=7.0,
            max_moisture_pct=8.5,
            monthly_capacity_kg=38_000.0,
            unit_value_idr_per_kg=6_400.0,
            processing_cost_idr_per_kg=1_350.0,
            is_active=True,
        ),
        ProcessorDemand(
            processor_id=proc_polimer.id,
            accepted_material_type=MaterialType.PET,
            max_contamination_pct=5.0,
            max_moisture_pct=7.5,
            monthly_capacity_kg=30_000.0,
            unit_value_idr_per_kg=7_200.0,
            processing_cost_idr_per_kg=1_650.0,
            is_active=True,
        ),
        ProcessorDemand(
            processor_id=proc_komposit.id,
            accepted_material_type=MaterialType.Biomassa_Sekam_Bagasse,
            max_contamination_pct=10.0,
            max_moisture_pct=16.0,
            monthly_capacity_kg=60_000.0,
            unit_value_idr_per_kg=1_850.0,
            processing_cost_idr_per_kg=550.0,
            is_active=True,
        ),
        ProcessorDemand(
            processor_id=proc_komposit.id,
            accepted_material_type=MaterialType.Palet_Kayu_Industri,
            max_contamination_pct=8.5,
            max_moisture_pct=15.0,
            monthly_capacity_kg=40_000.0,
            unit_value_idr_per_kg=2_400.0,
            processing_cost_idr_per_kg=650.0,
            is_active=True,
        ),
        ProcessorDemand(
            processor_id=proc_komposit.id,
            accepted_material_type=MaterialType.PP,
            max_contamination_pct=11.0,
            max_moisture_pct=12.0,
            monthly_capacity_kg=25_000.0,
            unit_value_idr_per_kg=5_600.0,
            processing_cost_idr_per_kg=1_250.0,
            is_active=True,
        ),
        ProcessorDemand(
            processor_id=proc_rdf.id,
            accepted_material_type=MaterialType.Multilayer_Plastic,
            max_contamination_pct=15.0,
            max_moisture_pct=18.0,
            monthly_capacity_kg=80_000.0,
            unit_value_idr_per_kg=1_650.0,
            processing_cost_idr_per_kg=500.0,
            is_active=True,
        ),
        ProcessorDemand(
            processor_id=proc_rdf.id,
            accepted_material_type=MaterialType.LDPE,
            max_contamination_pct=13.0,
            max_moisture_pct=15.0,
            monthly_capacity_kg=35_000.0,
            unit_value_idr_per_kg=4_100.0,
            processing_cost_idr_per_kg=1_050.0,
            is_active=True,
        ),
    ]
    db.add_all(demands)
    db.flush()

    batch_specs = [
        (gen_amdk.id, MaterialType.HDPE, 1250.0, 2.4, 3.8, PhysicalForm.Cacahan_Flake, False, None, IntakeSource.IoT_Weighing_Webhook, BatchStatus.Terolah),
        (gen_amdk.id, MaterialType.PP, 920.0, 3.1, 4.2, PhysicalForm.Cacahan_Flake, False, None, IntakeSource.Manual_Form, BatchStatus.Terolah),
        (gen_amdk.id, MaterialType.PET, 1480.0, 2.8, 4.5, PhysicalForm.Utuh_Press, False, None, IntakeSource.IoT_Weighing_Webhook, BatchStatus.Dicocokkan),
        (gen_mamin.id, MaterialType.Multilayer_Plastic, 1850.0, 9.5, 11.2, PhysicalForm.Utuh_Press, False, None, IntakeSource.Manual_Form, BatchStatus.Dicocokkan),
        (gen_mamin.id, MaterialType.PP, 760.0, 8.8, 10.4, PhysicalForm.Utuh_Press, False, None, IntakeSource.Manual_Form, BatchStatus.Tercatat),
        (gen_mamin.id, MaterialType.LDPE, 640.0, 11.2, 13.5, PhysicalForm.Campuran_Kotor, False, None, IntakeSource.Manual_Form, BatchStatus.Tercatat),
        (gen_logistik.id, MaterialType.Palet_Kayu_Industri, 1600.0, 4.0, 11.5, PhysicalForm.Utuh_Press, False, None, IntakeSource.IoT_Weighing_Webhook, BatchStatus.Terolah),
        (gen_logistik.id, MaterialType.HDPE, 840.0, 4.5, 5.2, PhysicalForm.Utuh_Press, False, None, IntakeSource.Manual_Form, BatchStatus.Tercatat),
        (gen_logistik.id, MaterialType.PVC, 410.0, 16.5, 9.0, PhysicalForm.Campuran_Kotor, False, None, IntakeSource.Manual_Form, BatchStatus.Tercatat),
        (gen_agro.id, MaterialType.Biomassa_Sekam_Bagasse, 2400.0, 5.5, 13.2, PhysicalForm.Serbuk_Fiber, False, None, IntakeSource.IoT_Weighing_Webhook, BatchStatus.Terolah),
        (gen_agro.id, MaterialType.Biomassa_Sekam_Bagasse, 1950.0, 7.2, 21.8, PhysicalForm.Serbuk_Fiber, False, None, IntakeSource.Manual_Form, BatchStatus.Tercatat),
        (
            gen_mamin.id,
            MaterialType.HDPE,
            320.0,
            24.0,
            8.5,
            PhysicalForm.Campuran_Kotor,
            True,
            "Diblokir Guardrail B3: Bekas jerigen pelarut pembersih CIP korosif/B3, wajib dialihkan ke pengelola B3 berizin KLHK.",
            IntakeSource.Manual_Form,
            BatchStatus.Tercatat,
        ),
    ]

    batches: list[WasteBatch] = []
    for idx, spec in enumerate(batch_specs, start=1):
        b = WasteBatch(
            batch_code=f"BCH-2026-{idx:04d}",
            generator_id=spec[0],
            material_type=spec[1],
            weight_kg=spec[2],
            contamination_pct=spec[3],
            moisture_pct=spec[4],
            physical_form=spec[5],
            is_b3_flagged=spec[6],
            b3_Block_reason=spec[7],
            intake_source=spec[8],
            status=spec[9],
            qr_token=f"ST-BCH-2026-{idx:04d}-{uuid.uuid4().hex[:8].upper()}",
            is_simulation_data=True,
        )
        batches.append(b)
    db.add_all(batches)
    db.flush()

    org_map = {
        o.id: o
        for o in [gen_amdk, gen_mamin, gen_logistik, gen_agro, proc_polimer, proc_komposit, proc_rdf]
    }

    # Generate real ML symbiosis matches for pre-matched/processed batches so dashboard KPIs reflect genuine computations.
    locked_pairs = [
        (batches[0], demands[0]),  # HDPE -> Polimer Gresik
        (batches[1], demands[1]),  # PP -> Polimer Gresik
        (batches[2], demands[2]),  # PET -> Polimer Gresik
        (batches[3], demands[6]),  # Multilayer -> Energi Sirkular RDF
        (batches[6], demands[4]),  # Palet Kayu -> Komposit Biomassa
        (batches[9], demands[3]),  # Biomassa Sekam/Bagasse -> Komposit Biomassa
    ]
    for batch_obj, demand_obj in locked_pairs:
        res = evaluate_symbiosis_candidate(
            batch=batch_obj,
            generator=org_map[batch_obj.generator_id],
            demand=demand_obj,
            processor=org_map[demand_obj.processor_id],
        )
        db.add(
            SymbiosisMatch(
                batch_id=batch_obj.id,
                demand_id=demand_obj.id,
                suitability_class=res["suitability_class"],
                ml_confidence=res["ml_confidence"],
                symbiosis_score=res["symbiosis_score"],
                distance_km=res["distance_km"],
                estimated_logistics_cost_idr=res["estimated_logistics_cost_idr"],
                net_economic_value_idr=res["net_economic_value_idr"],
                co2e_avoided_kg=res["co2e_avoided_kg"],
                explanation_json=json.dumps(res["explanation"], ensure_ascii=False),
                is_locked=True,
            )
        )

    # Seed 3 IoT weighbridge telemetry logs linked to the IoT batches.
    iot_samples = [
        ("ESP32-LOADCELL-RKT01", 1255.0, 1250.0, 0.40, 11.4, batches[0].id),
        ("ESP32-LOADCELL-PRK02", 1592.0, 1600.0, 0.50, 14.2, batches[6].id),
        ("ESP32-LOADCELL-KRN03", 2415.0, 2400.0, 0.62, 12.8, batches[9].id),
    ]
    for dev_id, ref_w, meas_w, err_pct, lat_ms, conv_id in iot_samples:
        db.add(
            IoTTelemetryLog(
                device_id=dev_id,
                reference_weight_kg=ref_w,
                measured_weight_kg=meas_w,
                calibration_error_pct=err_pct,
                ingest_latency_ms=lat_ms,
                raw_payload_json=json.dumps(
                    {
                        "device_id": dev_id,
                        "measured_weight_kg": meas_w,
                        "reference_weight_kg": ref_w,
                        "simulation": "Data Simulasi Laboratorium (TKT 3-4)",
                    }
                ),
                converted_batch_id=conv_id,
            )
        )

    # Issue 2 initial Digital Product Passports enforcing strict conservation of mass.
    # DPP 1: Panel Polimer Daur Ulang 120x240cm (900 kg HDPE from Batch 1 + 600 kg PP from Batch 2; total product 1550 kg -> 96.77% recycled)
    alloc_1a = 900.0
    alloc_1b = 600.0
    co2_1 = round(
        calculate_co2e_avoided_for_clean_mass(MaterialType.HDPE, alloc_1a)
        + calculate_co2e_avoided_for_clean_mass(MaterialType.PP, alloc_1b),
        4,
    )
    total_w1 = 1550.0
    rec_pct_1 = round(((alloc_1a + alloc_1b) / total_w1) * 100.0, 2)
    hash_1 = hashlib.sha256(
        f"DPP-2026-0001|PLM-GRS-240|{proc_polimer.id}|{total_w1}|{rec_pct_1}|{co2_1}".encode("utf-8")
    ).hexdigest()

    dpp_1 = DigitalProductPassport(
        dpp_code="DPP-2026-0001",
        product_name="Panel Polimer Daur Ulang 120x240cm (Simulasi Lab)",
        product_sku="PLM-GRS-240-HDPEPP",
        processor_id=proc_polimer.id,
        total_product_weight_kg=total_w1,
        recycled_content_pct=rec_pct_1,
        total_co2e_avoided_kg=co2_1,
        verification_hash=hash_1,
        is_simulation_data=True,
    )
    db.add(dpp_1)
    db.flush()
    db.add_all(
        [
            DPPBatchLink(dpp_id=dpp_1.id, batch_id=batches[0].id, allocated_weight_kg=alloc_1a),
            DPPBatchLink(dpp_id=dpp_1.id, batch_id=batches[1].id, allocated_weight_kg=alloc_1b),
        ]
    )

    # DPP 2: Decking Komposit Wood-Biomass Ekspor (1100 kg Palet Kayu Batch 7 + 1400 kg Sekam/Bagasse Batch 10 + 250 kg PP Batch 2; total product 2900 kg)
    alloc_2a = 1100.0
    alloc_2b = 1400.0
    alloc_2c = 250.0
    co2_2 = round(
        calculate_co2e_avoided_for_clean_mass(MaterialType.Palet_Kayu_Industri, alloc_2a)
        + calculate_co2e_avoided_for_clean_mass(MaterialType.Biomassa_Sekam_Bagasse, alloc_2b)
        + calculate_co2e_avoided_for_clean_mass(MaterialType.PP, alloc_2c),
        4,
    )
    total_w2 = 2900.0
    rec_pct_2 = round(((alloc_2a + alloc_2b + alloc_2c) / total_w2) * 100.0, 2)
    hash_2 = hashlib.sha256(
        f"DPP-2026-0002|WPC-SDA-300|{proc_komposit.id}|{total_w2}|{rec_pct_2}|{co2_2}".encode("utf-8")
    ).hexdigest()

    dpp_2 = DigitalProductPassport(
        dpp_code="DPP-2026-0002",
        product_name="Papan Decking Komposit Kayu-Biomassa WPC 300cm (Simulasi Lab)",
        product_sku="WPC-SDA-300-BIO",
        processor_id=proc_komposit.id,
        total_product_weight_kg=total_w2,
        recycled_content_pct=rec_pct_2,
        total_co2e_avoided_kg=co2_2,
        verification_hash=hash_2,
        is_simulation_data=True,
    )
    db.add(dpp_2)
    db.flush()
    db.add_all(
        [
            DPPBatchLink(dpp_id=dpp_2.id, batch_id=batches[6].id, allocated_weight_kg=alloc_2a),
            DPPBatchLink(dpp_id=dpp_2.id, batch_id=batches[9].id, allocated_weight_kg=alloc_2b),
            DPPBatchLink(dpp_id=dpp_2.id, batch_id=batches[1].id, allocated_weight_kg=alloc_2c),
        ]
    )

    try:
        db.commit()
        return True
    except IntegrityError:
        # Concurrent serverless cold starts can race on initial seed; reuse winner's data.
        db.rollback()
        return False
