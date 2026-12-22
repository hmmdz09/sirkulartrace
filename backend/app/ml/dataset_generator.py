"""Domain-grounded synthetic industrial waste training dataset generator (900 samples)."""

from pathlib import Path
import numpy as np
import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BACKEND_DIR / "data"
DATASET_CSV_PATH = DATA_DIR / "synthetic_waste_training_data.csv"

MATERIALS = [
    "HDPE",
    "PP",
    "LDPE",
    "PET",
    "PVC",
    "Multilayer_Plastic",
    "Biomassa_Sekam_Bagasse",
    "Palet_Kayu_Industri",
]

PHYSICAL_FORMS = [
    "Utuh_Press",
    "Cacahan_Flake",
    "Serbuk_Fiber",
    "Campuran_Kotor",
]

COMPATIBLE_FAMILIES = {
    ("HDPE", "PP"),
    ("PP", "HDPE"),
    ("LDPE", "Multilayer_Plastic"),
    ("Biomassa_Sekam_Bagasse", "Palet_Kayu_Industri"),
    ("Palet_Kayu_Industri", "Biomassa_Sekam_Bagasse"),
}


def generate_synthetic_waste_dataset(
    n_samples: int = 900,
    seed: int = 42,
    output_path: Path | None = None,
) -> pd.DataFrame:
    """
    Generate realistic industrial batch-to-processor suitability records.
    Latent lab assay noise prevents trivial 100% separability while preserving physical laws.
    """
    if n_samples < 800:
        raise ValueError("Minimal 800 sampel historis diperlukan untuk evaluasi TKT 3-4.")

    rng = np.random.default_rng(seed)
    rows: list[dict[str, object]] = []

    for i in range(n_samples):
        batch_mat = str(rng.choice(MATERIALS))
        mode_roll = rng.random()

        # Stratified regime sampling so all 3 industrial classes are well represented.
        if mode_roll < 0.36:
            demand_mat = batch_mat
            phys_form = str(rng.choice(["Cacahan_Flake", "Utuh_Press", "Serbuk_Fiber"], p=[0.5, 0.35, 0.15]))
            demand_max_contam = float(np.round(rng.uniform(5.0, 14.0), 2))
            demand_max_moist = float(np.round(rng.uniform(8.0, 18.0), 2))
            contam_pct = float(np.clip(np.round(rng.uniform(0.4, demand_max_contam - 0.3), 2), 0.2, 35.0))
            moist_pct = float(np.clip(np.round(rng.uniform(1.5, demand_max_moist - 0.5), 2), 0.5, 40.0))
            pvc_chlorine_risk = int(batch_mat == "PVC" and rng.random() < 0.15)
        elif mode_roll < 0.70:
            if rng.random() < 0.80:
                demand_mat = batch_mat
            else:
                compat = [m for (b, m) in COMPATIBLE_FAMILIES if b == batch_mat]
                demand_mat = compat[0] if compat else batch_mat
            phys_form = str(rng.choice(PHYSICAL_FORMS, p=[0.35, 0.20, 0.15, 0.30]))
            demand_max_contam = float(np.round(rng.uniform(4.0, 12.0), 2))
            demand_max_moist = float(np.round(rng.uniform(7.0, 16.0), 2))
            contam_pct = float(np.clip(np.round(demand_max_contam + rng.uniform(-1.0, 6.5), 2), 1.0, 35.0))
            moist_pct = float(np.clip(np.round(demand_max_moist + rng.uniform(-1.5, 8.0), 2), 2.0, 42.0))
            pvc_chlorine_risk = int((batch_mat == "PVC" or phys_form == "Campuran_Kotor") and rng.random() < 0.22)
        else:
            if rng.random() < 0.45:
                other_mats = [m for m in MATERIALS if m != batch_mat and (batch_mat, m) not in COMPATIBLE_FAMILIES]
                demand_mat = str(rng.choice(other_mats))
            else:
                demand_mat = batch_mat
            phys_form = str(rng.choice(PHYSICAL_FORMS, p=[0.20, 0.15, 0.15, 0.50]))
            demand_max_contam = float(np.round(rng.uniform(3.5, 11.0), 2))
            demand_max_moist = float(np.round(rng.uniform(6.0, 15.0), 2))
            contam_pct = float(np.clip(np.round(rng.uniform(13.5, 34.0), 2), 2.0, 45.0))
            moist_pct = float(np.clip(np.round(rng.uniform(16.0, 38.0), 2), 3.0, 48.0))
            pvc_chlorine_risk = int(batch_mat == "PVC" or rng.random() < 0.45)

        weight_kg = float(np.round(rng.uniform(120.0, 5200.0), 1))
        exact_match = int(batch_mat == demand_mat)
        family_compatible = int(exact_match == 1 or (batch_mat, demand_mat) in COMPATIBLE_FAMILIES)

        # Latent true material state incorporates field sampling variance (+-1.35% contam, +-1.8% moisture).
        true_contam = contam_pct + float(rng.normal(0.0, 1.35))
        true_moist = moist_pct + float(rng.normal(0.0, 1.80))
        true_contam_margin = demand_max_contam - true_contam
        true_moist_margin = demand_max_moist - true_moist

        if (
            family_compatible == 0
            or true_contam > 18.5
            or true_moist > 26.5
            or (pvc_chlorine_risk == 1 and (demand_mat in {"HDPE", "PP", "PET"} or true_contam > 9.0))
            or (phys_form == "Campuran_Kotor" and true_contam > 14.0)
            or true_contam_margin < -7.0
            or true_moist_margin < -9.5
        ):
            suitability = "Tidak_Sesuai_Risiko_Kontaminasi"
        elif (
            exact_match == 1
            and pvc_chlorine_risk == 0
            and phys_form != "Campuran_Kotor"
            and true_contam_margin >= 0.4
            and true_moist_margin >= 0.6
            and true_contam <= 11.5
        ):
            suitability = "Layak_Langsung_Olah"
        else:
            suitability = "Perlu_PreSorting_Cuci"

        rows.append(
            {
                "sample_id": f"HIST-{i + 1:04d}",
                "batch_material": batch_mat,
                "demand_material": demand_mat,
                "physical_form": phys_form,
                "weight_kg": weight_kg,
                "contamination_pct": contam_pct,
                "moisture_pct": moist_pct,
                "demand_max_contamination_pct": demand_max_contam,
                "demand_max_moisture_pct": demand_max_moist,
                "contamination_margin_pct": round(demand_max_contam - contam_pct, 2),
                "moisture_margin_pct": round(demand_max_moist - moist_pct, 2),
                "material_exact_match": exact_match,
                "material_family_compatible": family_compatible,
                "is_pvc_chlorine_risk": pvc_chlorine_risk,
                "suitability_class": suitability,
            }
        )

    df = pd.DataFrame(rows)
    target = output_path or DATASET_CSV_PATH
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(target, index=False)
    except OSError:
        # Read-only serverless bundle fallback (/tmp).
        fallback = Path("/tmp") / target.name
        df.to_csv(fallback, index=False)
    return df
