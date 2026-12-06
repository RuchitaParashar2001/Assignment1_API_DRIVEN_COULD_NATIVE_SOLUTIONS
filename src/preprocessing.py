import logging

import pandas as pd


logger = logging.getLogger(__name__)


def generate_summary_statistics(data):
    logger.info("Generated summary statistics")
    return data.describe(include="all").T


def check_missing_values(data):
    missing = data.isna()
    return pd.DataFrame({
        "missing_count": missing.sum(),
        "missing_percent": missing.mean() * 100,
    })


def numerical_features(data):
    return data.drop(columns="loan_status").select_dtypes(include="number").columns


def preprocess_data(data):
    cleaned = data.copy()
    for column in numerical_features(cleaned):
        missing_count = cleaned[column].isna().sum()
        if missing_count:
            median = cleaned[column].median()
            if pd.isna(median):
                raise ValueError(f"Cannot calculate a median for {column}")
            cleaned[column] = cleaned[column].fillna(median)
            logger.info("Filled %s missing values in %s with %s", missing_count, column, median)
    return cleaned


def normalize_data(data):
    normalized = data.copy()
    columns = numerical_features(data)
    minimum = data[columns].min()
    span = data[columns].max() - minimum
    normalized[columns] = (data[columns] - minimum) / span.replace(0, 1)
    logger.info("Applied Min-Max normalization to %s numerical features", len(columns))
    return normalized
