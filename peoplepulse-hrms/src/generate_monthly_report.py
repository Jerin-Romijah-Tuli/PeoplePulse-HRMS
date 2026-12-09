"""Generate the sample monthly HR report (Markdown) from the synthetic data.
Usage: python src/generate_monthly_report.py"""
import pandas as pd
from common import *
import kpis as k

def fmt(v, suf="", d=1):
    return "n/a" if pd.isna(v) else f"{v:,.{d}f}{suf}"

def main():
    data = load_all()
    m0, m1 = pd.Timestamp("2026-11-01"), pd.Timestamp("2026-11-30")
    kp = k.dashboard_kpis(data, m0, m1)
    emp, cand, req, att = data["employees"], data["candidates"], data["requisitions"], data["attendance"]
    ann = k.attrition(emp, "2025-12-01", AS_OF)
    nov_att = k.attendance_monthly(att, emp, by=None).query("month == '2026-11'").iloc[0]
    dept_att = k.attendance_monthly(att, emp, "department").query("month == '2026-11'").sort_values("attendance_rate_pct")
    eng = k.engagement_scores(data["survey"], "department")
    org = k.engagement_scores(data["survey"], None).iloc[0]
    on, off = data["onboarding_tasks"], data["offboarding_tasks"]
    on_nov = on[on.joining_date.between(m0, m1)]
    prob = emp[(emp.employment_status == "Probation") & emp.probation_end_date.between(AS_OF, AS_OF + pd.Timedelta(days=45))]
    anom = k.attendance_anomalies(att)
    low_ld = eng[eng.learning_dev <= org.learning_dev - 0.15].sort_values("learning_dev")
    lines = [
        "# PeoplePulse HRMS - Monthly HR Report: November 2026",
        "*Prepared by: HR Operations (sample). Data: 100% synthetic - no real employee data.*", "",
        "## 1. Executive summary",
        f"- Headcount closed the month at **{kp['total_employees']}** with **{kp['new_joiners']} joiners** and **{kp['employee_exits']} exits**.",
        f"- Monthly attrition was **{fmt(kp['attrition_rate_pct'], '%', 2)}**; trailing 12-month attrition is **{fmt(ann['attrition_rate_pct'], '%', 1)}**.",
        f"- Attendance rate was **{fmt(nov_att.attendance_rate_pct, '%')}** ({fmt(nov_att.attendance_rate_excl_leave_pct, '%')} excluding approved leave).",
        f"- There are **{kp['open_vacancies']} open vacancies**; average time-to-hire (offers accepted in the month) was **{fmt(kp['time_to_hire_days'], ' days')}**.",
        f"- Engagement survey (Oct 2026, {len(data['survey'])} anonymous responses): **{fmt(org.engagement_score, '/5', 2)}** overall.", "",
        "## 2. KPI dashboard", "| KPI | Value | What it tells HR |", "|---|---:|---|",
        f"| Total employees | {kp['total_employees']} | Workforce size |", f"| New joiners | {kp['new_joiners']} | Recruitment activity |",
        f"| Employee exits | {kp['employee_exits']} | Workforce movement |", f"| Attrition rate (month) | {fmt(kp['attrition_rate_pct'], '%', 2)} | Retention |",
        f"| Average tenure | {fmt(kp['avg_tenure_years'], ' yrs', 2)} | Workforce experience |",
        f"| Attendance rate | {fmt(kp['attendance_rate_pct'], '%')} | Attendance trend |",
        f"| Leave utilisation (Sep-Nov) | {fmt(k.overall_leave_utilization_pct(att, emp), '%')} | Leave patterns |",
        f"| Open vacancies | {kp['open_vacancies']} | Recruitment workload |", f"| Time-to-hire | {fmt(kp['time_to_hire_days'], ' days')} | Recruitment efficiency |",
        f"| Engagement score | {fmt(org.engagement_score, '/5', 2)} | Employee experience |", "",
        "## 3. Recruitment", f"- Pipeline (all 2026 candidates): {len(cand)} applications -> {(cand.stage_number>=9).sum()} offers -> "
        f"{(cand.stage_number>=10).sum()} accepted; offer acceptance rate **{fmt(k.offer_acceptance_rate(cand), '%')}**.",
        "- Source performance (accepted offers): " + "; ".join(f"{r.source} {int(r.accepted)}" for r in k.source_performance(cand).itertuples()) + ".",
        "- Referral hires converted best in this dataset; sample sizes are small, so treat source comparisons as indicative.", "",
        "## 4. Onboarding, probation and offboarding",
        f"- November joiners: {on_nov.employee_id.nunique()}; onboarding tasks complete: {(on_nov.status=='Complete').mean()*100:.0f}% "
        f"({(on_nov.status=='Overdue').sum()} overdue; owners to chase: {', '.join(on_nov[on_nov.status=='Overdue'].responsible.value_counts().index[:3]) or 'none'}).",
        f"- Probation reviews falling due within 45 days: **{len(prob)}** employees - confirm review dates are scheduled with managers.",
        f"- Offboarding cases since Sep: {off.employee_id.nunique()}; open clearance tasks: {(off.status!='Complete').sum()} (IT/Finance/HR share ownership).", "",
        "## 5. Attendance and leave",
        f"- Lowest attendance departments (Nov): " + ", ".join(f"{r.department} {r.attendance_rate_pct:.1f}%" for r in dept_att.head(3).itertuples()) + ".",
        f"- {len(anom)} records were flagged for **context review** (missed punches, short days, frequent late arrivals). Flags are prompts for a supportive conversation "
        "and data correction, not findings of misconduct.", "",
        "## 6. Engagement and learning",
        f"- Org scores: manager support {org.manager_support:.2f}, learning & development {org.learning_dev:.2f}, communication {org.communication:.2f}.",
        *[f"- {r.department}: learning & development {r.learning_dev:.2f} vs organisation {org.learning_dev:.2f}. A structured mentoring or training initiative may help; "
          "validate with focus groups, as the survey shows association not cause." for r in low_ld.itertuples()], "",
        "## 7. Recommended actions (for discussion)",
        "1. Confirm probation review dates for upcoming cases and send manager reminders.",
        "2. Chase the overdue onboarding tasks listed in section 4 with their owners before month-end.",
        "3. Pilot a mentoring/training initiative where learning scores trail the organisation average, then re-survey.",
        "4. Bring exit-interview themes to the next People & Culture review (compensation is the most frequently recorded reason); numbers are small, so look for patterns over several quarters.",
        "5. Clean missed-punch records with employees before payroll cut-off.", "",
        "## 8. Data notes",
        "Synthetic data; survey is anonymous and reported at department level only (groups under 10 suppressed). "
        "Attendance window: Sep-Nov 2026. Leave entitlement and 09:30 late cut-off are policy assumptions documented in the README."]
    p = ROOT / "docs" / "Sample_Monthly_HR_Report_Nov-2026.md"
    p.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))

if __name__ == "__main__":
    main()
