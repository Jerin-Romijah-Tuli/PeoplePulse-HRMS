"""Generate fully synthetic HR data (500 employees) for PeoplePulse HRMS.
Run:  python src/generate_data.py      (deterministic: seed = 42)"""
import numpy as np
import pandas as pd
from common import *

rng = np.random.default_rng(42)
N = 500

# dept: (headcount weight, designations, attrition multiplier [synthetic assumption])
DEPTS = {
    "Engineering":        (0.40, ["Associate Software Engineer", "Software Engineer", "Senior Software Engineer", "Tech Lead"], 1.15),
    "QA":                 (0.10, ["QA Engineer", "Senior QA Engineer"], 1.10),
    "Product & Design":   (0.08, ["UI/UX Designer", "Product Analyst"], 0.90),
    "Business Analysis":  (0.07, ["Business Analyst", "Senior Business Analyst"], 0.90),
    "DevOps":             (0.06, ["DevOps Engineer", "Systems Engineer"], 0.95),
    "Sales & Marketing":  (0.08, ["Sales Executive", "Marketing Executive"], 1.60),
    "HR":                 (0.03, ["HR Executive", "Talent Acquisition Executive"], 0.50),
    "Finance":            (0.04, ["Accounts Executive", "Finance Analyst"], 0.50),
    "Admin & Operations": (0.05, ["Admin Executive", "Office Coordinator"], 0.70),
    "Customer Support":   (0.09, ["Support Engineer", "Customer Success Executive"], 1.90),
}
CODES = {d: "".join(w[0] for w in d.replace("&", "").split()).upper()[:4] for d in DEPTS}

def pick_desig(d):
    lst = DEPTS[d][1]
    p = np.array([.35, .40, .20, .05][:len(lst)]) if len(lst) > 2 else np.array([.6, .4])
    return rng.choice(lst, p=p / p.sum())

def minutes_to_hhmm(m):
    return f"{int(m // 60):02d}:{int(m % 60):02d}"

# ---------------------------------------------------------------- employees
names = list(DEPTS)
w = np.array([DEPTS[d][0] for d in names])
df = pd.DataFrame({"department": rng.choice(names, N, p=w / w.sum())})
start = pd.Timestamp("2021-01-04")
span = (AS_OF - start).days
df["joining_date"] = start + pd.to_timedelta((rng.beta(1.7, 1.0, N) * span).astype(int), unit="D")
df = df.sort_values("joining_date").reset_index(drop=True)
df["employee_id"] = [f"EMP-{i+1:03d}" for i in range(N)]
df["employee_name"] = [f"Employee {i+1:03d}" for i in range(N)]
df["gender"] = rng.choice(["Female", "Male"], N, p=[.38, .62])      # used ONLY for fairness auditing
df["designation"] = df.department.map(pick_desig)
df["employment_type"] = rng.choice(["Full-time", "Contract", "Intern"], N, p=[.86, .08, .06])
df["reporting_manager"] = [f"Manager {CODES[d]}-{rng.integers(1, 4)}" for d in df.department]
df["work_location"] = rng.choice(["Dhaka", "Chattogram", "Remote"], N, p=[.82, .10, .08])
df["email"] = [f"employee{i+1:03d}@example.com" for i in range(N)]
df["phone"] = [f"+88010000{i+1:05d}" for i in range(N)]            # obviously fake numbers
df["probation_end_date"] = df.joining_date + pd.DateOffset(months=3)

# latent traits drive the (synthetic) exit hazard -> gives the analysis something to find
rating = rng.choice([1, 2, 3, 4, 5], N, p=[.05, .15, .45, .25, .10])
prop = rng.beta(3, 2, N)                                            # learning-participation propensity
hz = (0.11 * df.department.map({d: DEPTS[d][2] for d in DEPTS})
      * df.employment_type.map({"Full-time": 1.0, "Contract": 1.4, "Intern": 1.8})
      * pd.Series(rating).map({1: 2.2, 2: 1.6, 3: 1.0, 4: 0.7, 5: 0.5}) * (1.5 - prop))
maxten = (AS_OF - df.joining_date).dt.days
leaves = (rng.random(N) < hz.clip(0, .7)) & (maxten >= 45)
early = rng.random(N) < 0.45
ten = np.where(early, [rng.integers(30, max(31, min(m, 365)) + 1) for m in maxten],
               (30 + (maxten - 30).clip(lower=0) * rng.beta(1.1, 1.6, N)).astype(int))
ten = np.minimum(ten, maxten)
df["exit_date"] = pd.NaT
df.loc[leaves, "exit_date"] = df.joining_date[leaves] + pd.to_timedelta(ten[leaves], unit="D")
df["exit_type"] = None
df["exit_reason"] = None
df["resignation_date"] = pd.NaT
for i in df.index[leaves]:
    if df.at[i, "employment_type"] == "Contract" and rng.random() < .3:
        df.at[i, "exit_type"], df.at[i, "exit_reason"] = "End of Contract", "Contract ended"
    elif rng.random() < .05:
        df.at[i, "exit_type"], df.at[i, "exit_reason"] = "Termination", "Performance / conduct (HR-managed)"
    else:
        df.at[i, "exit_type"] = "Resignation"
        df.at[i, "exit_reason"] = rng.choice(
            ["Better opportunity", "Higher studies", "Personal / family", "Relocation", "Compensation",
             "Career growth"], p=[.30, .14, .16, .08, .16, .16])
        notice = 30 if df.at[i, "employment_type"] == "Full-time" else 15
        df.at[i, "resignation_date"] = max(df.at[i, "joining_date"], df.at[i, "exit_date"] - pd.Timedelta(days=notice))
df["employment_status"] = np.where(df.exit_date.notna(), "Exited",
                          np.where((df.probation_end_date > AS_OF) & (df.employment_type == "Full-time"), "Probation", "Active"))

cols = ["employee_id", "employee_name", "gender", "department", "designation", "employment_type",
        "joining_date", "reporting_manager", "employment_status", "probation_end_date", "work_location",
        "email", "phone", "resignation_date", "exit_date", "exit_type", "exit_reason"]
emp = df[cols].copy()
emp.to_csv(DATA / "employees.csv", index=False)

# --------------------------------------------------- dirty export (for the validation demo)
dirty = emp.copy()
for c in ["joining_date", "probation_end_date", "resignation_date", "exit_date"]:
    dirty[c] = dirty[c].dt.strftime("%Y-%m-%d")
dirty = dirty.astype(object)
dirty.loc[[10, 77, 150], "email"] = None
dirty.loc[[33, 210], "phone"] = None
dirty.loc[[61, 240], "reporting_manager"] = None
dirty.loc[5, "department"] = None
dirty.loc[400, "joining_date"] = None
dirty.loc[221, "email"] = "employee222@example"
dirty.loc[[90, 333], "probation_end_date"] = "2020-01-01"
dirty.loc[12, "department"] = "enginering"
dirty.loc[44, "department"] = "QA "
dirty.loc[130, "department"] = "customer support"
dirty.loc[[55, 301], "employment_status"] = "Active"
dirty.loc[[55, 301], "exit_date"] = "2026-06-30"
dirty.loc[99, "employee_id"] = "EMP-7A"
dirty = pd.concat([dirty, dirty.iloc[[16]],                       # exact duplicate row
                   dirty.iloc[[119]].assign(employee_id="EMP-050"),  # duplicate ID, different person
                   dirty.iloc[[299]].assign(employee_id="EMP-501")],  # same person, new ID
                  ignore_index=True)
dirty.to_csv(DATA / "employees_raw_dirty.csv", index=False)

# ------------------------------------------------------- performance reviews + goals
RL = {1: "Needs Improvement", 2: "Below Expectations", 3: "Meets Expectations", 4: "Exceeds Expectations", 5: "Outstanding"}
FB = {1: ["Needs clearer priorities and coaching"], 2: ["Inconsistent delivery; support plan agreed"],
      3: ["Reliable contributor", "Meets goals; growth areas identified"],
      4: ["Strong delivery and ownership", "Supports teammates well"], 5: ["Role model; ready for stretch work"]}
PLANS = ["Technical upskilling", "Communication skills", "Leadership foundations", "Domain knowledge",
         "Mentoring programme", "Process & tools training"]
rev = []
for i, r in df.iterrows():
    end = r.exit_date if pd.notna(r.exit_date) else AS_OF
    tenure = (end - r.joining_date).days
    if tenure >= 120:
        d = r.joining_date + pd.Timedelta(days=90 + int(rng.integers(0, max(1, tenure - 90))))
        rt = int(rating[i])
        rev.append(dict(employee_id=r.employee_id, review_cycle="2026-H1", review_date=d, rating=rt,
                        rating_label=RL[rt], goal_completion_pct=int(np.clip(rng.normal(40 + rt * 10, 8), 10, 100)),
                        manager_feedback=rng.choice(FB[rt]), development_plan=rng.choice(PLANS),
                        next_review_date=d + pd.DateOffset(months=6)))
pd.DataFrame(rev).to_csv(DATA / "performance_reviews.csv", index=False)

KRA = {  # KRA, KPI, unit, target  (all higher-is-better)
    "Engineering": [("Delivery", "Sprint stories delivered", "%", 90), ("Quality", "Peer-reviewed PRs merged", "count", 20)],
    "QA": [("Quality assurance", "Test cases executed", "count", 150), ("Defect prevention", "Escaped-defect reduction", "%", 15)],
    "Product & Design": [("Design delivery", "Design tasks approved first time", "%", 80), ("User research", "Research sessions run", "count", 6)],
    "Business Analysis": [("Requirements", "Requirement documents signed off", "count", 8), ("Stakeholder mgmt", "Stakeholder satisfaction", "%", 85)],
    "DevOps": [("Reliability", "Deployments without rollback", "%", 95), ("Automation", "Manual tasks automated", "count", 5)],
    "Sales & Marketing": [("Pipeline", "Qualified leads generated", "count", 40), ("Campaigns", "Campaigns delivered on time", "%", 90)],
    "HR": [("HR operations", "HR requests closed within SLA", "%", 95), ("Talent", "Roles closed within target time", "%", 80)],
    "Finance": [("Accuracy", "Reconciliations completed on time", "%", 98), ("Reporting", "Monthly reports on time", "count", 12)],
    "Admin & Operations": [("Operations", "Service requests closed within SLA", "%", 92), ("Vendor mgmt", "Vendor reviews completed", "count", 4)],
    "Customer Support": [("Responsiveness", "Tickets resolved within SLA", "%", 92), ("Satisfaction", "CSAT score", "%", 88)],
}
goals, gid = [], 1
rmap = {r["employee_id"]: r["goal_completion_pct"] for r in rev}
for _, r in df[df.exit_date.isna()].iterrows():
    base = rmap.get(r.employee_id, 55)
    for kra, kpi, unit, tgt in KRA[r.department]:
        pct = int(np.clip(rng.normal(base + 5, 12), 5, 110))
        goals.append(dict(goal_id=f"G-{gid:04d}", employee_id=r.employee_id, review_cycle="2026", kra=kra, kpi=kpi,
                          unit=unit, target=tgt, actual=round(tgt * pct / 100, 1), completion_pct=pct,
                          goal_statement=f"Achieve {tgt}{'%' if unit == '%' else ' ' + unit} on '{kpi}' by 31 Dec 2026",
                          due_date=pd.Timestamp("2026-12-31"),
                          status="Completed" if pct >= 100 else "On Track" if pct >= 70 else "At Risk"))
        gid += 1
pd.DataFrame(goals).to_csv(DATA / "goals.csv", index=False)

# ------------------------------------------------------------------ training
SESS = [("Code of Conduct & Policy Refresher", "Compliance", 2, "All", True), ("Information Security Awareness", "Compliance", 2, "All", True),
        ("Git & Code Review Practices", "Technical", 4, "Engineering", False), ("Cloud Fundamentals", "Technical", 6, "DevOps", False),
        ("Test Automation Basics", "Technical", 6, "QA", False), ("UX Research Methods", "Technical", 4, "Product & Design", False),
        ("Business Writing", "Soft Skills", 3, "All", False), ("Giving & Receiving Feedback", "Soft Skills", 3, "All", False),
        ("New Manager Essentials", "Leadership", 6, "All", False), ("Customer Communication Skills", "Soft Skills", 4, "Customer Support", False),
        ("Consultative Selling", "Technical", 4, "Sales & Marketing", False), ("Excel for Finance Reporting", "Technical", 4, "Finance", False),
        ("Time & Priority Management", "Soft Skills", 3, "All", False), ("Secure Coding", "Technical", 6, "Engineering", False),
        ("Requirement Analysis Workshop", "Technical", 6, "Business Analysis", False), ("Wellbeing & Stress Management", "Soft Skills", 2, "All", False),
        ("Mentoring Skills", "Leadership", 4, "All", False), ("Agile & Scrum Practices", "Technical", 4, "Engineering", False),
        ("Incident Response Drill", "Technical", 3, "DevOps", False), ("Data-driven Decision Making", "Technical", 4, "All", False),
        ("Policy Refresher: Leave & Attendance", "Compliance", 1, "All", True), ("Presentation Skills", "Soft Skills", 3, "All", False),
        ("Career Development Planning", "Leadership", 3, "All", False), ("Year-end Review Preparation", "Compliance", 2, "All", True)]
dates = pd.to_datetime(np.linspace(pd.Timestamp("2026-01-20").value, pd.Timestamp("2026-12-20").value, len(SESS))).normalize()
sess = pd.DataFrame([dict(session_id=f"TR-{i+1:02d}", title=t, category=c, date=dates[i], hours=h, target_department=d,
                          mandatory=m, trainer=rng.choice(["Internal", "External"])) for i, (t, c, h, d, m) in enumerate(SESS)])
sess.to_csv(DATA / "training_sessions.csv", index=False)
pmap = dict(zip(df.employee_id, prop))
ta = []
for _, s in sess[sess.date <= AS_OF].iterrows():
    live = df[(df.joining_date <= s.date) & (df.exit_date.isna() | (df.exit_date >= s.date))]
    if s.target_department != "All":
        live = live[live.department == s.target_department]
    for e in live.employee_id:
        p = 0.9 if s.mandatory else 0.25 + 0.6 * pmap[e]
        ta.append((s.session_id, e, "Y" if rng.random() < p else "N"))
pd.DataFrame(ta, columns=["session_id", "employee_id", "attended"]).to_csv(DATA / "training_attendance.csv", index=False)

# ---------------------------------------------------------------- attendance
days = scheduled_days()
g = df[["employee_id", "joining_date", "exit_date", "gender"]].merge(pd.DataFrame({"date": days}), how="cross")
g = g[(g.joining_date <= g.date) & (g.exit_date.isna() | (g.exit_date >= g.date))].reset_index(drop=True)
n = len(g)
chronic = set(rng.choice(df.employee_id[df.exit_date.isna()], 15, replace=False))
u = rng.random(n)
is_leave, is_abs = u < 0.035, (u >= 0.035) & (u < 0.047)
ltype = rng.choice(["Annual Leave", "Casual Leave", "Sick Leave", "Unpaid Leave"], n, p=[.40, .30, .27, .03])
elig = df[(df.gender == "Female") & df.exit_date.isna() & (df.employment_type == "Full-time") & (df.joining_date < "2026-01-01")].employee_id
for e in rng.choice(elig, 3, replace=False):                         # maternity leave blocks
    s0 = pd.Timestamp("2026-08-10") + pd.Timedelta(days=int(rng.integers(0, 40)))
    m = (g.employee_id == e) & (g.date >= s0) & (g.date <= s0 + pd.Timedelta(days=112))
    is_leave |= m.values
    ltype = np.where(m.values, "Maternity Leave", ltype)
mean_in = np.where(g.employee_id.isin(chronic), 582, 545)
cin = rng.normal(mean_in, 18)
hrs = np.clip(rng.normal(8.7, 0.8, n), 2, 12)
cout = cin + hrs * 60
miss_out = rng.random(n) < 0.004
late = (cin > LATE_AFTER_MIN) & ~is_leave & ~is_abs
status = np.where(is_leave, "Leave", np.where(is_abs, "Absent", np.where(late, "Late", "Present")))
att = pd.DataFrame({
    "employee_id": g.employee_id, "date": g.date.dt.strftime("%Y-%m-%d"),
    "check_in": [minutes_to_hhmm(x) if s in ("Present", "Late") else "" for x, s in zip(cin, status)],
    "check_out": [minutes_to_hhmm(x) if s in ("Present", "Late") and not mo else "" for x, s, mo in zip(cout, status, miss_out)],
    "working_hours": [round(h, 2) if s in ("Present", "Late") and not mo else np.nan for h, s, mo in zip(hrs, status, miss_out)],
    "attendance_status": status, "late_arrival": np.where(late, "Y", "N"), "absence": np.where(is_abs, "Y", "N"),
    "leave_type": np.where(is_leave, ltype, "")})
att.to_csv(DATA / "attendance.csv", index=False)

# -------------------------------------------------------------------- survey
QS = ["q1_manager_support", "q2_role_clarity", "q3_learning_opportunities", "q4_communication",
      "q5_feel_valued", "q6_recommend_workplace"]
dept_eff = {"Engineering": {"q3_learning_opportunities": -.45}, "Customer Support": {"q1_manager_support": -.35, "q5_feel_valued": -.30},
            "Sales & Marketing": {"q4_communication": -.25}, "HR": {c: .25 for c in QS}, "Finance": {"q2_role_clarity": .25}}
active = df[df.exit_date.isna()]
resp = active.sample(frac=0.78, random_state=7)
rows = []
for _, r in resp.iterrows():
    z = rng.normal(0, .6)
    ten_y = (AS_OF - r.joining_date).days / 365.25
    row = {"department": r.department, "tenure_band": "<1 year" if ten_y < 1 else "1-3 years" if ten_y < 3 else "3+ years"}
    for q in QS:
        row[q] = int(np.clip(round(3.75 + z + dept_eff.get(r.department, {}).get(q, 0) + rng.normal(0, .65)), 1, 5))
    rows.append(row)
sv = pd.DataFrame(rows).sample(frac=1, random_state=3).reset_index(drop=True)   # shuffle: no link to ID
sv.insert(0, "respondent_id", [f"R{i+1:04d}" for i in range(len(sv))])
sv.insert(1, "survey_date", "2026-10-15")
sv.to_csv(DATA / "survey.csv", index=False)

# ------------------------------------------------- requisitions + candidates
SRC = {"LinkedIn": (.32, 1.0), "Job Portal": (.28, .85), "Referral": (.20, 1.25), "Campus Hiring": (.10, 1.05), "Company Website": (.10, .95)}
TRANS = {4: .40, 5: .65, 6: .65, 7: .60, 8: .65, 9: .78, 10: .92}
GAPS = {4: (2, 5), 5: (3, 7), 6: (4, 8), 7: (3, 7), 8: (3, 7), 9: (2, 5), 10: (2, 10), 11: (14, 45)}
DATEC = {4: "cv_screening_date", 5: "hr_interview_date", 6: "assessment_date", 7: "tech_interview_date",
         8: "final_interview_date", 9: "offer_date", 10: "offer_accept_date", 11: "joining_date"}
rdw = np.array([.45, .10, .08, .08, .06, .08, .03, .03, .02, .07])
reqs, cands, cid = [], [], 1
for k in range(36):
    dep = rng.choice(names, p=rdw / rdw.sum())
    pos = rng.choice(DEPTS[dep][1])
    rd = pd.Timestamp("2026-01-05") + pd.Timedelta(days=int(rng.integers(0, 290)))
    ad = rd + pd.Timedelta(days=int(rng.integers(2, 8)))
    openings = int(rng.choice([1, 2, 3], p=[.6, .3, .1]))
    accepted_dates = []
    batch = []
    for _ in range(int(rng.integers(12, 45))):
        app = ad + pd.Timedelta(days=int(rng.integers(1, 46)))
        if app <= AS_OF:
            batch.append(app)
    for app in sorted(batch):
        src = rng.choice(list(SRC), p=np.array([v[0] for v in SRC.values()]))
        f = SRC[src][1]
        rec = {"candidate_id": f"C-{cid:04d}", "candidate_name": f"Candidate {cid:04d}", "requisition_id": f"REQ-2026-{k+1:03d}",
               "position": pos, "department": dep, "source": src, "application_date": app}
        cid += 1
        stage, dt, status = 3, app, "In Progress"
        while stage < 11:
            p = 1.0 if stage == 3 else min(.97, TRANS[stage] * f)
            if rng.random() >= p:
                status = "Rejected" if stage < 9 else "Offer Declined" if stage == 9 else "Did Not Join"
                break
            if stage == 8 and len(accepted_dates) >= openings:
                status = "Position Filled"
                break
            nxt = stage + 1
            nd = dt + pd.Timedelta(days=int(rng.integers(*GAPS[nxt])))
            if nd > AS_OF:
                break
            stage, dt = nxt, nd
            rec[DATEC[nxt]] = nd
            if nxt == 10:
                accepted_dates.append(nd)
        if stage == 11:
            status = "Joined"
        elif stage == 10 and status == "In Progress":
            status = "Offer Accepted"
        elif stage == 9 and status == "In Progress":
            status = "Offer Issued"
        rec.update(stage_number=stage, furthest_stage=STAGES[stage], status=status)
        cands.append(rec)
    st = "Filled" if len(accepted_dates) >= openings else ("Cancelled" if rd < pd.Timestamp("2026-06-01") and rng.random() < .5 else "Open")
    reqs.append(dict(requisition_id=f"REQ-2026-{k+1:03d}", position=pos, department=dep, openings=openings,
                     hiring_manager=f"Manager {CODES[dep]}-{rng.integers(1, 4)}", requisition_date=rd, advertised_date=ad,
                     status=st, hires_accepted=len(accepted_dates),
                     filled_date=sorted(accepted_dates)[openings - 1] if st == "Filled" else pd.NaT))
cdf = pd.DataFrame(cands)
for c in DATEC.values():
    if c not in cdf:
        cdf[c] = pd.NaT
cdf = cdf[["candidate_id", "candidate_name", "requisition_id", "position", "department", "source", "application_date",
           "cv_screening_date", "hr_interview_date", "assessment_date", "tech_interview_date", "final_interview_date",
           "offer_date", "offer_accept_date", "joining_date", "stage_number", "furthest_stage", "status"]]
cdf.to_csv(DATA / "candidates.csv", index=False)
pd.DataFrame(reqs).to_csv(DATA / "requisitions.csv", index=False)

# ----------------------------------------------- onboarding / offboarding tasks
ON = [("Offer letter issued", "HR", -7), ("Required documents collected", "HR", 0), ("Employee information entered", "HR", 1),
      ("Email account created", "IT", 0), ("Laptop assigned", "IT", 1), ("Team introduction", "Manager", 2),
      ("Company orientation", "HR", 3), ("Policy acknowledgement", "Employee", 5), ("Probation review scheduled", "HR/Manager", 14)]
OFF = [("Resignation received", "HR", -30), ("Resignation acknowledgement", "HR", -29), ("Notice period tracking", "HR", -1),
       ("Exit interview", "HR", -3), ("Knowledge transfer", "Manager", -2), ("Company assets returned", "IT/Admin", 0),
       ("Access revocation coordination", "IT", 0), ("Final clearance (dues & settlement)", "Finance/HR", 3),
       ("Employee record updated", "HR", 4)]
def mk(frame, datecol, tasks, idcol="employee_id"):
    out = []
    for _, r in frame.iterrows():
        for i, (t, o, off) in enumerate(tasks, 1):
            due = r[datecol] + pd.Timedelta(days=off)
            done = due <= AS_OF and rng.random() < .93
            status = "Complete" if done else "Overdue" if due < AS_OF else "Pending"
            out.append({idcol: r.employee_id, "task_no": i, "task": t, "responsible": o, datecol: r[datecol],
                        "due_date": due, "status": status})
    return pd.DataFrame(out)
mk(df[df.joining_date >= "2026-09-01"], "joining_date", ON).to_csv(DATA / "onboarding_tasks.csv", index=False)
exits = df[df.exit_date >= "2026-09-01"].copy()
exits["exit_date"] = pd.to_datetime(exits.exit_date)
mk(exits, "exit_date", OFF).to_csv(DATA / "offboarding_tasks.csv", index=False)

print(f"employees={len(emp)} exited={(emp.employment_status=='Exited').sum()} candidates={len(cdf)} "
      f"requisitions={len(reqs)} attendance_rows={len(att)} survey={len(sv)}")
