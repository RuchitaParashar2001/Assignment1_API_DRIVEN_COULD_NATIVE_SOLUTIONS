"""Prefect orchestration for the credit-risk preprocessing and EDA pipeline."""
import logging
from pathlib import Path

from prefect import flow, get_run_logger, task

from eda.pipeline import run_eda
from src.ingestion import ingest_data
from src.preprocessing import (
    check_missing_values,
    generate_summary_statistics,
    normalize_data,
    numerical_features,
    preprocess_data,
)

ROOT = Path(__file__).resolve().parent
DEFAULT_SOURCE = ROOT / "data" / "credit_risk_dataset.csv"
DEFAULT_OUTPUT = ROOT / "output"
DEFAULT_EDA_OUTPUT = DEFAULT_OUTPUT / "eda"
DEFAULT_LOGS = ROOT / "logs"


@task(name="Preprocess credit-risk data")
def preprocess_dataset(
    source_csv: str = str(DEFAULT_SOURCE),
    output_dir: str = str(DEFAULT_OUTPUT),
) -> str:
    logger = get_run_logger()
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    data = ingest_data(source_csv)
    logger.info("Loaded dataset: %s rows, %s columns", *data.shape)
    logger.info("Data types:\n%s", data.dtypes.to_string())

    summary = generate_summary_statistics(data)
    before = check_missing_values(data)
    logger.info("Summary statistics:\n%s", summary.to_string())
    logger.info("Missing values before imputation:\n%s", before.to_string())

    cleaned = preprocess_data(data)
    after = check_missing_values(cleaned)
    normalized = normalize_data(cleaned)
    numeric = numerical_features(cleaned)
    logger.info("Missing values after imputation:\n%s", after.to_string())
    logger.info(
        "Normalized numeric ranges:\n%s",
        normalized[numeric].agg(["min", "max"]).T.round(6).to_string(),
    )

    summary.to_csv(output / "summary_statistics.csv")
    before.to_csv(output / "missing_values_before.csv")
    after.to_csv(output / "missing_values_after.csv")
    cleaned_path = output / "cleaned_data.csv"
    cleaned.to_csv(cleaned_path, index=False)
    normalized.to_csv(output / "normalized_data.csv", index=False)
    logger.info("Saved preprocessing outputs to %s", output)
    return str(cleaned_path)


def _forward_eda_activity(
    logger: logging.Logger | logging.LoggerAdapter[logging.Logger],
    activity_path: Path,
    offset: int,
) -> None:
    if not activity_path.exists():
        return
    with activity_path.open("rb") as activity_file:
        activity_file.seek(offset)
        for line in activity_file:
            logger.info("EDA activity: %s", line.decode("utf-8").rstrip())


@task(name="Run exploratory data analysis")
def analyze_dataset(
    cleaned_csv: str,
    output_dir: str = str(DEFAULT_EDA_OUTPUT),
    log_dir: str = str(DEFAULT_LOGS),
) -> dict:
    logger = get_run_logger()
    activity_path = Path(log_dir) / "eda_activity.jsonl"
    activity_offset = activity_path.stat().st_size if activity_path.exists() else 0

    try:
        summary = run_eda(
            cleaned_csv,
            output_dir=output_dir,
            make_charts=True,
            log_dir=log_dir,
        )
    except Exception:
        _forward_eda_activity(logger, activity_path, activity_offset)
        raise

    _forward_eda_activity(logger, activity_path, activity_offset)
    logger.info(
        "EDA completed: run_id=%s, rows=%s, default_rate=%s",
        summary["run_id"],
        summary["dataset"]["rows"],
        summary["dataset"]["default_rate"],
    )
    return {
        "run_id": summary["run_id"],
        "status": summary["status"],
        "rows": summary["dataset"]["rows"],
    }


@flow(name="Credit-risk data pipeline", log_prints=True)
def credit_risk_pipeline(
    source_csv: str = str(DEFAULT_SOURCE),
    output_dir: str = str(DEFAULT_OUTPUT),
    eda_output_dir: str = str(DEFAULT_EDA_OUTPUT),
    log_dir: str = str(DEFAULT_LOGS),
) -> dict:
    cleaned_csv = preprocess_dataset(source_csv, output_dir)
    return analyze_dataset(cleaned_csv, eda_output_dir, log_dir)


if __name__ == "__main__":
    credit_risk_pipeline.serve(
        name="credit-risk-every-two-minutes",
        cron="*/2 * * * *",
        limit=1,
    )
