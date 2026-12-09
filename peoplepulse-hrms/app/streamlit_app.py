"""PeoplePulse HRMS - interactive management dashboard.   Run:  streamlit run app/streamlit_app.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from common import *
import kpis as k
from validate_employees import validate

st.set_page_config(page_title="PeoplePulse HRMS", page_icon=":busts_in_silhouette:", layout="wide")

@st.cache_data
def get_data():
    return load_all()

data = get_data()
emp_all = data["employees"]

# ------------------------------------------------------------------ sidebar filters
st.sidebar.title("PeoplePulse HRMS")
st.sidebar.caption("Employee lifecycle & people analytics - **synthetic data only**")
period = st.sidebar.date_input("Reporting period", (ATT_START.date(), AS_OF.date()),
                               min_value=pd.Timestamp("2021-01-01").date(), max_value=AS_OF.date())
if len(period) != 2:
    st.info("Select both a start and an end date.")
    st.stop()
start, end = pd.Timestamp(period[0]), pd.Timestamp(period[1])
depts = st.sidebar.multiselect("Department", DEPARTMENTS, default=DEPARTMENTS)
if not depts:
    st.warning("Select at least one department.")
    st.stop()
st.sidebar.markdown("---")
st.sidebar.caption("Attendance and engagement KPIs only cover the Sep-Nov 2026 attendance window and the Oct 2026 survey.")

emp = emp_all[emp_all.department.isin(depts)]
kp = k.dashboard_kpis(data, start, end, depts)

def f(v, fmt="{:.1f}", suf=""):
    return "n/a" if v is None or pd.isna(v) else fmt.format(v) + suf

st.title("HR Management Dashboard")
st.caption(f"Period {start.date()} to {end.date()} | {len(depts)} of {len(DEPARTMENTS)} departments")
c = st.columns(5)
c[0].metric("Total employees", kp["total_employees"], help="Employees employed on the period end date")
c[1].metric("New joiners", kp["new_joiners"], help="Joining date within the period")
c[2].metric("Employee exits", kp["employee_exits"], help="Exit date within the period")
c[3].metric("Attrition rate", f(kp["attrition_rate_pct"], "{:.2f}", "%"), help="Leavers / ((opening + closing headcount) / 2) x 100")
c[4].metric("Average tenure", f(kp["avg_tenure_years"], "{:.2f}", " yrs"))
c = st.columns(5)
c[0].metric("Attendance rate", f(kp["attendance_rate_pct"], "{:.1f}", "%"), help="Days present / scheduled working days x 100")
c[1].metric("Leave utilisation", f(kp["leave_utilization_pct"], "{:.1f}", "%"), help="Leave days (excl. maternity) / pro-rated entitlement")
c[2].metric("Open vacancies", kp["open_vacancies"])
c[3].metric("Time-to-hire", f(kp["time_to_hire_days"], "{:.1f}", " days"), help="Application to offer acceptance, offers accepted in the period")
c[4].metric("Engagement score", f(kp["engagement_score"], "{:.2f}", " / 5"))

tabs = st.tabs(["Workforce & attrition", "Recruitment", "Attendance & leave", "Engagement", "Onboarding & probation", "Data quality", "About"])

# ----------------------------------------------------------- workforce & attrition
with tabs[0]:
    a, b = st.columns(2)
    hc = emp[emp.joining_date.le(end) & (emp.exit_date.isna() | (emp.exit_date > end))].groupby("department").size().reset_index(name="headcount")
    a.plotly_chart(px.bar(hc.sort_values("headcount"), x="headcount", y="department", orientation="h", title="Headcount by department"), width="stretch")
    ad = k.attrition_by_department(emp, start, end)
    b.plotly_chart(px.bar(ad.sort_values("attrition_rate_pct"), x="attrition_rate_pct", y="department", orientation="h",
                          title="Attrition rate by department (selected period)", labels={"attrition_rate_pct": "%"}), width="stretch")
    st.caption("Short periods produce small numbers: one exit in a small department can swing the rate. Use a 12-month period for trends.")
    a, b = st.columns(2)
    ex = emp[emp.exit_date.notna() & (emp.exit_date <= end)].copy()
    ex["tenure_months"] = (ex.exit_date - ex.joining_date).dt.days / 30.44
    a.plotly_chart(px.histogram(ex, x="tenure_months", nbins=24, title="Tenure at exit (months), all recorded exits"), width="stretch")
    reasons = ex.exit_reason.value_counts().reset_index()
    reasons.columns = ["reason", "exits"]
    b.plotly_chart(px.bar(reasons.sort_values("exits"), x="exits", y="reason", orientation="h", title="Recorded exit reasons"), width="stretch")
    st.metric("First-year attrition (cohorts joined 1+ year before period end)", f(k.first_year_attrition_pct(emp, end), "{:.1f}", "%"))
    with st.expander("Exploratory attrition-factor model: read the limitations"):
        p = OUT / "attrition_model_report.md"
        st.markdown(p.read_text() if p.exists() else "Run `python src/attrition_model.py` to generate the report.")

# --------------------------------------------------------------------- recruitment
with tabs[1]:
    cand = data["candidates"]; cand = cand[cand.department.isin(depts)]
    if cand.empty:
        st.info("No candidates for the selected departments.")
    else:
        fn = k.funnel(cand)
        a, b = st.columns(2)
        a.plotly_chart(px.funnel(fn, x="candidates", y="stage", title="Recruitment funnel (stages 3-11)"), width="stretch")
        sp = k.source_performance(cand)
        b.plotly_chart(px.bar(sp, x="source", y="accepted", title="Accepted offers by source"), width="stretch")
        m = st.columns(3)
        m[0].metric("Offer acceptance rate", f(k.offer_acceptance_rate(cand), "{:.1f}", "%"), help="Accepted offers / total offers x 100")
        tth = k.time_to_hire_days(cand)
        m[1].metric("Avg time-to-hire (all 2026)", f(tth.mean(), "{:.1f}", " days"))
        m[2].metric("Open requisitions", int((data["requisitions"].query("status == 'Open'").department.isin(depts)).sum()))
        st.subheader("Source performance")
        st.dataframe(sp.round(1), width="stretch", hide_index=True)
        st.subheader("Funnel conversion")
        st.dataframe(fn.round(1), width="stretch", hide_index=True)
        st.subheader("Requisitions")
        st.dataframe(data["requisitions"][data["requisitions"].department.isin(depts)], width="stretch", hide_index=True)

# ---------------------------------------------------------------- attendance & leave
with tabs[2]:
    att = data["attendance"]
    att = att[att.employee_id.isin(emp.employee_id) & att.date.between(start, end)]
    if att.empty:
        st.info("No attendance records in this period/department selection (data covers Sep-Nov 2026).")
    else:
        mo = k.attendance_monthly(att, emp_all, by=None)
        dm = k.attendance_monthly(att, emp_all, "department")
        a, b = st.columns(2)
        a.plotly_chart(px.line(mo, x="month", y="attendance_rate_pct", markers=True, title="Monthly attendance rate (%)"), width="stretch")
        tot = dm.groupby("department")[["days_present", "scheduled_days"]].sum()
        tot["attendance_rate_pct"] = tot.days_present / tot.scheduled_days * 100
        b.plotly_chart(px.bar(tot.reset_index().sort_values("attendance_rate_pct"), x="attendance_rate_pct", y="department", orientation="h",
                              title="Attendance rate by department (%)", range_x=[85, 100]), width="stretch")
        by_type, ldept, ent = k.leave_utilization(att, emp_all)
        a, b = st.columns(2)
        a.plotly_chart(px.pie(by_type, names="leave_type", values="leave_days", title="Leave days by type"), width="stretch")
        b.dataframe(ldept.round(1), width="stretch", hide_index=True)
        st.subheader("Monthly summary")
        st.dataframe(mo.round(1), width="stretch", hide_index=True)
        an = k.attendance_anomalies(att)
        st.subheader(f"Records flagged for context review ({len(an)})")
        st.warning("These flags are prompts for a supportive, policy-based conversation and for correcting data (e.g. missed punches). "
                   "They are not evidence of misconduct. Check approved leave, shifts, remote work and emergencies first.")
        st.dataframe(an, width="stretch", hide_index=True)

# --------------------------------------------------------------------- engagement
with tabs[3]:
    sv = data["survey"]; sv = sv[sv.department.isin(depts)]
    if sv.empty:
        st.info("No survey responses for the selected departments.")
    else:
        es = k.engagement_scores(sv, "department")
        org = k.engagement_scores(data["survey"], None).iloc[0]
        a, b = st.columns(2)
        a.plotly_chart(px.bar(es.sort_values("engagement_score"), x="engagement_score", y="department", orientation="h",
                              title="Engagement score by department (1-5)", range_x=[1, 5]), width="stretch")
        long = es.melt(id_vars="department", value_vars=["manager_support", "learning_dev", "communication"], var_name="dimension")
        b.plotly_chart(px.bar(long, x="department", y="value", color="dimension", barmode="group", title="Manager support / learning & development / communication"), width="stretch")
        es["ld_gap_vs_org"] = es.learning_dev - org.learning_dev
        st.dataframe(es.round(2), width="stretch", hide_index=True)
        for r in es[es.ld_gap_vs_org <= -0.15].itertuples():
            st.info(f"**{r.department}**: learning & development score {r.learning_dev:.2f} vs organisation {org.learning_dev:.2f}. "
                    "A structured mentoring or training initiative may help - validate with focus groups first; the survey shows association, not causation.")
        st.caption("Survey is anonymous (no employee ID). Departments with fewer than 10 respondents are suppressed.")

# ------------------------------------------------------------ onboarding & probation
with tabs[4]:
    on = data["onboarding_tasks"]; on = on[on.employee_id.isin(emp.employee_id)]
    if on.empty:
        st.info("No onboarding records for the selected departments.")
    else:
        os_ = on.groupby(["responsible", "status"]).size().reset_index(name="tasks")
        st.plotly_chart(px.bar(os_, x="responsible", y="tasks", color="status", title="Onboarding tasks by owner and status",
                               color_discrete_map={"Complete": "#2E7D32", "Pending": "#9E9E9E", "Overdue": "#C62828"}), width="stretch")
        jt = on.groupby("employee_id").agg(joining_date=("joining_date", "first"), tasks=("task", "count"),
                                           complete=("status", lambda s: (s == "Complete").sum()), overdue=("status", lambda s: (s == "Overdue").sum())).reset_index()
        jt["completion_pct"] = (jt.complete / jt.tasks * 100).round(0)
        st.subheader("Employee joining tracker")
        st.dataframe(jt.merge(emp[["employee_id", "department", "reporting_manager"]], on="employee_id").sort_values("joining_date", ascending=False),
                     width="stretch", hide_index=True)
    st.subheader("Probation monitoring")
    pr = emp[emp.employment_status.eq("Probation")][["employee_id", "department", "reporting_manager", "joining_date", "probation_end_date"]].copy()
    pr["days_remaining"] = (pr.probation_end_date - AS_OF).dt.days
    pr["suggested_action"] = np.select([pr.days_remaining < 0, pr.days_remaining <= 30, pr.days_remaining <= 45],
                                       ["Review overdue", "Schedule review now", "Remind manager"], "On track")
    st.dataframe(pr.sort_values("probation_end_date"), width="stretch", hide_index=True)
    off = data["offboarding_tasks"]; off = off[off.employee_id.isin(emp.employee_id)]
    st.subheader("Offboarding clearance status")
    if off.empty:
        st.info("No offboarding records in the selection.")
    else:
        st.dataframe(off.groupby(["responsible", "status"]).size().unstack(fill_value=0), width="stretch")

# ------------------------------------------------------------------ data quality
with tabs[5]:
    st.write("Demonstration of the Module 1 validation script on a deliberately messy HR export (`data/employees_raw_dirty.csv`).")
    raw = pd.read_csv(DATA / "employees_raw_dirty.csv", dtype=str)
    rep = validate(raw)
    m = st.columns(3)
    m[0].metric("Records checked", len(raw)); m[1].metric("Issues found", len(rep)); m[2].metric("High severity", int((rep.severity == "High").sum()))
    st.dataframe(rep, width="stretch", hide_index=True)
    clean = validate(emp_all.astype(str).replace({"NaT": None, "nan": None, "None": None}))
    st.success(f"The cleaned employee master has {len(clean)} validation issues.") if len(clean) == 0 else st.warning(f"Master has {len(clean)} issues")

with tabs[6]:
    st.markdown("""
**PeoplePulse HRMS** is a portfolio project covering eight HR modules: employee master data, recruitment, onboarding/offboarding,
attendance & leave, engagement, performance & learning, attrition analytics and management reporting.

* All data is synthetic (generated with a fixed random seed). No real employee or company data is used.
* Metrics are descriptive. HR data needs context and policy interpretation; no figure here is a judgement about any individual.
* The survey is anonymous and analysed at department level only.
* The exploratory attrition model is a method demonstration, not a predictor of any person's intentions.
""")
