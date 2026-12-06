"""Synthetic test data with the same schema as Kaggle's credit_risk_dataset.csv.

Used ONLY by the unit tests so they run fast and do not depend on the real
dataset. All numbers it produces are simulated - never use them in the report.
"""
import numpy as np
import pandas as pd

GRADES = list("ABCDEFG")
INTENTS = ["EDUCATION", "MEDICAL", "VENTURE", "PERSONAL",
           "DEBTCONSOLIDATION", "HOMEIMPROVEMENT"]


def make_sample(n_rows: int = 32581, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    age = np.clip(rng.gamma(9, 3.1, n_rows) + 4, 20, 80).round().astype(int)
    income = np.clip(rng.lognormal(10.95, 0.55, n_rows), 4000, 1_200_000).round()
    emp_len = np.clip(rng.gamma(1.6, 3.0, n_rows), 0, age - 16).round()
    home = rng.choice(["RENT", "MORTGAGE", "OWN", "OTHER"], n_rows,
                      p=[0.505, 0.412, 0.079, 0.004])
    intent = rng.choice(INTENTS, n_rows, p=[0.20, 0.19, 0.17, 0.17, 0.16, 0.11])
    grade_idx = np.clip(rng.choice(7, n_rows, p=[0.33, 0.32, 0.20, 0.11, 0.03, 0.007, 0.003]), 0, 6)
    grade = np.array(GRADES)[grade_idx]
    loan_amnt = np.clip(rng.lognormal(8.9, 0.6, n_rows), 500, 35000).round(-2)
    int_rate = np.clip(7.5 + grade_idx * 2.6 + rng.normal(0, 1.2, n_rows), 5.4, 23.2).round(2)
    pct_income = np.clip(loan_amnt / income, 0, 0.83).round(2)
    prior_default = np.where(rng.random(n_rows) < 0.06 + 0.12 * (grade_idx >= 3), "Y", "N")
    cred_hist = np.clip((age - 18) * rng.uniform(0.2, 0.6, n_rows), 2, 30).round().astype(int)

    # Default probability driven by the same factors seen in the real data
    logit = (-3.6 + 6.0 * pct_income + 0.55 * grade_idx
             + 0.9 * (home == "RENT") - 0.6 * (home == "OWN")
             + 0.35 * np.isin(intent, ["MEDICAL", "DEBTCONSOLIDATION", "HOMEIMPROVEMENT"])
             - 0.35 * np.isin(intent, ["VENTURE", "EDUCATION"])
             - 0.25 * np.log(income / 55000) - 0.03 * emp_len)
    status = (rng.random(n_rows) < 1 / (1 + np.exp(-logit))).astype(int)

    return pd.DataFrame({
        "person_age": age,
        "person_income": income.astype(int),
        "person_home_ownership": home,
        "person_emp_length": emp_len,
        "loan_intent": intent,
        "loan_grade": grade,
        "loan_amnt": loan_amnt.astype(int),
        "loan_int_rate": int_rate,
        "loan_status": status,
        "loan_percent_income": pct_income,
        "cb_person_default_on_file": prior_default,
        "cb_person_cred_hist_length": cred_hist,
    })

