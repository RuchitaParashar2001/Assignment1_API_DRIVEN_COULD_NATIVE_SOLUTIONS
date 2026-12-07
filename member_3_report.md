# Credit risk assessment
Member 3 contribution to Assignment I — DataOps with Prefect (activity 1.5)

Member 3 automated Member 1's preprocessing and Member 2's EDA as a scheduled Prefect
pipeline. The flow is defined in `prefect_flow.py` and is configured to run every two
minutes. Prefect Cloud records the flow and task runs, durations, states and logs.

## 1.5.1 Data pipeline

The flow runs two tasks in sequence:

1. **Preprocess credit-risk data:** loads `data/credit_risk_dataset.csv`, reports data
   types and summary statistics, checks missing values, imputes missing numeric values
   with the existing preprocessing functions, normalizes numeric features, and writes
   the results to `output/`.
2. **Run exploratory data analysis:** reads `output/cleaned_data.csv` and calls
   `eda.pipeline.run_eda` with chart generation enabled. It produces the EDA tables,
   business insights, summary JSON and charts under `output/eda/`.

The cleaned dataset stays in its original units for EDA; the normalized dataset is
saved separately. Each run replaces the output files from the previous run.

## 1.5.2 Scheduling and deployment

The flow uses Prefect's `serve` deployment with the cron expression `*/2 * * * *`,
which schedules it every two minutes. Its deployment name is
`credit-risk-every-two-minutes`. A concurrency limit of one prevents overlapping runs
from writing to the same output files.

The deployment is registered in the Prefect Cloud workspace. The process running
`python prefect_flow.py` must remain active and have access to the project and source
dataset for scheduled runs to execute.

**Cloud deployment:** [credit-risk-every-two-minutes](https://app.prefect.cloud/account/8838c462-79b8-4c61-b389-1a88c59bb242/workspace/f2cb09b1-869b-4746-8d48-d384c6dabff1/deployments/deployment/137a6d11-45b8-4738-b7c2-c6ce5ebdaba8)

## 1.5.3 Logging and failure handling

- Prefect run logs include the preprocessing details, task statuses and EDA activity
  records, including activity names, success or failure status and duration.
- Local EDA logs are also kept in `logs/eda.log` and `logs/eda_activity.jsonl`.
- If preprocessing or EDA raises an error, the exception is propagated so Prefect marks
  the task and flow run as failed. EDA activity records written before a failure are
  forwarded to the Prefect run logs.

The generated datasets and charts are written to the project directory on the machine
serving the flow; Prefect Cloud stores the run metadata and logs, not these local files.

## 1.5.4 Setup and execution

Install the project dependencies:

```powershell
python -m pip install -r requirements.txt
```

Log in to Prefect Cloud using an API key and workspace handle:

```powershell
python -m prefect cloud login --key "<YOUR_PREFECT_CLOUD_API_KEY>" --workspace "<ACCOUNT_HANDLE>/<WORKSPACE_HANDLE>"
```

Replace the placeholders in the terminal with your own values. Do not put a real API
key in this report, source code, screenshots or a committed file.

Start the deployment process:

```powershell
python prefect_flow.py
```

## 1.5.5 Verification and evidence

The project test suite passed: 17 tests. A local end-to-end smoke test using a
500-row synthetic sample completed both Prefect tasks and generated the EDA outputs,
including charts. This test verifies the orchestration; it is not a new experiment on
the original dataset.

Before submission, add screenshots from the Prefect Cloud workspace:

- **Deployment and schedule:** insert a screenshot showing the deployment name and
  its two-minute schedule.
- **Successful flow run:** insert a screenshot showing the successful flow and task
  states.
- **Run logs:** insert a screenshot showing preprocessing details and forwarded EDA
  activity records.
