import logging
from pathlib import Path

from src.ingestion import display_dataset_details, ingest_data
from src.preprocessing import (
    check_missing_values,
    generate_summary_statistics,
    normalize_data,
    numerical_features,
    preprocess_data,
)


ROOT = Path(__file__).resolve().parent


def main():
    output = ROOT / "output"
    logs = ROOT / "logs"
    output.mkdir(exist_ok=True)
    logs.mkdir(exist_ok=True)
    logging.basicConfig(
        filename=logs / "preprocessing.log",
        filemode="w",
        level=logging.INFO,
        format="%(levelname)s %(message)s",
    )

    data = ingest_data(ROOT / "data" / "credit_risk_dataset.csv")
    display_dataset_details(data)
    summary = generate_summary_statistics(data)
    print("\nSummary statistics")
    print(summary.to_string())

    before = check_missing_values(data)
    logging.info("Found %s missing values before imputation", before["missing_count"].sum())
    cleaned = preprocess_data(data)
    after = check_missing_values(cleaned)
    logging.info("Found %s missing values after imputation", after["missing_count"].sum())
    print("\nMissing values before and after imputation")
    counts = before["missing_count"].rename("before").to_frame()
    counts["after"] = after["missing_count"]
    print(counts.to_string())

    normalized = normalize_data(cleaned)
    print("\nRanges after normalization")
    print(normalized[numerical_features(cleaned)].agg(["min", "max"]).T.round(6).to_string())

    summary.to_csv(output / "summary_statistics.csv")
    before.to_csv(output / "missing_values_before.csv")
    after.to_csv(output / "missing_values_after.csv")
    cleaned.to_csv(output / "cleaned_data.csv", index=False)
    normalized.to_csv(output / "normalized_data.csv", index=False)
    logging.info("Saved datasets and reports")


if __name__ == "__main__":
    main()
