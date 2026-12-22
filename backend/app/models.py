from datetime import datetime, timezone
import enum
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class OrgType(str, enum.Enum):
    waste_generator = "waste_generator"
    recycler_processor = "recycler_processor"
    environmental_auditor = "environmental_auditor"


class MaterialType(str, enum.Enum):
    HDPE = "HDPE"
    PP = "PP"
    LDPE = "LDPE"
    PET = "PET"
    PVC = "PVC"
    Multilayer_Plastic = "Multilayer_Plastic"
    Biomassa_Sekam_Bagasse = "Biomassa_Sekam_Bagasse"
    Palet_Kayu_Industri = "Palet_Kayu_Industri"


class PhysicalForm(str, enum.Enum):
    Utuh_Press = "Utuh_Press"
    Cacahan_Flake = "Cacahan_Flake"
    Serbuk_Fiber = "Serbuk_Fiber"
    Campuran_Kotor = "Campuran_Kotor"


class IntakeSource(str, enum.Enum):
    Manual_Form = "Manual_Form"
    IoT_Weighing_Webhook = "IoT_Weighing_Webhook"


class BatchStatus(str, enum.Enum):
    Tercatat = "Tercatat"
    Dicocokkan = "Dicocokkan"
    Dalam_Pengiriman = "Dalam_Pengiriman"
    Terolah = "Terolah"


class SuitabilityClass(str, enum.Enum):
    Layak_Langsung_Olah = "Layak_Langsung_Olah"
    Perlu_PreSorting_Cuci = "Perlu_PreSorting_Cuci"
    Tidak_Sesuai_Risiko_Kontaminasi = "Tidak_Sesuai_Risiko_Kontaminasi"


class LabRunStatus(str, enum.Enum):
    PASS = "PASS"
    FAIL = "FAIL"


class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    org_type = Column(Enum(OrgType), nullable=False, index=True)
    industry_sector = Column(String(150), nullable=False)
    city = Column(String(100), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    pertek_license_no = Column(String(100), nullable=False)
    is_simulation_data = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (
        CheckConstraint("latitude >= -90.0 AND latitude <= 90.0", name="ck_org_lat"),
        CheckConstraint("longitude >= -180.0 AND longitude <= 180.0", name="ck_org_lon"),
    )

    generated_batches = relationship("WasteBatch", back_populates="generator")
    demands = relationship("ProcessorDemand", back_populates="processor")
    issued_dpps = relationship("DigitalProductPassport", back_populates="processor")


class WasteBatch(Base):
    __tablename__ = "waste_batches"

    id = Column(Integer, primary_key=True, index=True)
    batch_code = Column(String(40), unique=True, nullable=False, index=True)
    generator_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    material_type = Column(Enum(MaterialType), nullable=False, index=True)
    weight_kg = Column(Float, nullable=False)
    contamination_pct = Column(Float, nullable=False)
    moisture_pct = Column(Float, nullable=False)
    physical_form = Column(Enum(PhysicalForm), nullable=False)
    is_b3_flagged = Column(Boolean, nullable=False, default=False, index=True)
    b3_Block_reason = Column(String(300), nullable=True)
    intake_source = Column(Enum(IntakeSource), nullable=False, default=IntakeSource.Manual_Form)
    status = Column(Enum(BatchStatus), nullable=False, default=BatchStatus.Tercatat, index=True)
    qr_token = Column(String(80), unique=True, nullable=False, index=True)
    is_simulation_data = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (
        CheckConstraint("weight_kg > 0", name="ck_batch_weight_positive"),
        CheckConstraint(
            "contamination_pct >= 0.0 AND contamination_pct <= 100.0",
            name="ck_batch_contamination_range",
        ),
        CheckConstraint(
            "moisture_pct >= 0.0 AND moisture_pct <= 100.0",
            name="ck_batch_moisture_range",
        ),
    )

    generator = relationship("Organization", back_populates="generated_batches")
    matches = relationship("SymbiosisMatch", back_populates="batch", cascade="all, delete-orphan")
    dpp_links = relationship("DPPBatchLink", back_populates="batch")


class ProcessorDemand(Base):
    __tablename__ = "processor_demands"

    id = Column(Integer, primary_key=True, index=True)
    processor_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    accepted_material_type = Column(Enum(MaterialType), nullable=False, index=True)
    max_contamination_pct = Column(Float, nullable=False)
    max_moisture_pct = Column(Float, nullable=False)
    monthly_capacity_kg = Column(Float, nullable=False)
    unit_value_idr_per_kg = Column(Float, nullable=False)
    processing_cost_idr_per_kg = Column(Float, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True, index=True)

    __table_args__ = (
        CheckConstraint(
            "max_contamination_pct >= 0.0 AND max_contamination_pct <= 100.0",
            name="ck_demand_contamination_range",
        ),
        CheckConstraint(
            "max_moisture_pct >= 0.0 AND max_moisture_pct <= 100.0",
            name="ck_demand_moisture_range",
        ),
        CheckConstraint("monthly_capacity_kg > 0", name="ck_demand_capacity_positive"),
        CheckConstraint("unit_value_idr_per_kg >= 0", name="ck_demand_value_nonneg"),
        CheckConstraint("processing_cost_idr_per_kg >= 0", name="ck_demand_cost_nonneg"),
    )

    processor = relationship("Organization", back_populates="demands")
    matches = relationship("SymbiosisMatch", back_populates="demand")


class SymbiosisMatch(Base):
    __tablename__ = "symbiosis_matches"

    id = Column(Integer, primary_key=True, index=True)
    batch_id = Column(Integer, ForeignKey("waste_batches.id"), nullable=False, index=True)
    demand_id = Column(Integer, ForeignKey("processor_demands.id"), nullable=False, index=True)
    suitability_class = Column(Enum(SuitabilityClass), nullable=False)
    ml_confidence = Column(Float, nullable=False)
    symbiosis_score = Column(Float, nullable=False)
    distance_km = Column(Float, nullable=False)
    estimated_logistics_cost_idr = Column(Float, nullable=False)
    net_economic_value_idr = Column(Float, nullable=False)
    co2e_avoided_kg = Column(Float, nullable=False)
    explanation_json = Column(Text, nullable=False)
    is_locked = Column(Boolean, nullable=False, default=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (
        CheckConstraint("ml_confidence >= 0.0 AND ml_confidence <= 1.0", name="ck_match_conf"),
        CheckConstraint("symbiosis_score >= 0.0 AND symbiosis_score <= 100.0", name="ck_match_score"),
        CheckConstraint("distance_km >= 0.0", name="ck_match_dist"),
        CheckConstraint("co2e_avoided_kg >= 0.0", name="ck_match_co2e"),
    )

    batch = relationship("WasteBatch", back_populates="matches")
    demand = relationship("ProcessorDemand", back_populates="matches")


class DigitalProductPassport(Base):
    __tablename__ = "digital_product_passports"

    id = Column(Integer, primary_key=True, index=True)
    dpp_code = Column(String(40), unique=True, nullable=False, index=True)
    product_name = Column(String(200), nullable=False)
    product_sku = Column(String(80), nullable=False)
    processor_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)
    total_product_weight_kg = Column(Float, nullable=False)
    recycled_content_pct = Column(Float, nullable=False)
    total_co2e_avoided_kg = Column(Float, nullable=False)
    verification_hash = Column(String(64), unique=True, nullable=False, index=True)
    is_simulation_data = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (
        CheckConstraint("total_product_weight_kg > 0", name="ck_dpp_weight_positive"),
        CheckConstraint(
            "recycled_content_pct >= 0.0 AND recycled_content_pct <= 100.0",
            name="ck_dpp_recycled_pct",
        ),
        CheckConstraint("total_co2e_avoided_kg >= 0.0", name="ck_dpp_co2e_nonneg"),
    )

    processor = relationship("Organization", back_populates="issued_dpps")
    batch_links = relationship("DPPBatchLink", back_populates="dpp", cascade="all, delete-orphan")


class DPPBatchLink(Base):
    __tablename__ = "dpp_batch_links"

    id = Column(Integer, primary_key=True, index=True)
    dpp_id = Column(Integer, ForeignKey("digital_product_passports.id"), nullable=False, index=True)
    batch_id = Column(Integer, ForeignKey("waste_batches.id"), nullable=False, index=True)
    allocated_weight_kg = Column(Float, nullable=False)

    __table_args__ = (
        CheckConstraint("allocated_weight_kg > 0", name="ck_link_allocated_positive"),
        UniqueConstraint("dpp_id", "batch_id", name="uq_dpp_batch_pair"),
    )

    dpp = relationship("DigitalProductPassport", back_populates="batch_links")
    batch = relationship("WasteBatch", back_populates="dpp_links")


class IoTTelemetryLog(Base):
    __tablename__ = "iot_telemetry_logs"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String(80), nullable=False, index=True)
    reference_weight_kg = Column(Float, nullable=True)
    measured_weight_kg = Column(Float, nullable=False)
    calibration_error_pct = Column(Float, nullable=True)
    ingest_latency_ms = Column(Float, nullable=False)
    raw_payload_json = Column(Text, nullable=False)
    converted_batch_id = Column(Integer, ForeignKey("waste_batches.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    __table_args__ = (
        CheckConstraint("measured_weight_kg > 0", name="ck_iot_measured_positive"),
        CheckConstraint("ingest_latency_ms >= 0", name="ck_iot_latency_nonneg"),
    )


class LabTestRun(Base):
    __tablename__ = "lab_test_runs"

    id = Column(Integer, primary_key=True, index=True)
    run_code = Column(String(50), unique=True, nullable=False, index=True)
    test_suite_name = Column(String(120), nullable=False, index=True)
    status = Column(Enum(LabRunStatus), nullable=False)
    summary_metrics_json = Column(Text, nullable=False)
    executed_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class SyncEvent(Base):
    __tablename__ = "sync_events"

    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String(60), nullable=False, index=True)
    source_pov = Column(String(40), nullable=False)
    target_povs_json = Column(Text, nullable=False)
    title = Column(String(200), nullable=False)
    detail = Column(Text, nullable=False)
    payload_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
