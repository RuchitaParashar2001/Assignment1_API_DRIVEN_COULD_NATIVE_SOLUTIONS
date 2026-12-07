import json
import logging

import pytest

from eda.logger import LOGGER_NAME
from prefect_flow import analyze_dataset, preprocess_dataset
from sample_data import make_sample


@pytest.fixture(autouse=True)
def close_eda_log_handlers():
    yield
    logger = logging.getLogger(LOGGER_NAME)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()


def test_prefect_tasks_preprocess_and_run_eda(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "prefect_flow.get_run_logger",
        lambda: logging.getLogger("test.prefect_flow"),
    )
    source = tmp_path / "source.csv"
    make_sample(n_rows=500, seed=21).to_csv(source, index=False)
    output = tmp_path / "output"

    cleaned_csv = preprocess_dataset.fn(str(source), str(output))

    assert (output / "summary_statistics.csv").exists()
    assert (output / "normalized_data.csv").exists()

    eda_output = tmp_path / "eda"
    logs = tmp_path / "logs"
    result = analyze_dataset.fn(cleaned_csv, str(eda_output), str(logs))

    assert result["status"] == "SUCCESS"
    assert result["rows"] == 500
    assert (eda_output / "eda_summary.json").exists()
    assert (eda_output / "charts" / "correlation_heatmap.png").exists()
    activity = (logs / "eda_activity.jsonl").read_text(encoding="utf-8").splitlines()
    assert activity
    assert all(isinstance(json.loads(line), dict) for line in activity)
