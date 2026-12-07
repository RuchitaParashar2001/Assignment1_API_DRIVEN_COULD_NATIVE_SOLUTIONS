# Business insights - loan default drivers

- Overall default rate is 21.8% (7,108 of 32,581 loans).
- Top 5 predictors of default (Random Forest): loan_percent_income, loan_grade, person_income, loan_int_rate, person_home_ownership.
- loan_percent_income has a moderate positive correlation with default (r = 0.38): higher values go with more defaults.
- loan_int_rate has a moderate positive correlation with default (r = 0.32): higher values go with more defaults.
- person_income has a weak negative correlation with default (r = -0.14): lower values go with more defaults.
- loan_grade shows a strong association with default (Cramér's V = 0.41, p < 0.001).
- person_income_group shows a moderate association with default (Cramér's V = 0.27, p < 0.001).
- person_home_ownership shows a moderate association with default (Cramér's V = 0.24, p < 0.001).
- loan_grade = G defaults at 98.4% (4.51x the average) vs 10.0% for A.
- person_income_group = <25K defaults at 52.2% (2.39x the average) vs 9.4% for 100-150K.
- cb_person_default_on_file = Y defaults at 37.8% (1.73x the average) vs 18.4% for N.
- loan_amnt_group = 20K+ defaults at 34.8% (1.59x the average) vs 18.0% for 5-10K.

## Recommendations

- Use loan_percent_income, loan_grade, person_income as the primary credit-risk screens.
- Tighten approval or risk-based pricing for loan_grade = G (default rate 98%).
- Tighten approval or risk-based pricing for person_income_group = <25K (default rate 52%).
- Tighten approval or risk-based pricing for cb_person_default_on_file = Y (default rate 38%).
- Feed the top-ranked features into the downstream credit scoring model and re-check these drivers on every scheduled pipeline run.
