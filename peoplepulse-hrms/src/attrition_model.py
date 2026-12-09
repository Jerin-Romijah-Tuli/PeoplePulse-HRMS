"""Module 7 (extension) - EXPLORATORY attrition-factor model on SYNTHETIC data.

Purpose : learn which workforce factors are statistically associated with exits, and practise model evaluation + fairness checks.
NOT for  : predicting or labelling any individual's intention to resign, and NEVER a basis for action against an employee.
Design  : aggregate outputs only (coefficients, AUC, group metrics). No per-employee risk list is produced."""
import numpy as np, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from common import *

def build():
    emp, rev, ta = load("employees"), load("performance_reviews"), load("training_attendance")
    part = ta.groupby("employee_id").attended.apply(lambda x: (x == "Y").mean()).rename("training_participation")
    d = emp.merge(rev[["employee_id", "rating"]], on="employee_id").merge(part, on="employee_id", how="left")
    d["training_participation"] = d.training_participation.fillna(d.training_participation.median())
    d["left"] = d.exit_date.notna().astype(int)
    return d

def main():
    d = build()
    cat, num = ["department", "employment_type", "work_location"], ["rating", "training_participation"]   # gender deliberately EXCLUDED
    X, y = d[cat + num], d["left"]
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=.3, stratify=y, random_state=1)
    pipe = Pipeline([("prep", ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), cat), ("n", StandardScaler(), num)])),
                     ("lr", LogisticRegression(max_iter=1000, class_weight="balanced"))]).fit(Xtr, ytr)
    p = pipe.predict_proba(Xte)[:, 1]
    auc = roc_auc_score(yte, p)
    names = pipe.named_steps["prep"].get_feature_names_out()
    coef = pd.DataFrame({"feature": [n.split("__", 1)[1] for n in names], "coef": pipe.named_steps["lr"].coef_[0]}).assign(odds_ratio=lambda x: np.exp(x.coef)).sort_values("coef")
    coef.to_csv(OUT / "attrition_model_coefficients.csv", index=False)

    thr = np.quantile(p, .8)                                  # fairness audit on the held-out set, top-20% score band
    t = Xte.assign(y=yte.values, p=p, flag=(p >= thr)).join(d.gender)
    fair = t.groupby("gender").apply(lambda g: pd.Series({"n": len(g), "actual_exit_rate": g.y.mean(), "mean_score": g.p.mean(),
                                    "flagged_rate": g.flag.mean(), "recall": g[g.y == 1].flag.mean() if (g.y == 1).any() else np.nan}), include_groups=False)
    di = fair.flagged_rate.min() / fair.flagged_rate.max() if fair.flagged_rate.max() > 0 else np.nan
    fair.to_csv(OUT / "attrition_model_fairness.csv")

    md = f"""# Exploratory attrition-factor model (synthetic data)

**Read this first:** exploratory analysis on synthetic data. It is not a reliable prediction of any individual's intentions and must
not be used to label, rank, monitor or take action against employees. No individual-level scores are exported.

* Sample: {len(d)} employees with a performance review ({int(y.sum())} exits). Train/test split 70/30, stratified.
* Model: class-weighted logistic regression; features = department, employment type, location, last rating, training participation.
  Gender and other protected attributes are excluded from the features.
* Held-out ROC AUC: **{auc:.2f}** (0.5 = chance). With few exits, this estimate is noisy; treat it as indicative only.

## Associations (odds ratio per feature, other features held constant)
Higher association with leaving:

{coef.tail(5).iloc[::-1].round(2).to_markdown(index=False)}

Lower association with leaving:

{coef.head(5).round(2).to_markdown(index=False)}

## Fairness check (held-out set, top-20% score band; gender audited but NOT a feature)
{fair.round(3).to_markdown()}

Disparate-impact ratio (lowest / highest flagged rate): **{di:.2f}** (a common rule of thumb flags values below 0.80).
Small groups and synthetic data limit what this proves; proxies (department, role mix) can still carry group differences.

## Limitations
1. Synthetic data: relationships were built into the generator, so results demonstrate method, not real-world truth.
2. Ratings are the last review before exit/reporting date and may be influenced by the exit process itself (reverse causality).
3. Few exits -> unstable estimates; no causal claims. Association is not causation.
4. Real use would need consent, a lawful basis, privacy review, human oversight and focus on *systemic* retention drivers (workload, growth, pay, management).
"""
    (OUT / "attrition_model_report.md").write_text(md)
    print(md)

if __name__ == "__main__":
    main()
