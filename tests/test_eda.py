"""M2.13 Unit tests for the EDA & feature-engineering functions.

Run:  python -m pytest tests -v
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from sample_data import make_sample  # noqa: E402  (small synthetic data, fast tests)

from eda import (analyse_dataset, bin_features, categorical_association,  # noqa: E402
                 cramers_v, encode_features, feature_importance, numerical_correlation,
                 plot_correlation_heatmap, plot_feature_importance, run_eda, setup_logger,
                 validate_input)
from eda import config as C  # noqa: E402


@pytest.fixture(scope="module")
def df():
    return make_sample(n_rows=1500, seed=7)


@pytest.fixture(autouse=True)
def _logs(tmp_path):
    setup_logger(str(tmp_path / "logs"))


# ---------------- input validation / M2.01
def test_validate_rejects_missing_columns(df):
    with pytest.raises(ValueError, match="Missing required columns"):
        validate_input(df.drop(columns=["loan_grade"]))


def test_validate_rejects_non_binary_target(df):
    bad = df.copy()
    bad.loc[0, C.TARGET] = 2
    with pytest.raises(ValueError, match="binary"):
        validate_input(bad)


def test_validate_rejects_empty():
    with pytest.raises(ValueError):
        validate_input(pd.DataFrame())


def test_analyse_dataset(df):
    s = analyse_dataset(df)
    assert s["rows"] == len(df)
    assert s["target_distribution"]["default"] + s["target_distribution"]["non_default"] == len(df)
    assert 0 < s["default_rate"] < 1
    json.dumps(s, default=str)  # must be API-serialisable


# ---------------- M2.02
def test_numerical_correlation(df):
    corr, target_corr = numerical_correlation(df)
    assert corr.shape == (len(C.NUMERIC_COLS) + 1,) * 2
    assert np.allclose(np.diag(corr.values), 1.0)
    assert np.allclose(corr.values, corr.values.T)
    assert corr.abs().max().max() <= 1.0
    assert set(target_corr["feature"]) == set(C.NUMERIC_COLS)
    assert target_corr["abs_r"].is_monotonic_decreasing


# ---------------- M2.03
def test_cramers_v_bounds():
    x = pd.Series(list("aabbccaabbcc"))
    assert cramers_v(x, x) == pytest.approx(1.0, abs=0.15)
    assert cramers_v(x, pd.Series([1] * 12)) == 0.0  # constant column -> no association


def test_categorical_association(df):
    report, matrix = categorical_association(df)
    assert set(report["feature"]) == set(C.CATEGORICAL_COLS)
    assert report["cramers_v"].between(0, 1).all()
    assert report["p_value"].between(0, 1).all()
    assert (np.diag(matrix.values) == 1).all()


# ---------------- M2.05
def test_binning_original_scale(df):
    out = bin_features(df)
    for col, spec in C.BINS.items():
        g = out[f"{col}_group"]
        assert g.notna().all(), f"{col}_group has unbinned rows"
        assert set(g.astype(str)) <= set(spec["labels"])
    assert len(out) == len(df)
    assert "person_age_group" not in df.columns  # input not mutated


def test_binning_falls_back_on_normalized_input(df):
    norm = df.copy()
    for col in C.BINS:
        norm[col] = (norm[col] - norm[col].min()) / (norm[col].max() - norm[col].min())
    out = bin_features(norm)
    assert out["person_income_group"].nunique() <= C.QUANTILE_BINS


# ---------------- M2.06
def test_encoding(df):
    enc = encode_features(bin_features(df))
    assert not any(enc.dtypes == object), "categorical text left after encoding"
    assert enc["loan_grade"].between(0, 6).all()
    assert set(enc["cb_person_default_on_file"].unique()) <= {0, 1}
    assert any(c.startswith("loan_intent_") for c in enc.columns)
    assert any(c.startswith("person_home_ownership_") for c in enc.columns)
    assert not any(c.endswith("_group") for c in enc.columns)
    # one-hot rows sum to 1
    oh = enc[[c for c in enc.columns if c.startswith("loan_intent_")]]
    assert (oh.sum(axis=1) == 1).all()


def test_encoding_rejects_unknown_grade(df):
    bad = df.copy()
    bad.loc[0, "loan_grade"] = "Z"
    with pytest.raises(ValueError, match="Unexpected values"):
        encode_features(bad)


# ---------------- M2.09
def test_feature_importance(df):
    imp, grouped, metrics = feature_importance(encode_features(df))
    assert imp["importance"].sum() == pytest.approx(1.0, abs=1e-3)
    assert grouped["importance"].sum() == pytest.approx(1.0, abs=1e-3)
    assert set(grouped["feature"]) == set(C.NUMERIC_COLS + C.CATEGORICAL_COLS)
    assert imp["importance"].is_monotonic_decreasing
    assert 0.5 < metrics["roc_auc"] <= 1.0


# ---------------- M2.04 / M2.10 charts
def test_charts_are_written(df, tmp_path):
    corr, _ = numerical_correlation(df)
    imp, _, _ = feature_importance(encode_features(df))
    paths = plot_correlation_heatmap(corr, str(tmp_path)) + plot_feature_importance(imp, str(tmp_path))
    for p in paths:
        assert os.path.getsize(p) > 5_000


# ---------------- end-to-end + M2.12 logging
def test_run_eda_end_to_end(df, tmp_path):
    out = tmp_path / "out"
    s = run_eda(df, str(out))
    assert s["status"] == "SUCCESS"
    for f in ("eda_summary.json", "business_insights.md", "tables/encoded_dataset.csv",
              "tables/correlation_matrix.csv", "tables/feature_importance.csv",
              "charts/correlation_heatmap.png", "logs/eda.log", "logs/eda_activity.jsonl"):
        assert (out / f).exists(), f
    acts = [json.loads(l) for l in (out / "logs/eda_activity.jsonl").read_text().splitlines()]
    logged = {a["task_id"] for a in acts if a["status"] == "SUCCESS"}
    assert {"M2.01", "M2.02", "M2.03", "M2.04", "M2.05", "M2.06", "M2.07",
            "M2.08", "M2.09", "M2.10", "M2.11"} <= logged
    assert len(s["business_insights"]["key_findings"]) >= 5


def test_failure_is_logged(tmp_path):
    out = tmp_path / "bad"
    with pytest.raises(ValueError):
        run_eda(pd.DataFrame({"x": [1, 2]}), str(out))
    acts = [json.loads(l) for l in (out / "logs/eda_activity.jsonl").read_text().splitlines()]
    assert acts[-1]["status"] == "FAILED"


def test_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        run_eda(str(tmp_path / "nope.csv"), str(tmp_path / "o"))
