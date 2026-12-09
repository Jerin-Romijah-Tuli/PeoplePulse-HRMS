"""Module 5 - Engagement survey analytics + Training Needs Analysis (TNA) signal. Descriptive only - no causal claims."""
import pandas as pd
from common import *
import kpis as k

def main():
    sv, emp, ta = load("survey"), load("employees"), load("training_attendance")
    org = k.engagement_scores(sv, by=None).iloc[0]
    dept = k.engagement_scores(sv, "department")
    dept["ld_gap_vs_org"] = dept.learning_dev - org.learning_dev
    part = ta.merge(emp[["employee_id", "department"]], on="employee_id").groupby("department").attended.apply(lambda x: (x == "Y").mean() * 100)
    dept["training_participation_pct"] = dept.department.map(part)
    dept.to_csv(OUT / "engagement_by_department.csv", index=False)
    print(f"Respondents: {len(sv)} | Org engagement {org.engagement_score:.2f}/5 | manager support {org.manager_support:.2f} | "
          f"L&D {org.learning_dev:.2f} | communication {org.communication:.2f}")
    print(dept.round(2).to_string(index=False))
    low = dept[dept.ld_gap_vs_org <= -0.15].sort_values("ld_gap_vs_org")
    print("\nTNA signal (L&D score >= 0.15 below organisation average):")
    for r in low.itertuples():
        print(f" - {r.department}: L&D {r.learning_dev:.2f} vs org {org.learning_dev:.2f}. A structured training/mentoring initiative may help; "
              f"validate with focus groups before acting (survey shows association, not cause).")

if __name__ == "__main__":
    main()
