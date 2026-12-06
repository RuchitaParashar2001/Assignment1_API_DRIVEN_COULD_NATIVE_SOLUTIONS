import logging

import pandas as pd


logger = logging.getLogger(__name__)


def ingest_data(file_path):
    data = pd.read_csv(file_path)
    logger.info("Loaded %s rows and %s columns", *data.shape)
    return data


def display_dataset_details(data):
    print(f"Dataset size: {len(data):,} rows, {len(data.columns)} columns")
    print("\nData types")
    print(data.dtypes.to_string())
