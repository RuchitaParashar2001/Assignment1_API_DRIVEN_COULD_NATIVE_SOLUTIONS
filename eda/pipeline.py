"""Single entry point for Member 3 (DataOps scheduler) and Member 4 (APIs).

    from eda.pipeline import run_eda
    summary = run_eda("output/cleaned_data.csv", output_dir="output/eda", log_dir="logs")

`run_eda` accepts a CSV path OR a DataFrame (e.g. Member 1's preprocess() result),
writes all artefacts to output_dir and returns a JSON-serialisable summary dict.
"""
import json
import os
from datetime import datetime, timezone

import pandas as pd

from . import config as C
from .analysis import (analyse_dataset, business_insights, categorical_association,
                       numerical_correlation)
from .features import bin_features, encode_features
from .importance import feature_importance
from .logger import get_logger, setup_logger
from .visuals import (plot_bivariate, plot_correlation_heatmap, plot_feature_importance,
                      plot_univariate)


def load_data(source) -> pd.DataFrame:
    if isinstance(source, pd.DataFrame):
        return source.copy()
    if isinstance(source, str) and os.path.exists(source):
        return pd.read_csv(source)
    raise FileNotFoundError(f"Cleaned dataset not found: {source}")


def run_eda(source, output_dir: str = "output/eda", make_charts: bool = True,
            data_note: str | None = None, log_dir: str | None = None) -> dict:
    """Run every EDA step (M2.01-M2.11) and return a JSON-serialisable summary.

    source     : path to Member 1's cleaned CSV, or a DataFrame
    output_dir : where tables/, charts/, eda_summary.json, business_insights.md go
    log_dir    : where eda.log and eda_activity.jsonl go (default: <output_dir>/logs)
    data_note  : optional footnote stamped on every chart (e.g. "SAMPLE DATA")
    """
    from . import visuals
    visuals.FOOTNOTE = data_note
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    tables = os.path.join(output_dir, "tables")
    charts = os.path.join(output_dir, "charts")
    os.makedirs(tables, exist_ok=True)
    log = setup_logger(log_dir or os.path.join(output_dir, "logs"))
    log.info(f"===== EDA run {run_id} started =====")

    df = load_data(source)

    # M2.01
    overview = analyse_dataset(df)

    # M2.02 + M2.04
    corr, target_corr = numerical_correlation(df)
    corr.to_csv(os.path.join(tables, "correlation_matrix.csv"))
    target_corr.to_csv(os.path.join(tables, "correlation_with_default.csv"), index=False)

    # M2.05
    binned = bin_features(df)
    binned_cols = [f"{c}_group" for c in C.BINS]
    binned.to_csv(os.path.join(tables, "binned_dataset.csv"), index=False)

    # M2.03 (categorical + binned features vs default)
    assoc, cat_matrix = categorical_association(binned, extra_cols=binned_cols)
    assoc.to_csv(os.path.join(tables, "categorical_association.csv"), index=False)
    cat_matrix.to_csv(os.path.join(tables, "cramers_v_matrix.csv"))

    # M2.06
    encoded = encode_features(binned)
    encoded.to_csv(os.path.join(tables, "encoded_dataset.csv"), index=False)

    # M2.09
    importance, grouped, rf_metrics = feature_importance(encoded)
    importance.to_csv(os.path.join(tables, "feature_importance.csv"), index=False)
    grouped.to_csv(os.path.join(tables, "feature_importance_grouped.csv"), index=False)

    # M2.04, M2.07, M2.08, M2.10
    chart_paths = []
    if make_charts:
        chart_paths += plot_correlation_heatmap(corr, charts)
        chart_paths += plot_correlation_heatmap(
            cat_matrix.astype(float), charts, name="cramers_v_heatmap.png",
            title="Cramér's V - association between categorical features",
            sequential=True)
        chart_paths += plot_univariate(df, charts)
        chart_paths += plot_bivariate(binned, charts, binned_cols)
        chart_paths += plot_feature_importance(importance, charts)
        chart_paths += plot_feature_importance(
            grouped, charts, name="feature_importance_grouped.png",
            title="Random Forest importance - one-hot columns combined")

    # M2.11
    insights = business_insights(binned, target_corr, assoc, grouped, binned_cols)
    with open(os.path.join(output_dir, "business_insights.md"), "w", encoding="utf-8") as f:
        f.write("# Business insights - loan default drivers\n\n")
        f.writelines(f"- {line}\n" for line in insights["key_findings"])
        f.write("\n## Recommendations\n\n")
        f.writelines(f"- {line}\n" for line in insights["recommendations"])

    summary = {
        "run_id": run_id,
        "status": "SUCCESS",
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "dataset": {k: overview[k] for k in ("rows", "columns", "default_rate",
                                             "target_distribution", "missing_values_total",
                                             "duplicate_rows", "invalid_values")},
        "top_correlations_with_default": target_corr.head(5).to_dict(orient="records"),
        "categorical_association": assoc.to_dict(orient="records"),
        "feature_importance_top10": importance.head(10).to_dict(orient="records"),
        "feature_importance_grouped": grouped.to_dict(orient="records"),
        "random_forest_metrics": rf_metrics,
        "business_insights": insights,
        "artifacts": {"tables": sorted(os.listdir(tables)),
                      "charts": [os.path.basename(p) for p in chart_paths]},
    }
    with open(os.path.join(output_dir, "eda_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, default=str)
    log.info(f"===== EDA run {run_id} finished: {len(chart_paths)} charts, "
             f"{len(summary['artifacts']['tables'])} tables =====")
    return summary
