"""Deterministic mass balance and carbon emission avoidance calculator."""

from dataclasses import dataclass
from app.models import MaterialType


@dataclass(frozen=True)
class EmissionFactorSpec:
    material_type: MaterialType
    label_id: str
    baseline_disposal_virgin_ef: float
    circular_processing_ef: float
    methodology_reference: str
    circular_pathway: str

    @property
    def net_avoided_ef(self) -> float:
        return round(self.baseline_disposal_virgin_ef - self.circular_processing_ef, 4)


# Factors in kg CO2e per kg clean material diverted from landfill/open dumping + virgin substitution.
# Grounded in IPCC 2006/2019 Vol. 5 (Waste), US EPA WARM v16 (Plastics & Wood), and Pedoman IGRK KLHK RI.
EMISSION_FACTORS: dict[MaterialType, EmissionFactorSpec] = {
    MaterialType.HDPE: EmissionFactorSpec(
        material_type=MaterialType.HDPE,
        label_id="Polietilena Densitas Tinggi (HDPE)",
        baseline_disposal_virgin_ef=2.1500,
        circular_processing_ef=0.5700,
        methodology_reference="US EPA WARM v16 (HDPE Recycled vs Virgin + Landfill) & IPCC 2019 Vol. 5",
        circular_pathway="Ekstrusi mekanis pelet/papan polimer sekunder",
    ),
    MaterialType.PP: EmissionFactorSpec(
        material_type=MaterialType.PP,
        label_id="Polipropilena (PP)",
        baseline_disposal_virgin_ef=2.0500,
        circular_processing_ef=0.5300,
        methodology_reference="US EPA WARM v16 (PP Mechanical Recycling) & IPCC 2019 Vol. 5",
        circular_pathway="Pencacahan flake & injeksi/lembaran polimer",
    ),
    MaterialType.LDPE: EmissionFactorSpec(
        material_type=MaterialType.LDPE,
        label_id="Polietilena Densitas Rendah (LDPE)",
        baseline_disposal_virgin_ef=2.1000,
        circular_processing_ef=0.6200,
        methodology_reference="US EPA WARM v16 (LDPE Film Recycling) & Pedoman IGRK KLHK",
        circular_pathway="Pencucian intensif & re-pelletizing film industri",
    ),
    MaterialType.PET: EmissionFactorSpec(
        material_type=MaterialType.PET,
        label_id="Polietilena Tereftalat (PET)",
        baseline_disposal_virgin_ef=2.5500,
        circular_processing_ef=0.7200,
        methodology_reference="US EPA WARM v16 (PET Flake/Resin Substitution) & IPCC 2019 Vol. 5",
        circular_pathway="Hot-wash flake rPET grade industri/serat",
    ),
    MaterialType.PVC: EmissionFactorSpec(
        material_type=MaterialType.PVC,
        label_id="Polivinil Klorida (PVC)",
        baseline_disposal_virgin_ef=2.2000,
        circular_processing_ef=0.8800,
        methodology_reference="IPCC 2019 Vol. 5 & European VinylPlus LCA Benchmark",
        circular_pathway="Daur ulang mekanis profil kaku terpisah (non-termal)",
    ),
    MaterialType.Multilayer_Plastic: EmissionFactorSpec(
        material_type=MaterialType.Multilayer_Plastic,
        label_id="Plastik Multilayer / Laminasi",
        baseline_disposal_virgin_ef=1.8500,
        circular_processing_ef=0.9500,
        methodology_reference="KLHK Pedoman Co-Processing RDF Semen & IPCC 2006 Vol. 5",
        circular_pathway="Papan komposit tekan panas / substitusi bahan bakar RDF",
    ),
    MaterialType.Biomassa_Sekam_Bagasse: EmissionFactorSpec(
        material_type=MaterialType.Biomassa_Sekam_Bagasse,
        label_id="Biomassa Sekam Padi & Ampas Tebu (Bagasse)",
        baseline_disposal_virgin_ef=1.1800,
        circular_processing_ef=0.2400,
        methodology_reference="IPCC 2019 Vol. 5 (Penghindaran CH4 Anaerobik Open Dumping, GWP100=28) & IGRK KLHK",
        circular_pathway="Serat penguat komposit bio-polimer / briket biomassa",
    ),
    MaterialType.Palet_Kayu_Industri: EmissionFactorSpec(
        material_type=MaterialType.Palet_Kayu_Industri,
        label_id="Palet & Kemasan Kayu Industri",
        baseline_disposal_virgin_ef=1.3500,
        circular_processing_ef=0.2300,
        methodology_reference="US EPA WARM v16 (Dimensional Lumber Recycling) & IPCC 2019 Vol. 5",
        circular_pathway="Rekondisi palet & serat komposit wood-plastic (WPC)",
    ),
}

# Equivalency denominators from US EPA Greenhouse Gas Equivalencies Calculator (documented openly in UI).
KG_CO2E_PER_TREE_SEEDLING_10YR = 21.77
KG_CO2E_PER_PASSENGER_CAR_KM = 0.192


def compute_batch_mass_balance(
    weight_kg: float,
    contamination_pct: float,
    already_allocated_kg: float = 0.0,
) -> dict[str, float]:
    """
    Enforce conservation of mass:
      weight_kg == clean_recoverable_kg + residual_weight_kg
      weight_kg >= already_allocated_kg + residual_weight_kg
    """
    if weight_kg <= 0:
        raise ValueError("Berat batch harus lebih besar dari 0 kg.")
    if not (0.0 <= contamination_pct <= 100.0):
        raise ValueError("Persentase kontaminasi harus berada pada rentang 0-100%.")
    if already_allocated_kg < 0:
        raise ValueError("Berat teralokasi tidak boleh negatif.")

    residual_kg = round(weight_kg * (contamination_pct / 100.0), 4)
    clean_recoverable_kg = round(weight_kg - residual_kg, 4)

    if round(already_allocated_kg + residual_kg - weight_kg, 4) > 1e-6:
        raise ValueError(
            f"Pelanggaran kekekalan massa: alokasi ({already_allocated_kg:.2f} kg) + "
            f"residu ({residual_kg:.2f} kg) melebihi berat input batch ({weight_kg:.2f} kg)."
        )

    available_kg = max(0.0, round(clean_recoverable_kg - already_allocated_kg, 4))
    return {
        "input_weight_kg": round(weight_kg, 4),
        "residual_weight_kg": residual_kg,
        "clean_recoverable_kg": clean_recoverable_kg,
        "allocated_weight_kg": round(already_allocated_kg, 4),
        "available_weight_kg": available_kg,
    }


def calculate_co2e_avoided_for_clean_mass(
    material_type: MaterialType,
    clean_mass_kg: float,
    is_b3_flagged: bool = False,
) -> float:
    """Calculate deterministic CO2e avoided (kg) for a verified non-B3 clean recycled mass."""
    if clean_mass_kg < 0:
        raise ValueError("Massa bersih tidak boleh negatif.")
    if is_b3_flagged or clean_mass_kg == 0:
        return 0.0
    spec = EMISSION_FACTORS[material_type]
    return round(clean_mass_kg * spec.net_avoided_ef, 4)


def calculate_batch_potential_co2e(
    material_type: MaterialType,
    weight_kg: float,
    contamination_pct: float,
    is_b3_flagged: bool = False,
) -> float:
    """Calculate potential CO2e avoided for an entire batch based on its clean recoverable mass."""
    mb = compute_batch_mass_balance(weight_kg=weight_kg, contamination_pct=contamination_pct)
    return calculate_co2e_avoided_for_clean_mass(
        material_type=material_type,
        clean_mass_kg=mb["clean_recoverable_kg"],
        is_b3_flagged=is_b3_flagged,
    )


def compute_carbon_equivalencies(co2e_avoided_kg: float) -> dict[str, object]:
    """Return transparent equivalencies alongside exact formulas for public verification."""
    safe_co2 = max(0.0, round(co2e_avoided_kg, 4))
    tree_seedlings = round(safe_co2 / KG_CO2E_PER_TREE_SEEDLING_10YR, 2)
    car_km_avoided = round(safe_co2 / KG_CO2E_PER_PASSENGER_CAR_KM, 1)
    return {
        "co2e_avoided_kg": safe_co2,
        "equivalent_tree_seedlings_10yr": tree_seedlings,
        "equivalent_passenger_car_km_avoided": car_km_avoided,
        "tree_formula": f"{safe_co2} kg CO2e / {KG_CO2E_PER_TREE_SEEDLING_10YR} kg CO2e per bibit pohon (10 tahun, US EPA)",
        "car_km_formula": f"{safe_co2} kg CO2e / {KG_CO2E_PER_PASSENGER_CAR_KM} kg CO2e per km mobil penumpang bensin rata-rata",
    }


def list_emission_factor_specs() -> list[dict[str, object]]:
    return [
        {
            "material_type": spec.material_type.value,
            "label_id": spec.label_id,
            "baseline_disposal_virgin_ef": spec.baseline_disposal_virgin_ef,
            "circular_processing_ef": spec.circular_processing_ef,
            "net_avoided_ef": spec.net_avoided_ef,
            "circular_pathway": spec.circular_pathway,
            "methodology_reference": spec.methodology_reference,
            "formula": "Massa_Bersih_kg * (EF_Baseline_TPA_Virgin - EF_Proses_Sirkular)",
        }
        for spec in EMISSION_FACTORS.values()
    ]
