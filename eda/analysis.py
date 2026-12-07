"""M2.01 Dataset analysis, M2.02 Numerical correlation,
M2.03 Categorical association, M2.11 Business interpretation."""
import numpy as np
import pandas as pd
from scipy import stats

from . import config as C
from .logger import get_logger, log_activity


def validate_input(df: pd.DataFrame) -> None:
    """Fail fast if Member 1's dataset is missing columns we depend on."""
    if not isinstance(df, pd.DataFrame) or df.empty:
        raise ValueError("Input must be a non-empty pandas DataFrame")
    missing = [c for c in C.REQUIRED_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    if not set(df[C.TARGET].dropna().unique()) <= {0, 1}:
        raise ValueError(f"'{C.TARGET}' must be binary 0/1")


# ---------------------------------------------------------------- M2.01
@log_activity("M2.01", "Dataset analysis")
def analyse_dataset(df: pd.DataFrame) -> dict:
    """Summary of the cleaned dataset handed over by Member 1."""
    validate_input(df)
    log = get_logger()
    counts = df[C.TARGET].value_counts().to_dict()
    summary = {
        "rows": int(len(df)),
        "columns": int(df.shape[1]),
        "numeric_columns": C.NUMERIC_COLS,
        "categorical_columns": C.CATEGORICAL_COLS,
        "missing_values_total": int(df.isna().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
        "target_distribution": {"non_default": int(counts.get(0, 0)),
                                "default": int(counts.get(1, 0))},
        "default_rate": round(float(df[C.TARGET].mean()), 4),
        "numeric_summary": df[C.NUMERIC_COLS].describe().T.round(3).to_dict(orient="index"),
        "categorical_levels": {c: df[c].value_counts().to_dict() for c in C.CATEGORICAL_COLS},
    }
    invalid = {
        "age_over_100": int((df["person_age"] > 100).sum()),
        "emp_length_over_age_minus_14": int((df["person_emp_length"] > df["person_age"] - 14).sum()),
    }
    summary["invalid_values"] = invalid
    if summary["duplicate_rows"]:
        log.warning(f"Input has {summary['duplicate_rows']} duplicate rows (M1.10 not applied?)")
    if any(invalid.values()):
        log.warning(f"Input has implausible values {invalid} (M1.11 not applied?)")
    if summary["missing_values_total"]:
        log.warning(f"Input still has {summary['missing_values_total']} missing values "
                    "- check Member 1 imputation")
    log.info(f"Rows={summary['rows']}, Cols={summary['columns']}, "
             f"Default rate={summary['default_rate']:.2%}")
    return summary


# ---------------------------------------------------------------- M2.02
@log_activity("M2.02", "Numerical correlation (Pearson)")
def numerical_correlation(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Pearson correlation matrix for numeric features + target.

    Returns (corr_matrix, target_correlation) where target_correlation holds r
    and p-value of each feature against loan_status (point-biserial = Pearson
    with a binary variable).
    """
    cols = C.NUMERIC_COLS + [C.TARGET]
    corr = df[cols].corr(method="pearson").round(4)

    rows = []
    for col in C.NUMERIC_COLS:
        sub = df[[col, C.TARGET]].dropna()
        r, p = stats.pearsonr(sub[col], sub[C.TARGET])
        rows.append({"feature": col, "pearson_r": round(float(r), 4),
                     "p_value": float(p), "abs_r": round(abs(float(r)), 4)})
    target_corr = pd.DataFrame(rows).sort_values("abs_r", ascending=False).reset_index(drop=True)

    strong = [(a, b, corr.loc[a, b]) for i, a in enumerate(cols) for b in cols[i + 1:]
              if abs(corr.loc[a, b]) >= 0.5]
    for a, b, r in strong:
        get_logger().info(f"Strong correlation: {a} ~ {b} r={r:.2f}")
    return corr, target_corr


# ---------------------------------------------------------------- M2.03
def cramers_v(x: pd.Series, y: pd.Series) -> float:
    """Bias-corrected Cramér's V (0 = no association, 1 = perfect)."""
    table = pd.crosstab(x, y)
    if table.shape[0] < 2 or table.shape[1] < 2:
        return 0.0
    chi2 = stats.chi2_contingency(table, correction=False)[0]
    n = table.values.sum()
    phi2 = chi2 / n
    r, k = table.shape
    phi2c = max(0.0, phi2 - (k - 1) * (r - 1) / (n - 1))
    rc, kc = r - (r - 1) ** 2 / (n - 1), k - (k - 1) ** 2 / (n - 1)
    denom = min(kc - 1, rc - 1)
    return float(np.sqrt(phi2c / denom)) if denom > 0 else 0.0


@log_activity("M2.03", "Categorical association (Chi-square + Cramér's V)")
def categorical_association(df: pd.DataFrame, extra_cols: list | None = None
                            ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Chi-square test of independence and Cramér's V of each categorical
    feature (plus any binned features) against loan_status, and a pairwise
    Cramér's V matrix between categorical features.
    """
    cols = C.CATEGORICAL_COLS + [c for c in (extra_cols or []) if c in df.columns]
    rows = []
    for col in cols:
        table = pd.crosstab(df[col], df[C.TARGET])
        chi2, p, dof, _ = stats.chi2_contingency(table)
        rows.append({
            "feature": col, "chi2": round(float(chi2), 2), "dof": int(dof),
            "p_value": float(p), "cramers_v": round(cramers_v(df[col], df[C.TARGET]), 4),
            "significant_at_5pct": bool(p < 0.05),
        })
    report = pd.DataFrame(rows).sort_values("cramers_v", ascending=False).reset_index(drop=True)

    matrix = pd.DataFrame(index=C.CATEGORICAL_COLS, columns=C.CATEGORICAL_COLS, dtype=float)
    for a in C.CATEGORICAL_COLS:
        for b in C.CATEGORICAL_COLS:
            matrix.loc[a, b] = 1.0 if a == b else round(cramers_v(df[a], df[b]), 4)
    return report, matrix


# ---------------------------------------------------------------- M2.11
def _strength(v: float) -> str:
    """Cramér's V wording."""
    return "strong" if v >= 0.3 else "moderate" if v >= 0.15 else "weak"


def _r_strength(r: float) -> str:
    """Pearson |r| wording (Cohen: 0.1 small, 0.3 medium, 0.5 large)."""
    return "strong" if r >= 0.5 else "moderate" if r >= 0.3 else "weak"


@log_activity("M2.11", "Business interpretation")
def business_insights(df: pd.DataFrame, target_corr: pd.DataFrame,
                      assoc: pd.DataFrame, importance: pd.DataFrame,
                      binned_cols: list) -> dict:
    """Turn the statistics into plain-language findings on default drivers."""
    overall = float(df[C.TARGET].mean())
    insights = []

    # Highest-risk segment in each categorical / binned feature
    segments = []
    for col in C.CATEGORICAL_COLS + binned_cols:
        g = df.groupby(col, observed=True)[C.TARGET].agg(["mean", "size"])
        g = g[g["size"] >= max(30, 0.001 * len(df))]  # ignore tiny groups
        if g.empty:
            continue
        top = g["mean"].idxmax()
        low = g["mean"].idxmin()
        segments.append({
            "feature": col,
            "highest_risk_group": str(top), "highest_default_rate": round(float(g.loc[top, "mean"]), 4),
            "lowest_risk_group": str(low), "lowest_default_rate": round(float(g.loc[low, "mean"]), 4),
            "lift_vs_overall": round(float(g.loc[top, "mean"] / overall), 2),
        })
    segments.sort(key=lambda s: s["lift_vs_overall"], reverse=True)

    top_feats = importance.head(5)["feature"].tolist()
    insights.append(f"Overall default rate is {overall:.1%} "
                    f"({int(df[C.TARGET].sum()):,} of {len(df):,} loans).")
    insights.append("Top 5 predictors of default (Random Forest): " + ", ".join(top_feats) + ".")

    for _, r in target_corr.head(3).iterrows():
        direction = "higher" if r["pearson_r"] > 0 else "lower"
        insights.append(f"{r['feature']} has a {_r_strength(r['abs_r'])} "
                        f"{'positive' if r['pearson_r'] > 0 else 'negative'} correlation with default "
                        f"(r = {r['pearson_r']:.2f}): {direction} values go with more defaults.")
    for _, r in assoc.head(3).iterrows():
        insights.append(f"{r['feature']} shows a {_strength(r['cramers_v'])} association with "
                        f"default (Cramér's V = {r['cramers_v']:.2f}, p {'< 0.001' if r['p_value'] < 0.001 else '= %.3f' % r['p_value']}).")
    for s in segments[:4]:
        insights.append(f"{s['feature']} = {s['highest_risk_group']} defaults at "
                        f"{s['highest_default_rate']:.1%} ({s['lift_vs_overall']}x the average) vs "
                        f"{s['lowest_default_rate']:.1%} for {s['lowest_risk_group']}.")

    recommendations = [f"Use {', '.join(top_feats[:3])} as the primary credit-risk screens."]
    for s in segments[:3]:
        recommendations.append(
            f"Tighten approval or risk-based pricing for {s['feature']} = {s['highest_risk_group']} "
            f"(default rate {s['highest_default_rate']:.0%}).")
    recommendations.append("Feed the top-ranked features into the downstream credit scoring model "
                           "and re-check these drivers on every scheduled pipeline run.")
    for line in insights:
        get_logger().info(f"Insight: {line}")
    return {"overall_default_rate": round(overall, 4), "key_findings": insights,
            "risk_segments": segments, "top_features": top_feats,
            "recommendations": recommendations}
