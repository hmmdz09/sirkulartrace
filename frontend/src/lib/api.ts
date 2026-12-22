function resolveApiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_API_URL?.trim();
  if (configured) {
    return configured === "/" ? "" : configured.replace(/\/$/, "");
  }
  if (typeof window !== "undefined") {
    const host = window.location.hostname;
    if (host !== "localhost" && host !== "127.0.0.1") {
      // Production / preview same-origin deployment routes /api/* directly to FastAPI.
      return "";
    }
  }
  if (process.env.VERCEL === "1" || process.env.NEXT_PUBLIC_VERCEL_ENV) {
    return "";
  }
  return "http://127.0.0.1:8000";
}

export const API_BASE_URL = resolveApiBaseUrl();

export type ActiveRole =
  | "waste_generator"
  | "recycler_processor"
  | "environmental_auditor";

export interface Organization {
  id: number;
  name: string;
  org_type: ActiveRole;
  industry_sector: string;
  city: string;
  latitude: number;
  longitude: number;
  pertek_license_no: string;
  is_simulation_data: boolean;
  created_at: string;
}

export interface WasteBatch {
  id: number;
  batch_code: string;
  generator_id: number;
  generator_name: string;
  generator_city: string;
  material_type: string;
  weight_kg: number;
  contamination_pct: number;
  moisture_pct: number;
  physical_form: string;
  is_b3_flagged: boolean;
  b3_block_reason: string | null;
  intake_source: "Manual_Form" | "IoT_Weighing_Webhook";
  status: "Tercatat" | "Dicocokkan" | "Dalam_Pengiriman" | "Terolah";
  qr_token: string;
  is_simulation_data: boolean;
  residual_weight_kg: number;
  allocated_weight_kg: number;
  available_weight_kg: number;
  potential_co2e_avoided_kg: number;
  marketplace_eligible: boolean;
  created_at: string;
}

export interface DashboardSummary {
  kpis: {
    total_diverted_weight_kg: number;
    total_recorded_non_b3_kg: number;
    total_available_clean_kg: number;
    total_residual_kg: number;
    total_allocated_dpp_kg: number;
    net_circular_economic_value_idr: number;
    total_co2e_avoided_kg: number;
    potential_all_batches_co2e_kg: number;
    verified_dpp_co2e_avoided_kg: number;
    total_batches_count: number;
    b3_blocked_count: number;
    b3_blocked_weight_kg: number;
    total_dpp_issued_count: number;
    avg_dpp_recycled_pct: number;
    total_monthly_capacity_kg: number;
    locked_symbiosis_contracts_count: number;
    mass_conservation_valid: boolean;
  };
  ecosystem_flow: {
    generator_orgs_count: number;
    processor_orgs_count: number;
    auditor_orgs_count: number;
    batches_total_count: number;
    non_b3_recorded_kg: number;
    pending_match_count: number;
    b3_blocked_count: number;
    locked_contracts_count: number;
    matched_ready_dpp_count: number;
    dpps_issued_count: number;
    allocated_dpp_kg: number;
    mass_conservation_valid: boolean;
    verified_co2e_kg: number;
    lab_passed_count: number;
    lab_total_count: number;
  };
  chain_ledger: Array<{
    batch_id: number;
    batch_code: string;
    generator_id: number;
    generator_name: string;
    material_type: string;
    weight_kg: number;
    available_clean_kg: number;
    residual_kg: number;
    allocated_dpp_kg: number;
    intake_source: string;
    status: string;
    is_b3_flagged: boolean;
    b3_block_reason: string | null;
    matched_processor_name: string | null;
    distance_km: number | null;
    net_economic_value_idr: number | null;
    linked_dpps: Array<{
      dpp_id: number;
      dpp_code: string;
      product_name: string;
      allocated_weight_kg: number;
      verification_hash: string;
    }>;
    verified_co2e_kg: number;
    potential_co2e_kg: number;
    mass_balance_valid: boolean;
    stage_code:
      | "B3_BLOCKED"
      | "DPP_VERIFIED"
      | "MATCHED_PENDING_DPP"
      | "RECORDED_PENDING_MATCH";
  }>;
  material_allocation_trends: Array<{
    material_type: string;
    recorded_kg: number;
    diverted_kg: number;
    allocated_dpp_kg: number;
    available_kg: number;
    co2e_avoided_kg: number;
  }>;
  status_breakdown: Array<{
    status: string;
    count: number;
    weight_kg: number;
  }>;
  demands_summary: Array<{
    id: number;
    processor_id: number;
    processor_name: string;
    processor_city: string;
    accepted_material_type: string;
    max_contamination_pct: number;
    max_moisture_pct: number;
    monthly_capacity_kg: number;
    unit_value_idr_per_kg: number;
  }>;
  recent_iot_summary: Array<{
    id: number;
    device_id: string;
    measured_weight_kg: number;
    calibration_error_pct: number | null;
    ingest_latency_ms: number;
    converted_batch_id: number | null;
    created_at: string;
  }>;
  latest_lab_runs_summary: Array<{
    run_code: string;
    test_suite_name: string;
    status: "PASS" | "FAIL";
    executed_at: string;
    headline: string;
  }>;
  has_simulation_data: boolean;
  simulation_label: string | null;
}

export interface IoTTelemetryLog {
  id: number;
  device_id: string;
  reference_weight_kg: number | null;
  measured_weight_kg: number;
  calibration_error_pct: number | null;
  ingest_latency_ms: number;
  raw_payload_json: string;
  converted_batch_id: number | null;
  created_at: string;
}

export interface SymbiosisMatch {
  id: number;
  batch_id: number;
  batch_code: string;
  demand_id: number;
  processor_id: number;
  processor_name: string;
  processor_city: string;
  accepted_material_type: string;
  suitability_class:
    | "Layak_Langsung_Olah"
    | "Perlu_PreSorting_Cuci"
    | "Tidak_Sesuai_Risiko_Kontaminasi";
  ml_confidence: number;
  symbiosis_score: number;
  distance_km: number;
  estimated_logistics_cost_idr: number;
  net_economic_value_idr: number;
  co2e_avoided_kg: number;
  explanation: {
    summary_reason: string;
    feature_drivers: Array<{
      factor: string;
      impact: string;
      detail: string;
    }>;
    class_probabilities: Record<string, number>;
    economics_breakdown: {
      clean_recoverable_mass_kg: number;
      unit_price_idr_per_kg: number;
      gross_material_value_idr: number;
      estimated_logistics_cost_idr: number;
      presorting_washing_penalty_idr: number;
      net_economic_value_idr: number;
    };
    score_components: {
      suitability_and_material_pts: number;
      purity_moisture_tolerance_pts: number;
      economic_viability_pts: number;
      logistics_proximity_pts: number;
      total_symbiosis_score: number;
    };
  };
  is_locked: boolean;
  created_at: string;
}

export interface DPPBatchTrace {
  batch_id: number;
  batch_code: string;
  material_type: string;
  allocated_weight_kg: number;
  co2e_avoided_kg: number;
  generator_name: string;
  generator_city: string;
  generator_sector: string;
  pertek_license_no: string;
  intake_source: string;
  is_simulation_data: boolean;
}

export interface DigitalProductPassport {
  id: number;
  dpp_code: string;
  product_name: string;
  product_sku: string;
  processor_id: number;
  processor_name: string;
  processor_city: string;
  processor_pertek_no: string;
  total_product_weight_kg: number;
  total_recycled_allocated_kg: number;
  recycled_content_pct: number;
  total_co2e_avoided_kg: number;
  verification_hash: string;
  is_simulation_data: boolean;
  created_at: string;
  batch_traces: DPPBatchTrace[];
  carbon_equivalencies: {
    co2e_avoided_kg: number;
    equivalent_tree_seedlings_10yr: number;
    equivalent_passenger_car_km_avoided: number;
    tree_formula: string;
    car_km_formula: string;
  };
}

export interface DigitalSignatureProof {
  certificate_no: string;
  certificate_type: string;
  algorithm: string;
  key_id: string;
  signed_at_utc: string;
  signer_name: string;
  signer_role: string;
  signer_license_no: string;
  auditor_authority: string;
  payload_sha256: string;
  signature_hex: string;
  signature_fingerprint: string;
  canonical_payload: string;
  signature_valid: boolean;
}

export interface PublicVerifyResponse {
  verified: boolean;
  hash_algorithm: string;
  verification_timestamp_utc: string;
  simulation_disclaimer: string | null;
  passport: DigitalProductPassport;
  digital_signature: DigitalSignatureProof;
  co2e_calculation_proof: Array<{
    batch_code: string;
    material_type: string;
    allocated_weight_kg: number;
    net_avoided_ef: number;
    co2e_avoided_kg: number;
    calculation_expression: string;
    methodology_reference: string;
  }>;
}

export interface PublicBatchVerifyResponse {
  verified: boolean;
  hash_algorithm: string;
  verification_timestamp_utc: string;
  simulation_disclaimer: string | null;
  batch: {
    id: number;
    batch_code: string;
    qr_token: string;
    generator_id: number;
    generator_name: string;
    generator_city: string;
    generator_sector: string;
    generator_pertek_no: string;
    material_type: string;
    physical_form: string;
    intake_source: string;
    status: string;
    weight_kg: number;
    contamination_pct: number;
    moisture_pct: number;
    residual_weight_kg: number;
    clean_recoverable_kg: number;
    allocated_to_dpp_kg: number;
    available_weight_kg: number;
    mass_balance_valid: boolean;
    is_b3_flagged: boolean;
    b3_block_reason: string | null;
    is_simulation_data: boolean;
    potential_co2e_avoided_kg: number;
    matched_processor_name: string | null;
    matched_processor_city: string | null;
    distance_km: number | null;
    linked_dpps: Array<{
      dpp_id: number;
      dpp_code: string;
      product_name: string;
      verification_hash: string;
      allocated_weight_kg: number;
    }>;
    created_at: string;
  };
  digital_signature: DigitalSignatureProof;
}

export interface ComplianceSummary {
  totals: {
    total_batches: number;
    non_b3_batches: number;
    b3_flagged_batches: number;
    b3_flagged_weight_kg: number;
    non_b3_input_weight_kg: number;
    non_b3_residual_kg: number;
    allocated_to_dpp_kg: number;
    non_b3_available_kg: number;
    mass_conservation_valid: boolean;
    mass_conservation_equation: string;
    potential_co2e_avoided_kg: number;
    verified_dpp_co2e_avoided_kg: number;
    carbon_equivalencies: DigitalProductPassport["carbon_equivalencies"];
  };
  emission_factors: Array<{
    material_type: string;
    label_id: string;
    baseline_disposal_virgin_ef: number;
    circular_processing_ef: number;
    net_avoided_ef: number;
    circular_pathway: string;
    methodology_reference: string;
    formula: string;
  }>;
  batch_ledger: Array<{
    batch_id: number;
    batch_code: string;
    generator_name: string;
    generator_pertek_no: string;
    material_type: string;
    intake_source: string;
    status: string;
    is_b3_flagged: boolean;
    b3_block_reason: string | null;
    is_simulation_data: boolean;
    contamination_pct: number;
    moisture_pct: number;
    input_weight_kg: number;
    residual_weight_kg: number;
    clean_recoverable_kg: number;
    allocated_weight_kg: number;
    available_weight_kg: number;
    mass_balance_valid: boolean;
    potential_co2e_avoided_kg: number;
    created_at: string;
  }>;
}

export interface LabRun {
  id: number;
  run_code: string;
  test_suite_name: string;
  status: "PASS" | "FAIL";
  summary_metrics: Record<string, unknown>;
  executed_at: string;
}

export interface RealtimeSyncEvent {
  id: number;
  event_type:
    | "batch_created"
    | "batch_status_updated"
    | "iot_ingested"
    | "match_locked"
    | "dpp_issued"
    | "organization_created"
    | "lab_run_completed"
    | string;
  source_pov: ActiveRole | string;
  target_povs: string[];
  title: string;
  detail: string;
  payload: Record<string, unknown>;
  timestamp: string;
}

export interface RecentEventsResponse {
  revision: number;
  events: RealtimeSyncEvent[];
}

export async function apiRequest<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers || {}),
    },
    cache: "no-store",
  });

  if (!res.ok) {
    let message = `Permintaan API gagal (${res.status})`;
    try {
      const errBody = await res.json();
      if (typeof errBody?.detail === "string") {
        message = errBody.detail;
      } else if (Array.isArray(errBody?.detail)) {
        message = errBody.detail
          .map((item: { msg?: string }) => item.msg || "Input tidak valid")
          .join("; ");
      }
    } catch {
      // Keep fallback status message when response body is not JSON.
    }
    throw new Error(message);
  }

  return res.json() as Promise<T>;
}
