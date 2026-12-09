# Exploratory attrition-factor model (synthetic data)

**Read this first:** exploratory analysis on synthetic data. It is not a reliable prediction of any individual's intentions and must
not be used to label, rank, monitor or take action against employees. No individual-level scores are exported.

* Sample: 451 employees with a performance review (43 exits). Train/test split 70/30, stratified.
* Model: class-weighted logistic regression; features = department, employment type, location, last rating, training participation.
  Gender and other protected attributes are excluded from the features.
* Held-out ROC AUC: **0.64** (0.5 = chance). With few exits, this estimate is noisy; treat it as indicative only.

## Associations (odds ratio per feature, other features held constant)
Higher association with leaving:

| feature                       |   coef |   odds_ratio |
|:------------------------------|-------:|-------------:|
| department_Admin & Operations |   0.77 |         2.16 |
| department_Product & Design   |   0.73 |         2.07 |
| department_QA                 |   0.58 |         1.78 |
| department_Engineering        |   0.54 |         1.71 |
| department_Customer Support   |   0.5  |         1.65 |

Lower association with leaving:

| feature                      |   coef |   odds_ratio |
|:-----------------------------|-------:|-------------:|
| department_Finance           |  -1.38 |         0.25 |
| department_HR                |  -1    |         0.37 |
| department_Business Analysis |  -0.77 |         0.46 |
| rating                       |  -0.57 |         0.57 |
| employment_type_Contract     |  -0.51 |         0.6  |

## Fairness check (held-out set, top-20% score band; gender audited but NOT a feature)
| gender   |   n |   actual_exit_rate |   mean_score |   flagged_rate |   recall |
|:---------|----:|-------------------:|-------------:|---------------:|---------:|
| Female   |  58 |              0.086 |        0.423 |          0.19  |      0.4 |
| Male     |  78 |              0.103 |        0.468 |          0.218 |      0.5 |

Disparate-impact ratio (lowest / highest flagged rate): **0.87** (a common rule of thumb flags values below 0.80).
Small groups and synthetic data limit what this proves; proxies (department, role mix) can still carry group differences.

## Limitations
1. Synthetic data: relationships were built into the generator, so results demonstrate method, not real-world truth.
2. Ratings are the last review before exit/reporting date and may be influenced by the exit process itself (reverse causality).
3. Few exits -> unstable estimates; no causal claims. Association is not causation.
4. Real use would need consent, a lawful basis, privacy review, human oversight and focus on *systemic* retention drivers (workload, growth, pay, management).
