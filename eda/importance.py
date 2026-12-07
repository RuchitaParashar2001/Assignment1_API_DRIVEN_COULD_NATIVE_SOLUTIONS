"""M2.09 Feature importance with a Random Forest classifier."""
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split

from . import config as C
from .logger import get_logger, log_activity


def _parent(col: str) -> str:
    for p in C.ONE_HOT_COLS:
        if col.startswith(p + "_"):
            return p
    return col


@log_activity("M2.09", "Feature importance (Random Forest)")
def feature_importance(encoded: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Train a Random Forest on the encoded data.

    Returns
      importance  - one row per encoded column, sorted, importances sum to 1
      grouped     - one-hot columns summed back to their original feature
      metrics     - hold-out accuracy / F1 / ROC-AUC (shows the ranking is credible)
    """
    X = encoded.drop(columns=[C.TARGET])
    y = encoded[C.TARGET].astype(int)
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=C.TEST_SIZE, random_state=C.RANDOM_STATE, stratify=y)

    model = RandomForestClassifier(**C.RF_PARAMS).fit(X_tr, y_tr)
    pred = model.predict(X_te)
    proba = model.predict_proba(X_te)[:, 1]
    metrics = {
        "model": "RandomForestClassifier",
        "params": {k: v for k, v in C.RF_PARAMS.items() if k != "n_jobs"},
        "train_rows": int(len(X_tr)), "test_rows": int(len(X_te)),
        "accuracy": round(float(accuracy_score(y_te, pred)), 4),
        "f1_default": round(float(f1_score(y_te, pred)), 4),
        "roc_auc": round(float(roc_auc_score(y_te, proba)), 4),
    }

    importance = (pd.DataFrame({"feature": X.columns, "importance": model.feature_importances_})
                  .sort_values("importance", ascending=False).reset_index(drop=True))
    importance["rank"] = importance.index + 1
    importance["importance"] = importance["importance"].round(5)

    grouped = (importance.assign(feature=importance["feature"].map(_parent))
               .groupby("feature", as_index=False)["importance"].sum()
               .sort_values("importance", ascending=False).reset_index(drop=True))
    grouped["rank"] = grouped.index + 1
    grouped["importance"] = grouped["importance"].round(5)

    get_logger().info(f"RF hold-out metrics: {metrics}")
    return importance, grouped, metrics
