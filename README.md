# Credit risk assessment

Member 1 covers the business problem, data ingestion and preprocessing.

Install the dependencies with `python -m pip install -r requirements.txt`, then run `python run_preprocessing.py`. The original Kaggle CSV is included in `data/`.

The script displays data types, summary statistics, missing-value counts and normalized ranges. It saves reports and two datasets in `output/`. Use `cleaned_data.csv` for analysis in the original units. Use `normalized_data.csv` for the Min-Max scaled numerical features. The execution log is in `logs/preprocessing.log`.

The reusable functions are `ingest_data`, `preprocess_data` and `normalize_data`.

Each successful run replaces the CSVs in `output/` and the log in `logs/` in this checkout.
