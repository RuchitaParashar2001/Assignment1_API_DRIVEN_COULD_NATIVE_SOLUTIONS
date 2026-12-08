# Credit risk assessment

Member 1 covers the business problem, data ingestion and preprocessing.

Install the dependencies with `python -m pip install -r requirements.txt`, then run `python run_preprocessing.py`. The original Kaggle CSV is included in `data/`.

The script displays data types, summary statistics, missing-value counts and normalized ranges. It saves reports and two datasets in `output/`. Use `cleaned_data.csv` for analysis in the original units. Use `normalized_data.csv` for the Min-Max scaled numerical features. The execution log is in `logs/preprocessing.log`.

The reusable functions are `ingest_data`, `preprocess_data` and `normalize_data`.

Each successful run replaces the CSVs in `output/` and the log in `logs/` in this checkout.

## Member 2 — Exploratory data analysis

Member 2 covers EDA and feature engineering (activity 1.4). Run it after preprocessing:

```bash
python -m pip install -r requirements.txt
python run_preprocessing.py      # Member 1: creates output/cleaned_data.csv
python run_eda.py                # Member 2: reads it, writes output/eda/
python -m pytest tests -v        # 16 unit tests for the EDA functions
```

`run_eda.py` reads `output/cleaned_data.csv` (original units) and saves:

- `output/eda/tables/`: correlation matrix, chi-square and Cramér's V results, binned and encoded datasets, Random Forest feature importance
- `output/eda/charts/`: 30 charts (heatmaps, histograms, bar charts, default-rate and box plots, feature importance)
- `output/eda/business_insights.md`: findings and recommendations
- `output/eda/eda_summary.json`: everything above as JSON, for the APIs (Member 4)
- `logs/eda.log` and `logs/eda_activity.jsonl`: one entry per EDA step with status and duration, for the cloud dashboard (Member 3)

Use `python run_eda.py --no-charts` for faster scheduled runs. The script exits with code 1 if a step fails.

The reusable entry point is `eda.pipeline.run_eda(source, output_dir, log_dir)`. It accepts a CSV path or a DataFrame and returns the summary dict. Column names and settings are in `eda/config.py`. The write-up is in `member_2_report.md`.

## Member 3 — Prefect DataOps (activity 1.5)

`prefect_flow.py` orchestrates preprocessing followed by the full EDA, including chart
generation. It writes preprocessing reports and datasets to `output/`, and forwards each
EDA activity record to the Prefect run logs. The original EDA log files are also kept
under `logs/`.

Install dependencies and authenticate to your Prefect Cloud workspace:

```bash
python -m pip install -r requirements.txt
prefect cloud login
```

Start and leave the deployment process running:

```bash
python prefect_flow.py
```

The flow registers the `credit-risk-every-two-minutes` deployment with a two-minute
cron schedule. View deployments, scheduled runs, task status, durations, and logs in the
Prefect Cloud dashboard. The computer or worker running this command must stay online and
have access to this project and its dataset. Runs are limited to one at a time to avoid
concurrent writes to the same output files. Run `python -m pytest tests -v` to test the
preprocessing and EDA tasks.

## Member 4 — Built-in Prefect APIs (activities 3.1–3.3)

These commands log in to the Prefect Cloud workspace and display the deployment's
live details. Install the project dependencies before running them.

```bash
prefect cloud login
python show_application_details.py
```

The script shows the flow name, deployment name and status, schedule, and latest
started run. Use `--deployment-id <uuid>` to inspect another deployment in the
configured workspace. See [member_4_report.md](member_4_report.md) for the API requests,
response examples, HTTP status checks, and screenshots.
