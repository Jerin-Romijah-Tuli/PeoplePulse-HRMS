"""Module 7 - Attrition & HR analytics (pandas / NumPy / Matplotlib / Seaborn)."""
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, seaborn as sns
from scipy.stats import spearmanr
from common import *
import kpis as k

sns.set_theme(style="whitegrid")
P_START, P_END = pd.Timestamp("2025-12-01"), AS_OF            # trailing 12 months

def main():
    emp, cand, sv = load("employees"), load("candidates"), load("survey")
    q = k.attrition(emp, "2026-09-01", "2026-11-30"); y = k.attrition(emp, P_START, P_END)
    dept = k.attrition_by_department(emp, P_START, P_END)
    eng = k.engagement_scores(sv, "department")[["department", "engagement_score"]]
    dept = dept.merge(eng, on="department")
    dept.to_csv(OUT / "attrition_by_department_12m.csv", index=False)
    ex = emp[emp.exit_date.notna()].copy(); ex["tenure_days"] = (ex.exit_date - ex.joining_date).dt.days
    print(f"Quarter (Sep-Nov 2026): {q['leavers']} leavers / avg HC {q['avg_headcount']:.1f} = {q['attrition_rate_pct']:.2f}% "
          f"(annualised {q['annualised_pct']:.1f}%)")
    print(f"Trailing 12 months    : {y['leavers']} leavers / avg HC {y['avg_headcount']:.1f} = {y['attrition_rate_pct']:.2f}%")
    print(f"Average tenure (current employees): {k.avg_tenure_years(emp):.2f} years")
    print(f"First-year attrition (cohorts >=1yr old): {k.first_year_attrition_pct(emp):.1f}% | "
          f"{(ex.tenure_days <= 365).mean()*100:.0f}% of all exits happened in year one")
    print("\nDepartment attrition (12m) vs engagement\n", dept[["department", "leavers", "avg_headcount", "attrition_rate_pct", "engagement_score"]].round(2).to_string(index=False))
    d = dept.dropna(subset=["engagement_score"])
    rho, p = spearmanr(d.engagement_score, d.attrition_rate_pct)
    print(f"\nSpearman (dept engagement vs dept attrition): rho={rho:.2f}, p={p:.2f}, n={len(d)} departments. "
          "Department-level only (the survey is anonymous), tiny n, association not causation.")
    print("\nTop exit reasons:\n", ex.exit_reason.value_counts().head(6).to_string())

    fig, ax = plt.subplots(figsize=(8, 4.5))
    sns.barplot(data=dept, y="department", x="attrition_rate_pct", color="#4C78A8", ax=ax)
    ax.set(title="Attrition rate by department (trailing 12 months)", xlabel="Attrition rate (%)", ylabel="")
    fig.tight_layout(); fig.savefig(FIG / "attrition_by_department.png", dpi=150); plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 4))
    sns.histplot(ex.tenure_days / 30.44, bins=24, color="#F58518", ax=ax)
    ax.axvline(12, ls="--", c="grey"); ax.set(title="Tenure at exit (months)", xlabel="Months", ylabel="Exits")
    fig.tight_layout(); fig.savefig(FIG / "tenure_at_exit.png", dpi=150); plt.close(fig)
    fig, ax = plt.subplots(figsize=(6, 4.5))
    sns.regplot(data=d, x="engagement_score", y="attrition_rate_pct", ax=ax, ci=None)
    for r in d.itertuples(): ax.annotate(r.department, (r.engagement_score, r.attrition_rate_pct), fontsize=7)
    ax.set(title=f"Engagement vs attrition by department (n={len(d)}, rho={rho:.2f})")
    fig.tight_layout(); fig.savefig(FIG / "engagement_vs_attrition.png", dpi=150); plt.close(fig)

if __name__ == "__main__":
    main()
