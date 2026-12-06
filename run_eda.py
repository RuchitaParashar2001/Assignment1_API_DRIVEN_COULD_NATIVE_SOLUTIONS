"""Member 2 - Exploratory Data Analysis and feature engineering (tasks M2.01-M2.15).

Run AFTER run_preprocessing.py (it reads Member 1's output/cleaned_data.csv):

    python run_preprocessing.py
    python run_eda.py

Outputs go to output/eda/ and logs to logs/eda.log + logs/eda_activity.jsonl.
"""
import argparse
import sys
from pathlib import Path

from eda.pipeline import run_eda

ROOT = Path(__file__).resolve().parent

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Credit risk EDA + feature engineering")
    ap.add_argument("--input", default=str(ROOT / "output" / "cleaned_data.csv"),
                    help="Member 1's cleaned CSV (original units, not normalized)")
    ap.add_argument("--output", default=str(ROOT / "output" / "eda"),
                    help="Folder for charts, tables, summary")
    ap.add_argument("--log-dir", default=str(ROOT / "logs"), help="Folder for EDA logs")
    ap.add_argument("--no-charts", action="store_true", help="Skip PNG charts (faster scheduled runs)")
    ap.add_argument("--data-note", default=None, help="Optional footnote stamped on every chart")
    a = ap.parse_args()
    try:
        s = run_eda(a.input, a.output, make_charts=not a.no_charts,
                    data_note=a.data_note, log_dir=a.log_dir)
    except Exception as exc:  # non-zero exit lets the scheduler mark the run as failed
        print(f"EDA failed: {exc}", file=sys.stderr)
        sys.exit(1)
    m = s["random_forest_metrics"]
    print(f"EDA OK - {s['dataset']['rows']:,} rows, default rate {s['dataset']['default_rate']:.1%}, "
          f"RF ROC-AUC {m['roc_auc']}")
    print("Top features:", ", ".join(s["business_insights"]["top_features"]))
    print(f"Outputs: {a.output}   Logs: {a.log_dir}")
