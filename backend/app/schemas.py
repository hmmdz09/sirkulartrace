from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.models import (
    BatchStatus,
    IntakeSource,
    LabRunStatus,
    MaterialType,
    OrgType,
    PhysicalForm,
    SuitabilityClass,
)


class OrganizationCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=200)
    org_type: OrgType
    industry_sector: str = Field(..., min_length=2, max_length=150)
    city: str = Field(..., min_length=2, max_length=100)
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    pertek_license_no: str = Field(..., min_length=3, max_length=100)
    is_simulation_data: bool = False


class OrganizationOut(OrganizationCreate):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class WasteBatchCreate(BaseModel):
    generator_id: int
    material_type: MaterialType
    weight_kg: float = Field(..., gt=0.0, le=1_000_000.0)
    contamination_pct: float = Field(..., ge=0.0, le=100.0)
    moisture_pct: float = Field(..., ge=0.0, le=100.0)
    physical_form: PhysicalForm
    is_b3_flagged: bool = False
    chemical_hazard_note: str | None = Field(default=None, max_length=300)
    intake_source: IntakeSource = IntakeSource.Manual_Form
    is_simulation_data: bool = False


class WasteBatchOut(BaseModel):
    id: int
    batch_code: str
    generator_id: int
    generator_name: str
    generator_city: str
    material_type: MaterialType
    weight_kg: float
    contamination_pct: float
    moisture_pct: float
    physical_form: PhysicalForm
    is_b3_flagged: bool
    b3_block_reason: str | None
    intake_source: IntakeSource
    status: BatchStatus
    qr_token: str
    is_simulation_data: bool
    residual_weight_kg: float
    allocated_weight_kg: float
    available_weight_kg: float
    potential_co2e_avoided_kg: float
    marketplace_eligible: bool
    created_at: datetime


class ProcessorDemandCreate(BaseModel):
    processor_id: int
    accepted_material_type: MaterialType
    max_contamination_pct: float = Field(..., ge=0.0, le=100.0)
    max_moisture_pct: float = Field(..., ge=0.0, le=100.0)
    monthly_capacity_kg: float = Field(..., gt=0.0)
    unit_value_idr_per_kg: float = Field(..., ge=0.0)
    processing_cost_idr_per_kg: float = Field(..., ge=0.0)
    is_active: bool = True


class ProcessorDemandOut(ProcessorDemandCreate):
    id: int
    processor_name: str
    processor_city: str
    model_config = ConfigDict(from_attributes=True)


class IoTIngestPayload(BaseModel):
    device_id: str = Field(..., min_length=3, max_length=80)
    measured_weight_kg: float = Field(..., gt=0.0, le=500_000.0)
    reference_weight_kg: float | None = Field(default=None, gt=0.0, le=500_000.0)
    moisture_pct: float = Field(default=8.0, ge=0.0, le=100.0)
    contamination_est_pct: float = Field(default=3.0, ge=0.0, le=100.0)
    material_type: MaterialType = MaterialType.HDPE
    sent_timestamp_ms: float | None = None


class IoTTelemetryOut(BaseModel):
    id: int
    device_id: str
    reference_weight_kg: float | None
    measured_weight_kg: float
    calibration_error_pct: float | None
    ingest_latency_ms: float
    raw_payload_json: str
    converted_batch_id: int | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class IoTConvertBatchRequest(BaseModel):
    generator_id: int
    material_type: MaterialType
    contamination_pct: float = Field(..., ge=0.0, le=100.0)
    moisture_pct: float = Field(..., ge=0.0, le=100.0)
    physical_form: PhysicalForm = PhysicalForm.Utuh_Press
    is_b3_flagged: bool = False


class SymbiosisMatchOut(BaseModel):
    id: int
    batch_id: int
    batch_code: str
    demand_id: int
    processor_id: int
    processor_name: str
    processor_city: str
    accepted_material_type: MaterialType
    suitability_class: SuitabilityClass
    ml_confidence: float
    symbiosis_score: float
    distance_km: float
    estimated_logistics_cost_idr: float
    net_economic_value_idr: float
    co2e_avoided_kg: float
    explanation: dict[str, Any]
    is_locked: bool
    created_at: datetime


class LockSymbiosisRequest(BaseModel):
    match_id: int
    advance_to_status: BatchStatus = BatchStatus.Dicocokkan

    @field_validator("advance_to_status")
    @classmethod
    def validate_target_status(cls, v: BatchStatus) -> BatchStatus:
        if v not in {BatchStatus.Dicocokkan, BatchStatus.Dalam_Pengiriman, BatchStatus.Terolah}:
            raise ValueError("Status kontrak harus Dicocokkan, Dalam_Pengiriman, atau Terolah.")
        return v


class DPPBatchAllocationInput(BaseModel):
    batch_id: int
    allocated_weight_kg: float = Field(..., gt=0.0)


class DPPCreateRequest(BaseModel):
    product_name: str = Field(..., min_length=3, max_length=200)
    product_sku: str = Field(..., min_length=3, max_length=80)
    processor_id: int
    total_product_weight_kg: float = Field(..., gt=0.0)
    allocations: list[DPPBatchAllocationInput] = Field(..., min_length=1)
    is_simulation_data: bool = False


class DPPBatchTraceItem(BaseModel):
    batch_id: int
    batch_code: str
    material_type: MaterialType
    allocated_weight_kg: float
    co2e_avoided_kg: float
    generator_name: str
    generator_city: str
    generator_sector: str
    pertek_license_no: str
    intake_source: IntakeSource
    is_simulation_data: bool


class DPPOut(BaseModel):
    id: int
    dpp_code: str
    product_name: str
    product_sku: str
    processor_id: int
    processor_name: str
    processor_city: str
    processor_pertek_no: str
    total_product_weight_kg: float
    total_recycled_allocated_kg: float
    recycled_content_pct: float
    total_co2e_avoided_kg: float
    verification_hash: str
    is_simulation_data: bool
    created_at: datetime
    batch_traces: list[DPPBatchTraceItem]
    carbon_equivalencies: dict[str, Any]


class LabRunOut(BaseModel):
    id: int
    run_code: str
    test_suite_name: str
    status: LabRunStatus
    summary_metrics: dict[str, Any]
    executed_at: datetime
