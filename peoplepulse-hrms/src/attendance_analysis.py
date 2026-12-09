"""Module 4 - Attendance & leave analytics: monthly summaries, department reports, anomaly flags.
NOTE: flags are prompts for context-aware HR review. They are NOT evidence of misconduct."""
from common import *
import kpis as k

def main():
    att, emp = load("attendance"), load("employees")
    monthly = k.attendance_monthly(att, emp, by=None)
    dept = k.attendance_monthly(att, emp, by="department")
    by_type, leave_dept, ent = k.leave_utilization(att, emp)
    an = k.attendance_anomalies(att)
    monthly.to_csv(OUT / "attendance_monthly_summary.csv", index=False)
    dept.to_csv(OUT / "attendance_department_monthly.csv", index=False)
    leave_dept.to_csv(OUT / "leave_utilization_by_department.csv", index=False)
    an.to_csv(OUT / "attendance_anomalies_for_review.csv", index=False)
    print("Monthly summary\n", monthly.round(1).to_string(index=False))
    print("\nLeave days by type\n", by_type.to_string(index=False))
    print(f"\nLeave utilisation (annual+sick+casual, pro-rated entitlement {ent:.1f} days/employee): "
          f"{k.overall_leave_utilization_pct(att, emp):.1f}%")
    print("\nAnomaly flags for context review:\n", an.flag.str.replace(r" in \d{4}-\d{2} \(\d+x\)", "", regex=True).value_counts().to_string())

if __name__ == "__main__":
    main()
