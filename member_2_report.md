# Credit risk assessment
Member 2 contribution to Assignment I — Exploratory Data Analysis (activity 1.4)

Member 2 built the EDA and feature-engineering module (`eda/`, `run_eda.py`). It reads the
cleaned dataset from Member 1 (`output/cleaned_data.csv`, original units), and writes all
tables, charts and insights to `output/eda/` and its logs to `logs/`. All figures below come
from that run.

## 1.4.1 Dataset analysis
The cleaned dataset has 32,581 loan applications and 12 columns: 7 numerical features,
4 categorical features and the target `loan_status` (1 = default). 7,108 loans defaulted
(21.8%), so defaults are the minority class. No values are missing after imputation.

## 1.4.2 Correlation between numerical features
We calculated Pearson correlation coefficients for the numerical features and the target.
Because `loan_status` is binary, its Pearson coefficient equals the point-biserial correlation.

| Feature | r with default |
|---|---|
| Loan as share of income | 0.38 |
| Interest rate | 0.32 |
| Annual income | −0.14 |
| Loan amount | 0.11 |
| Employment length | −0.08 |
| Age | −0.02 |
| Credit history length | −0.02 |

Two pairs of features are strongly related: age and credit history length (r = 0.86), and
loan amount and loan as share of income (r = 0.57). Each pair carries overlapping information.

*Figure: `output/eda/charts/correlation_heatmap.png`*

## 1.4.3 Association between categorical features and default
Pearson correlation does not apply to categories, so we used a chi-square test of
independence and measured strength with bias-corrected Cramér's V (0 = none, 1 = perfect).
All features are significant at the 5% level.

| Feature | Cramér's V | Strength |
|---|---|---|
| Loan grade | 0.41 | strong |
| Income group | 0.27 | moderate |
| Home ownership | 0.24 | moderate |
| Prior default on file | 0.18 | moderate |
| Loan purpose | 0.13 | weak |
| Loan amount group | 0.12 | weak |
| Age group | 0.03 | negligible |

*Figure: `cramers_v_heatmap.png`. Table: `tables/categorical_association.csv`*

## 1.4.4 Binning
We grouped three numerical features into bands that a credit officer can read:

- Age: ≤25, 26–35, 36–45, 46–60, 60+
- Income: <25K, 25–50K, 50–75K, 75–100K, 100–150K, 150K+
- Loan amount: <5K, 5–10K, 10–15K, 15–20K, 20K+

The bands feed the default-rate charts and the association tests.

## 1.4.5 Encoding
- Loan grade: ordinal (A = 0 to G = 6), because grades are ranked by risk.
- Loan purpose and home ownership: one-hot, because they have no order.
- Prior default on file: binary (N = 0, Y = 1).

The encoded dataset has 32,581 rows and 20 numerical columns (`tables/encoded_dataset.csv`).

## 1.4.6 Univariate analysis
Histograms show each numerical feature and bar charts show each category. Income is
right-skewed with a median of 55,000. Most applicants are under 30. Half of them rent (50.5%)
and 41.3% have a mortgage. Education (6,453) and medical (6,071) are the most common
loan purposes.

*Figures: `uni_hist_*.png`, `uni_bar_*.png`*

## 1.4.7 Bivariate analysis
We compared the default rate in every category and band, and compared numerical features
between defaulters and non-defaulters with box plots.

- **Loan grade:** the default rate rises from 10% for grade A to 59% for D and 98% for G.
- **Income:** applicants earning under 25K default at 52%; those earning 100–150K at 9%.
- **Home ownership:** renters default at 32%, home owners at 7%.
- **Prior default:** 38% with a prior default on file against 18% without.
- **Loan as share of income:** the median is 0.24 for defaulters and 0.13 for non-defaulters.
- **Age:** the default rate is about the same (21–24%) in every age band.

*Figures: `bi_default_rate_by_*.png`, `bi_box_*_by_status.png`*

## 1.4.8 Feature importance
We trained a Random Forest classifier (200 trees, maximum depth 12, balanced class weights)
on a stratified 80/20 split. On the 6,517 held-out loans it reached 91.7% accuracy,
an F1 score of 0.80 for defaults and a ROC-AUC of 0.93. The ranking below therefore comes
from a model that predicts default well. One-hot columns were summed back to their feature.

| Rank | Feature | Importance |
|---|---|---|
| 1 | Loan as share of income | 0.247 |
| 2 | Loan grade | 0.172 |
| 3 | Annual income | 0.156 |
| 4 | Interest rate | 0.127 |
| 5 | Home ownership | 0.110 |

*Figure: `feature_importance_grouped.png`*

## 1.4.9 Business insights
Default risk depends mostly on how much the loan costs the borrower relative to income,
not on who the borrower is. Loan size relative to income, loan grade, income and interest
rate are the strongest signals. Age and credit history length add almost nothing.

Recommendations for the lender:

1. Screen first on loan-to-income ratio, loan grade and income.
2. Tighten approval or price for risk on grades D–G, incomes under 25K, and applicants with a
   prior default on file.
3. Treat renters as higher risk than mortgage holders and home owners.
4. Use the top-ranked features in the credit scoring model and recheck them on each pipeline run.

## 1.4.10 Logging and testing
Each EDA step writes its start, finish, duration and status to `logs/eda.log`, and one JSON
line per step to `logs/eda_activity.jsonl` for the cloud dashboard. The run also warns
about data-quality issues it finds: the input still has 165 duplicate rows, 5 ages above 100
and 2 employment lengths longer than the applicant's working life.

16 pytest unit tests cover input validation, correlation properties, Cramér's V bounds,
binning, encoding, the Random Forest output, chart files, the full run and failure logging.
All 16 pass (`python -m pytest tests -v`).

## Handover to Member 3 — Cloud deployment and DataOps

The EDA stage runs as one command after preprocessing. Both steps can be scheduled together every 2 minutes.

**Run order**

    python run_preprocessing.py      # Member 1: writes output/cleaned_data.csv
    python run_eda.py --no-charts    # Member 2: reads it, writes output/eda/

`--no-charts` skips the 30 PNG charts, so a run takes about 4 seconds instead of 6. Run with charts on a slower schedule or on demand.

**Calling it from Python instead**

    from eda.pipeline import run_eda
    summary = run_eda("output/cleaned_data.csv", output_dir="output/eda",
                      log_dir="logs", make_charts=False)

`run_eda` also accepts a DataFrame, so it can follow Member 1's `preprocess_data()` without saving a CSV first. It returns the run summary as a dictionary.

**Options**

| Option | Default | Purpose |
|---|---|---|
| `--input` | `output/cleaned_data.csv` | Cleaned dataset from Member 1 |
| `--output` | `output/eda` | Tables, charts, summary JSON |
| `--log-dir` | `logs` | EDA log files |
| `--no-charts` | off | Faster scheduled runs |

**Failure handling:** if any step fails, the script exits with code 1 and the failure is logged, so the scheduler can mark that run as failed.

**Logs for the cloud dashboard**

- `logs/eda.log`: readable log of every step with timestamps
- `logs/eda_activity.jsonl`: one JSON line per step, for example:

      {"task_id": "M2.09", "activity": "Feature importance (Random Forest)",
       "status": "SUCCESS", "started_at": "2026-12-06T14:12:16+00:00", "duration_s": 1.7}

Both files are appended on every run, so they build a history across scheduled runs. Ship `eda_activity.jsonl` to the cloud logging service and chart `status` and `duration_s` per step. The run summary in `output/eda/eda_summary.json` has a `run_id` and `completed_at` for each run.

**Outputs:** each run overwrites `output/eda/`. To keep every run, pass `--output output/eda/<run_id>`.

**Environment:** Python 3.10+, packages in `requirements.txt`. Charts use matplotlib's headless backend, so no display is needed on a cloud VM or container.
