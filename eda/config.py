"""Central configuration for the EDA module (Member 2).

If Member 1 renames any column, change it HERE only.
"""
import math

TARGET = "loan_status"  # 1 = default, 0 = non-default

NUMERIC_COLS = [
    "person_age",
    "person_income",
    "person_emp_length",
    "loan_amnt",
    "loan_int_rate",
    "loan_percent_income",
    "cb_person_cred_hist_length",
]

CATEGORICAL_COLS = [
    "person_home_ownership",
    "loan_intent",
    "loan_grade",
    "cb_person_default_on_file",
]

REQUIRED_COLS = NUMERIC_COLS + CATEGORICAL_COLS + [TARGET]

# ---- M2.05 Binning (applied on ORIGINAL, un-normalized values) ----
BINS = {
    "person_age": {
        "edges": [0, 25, 35, 45, 60, math.inf],
        "labels": ["<=25", "26-35", "36-45", "46-60", "60+"],
    },
    "person_income": {
        "edges": [0, 25_000, 50_000, 75_000, 100_000, 150_000, math.inf],
        "labels": ["<25K", "25-50K", "50-75K", "75-100K", "100-150K", "150K+"],
    },
    "loan_amnt": {
        "edges": [0, 5_000, 10_000, 15_000, 20_000, math.inf],
        "labels": ["<5K", "5-10K", "10-15K", "15-20K", "20K+"],
    },
}
QUANTILE_BINS = 5  # fallback when values arrive already Min-Max normalized

# ---- M2.06 Encoding ----
ORDINAL_MAP = {"loan_grade": {g: i for i, g in enumerate("ABCDEFG")}}  # A = best
BINARY_MAP = {"cb_person_default_on_file": {"N": 0, "Y": 1}}
ONE_HOT_COLS = ["person_home_ownership", "loan_intent"]

# ---- M2.09 Random Forest ----
RF_PARAMS = dict(
    n_estimators=200,
    max_depth=12,
    min_samples_leaf=5,
    class_weight="balanced",  # default class is the minority (~22%)
    random_state=42,
    n_jobs=-1,
)
TEST_SIZE = 0.2
RANDOM_STATE = 42

# ---- Chart style (validated colour-blind-safe pair) ----
COLOR_PRIMARY = "#257de0"   # blue  - single series / non-default
COLOR_DEFAULT = "#f47230"   # orange - default
INK = "#191919"
INK_MUTED = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
SEQ_CMAP = ["#f4f8fe", "#9dc8f7", "#338ced", "#1757ac", "#0e3d7e"]  # light -> dark blue
HEATMAP_CMAP = ["#1757ac", "#84b9f3", "#efefef", "#f58f8f", "#c42c2d"]  # blue-grey-red
