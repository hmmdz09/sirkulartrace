"""Strict 80/20 train/hold-out RandomForestClassifier pipeline and live evaluator."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from app.ml.dataset_generator import COMPATIBLE_FAMILIES, DATASET_CSV_PATH, generate_synthetic_waste_dataset

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
ARTIFACTS_DIR = BACKEND_DIR / "artifacts"
MODEL_ARTIFACT_PATH = ARTIFACTS_DIR / "suitability_rf_pipeline.joblib"
EVAL_REPORT_PATH = ARTIFACTS_DIR / "holdout_eval_report.json"

CLASS_LABELS = [
    "Layak_Langsung_Olah",
    "Perlu_PreSorting_Cuci",
    "Tidak_Sesuai_Risiko_Kontaminasi",
]

NUMERIC_FEATURES = [
    "weight_kg",
    "contamination_pct",
    "moisture_pct",
    "demand_max_contamination_pct",
    "demand_max_moisture_pct",
    "contamination_margin_pct",
    "moisture_margin_pct",
    "material_exact_match",
    "material_family_compatible",
    "is_pvc_chlorine_risk",
]

CATEGORICAL_FEATURES = [
    "batch_material",
    "demand_material",
    "physical_form",
]

ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

FEATURE_DISPLAY_NAMES = {
    "contamination_margin_pct": "Margin Toleransi Kontaminan (%)",
    "contamination_pct": "Kadar Kontaminan Batch (%)",
    "moisture_margin_pct": "Margin Toleransi Kadar Air (%)",
    "moisture_pct": "Kadar Air Batch (%)",
    "material_exact_match": "Kecocokan Eksak Jenis Material",
    "material_family_compatible": "Kompatibilitas Keluarga Polimer/Biomassa",
    "is_pvc_chlorine_risk": "Indikator Risiko Klorin / Kontaminasi PVC",
    "physical_form": "Bentuk Fisik Limbah",
    "batch_material": "Jenis Material Batch",
    "demand_material": "Spesifikasi Material Pengolah",
    "demand_max_contamination_pct": "Batas Maks. Kontaminan Pengolah (%)",
    "demand_max_moisture_pct": "Batas Maks. Kadar Air Pengolah (%)",
    "weight_kg": "Berat Batch (kg)",
}

_CACHED_PIPELINE: Pipeline | None = None


def _build_rf_pipeline() -> Pipeline:
    numeric_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_pipe, NUMERIC_FEATURES),
            ("cat", categorical_pipe, CATEGORICAL_FEATURES),
        ]
    )
    rf = RandomForestClassifier(
        n_estimators=180,
        max_depth=12,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=1,
    )
    return Pipeline(steps=[("preprocessor", preprocessor), ("classifier", rf)])


def _load_and_validate_dataset() -> tuple[pd.DataFrame, dict[str, int]]:
    if not DATASET_CSV_PATH.exists():
        df = generate_synthetic_waste_dataset(n_samples=900, seed=42)
    else:
        df = pd.read_csv(DATASET_CSV_PATH)
        if len(df) < 800:
            df = generate_synthetic_waste_dataset(n_samples=900, seed=42)

    missing_target_rows = int(df["suitability_class"].isna().sum())
    invalid_weight_rows = int((df["weight_kg"] <= 0).sum())
    missing_feature_cells = int(df[ALL_FEATURES].isna().sum().sum())

    if missing_target_rows > 0 or invalid_weight_rows > 0:
        df = df[df["suitability_class"].notna() & (df["weight_kg"] > 0)].reset_index(drop=True)

    quality_audit = {
        "total_rows": int(len(df)),
        "missing_target_rows_dropped": missing_target_rows,
        "invalid_weight_rows_dropped": invalid_weight_rows,
        "missing_feature_cells_imputed": missing_feature_cells,
    }
    return df, quality_audit


def _aggregate_feature_importances(pipeline: Pipeline) -> list[dict[str, Any]]:
    pre: ColumnTransformer = pipeline.named_steps["preprocessor"]
    clf: RandomForestClassifier = pipeline.named_steps["classifier"]
    raw_names = pre.get_feature_names_out()
    importances = clf.feature_importances_

    grouped: dict[str, float] = {feat: 0.0 for feat in ALL_FEATURES}
    for raw_name, imp in zip(raw_names, importances):
        clean = raw_name.split("__", 1)[-1]
        matched = False
        for cat_feat in CATEGORICAL_FEATURES:
            if clean.startswith(f"{cat_feat}_"):
                grouped[cat_feat] += float(imp)
                matched = True
                break
        if not matched and clean in grouped:
            grouped[clean] += float(imp)

    ranked = sorted(grouped.items(), key=lambda kv: kv[1], reverse=True)
    return [
        {
            "feature_key": key,
            "feature_label": FEATURE_DISPLAY_NAMES.get(key, key),
            "importance": round(val, 4),
            "importance_pct": round(val * 100.0, 2),
        }
        for key, val in ranked
    ]


def train_and_evaluate_model(force_retrain: bool = False) -> dict[str, Any]:
    """
    Split dataset 80% Train / 20% Hold-out Test BEFORE fitting encoders/scalers,
    train RandomForestClassifier + baselines, persist artifacts, and return hold-out metrics.
    """
    global _CACHED_PIPELINE
    try:
        ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    df, quality_audit = _load_and_validate_dataset()

    X = df[ALL_FEATURES]
    y = df["suitability_class"]

    # Strict featurization ordering: split BEFORE fitting any preprocessor.
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        stratify=y,
        random_state=42,
    )

    if force_retrain or not MODEL_ARTIFACT_PATH.exists():
        pipeline = _build_rf_pipeline()
        pipeline.fit(X_train, y_train)
        try:
            joblib.dump(pipeline, MODEL_ARTIFACT_PATH)
        except OSError:
            pass
        _CACHED_PIPELINE = pipeline
    else:
        pipeline = get_trained_pipeline()

    # Baseline comparison models trained on identical X_train split.
    dummy = DummyClassifier(strategy="most_frequent")
    dummy.fit(X_train, y_train)
    dummy_acc = float(accuracy_score(y_test, dummy.predict(X_test)))

    logreg_pipe = Pipeline(
        steps=[
            ("preprocessor", _build_rf_pipeline().named_steps["preprocessor"]),
            ("logreg", LogisticRegression(max_iter=500, random_state=42)),
        ]
    )
    logreg_pipe.fit(X_train, y_train)
    logreg_acc = float(accuracy_score(y_test, logreg_pipe.predict(X_test)))
    logreg_f1 = float(f1_score(y_test, logreg_pipe.predict(X_test), average="macro"))

    # Live hold-out evaluation on 20% unseen test set.
    y_pred = pipeline.predict(X_test)
    y_proba = pipeline.predict_proba(X_test)
    clf_classes = list(pipeline.named_steps["classifier"].classes_)

    # Align probability columns with CLASS_LABELS order for OvR ROC-AUC.
    col_indices = [clf_classes.index(lbl) for lbl in CLASS_LABELS]
    aligned_proba = y_proba[:, col_indices]

    acc = float(accuracy_score(y_test, y_pred))
    macro_prec = float(precision_score(y_test, y_pred, labels=CLASS_LABELS, average="macro", zero_division=0))
    macro_rec = float(recall_score(y_test, y_pred, labels=CLASS_LABELS, average="macro", zero_division=0))
    macro_f1 = float(f1_score(y_test, y_pred, labels=CLASS_LABELS, average="macro", zero_division=0))
    roc_auc = float(
        roc_auc_score(
            y_test,
            aligned_proba,
            labels=CLASS_LABELS,
            multi_class="ovr",
            average="macro",
        )
    )
    cm = confusion_matrix(y_test, y_pred, labels=CLASS_LABELS).tolist()

    per_class = []
    prec_each = precision_score(y_test, y_pred, labels=CLASS_LABELS, average=None, zero_division=0)
    rec_each = recall_score(y_test, y_pred, labels=CLASS_LABELS, average=None, zero_division=0)
    f1_each = f1_score(y_test, y_pred, labels=CLASS_LABELS, average=None, zero_division=0)
    for idx, lbl in enumerate(CLASS_LABELS):
        support = int((y_test == lbl).sum())
        per_class.append(
            {
                "class_name": lbl,
                "precision": round(float(prec_each[idx]), 4),
                "recall": round(float(rec_each[idx]), 4),
                "f1_score": round(float(f1_each[idx]), 4),
                "support": support,
            }
        )

    report = {
        "model_name": "RandomForestClassifier (n_estimators=180, max_depth=12, balanced)",
        "dataset_path": str(DATASET_CSV_PATH.name),
        "artifact_path": str(MODEL_ARTIFACT_PATH.name),
        "data_quality_audit": quality_audit,
        "train_samples": int(len(X_train)),
        "holdout_test_samples": int(len(X_test)),
        "split_protocol": "80% Train / 20% Hold-out Test (stratify=y, random_state=42, fit preprocessor on train only)",
        "accuracy": round(acc, 4),
        "accuracy_pct": round(acc * 100.0, 2),
        "macro_precision": round(macro_prec, 4),
        "macro_recall": round(macro_rec, 4),
        "macro_f1": round(macro_f1, 4),
        "roc_auc_ovr": round(roc_auc, 4),
        "class_labels": CLASS_LABELS,
        "confusion_matrix": cm,
        "per_class_metrics": per_class,
        "feature_importances": _aggregate_feature_importances(pipeline),
        "baseline_comparison": {
            "majority_dummy_accuracy": round(dummy_acc, 4),
            "logistic_regression_accuracy": round(logreg_acc, 4),
            "logistic_regression_macro_f1": round(logreg_f1, 4),
            "random_forest_gain_over_logreg_pct": round((acc - logreg_acc) * 100.0, 2),
        },
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        EVAL_REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    except OSError:
        Path("/tmp/holdout_eval_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def get_trained_pipeline() -> Pipeline:
    global _CACHED_PIPELINE
    if _CACHED_PIPELINE is not None:
        return _CACHED_PIPELINE
    if MODEL_ARTIFACT_PATH.exists():
        _CACHED_PIPELINE = joblib.load(MODEL_ARTIFACT_PATH)
    else:
        train_and_evaluate_model(force_retrain=True)
    return _CACHED_PIPELINE


def predict_batch_demand_suitability(
    batch_material: str,
    demand_material: str,
    physical_form: str,
    weight_kg: float,
    contamination_pct: float,
    moisture_pct: float,
    demand_max_contamination_pct: float,
    demand_max_moisture_pct: float,
) -> dict[str, Any]:
    """Run live ML suitability prediction and extract instance-specific feature drivers."""
    pipeline = get_trained_pipeline()
    exact_match = int(batch_material == demand_material)
    family_compat = int(exact_match == 1 or (batch_material, demand_material) in COMPATIBLE_FAMILIES)
    pvc_risk = int(
        (batch_material == "PVC" and demand_material in {"HDPE", "PP", "PET"})
        or (physical_form == "Campuran_Kotor" and contamination_pct > 12.0)
    )
    contam_margin = round(demand_max_contamination_pct - contamination_pct, 2)
    moist_margin = round(demand_max_moisture_pct - moisture_pct, 2)

    row_df = pd.DataFrame(
        [
            {
                "weight_kg": weight_kg,
                "contamination_pct": contamination_pct,
                "moisture_pct": moisture_pct,
                "demand_max_contamination_pct": demand_max_contamination_pct,
                "demand_max_moisture_pct": demand_max_moisture_pct,
                "contamination_margin_pct": contam_margin,
                "moisture_margin_pct": moist_margin,
                "material_exact_match": exact_match,
                "material_family_compatible": family_compat,
                "is_pvc_chlorine_risk": pvc_risk,
                "batch_material": batch_material,
                "demand_material": demand_material,
                "physical_form": physical_form,
            }
        ]
    )

    proba = pipeline.predict_proba(row_df)[0]
    classes = list(pipeline.named_steps["classifier"].classes_)
    best_idx = int(np.argmax(proba))
    predicted_class = str(classes[best_idx])
    confidence = round(float(proba[best_idx]), 4)
    class_probabilities = {str(cls_name): round(float(p), 4) for cls_name, p in zip(classes, proba)}

    drivers: list[dict[str, str]] = []
    if exact_match == 1:
        drivers.append(
            {
                "factor": "Kecocokan Polimer/Biomassa",
                "impact": "Positif",
                "detail": f"Material {batch_material} sesuai spesifikasi langsung jalur produksi pengolah.",
            }
        )
    elif family_compat == 1:
        drivers.append(
            {
                "factor": "Kompatibilitas Keluarga Material",
                "impact": "Moderat",
                "detail": f"{batch_material} kompatibel sebagai campuran sekunder untuk jalur {demand_material} dengan pre-sorting.",
            }
        )
    else:
        drivers.append(
            {
                "factor": "Ketidakcocokan Material",
                "impact": "Negatif",
                "detail": f"Material {batch_material} berbeda dari spesifikasi permintaan {demand_material}.",
            }
        )

    if contam_margin >= 0:
        drivers.append(
            {
                "factor": "Margin Kontaminan",
                "impact": "Positif",
                "detail": f"Kontaminan {contamination_pct:.1f}% berada {contam_margin:.1f}% di bawah ambang batas ({demand_max_contamination_pct:.1f}%).",
            }
        )
    else:
        drivers.append(
            {
                "factor": "Kelebihan Kontaminan",
                "impact": "Negatif",
                "detail": f"Kontaminan {contamination_pct:.1f}% melampaui batas toleransi ({demand_max_contamination_pct:.1f}%) sebesar {abs(contam_margin):.1f}%.",
            }
        )

    if moist_margin >= 0:
        drivers.append(
            {
                "factor": "Margin Kadar Air",
                "impact": "Positif",
                "detail": f"Kadar air {moisture_pct:.1f}% memenuhi batas pengolah ({demand_max_moisture_pct:.1f}%).",
            }
        )
    else:
        drivers.append(
            {
                "factor": "Beban Pengeringan Kadar Air",
                "impact": "Negatif",
                "detail": f"Kadar air {moisture_pct:.1f}% melebihi batas ({demand_max_moisture_pct:.1f}%), memerlukan pengeringan awal.",
            }
        )

    if pvc_risk == 1:
        drivers.append(
            {
                "factor": "Risiko Kontaminasi Klorin / Campuran Kotor",
                "impact": "Negatif",
                "detail": "Terdeteksi risiko degradasi termal klorin/PVC atau fraksi kotor tinggi.",
            }
        )
    else:
        drivers.append(
            {
                "factor": "Kesiapan Bentuk Fisik",
                "impact": "Positif" if physical_form != "Campuran_Kotor" else "Moderat",
                "detail": f"Bentuk fisik {physical_form.replace('_', ' ')} siap masuk lini umpan.",
            }
        )

    return {
        "suitability_class": predicted_class,
        "ml_confidence": confidence,
        "class_probabilities": class_probabilities,
        "feature_drivers": drivers,
        "computed_margins": {
            "contamination_margin_pct": contam_margin,
            "moisture_margin_pct": moist_margin,
            "material_exact_match": bool(exact_match),
            "material_family_compatible": bool(family_compat),
        },
    }
