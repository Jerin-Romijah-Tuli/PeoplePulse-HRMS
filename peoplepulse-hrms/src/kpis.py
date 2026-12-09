"""Core HR metric functions (pure pandas). Used by scripts, Excel builder and the Streamlit app."""
import numpy as np
import pandas as pd
from common import *


# ------------------------------------------------------------------ workforce
def headcount_on(emp: pd.DataFrame, d) -> int:
    """Employees employed on date d (joined on/before d and not yet exited)."""
    return int(((emp.joining_date <= d) & (emp.exit_date.isna() | (emp.exit_date > d))).sum())

def attrition(emp: pd.DataFrame, start, end) -> dict:
    """Attrition Rate = leavers / average headcount x 100; average = (opening + closing) / 2."""
    opening = headcount_on(emp, pd.Timestamp(start) - pd.Timedelta(days=1))
    closing = headcount_on(emp, end)
    leavers = int(((emp.exit_date >= start) & (emp.exit_date <= end)).sum())
    avg = (opening + closing) / 2
    days = (pd.Timestamp(end) - pd.Timestamp(start)).days + 1
    rate = leavers / avg * 100 if avg else np.nan
    return dict(opening=opening, closing=closing, leavers=leavers, avg_headcount=avg,
                attrition_rate_pct=rate, annualised_pct=rate * 365 / days if avg else np.nan)

def attrition_by_department(emp, start, end) -> pd.DataFrame:
    rows = [dict(department=d, **attrition(emp[emp.department == d], start, end)) for d in sorted(emp.department.unique())]
    return pd.DataFrame(rows).sort_values("attrition_rate_pct", ascending=False)

def avg_tenure_years(emp, as_of=AS_OF) -> float:
    cur = emp[emp.joining_date.le(as_of) & (emp.exit_date.isna() | (emp.exit_date > as_of))]
    return float(((as_of - cur.joining_date).dt.days / 365.25).mean()) if len(cur) else np.nan

def first_year_attrition_pct(emp, as_of=AS_OF) -> float:
    """% of employees who left within 365 days. Uses only cohorts that joined >= 1 year ago (fully observed)."""
    coh = emp[emp.joining_date <= as_of - pd.Timedelta(days=365)]
    left = ((coh.exit_date - coh.joining_date).dt.days <= 365)
    return float(left.mean() * 100) if len(coh) else np.nan

def joiners_exits(emp, start, end):
    return (int(emp.joining_date.between(start, end).sum()), int(emp.exit_date.between(start, end).sum()))


# ----------------------------------------------------------------- recruitment
def time_to_hire_days(c: pd.DataFrame) -> pd.Series:
    """Application date -> offer acceptance date (days)."""
    return (c.offer_accept_date - c.application_date).dt.days.dropna()

def offer_acceptance_rate(c) -> float:
    offers, accepted = (c.stage_number >= 9).sum(), (c.stage_number >= 10).sum()
    return float(accepted / offers * 100) if offers else np.nan

def funnel(c) -> pd.DataFrame:
    rows, prev = [], None
    total = len(c)
    for k, name in STAGES.items():
        n = int((c.stage_number >= k).sum())
        rows.append(dict(stage_no=k, stage=name, candidates=n,
                         conversion_from_previous_pct=(n / prev * 100 if prev else np.nan),
                         cumulative_pct=n / total * 100 if total else np.nan))
        prev = n
    return pd.DataFrame(rows)

def source_performance(c) -> pd.DataFrame:
    g = c.groupby("source")
    out = pd.DataFrame({
        "applications": g.size(),
        "reached_interview": g.apply(lambda x: (x.stage_number >= 5).sum(), include_groups=False),
        "offers": g.apply(lambda x: (x.stage_number >= 9).sum(), include_groups=False),
        "accepted": g.apply(lambda x: (x.stage_number >= 10).sum(), include_groups=False),
        "avg_time_to_hire_days": g.apply(lambda x: time_to_hire_days(x).mean(), include_groups=False)})
    out["offer_acceptance_rate_pct"] = (out.accepted / out.offers.replace(0, np.nan) * 100)
    out["application_to_accept_pct"] = out.accepted / out.applications * 100
    return out.sort_values("accepted", ascending=False).reset_index()

def open_vacancies(req: pd.DataFrame) -> int:
    r = req[req.status == "Open"]
    return int((r.openings - r.hires_accepted).clip(lower=0).sum())


# ------------------------------------------------------------------ attendance
def attendance_monthly(att: pd.DataFrame, emp: pd.DataFrame, by="department") -> pd.DataFrame:
    a = att.merge(emp[["employee_id", "department"]], on="employee_id")
    a["month"] = a.date.dt.to_period("M").astype(str)
    keys = ["month"] + ([by] if by else [])
    g = a.groupby(keys)
    out = pd.DataFrame({
        "employees": g.employee_id.nunique(),
        "scheduled_days": g.size(),
        "days_present": g.apply(lambda x: x.attendance_status.isin(["Present", "Late"]).sum(), include_groups=False),
        "late_arrivals": g.apply(lambda x: (x.late_arrival == "Y").sum(), include_groups=False),
        "unplanned_absences": g.apply(lambda x: (x.absence == "Y").sum(), include_groups=False),
        "leave_days": g.apply(lambda x: (x.attendance_status == "Leave").sum(), include_groups=False),
        "avg_working_hours": g.working_hours.mean()}).reset_index()
    out["attendance_rate_pct"] = out.days_present / out.scheduled_days * 100          # = Days Present / Scheduled Days
    out["attendance_rate_excl_leave_pct"] = out.days_present / (out.scheduled_days - out.leave_days).replace(0, np.nan) * 100
    out["late_rate_pct"] = out.late_arrivals / out.days_present.replace(0, np.nan) * 100
    return out

def leave_utilization(att, emp) -> pd.DataFrame:
    """Leave days taken in the window vs. pro-rated entitlement (annual+sick+casual)."""
    months = (ATT_END - ATT_START).days / 30.4375
    ent = sum(LEAVE_ENTITLEMENT.values()) * months / 12
    lv = att[att.attendance_status == "Leave"].merge(emp[["employee_id", "department"]], on="employee_id")
    a = att.merge(emp[["employee_id", "department"]], on="employee_id")
    by_type = lv.groupby("leave_type").size().rename("leave_days").reset_index()
    emp_n = a.groupby("department").employee_id.nunique()
    take = lv[lv.leave_type != "Maternity Leave"].groupby("department").size().reindex(emp_n.index).fillna(0)
    dept = pd.DataFrame({"employees": emp_n, "leave_days_excl_maternity": take})
    dept["leave_utilization_pct"] = dept.leave_days_excl_maternity / (dept.employees * ent) * 100
    return by_type, dept.reset_index(), ent

def overall_leave_utilization_pct(att, emp) -> float:
    """Leave days (excl. maternity) / (employees x pro-rated entitlement) x 100."""
    _, d, ent = leave_utilization(att, emp)
    return float(d.leave_days_excl_maternity.sum() / (d.employees.sum() * ent) * 100)

def attendance_anomalies(att: pd.DataFrame) -> pd.DataFrame:
    """Flags records for HR CONTEXT REVIEW - these are data prompts, not findings of misconduct."""
    a = att.copy()
    a["month"] = a.date.dt.to_period("M").astype(str)
    flags = []
    m = a[a.attendance_status.isin(["Present", "Late"]) & a.check_out.isna()]
    flags += [dict(employee_id=r.employee_id, date=r.date, flag="Missing check-out",
                   note="Likely missed punch - confirm with employee before any adjustment") for r in m.itertuples()]
    m = a[a.attendance_status.isin(["Present", "Late"]) & (a.working_hours < 4)]
    flags += [dict(employee_id=r.employee_id, date=r.date, flag="Very short day (<4h)",
                   note="May be approved half-day/field work - verify") for r in m.itertuples()]
    late = a[a.late_arrival == "Y"].groupby(["employee_id", "month"]).size()
    flags += [dict(employee_id=e, date=pd.NaT, flag=f"Frequent late arrivals in {mo} ({n}x)",
                   note="Check commute/shift/approved flexibility; supportive conversation first") for (e, mo), n in late.items() if n >= 5]
    for e, grp in a[a.absence == "Y"].groupby("employee_id"):                       # 3+ consecutive unplanned absences
        d = grp.date.sort_values().tolist()
        run = 1
        for i in range(1, len(d)):
            run = run + 1 if (d[i] - d[i - 1]).days <= 3 else 1                     # Thu->Sun counts as consecutive
            if run == 3:
                flags.append(dict(employee_id=e, date=d[i], flag="3+ consecutive unplanned absence days",
                                  note="Possible illness/emergency - welfare check; confirm leave paperwork"))
    return pd.DataFrame(flags)


# ------------------------------------------------------------------ engagement
QS = ["q1_manager_support", "q2_role_clarity", "q3_learning_opportunities", "q4_communication",
      "q5_feel_valued", "q6_recommend_workplace"]
MIN_GROUP = 10                                                                      # anonymity threshold

def engagement_scores(sv: pd.DataFrame, by="department") -> pd.DataFrame:
    s = sv.copy()
    s["engagement_score"] = s[QS].mean(axis=1)
    g = s.groupby(by) if by else s.assign(all="Organisation").groupby("all")
    out = g.agg(respondents=("respondent_id", "count"), engagement_score=("engagement_score", "mean"),
                manager_support=("q1_manager_support", "mean"), role_clarity=("q2_role_clarity", "mean"),
                learning_dev=("q3_learning_opportunities", "mean"), communication=("q4_communication", "mean"),
                feel_valued=("q5_feel_valued", "mean"), recommend=("q6_recommend_workplace", "mean")).reset_index()
    out["favourable_pct"] = g.apply(lambda x: (x[QS] >= 4).to_numpy().mean() * 100, include_groups=False).values
    sc = [c for c in out.columns if c not in (out.columns[0], "respondents", "favourable_pct")]
    out.loc[out.respondents < MIN_GROUP, sc + ["favourable_pct"]] = np.nan          # suppress small groups
    return out


# -------------------------------------------------------------- dashboard bundle
def dashboard_kpis(data: dict, start, end, departments=None) -> dict:
    """The 10 management KPIs. Attendance/engagement use the survey & attendance windows available in the data."""
    emp = data["employees"]
    if departments:
        emp = emp[emp.department.isin(departments)]
    ids = set(emp.employee_id)
    att = data["attendance"][data["attendance"].employee_id.isin(ids)]
    att = att[(att.date >= start) & (att.date <= end)]
    sv = data["survey"] if not departments else data["survey"][data["survey"].department.isin(departments)]
    cand, req = data["candidates"], data["requisitions"]
    if departments:
        cand, req = cand[cand.department.isin(departments)], req[req.department.isin(departments)]
    a = attrition(emp, start, end)
    j, x = joiners_exits(emp, start, end)
    tth = time_to_hire_days(cand[cand.offer_accept_date.between(start, end)])
    return dict(
        total_employees=headcount_on(emp, end), new_joiners=j, employee_exits=x,
        attrition_rate_pct=a["attrition_rate_pct"], avg_tenure_years=avg_tenure_years(emp, pd.Timestamp(end)),
        attendance_rate_pct=(att.attendance_status.isin(["Present", "Late"]).sum() / len(att) * 100) if len(att) else np.nan,
        leave_utilization_pct=overall_leave_utilization_pct(att, emp) if len(att) else np.nan,
        open_vacancies=open_vacancies(req), time_to_hire_days=tth.mean() if len(tth) else np.nan,
        engagement_score=sv[QS].to_numpy().mean() if len(sv) else np.nan,
        _attrition_detail=a)
