import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_DIR = Path(os.environ.get("ALS_ARTIFACT_DIR", PROJECT_ROOT / "artifacts"))
MODEL_DIR = ARTIFACT_DIR / "models"
FIGURE_DIR = ARTIFACT_DIR / "figures"
for _p in (ARTIFACT_DIR, MODEL_DIR, FIGURE_DIR):
    _p.mkdir(parents=True, exist_ok=True)


def find_data_dir():
    candidates = [
        os.environ.get("PROACT_DIR"),
        PROJECT_ROOT / "data" / "PROACT",
        PROJECT_ROOT.parent / "2026_07_28_PROACT_ALL_FORMS",
        PROJECT_ROOT.parent.parent / "2026_07_28_PROACT_ALL_FORMS",
        Path("/home/zhipeng/Desktop/bitsxlamarato2026/2026_07_28_PROACT_ALL_FORMS"),
    ]
    for c in candidates:
        if c and Path(c).is_dir() and (Path(c) / "F_PROACT_ALSFRS.csv").exists():
            return Path(c)
    raise FileNotFoundError("Could not find the PRO-ACT CSV directory. Set PROACT_DIR.")


DATA_DIR = find_data_dir()

DAY = 1.0
MONTH = 30.4375
HORIZON_MONTHS = 24
PRIMARY_HORIZON_DAYS = 180
RANDOM_STATE = 20261212

PEG_Q3_MAX = 1.0
NIV_R3_MAX = 3.0
EPS = 1e-9

CLASS_NAMES = {
    0: ["none", "peg", "niv", "both", "death"],
    1: ["none", "niv", "death"],
    2: ["none", "peg", "death"],
    3: ["none", "death"],
}

STATE_NAMES = {0: "no PEG / no NIV", 1: "PEG only", 2: "NIV only", 3: "PEG + NIV"}

STATIC_FEATURES = [
    "age_at_visit",
    "age_missing",
    "sex_male",
    "race_caucasian",
    "race_missing",
    "onset_bulbar",
    "onset_limb",
    "onset_other",
    "onset_missing",
    "months_since_onset",
    "months_since_diagnosis",
    "onset_to_diagnosis_months",
    "onset_missing_duration",
    "el_escorial_ord",
    "el_escorial_missing",
    "riluzole_use",
    "fhx_als",
]

ALSFRS_FEATURES = [
    "Q1_Speech",
    "Q2_Salivation",
    "Q3_Swallowing",
    "Q4_Handwriting",
    "Q6_Dressing_and_Hygiene",
    "Q7_Turning_in_Bed",
    "Q8_Walking",
    "Q9_Climbing_Stairs",
    "Q10_Respiratory",
    "R1_Dyspnea",
    "R2_Orthopnea",
    "R3_Respiratory_Insufficiency",
    "alsfrs_r_total",
    "alsfrs_total10",
    "bulbar",
    "fine_motor",
    "gross_motor",
    "respiratory_r",
    "bulbar_delta_baseline",
    "respiratory_delta_baseline",
    "total_delta_baseline",
    "bulbar_slope_90",
    "bulbar_slope_180",
    "respiratory_slope_90",
    "respiratory_slope_180",
    "total_slope_90",
    "total_slope_180",
    "bulbar_min",
    "respiratory_min",
    "total_min",
    "n_prior_visits",
    "days_since_first_visit",
    "days_since_previous_visit",
]

VENT_FEATURES = [
    "vent_pct_last",
    "vent_pct_min",
    "vent_pct_baseline",
    "vent_pct_change",
    "vent_pct_slope_90",
    "vent_pct_slope_180",
    "vent_days_since",
    "has_fvc",
    "has_svc",
]

NUTRITION_FEATURES = [
    "weight_kg_last",
    "bmi_last",
    "weight_change_pct_baseline",
    "weight_slope_90",
    "weight_slope_180",
    "weight_min",
    "weight_days_since",
    "resp_rate_last",
    "pulse_last",
    "grip_kg_last",
    "grip_kg_slope_180",
    "grip_kg_min",
    "grip_days_since",
]

NFL_FEATURES = [
    "nfl_log10_last",
    "nfl_log10_slope_180",
    "nfl_days_since",
    "nfl_available",
]

LAB_FEATURES = []
for _lab in ["albumin", "creatinine", "ck", "hemoglobin", "chloride", "bicarbonate", "sodium", "glucose"]:
    LAB_FEATURES += [f"lab_{_lab}_last", f"lab_{_lab}_slope_180", f"lab_{_lab}_missing"]

STATE_FEATURES = [
    "months_since_peg",
    "months_since_niv",
    "had_peg",
    "had_niv",
]

TIME_FEATURES = ["horizon_month"]

MODEL_FEATURES = (
    STATIC_FEATURES
    + ALSFRS_FEATURES
    + VENT_FEATURES
    + NUTRITION_FEATURES
    + NFL_FEATURES
    + LAB_FEATURES
    + STATE_FEATURES
    + TIME_FEATURES
)

CATEGORICAL_FEATURES = []

LAB_TESTS = {
    "Albumin": "albumin",
    "Creatinine": "creatinine",
    "Creatine Kinase": "ck",
    "Hemoglobin": "hemoglobin",
    "Chloride": "chloride",
    "Bicarbonate": "bicarbonate",
    "Sodium": "sodium",
    "Glucose": "glucose",
}

LIGHTGBM_PARAMS = {
    "objective": "multiclass",
    "boosting_type": "gbdt",
    "learning_rate": 0.05,
    "num_leaves": 31,
    "min_child_samples": 60,
    "feature_fraction": 0.8,
    "bagging_fraction": 0.8,
    "bagging_freq": 1,
    "lambda_l2": 1.0,
    "max_depth": -1,
    "n_jobs": 8,
    "verbosity": -1,
    "seed": RANDOM_STATE,
}
