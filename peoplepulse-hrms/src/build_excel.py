"""Build the multi-sheet Excel workbook (PeoplePulse_HR_Workbook.xlsx).
Raw records are written as data; every KPI/summary is a live Excel formula so the workbook recalculates when data or the period changes."""
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation
from common import *
import kpis as k

F = "Arial"
HDR = PatternFill("solid", fgColor="1F4E79"); INP = PatternFill("solid", fgColor="FFF2CC")
GREY = PatternFill("solid", fgColor="F2F2F2"); RED = PatternFill("solid", fgColor="F8CBAD"); GRN = PatternFill("solid", fgColor="C6E0B4")
thin = Side(style="thin", color="BFBFBF")
DATE, PCT, N1, N2 = "yyyy-mm-dd", '0.0"%"', "0.0", "0.00"

data = load_all()
emp, req, cand = data["employees"], data["requisitions"], data["candidates"]
wb = Workbook()

def font(**kw):
    return Font(name=F, size=kw.pop("size", 10), **kw)

def put_df(ws, df, r0=1, c0=1, widths=None, datecols=()):
    """Write a DataFrame with a styled header; returns (first_data_row, last_data_row)."""
    for j, c in enumerate(df.columns):
        cell = ws.cell(r0, c0 + j, c.replace("_", " ").title()); cell.font = font(bold=True, color="FFFFFF"); cell.fill = HDR
        cell.alignment = Alignment(wrap_text=True, vertical="center")
    for i, row in enumerate(df.itertuples(index=False), r0 + 1):
        for j, v in enumerate(row):
            if isinstance(v, pd.Timestamp): v = v.to_pydatetime()
            elif v is pd.NaT or (isinstance(v, float) and np.isnan(v)): v = None
            elif isinstance(v, (np.integer,)): v = int(v)
            elif isinstance(v, (np.floating,)): v = float(v)
            c = ws.cell(i, c0 + j, v); c.font = font()
            if isinstance(v, __import__("datetime").datetime): c.number_format = DATE
    return r0 + 1, r0 + len(df)

def fit(ws, minw=9, maxw=34):
    for col in ws.columns:
        w = max((len(str(c.value)) if c.value is not None and not str(c.value).startswith("=") else 10) for c in col[:200])
        ws.column_dimensions[col[0].column_letter].width = max(minw, min(maxw, w + 2))

def title(ws, text, sub=None):
    ws["A1"] = text; ws["A1"].font = font(size=14, bold=True, color="1F4E79")
    if sub: ws["A2"] = sub; ws["A2"].font = font(italic=True, color="595959")

def hdr(ws, row, labels, col=1):
    for j, t in enumerate(labels):
        c = ws.cell(row, col + j, t); c.font = font(bold=True, color="FFFFFF"); c.fill = HDR
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")

def table_style(ws, r1, r2, c1, c2):
    for r in range(r1, r2 + 1):
        for c in range(c1, c2 + 1):
            ws.cell(r, c).border = Border(top=thin, bottom=thin, left=thin, right=thin)

ws0 = wb.active; ws0.title = "Guide"; dash = wb.create_sheet("HR_Dashboard")
S, E = "HR_Dashboard!$C$4", "HR_Dashboard!$C$5"            # reporting period inputs

# ------------------------------------------------------------- Employee_Master (Module 1)
ws = wb.create_sheet("Employee_Master")
r1, r2 = put_df(ws, emp)                                   # rows 2..501
n = len(emp); last = n + 1
ws.cell(1, 18, "Tenure (yrs) at period end").font = font(bold=True, color="FFFFFF"); ws.cell(1, 18).fill = HDR
for r in range(2, last + 1):
    c = ws.cell(r, 18, f'=IF(AND(G{r}<={E},OR(O{r}="",O{r}>{E})),({E}-G{r})/365.25,"")'); c.number_format = N2; c.font = font()
for col in "GJNO":
    for r in range(2, last + 1): ws[f"{col}{r}"].number_format = DATE
ws.freeze_panes = "C2"; ws.auto_filter.ref = f"A1:R{last}"
for rng, lst in (("D", ",".join(DEPARTMENTS)), ("F", "Full-time,Contract,Intern"), ("I", "Active,Probation,Exited"), ("K", "Dhaka,Chattogram,Remote")):
    dv = DataValidation(type="list", formula1=f'"{lst}"', allow_blank=False, showErrorMessage=True, errorTitle="Invalid value",
                        error="Pick a value from the list (controlled vocabulary).")
    ws.add_data_validation(dv); dv.add(f"{rng}2:{rng}{last+200}")
ws.conditional_formatting.add(f"A2:A{last+200}", FormulaRule(formula=[f"AND(A2<>\"\",COUNTIF($A$2:$A${last+200},$A2)>1)"], fill=RED))
ws.conditional_formatting.add(f"A2:R{last}", FormulaRule(formula=['$I2="Exited"'], fill=GREY))
fit(ws)
EM = lambda col: f"Employee_Master!${col}$2:${col}${last}"
JOIN, EXIT, DEPT = EM("G"), EM("O"), EM("D")

def hc(d, dept=None):
    dc = f",{DEPT},{dept}" if dept else ""
    return f'(COUNTIFS({JOIN},"<="&{d}{dc})-COUNTIFS({JOIN},"<="&{d},{EXIT},"<="&{d}{dc}))'

# --------------------------------------------------------- Requisitions + Recruitment (Module 2)
wq = wb.create_sheet("Requisitions"); a, b = put_df(wq, req)
wq.cell(1, 11, "Open Vacancies").font = font(bold=True, color="FFFFFF"); wq.cell(1, 11).fill = HDR
for r in range(2, len(req) + 2):
    wq.cell(r, 11, f'=IF(H{r}="Open",D{r}-I{r},0)').font = font()
    for col in "FGJ": wq[f"{col}{r}"].number_format = DATE
wq.freeze_panes = "B2"; wq.auto_filter.ref = f"A1:K{len(req)+1}"; fit(wq)
wr = wb.create_sheet("Recruitment_Tracker"); put_df(wr, cand); rl = len(cand) + 1
wr.cell(1, 19, "Time To Hire (days)").font = font(bold=True, color="FFFFFF"); wr.cell(1, 19).fill = HDR
for r in range(2, rl + 1):
    wr.cell(r, 19, f'=IF(AND(ISNUMBER(N{r}),ISNUMBER(G{r})),N{r}-G{r},"")').font = font()
    for col in "GHIJKLMNO": wr[f"{col}{r}"].number_format = DATE
wr.freeze_panes = "C2"; wr.auto_filter.ref = f"A1:S{rl}"; fit(wr)
dv = DataValidation(type="list", formula1='"In Progress,Rejected,Offer Issued,Offer Accepted,Offer Declined,Did Not Join,Position Filled,Joined"')
wr.add_data_validation(dv); dv.add(f"R2:R{rl+300}")
RT = lambda col: f"Recruitment_Tracker!${col}$2:${col}${rl}"

wsu = wb.create_sheet("Recruitment_Summary"); title(wsu, "Recruitment pipeline summary", "Counts and rates are formulas on Recruitment_Tracker. Offer Acceptance Rate = Accepted Offers / Total Offers x 100.")
hdr(wsu, 4, ["Stage #", "Stage", "Candidates reached", "Conversion from previous stage (%)", "Cumulative of applicants (%)"])
for i, (kno, name) in enumerate(STAGES.items()):
    r = 5 + i
    wsu.cell(r, 1, kno); wsu.cell(r, 2, name)
    wsu.cell(r, 3, f'=COUNTIF({RT("P")},">="&A{r})')
    wsu.cell(r, 4, "" if i == 0 else f"=IFERROR(C{r}/C{r-1}*100,\"\")").number_format = PCT
    wsu.cell(r, 5, f"=IFERROR(C{r}/$C$5*100,\"\")").number_format = PCT
table_style(wsu, 5, 13, 1, 5)
wsu["A15"] = "Stages 1-2 (Job requisition, Job advertisement) are tracked per requisition on the Requisitions sheet."; wsu["A15"].font = font(italic=True, color="595959")
wsu["A17"] = "Offer acceptance rate (%)"; wsu["A17"].font = font(bold=True)
wsu["C17"] = "=IFERROR(C12/C11*100,\"\")"; wsu["C17"].number_format = PCT
wsu["A18"] = "Average time-to-hire (days, application to offer acceptance)"; wsu["A18"].font = font(bold=True)
wsu["C18"] = f"=IFERROR(AVERAGE({RT('S')}),\"\")"; wsu["C18"].number_format = N1
hdr(wsu, 21, ["Source", "Applications", "Offers", "Accepted", "Offer acceptance rate (%)", "Application to accepted (%)", "Avg time-to-hire (days)"])
srcs = ["Referral", "LinkedIn", "Job Portal", "Campus Hiring", "Company Website"]
for i, s in enumerate(srcs):
    r = 22 + i
    wsu.cell(r, 1, s)
    wsu.cell(r, 2, f"=COUNTIF({RT('F')},A{r})")
    wsu.cell(r, 3, f'=COUNTIFS({RT("F")},A{r},{RT("P")},">=9")')
    wsu.cell(r, 4, f'=COUNTIFS({RT("F")},A{r},{RT("P")},">=10")')
    wsu.cell(r, 5, f'=IFERROR(D{r}/C{r}*100,"")').number_format = PCT
    wsu.cell(r, 6, f'=IFERROR(D{r}/B{r}*100,"")').number_format = PCT
    wsu.cell(r, 7, f'=IFERROR(AVERAGEIFS({RT("S")},{RT("F")},A{r}),"")').number_format = N1
table_style(wsu, 22, 26, 1, 7); fit(wsu, maxw=40); wsu.column_dimensions["A"].width = 30

# -------------------------------------------------- Onboarding / Offboarding / trackers (Module 3)
def checklist(name, ttl, tasks, owners, timing, sample_status):
    w = wb.create_sheet(name); title(w, ttl, "Edit the blue Status / Date / Remarks cells (Status has a dropdown). HR coordinates; IT, Finance and Managers own their execution steps.")
    hdr(w, 4, ["#", "Task", "Responsible", "Timing (days vs. " + ("joining" if "On" in name else "last working day") + ")", "Status", "Completed on", "Remarks"])
    for i, (t, o, tm) in enumerate(zip(tasks, owners, timing)):
        r = 5 + i
        for j, v in enumerate([i + 1, t, o, tm]): w.cell(r, 1 + j, v).font = font()
        w.cell(r, 5, sample_status[i]).font = font(color="0000FF")
        for c in (5, 6, 7): w.cell(r, c).fill = INP
        w.cell(r, 6).number_format = DATE
    dv = DataValidation(type="list", formula1='"Pending,In Progress,Complete,Overdue,N/A"'); w.add_data_validation(dv); dv.add("E5:E40")
    table_style(w, 5, 4 + len(tasks), 1, 7); fit(w, maxw=44)
    w.conditional_formatting.add("E5:E40", CellIsRule(operator="equal", formula=['"Complete"'], fill=GRN))
    w.conditional_formatting.add("E5:E40", CellIsRule(operator="equal", formula=['"Overdue"'], fill=RED))
    return w
ON = [("Offer letter issued", "HR", -7), ("Required documents collected", "HR", 0), ("Employee information entered", "HR", 1), ("Email account created", "IT", 0),
      ("Laptop assigned", "IT", 1), ("Team introduction", "Manager", 2), ("Company orientation", "HR", 3), ("Policy acknowledgement", "Employee", 5), ("Probation review scheduled", "HR/Manager", 14)]
OFF = [("Resignation received", "HR", -30), ("Resignation acknowledgement", "HR", -29), ("Notice period tracking", "HR", -1), ("Exit interview", "HR", -3),
       ("Knowledge transfer", "Manager", -2), ("Company assets returned", "IT/Admin", 0), ("Access revocation coordination", "IT", 0),
       ("Final clearance (dues & settlement)", "Finance/HR", 3), ("Employee record updated", "HR", 4)]
checklist("Onboarding_Checklist", "Employee onboarding checklist (template)", *zip(*[(t, o, d) for t, o, d in ON]) and ([x[0] for x in ON], [x[1] for x in ON], [x[2] for x in ON], ["Complete"] + ["Pending"] * 8))
checklist("Offboarding_Checklist", "Employee offboarding checklist (template)", [x[0] for x in OFF], [x[1] for x in OFF], [x[2] for x in OFF], ["Complete", "Complete"] + ["Pending"] * 7)

won = wb.create_sheet("Onboarding_Tasks"); on = data["onboarding_tasks"]; put_df(won, on); won.freeze_panes = "A2"; won.auto_filter.ref = f"A1:G{len(on)+1}"; fit(won)
for r in range(2, len(on) + 2):
    for col in "EF": won[f"{col}{r}"].number_format = DATE
wof = wb.create_sheet("Offboarding_Tasks"); of = data["offboarding_tasks"]; put_df(wof, of); wof.freeze_panes = "A2"; wof.auto_filter.ref = f"A1:G{len(of)+1}"; fit(wof)
for r in range(2, len(of) + 2):
    for col in "EF": wof[f"{col}{r}"].number_format = DATE
ON_R = lambda c: f"Onboarding_Tasks!${c}$2:${c}${len(on)+1}"

wj = wb.create_sheet("Joining_Tracker"); title(wj, "Employee joining tracker (joiners since 1 Sep 2026)", "Task counts are formulas on Onboarding_Tasks.")
join = emp[emp.joining_date >= ATT_START].sort_values("joining_date")[["employee_id", "employee_name", "department", "designation", "reporting_manager", "joining_date"]]
hdr(wj, 4, ["Employee ID", "Name", "Department", "Designation", "Manager", "Joining date", "Tasks complete", "Total tasks", "Completion (%)", "Overdue tasks"])
for i, row in enumerate(join.itertuples(index=False), 5):
    for j, v in enumerate(row): wj.cell(i, 1 + j, v.to_pydatetime() if isinstance(v, pd.Timestamp) else v).font = font()
    wj.cell(i, 6).number_format = DATE
    wj.cell(i, 7, f'=COUNTIFS({ON_R("A")},A{i},{ON_R("G")},"Complete")'); wj.cell(i, 8, f'=COUNTIFS({ON_R("A")},A{i})')
    wj.cell(i, 9, f'=IFERROR(G{i}/H{i}*100,"")').number_format = PCT; wj.cell(i, 10, f'=COUNTIFS({ON_R("A")},A{i},{ON_R("G")},"Overdue")')
wj.conditional_formatting.add(f"J5:J{4+len(join)}", CellIsRule(operator="greaterThan", formula=["0"], fill=RED))
wj.freeze_panes = "C5"; fit(wj)

wp = wb.create_sheet("Probation_Tracker"); title(wp, "Probation monitoring tracker", "Days remaining is measured to the reporting-period end date on HR_Dashboard. Mark 'Review scheduled?' once the manager meeting is booked.")
pr = emp[emp.employment_status == "Probation"].sort_values("probation_end_date")[["employee_id", "employee_name", "department", "reporting_manager", "joining_date", "probation_end_date"]]
hdr(wp, 4, ["Employee ID", "Name", "Department", "Manager", "Joining date", "Probation end", "Days remaining", "Suggested action", "Review scheduled? (Y/N)"])
for i, row in enumerate(pr.itertuples(index=False), 5):
    for j, v in enumerate(row): wp.cell(i, 1 + j, v.to_pydatetime() if isinstance(v, pd.Timestamp) else v).font = font()
    for c in (5, 6): wp.cell(i, c).number_format = DATE
    wp.cell(i, 7, f"=F{i}-{E}")
    wp.cell(i, 8, f'=IF(G{i}<0,"Review overdue",IF(G{i}<=30,"Schedule review now",IF(G{i}<=45,"Remind manager","On track")))')
    wp.cell(i, 9).fill = INP; wp.cell(i, 9).font = font(color="0000FF")
dv = DataValidation(type="list", formula1='"Y,N"'); wp.add_data_validation(dv); dv.add(f"I5:I{4+len(pr)+50}")
wp.conditional_formatting.add(f"H5:H{4+len(pr)}", CellIsRule(operator="equal", formula=['"Schedule review now"'], fill=RED))
wp.freeze_panes = "C5"; fit(wp)

# ------------------------------------------------------------- Attendance & leave (Module 4)
att = data["attendance"]
org = k.attendance_monthly(att, emp, by=None); dep = k.attendance_monthly(att, emp, "department")
wa = wb.create_sheet("Attendance_Monthly"); title(wa, "Monthly attendance summary (Sep-Nov 2026)", "Aggregated from 27,965 daily records (data/attendance.csv). Rates are formulas. Late arrivals / absences need context - they are not misconduct by default.")
H = ["Month", "Employees", "Scheduled days", "Days present", "Late arrivals", "Unplanned absences", "Leave days", "Attendance rate (%) = present / scheduled",
     "Late rate (% of present days)", "Attendance excl. approved leave (%)"]
hdr(wa, 4, H)
for i, r_ in enumerate(org.itertuples(index=False)):
    r = 5 + i
    for j, v in enumerate([r_.month, r_.employees, r_.scheduled_days, r_.days_present, r_.late_arrivals, r_.unplanned_absences, r_.leave_days]):
        wa.cell(r, 1 + j, int(v) if j else v).font = font()
for r in range(5, 9):
    if r == 8:
        wa.cell(8, 1, "Total").font = font(bold=True)
        for c in range(3, 8): wa.cell(8, c, f"=SUM({L(c)}5:{L(c)}7)").font = font(bold=True)
        wa.cell(8, 2, "=MAX(B5:B7)")
    wa.cell(r, 8, f'=IFERROR(D{r}/C{r}*100,"")').number_format = PCT
    wa.cell(r, 9, f'=IFERROR(E{r}/D{r}*100,"")').number_format = PCT
    wa.cell(r, 10, f'=IFERROR(D{r}/(C{r}-G{r})*100,"")').number_format = PCT
table_style(wa, 5, 8, 1, 10)
wa["A11"] = "Department-wise monthly report"; wa["A11"].font = font(bold=True, size=12)
hdr(wa, 12, ["Month", "Department"] + H[1:])
dep = dep.sort_values(["month", "department"]).reset_index(drop=True)
for i, r_ in enumerate(dep.itertuples(index=False)):
    r = 13 + i
    for j, v in enumerate([r_.month, r_.department, r_.employees, r_.scheduled_days, r_.days_present, r_.late_arrivals, r_.unplanned_absences, r_.leave_days]):
        wa.cell(r, 1 + j, int(v) if isinstance(v, (np.integer,)) else v).font = font()
    wa.cell(r, 9, f'=IFERROR(E{r}/D{r}*100,"")').number_format = PCT
    wa.cell(r, 10, f'=IFERROR(F{r}/E{r}*100,"")').number_format = PCT
    wa.cell(r, 11, f'=IFERROR(E{r}/(D{r}-H{r})*100,"")').number_format = PCT
dlast = 12 + len(dep); table_style(wa, 13, dlast, 1, 11)
wa.auto_filter.ref = f"A12:K{dlast}"; fit(wa, maxw=24); wa.row_dimensions[4].height = 45; wa.row_dimensions[12].height = 45

wl = wb.create_sheet("Leave_Summary"); title(wl, "Leave summary and utilisation", "Entitlements are policy ASSUMPTIONS (blue cells) - replace with your company policy. Maternity leave is reported separately.")
by_type, ldept, _ = k.leave_utilization(att, emp)
wl["A4"] = "Annual leave (days/yr)"; wl["B4"] = LEAVE_ENTITLEMENT["Annual Leave"]; wl["A5"] = "Sick leave (days/yr)"; wl["B5"] = LEAVE_ENTITLEMENT["Sick Leave"]
wl["A6"] = "Casual leave (days/yr)"; wl["B6"] = LEAVE_ENTITLEMENT["Casual Leave"]
wl["A7"] = "Window length (months)"; wl["B7"] = f"=(DATE(2026,11,30)-DATE(2026,9,1))/30.4375"; wl["B7"].number_format = N2
wl["A8"] = "Pro-rated entitlement per employee (days)"; wl["B8"] = "=(B4+B5+B6)*B7/12"; wl["B8"].number_format = N2
for r in (4, 5, 6): wl[f"B{r}"].font = font(color="0000FF"); wl[f"B{r}"].fill = INP
for r in range(4, 9): wl[f"A{r}"].font = font()
hdr(wl, 11, ["Leave type", "Leave days (Sep-Nov)"])
for i, r_ in enumerate(by_type.itertuples(index=False)): wl.cell(12 + i, 1, r_.leave_type); wl.cell(12 + i, 2, int(r_.leave_days))
hdr(wl, 19, ["Department", "Employees in window", "Leave days (excl. maternity)", "Leave utilisation (%)"])
for i, r_ in enumerate(ldept.itertuples(index=False)):
    r = 20 + i
    wl.cell(r, 1, r_.department); wl.cell(r, 2, int(r_.employees)); wl.cell(r, 3, int(r_.leave_days_excl_maternity))
    wl.cell(r, 4, f"=IFERROR(C{r}/(B{r}*$B$8)*100,\"\")").number_format = PCT
tr = 20 + len(ldept)
wl.cell(tr, 1, "Total").font = font(bold=True); wl.cell(tr, 2, f"=SUM(B20:B{tr-1})"); wl.cell(tr, 3, f"=SUM(C20:C{tr-1})")
wl.cell(tr, 4, f"=IFERROR(C{tr}/(B{tr}*$B$8)*100,\"\")").number_format = PCT
LEAVE_TOTAL = f"Leave_Summary!$D${tr}"; table_style(wl, 20, tr, 1, 4); fit(wl, maxw=40); wl.column_dimensions["A"].width = 40

# ---------------------------------------------------------------- Engagement (Module 5)
sv = data["survey"]
wsd = wb.create_sheet("Survey_Data"); put_df(wsd, sv); sl = len(sv) + 1
wsd.cell(1, 11, "Engagement (avg Q1-Q6)").font = font(bold=True, color="FFFFFF"); wsd.cell(1, 11).fill = HDR
for r in range(2, sl + 1): wsd.cell(r, 11, f"=AVERAGE(E{r}:J{r})").number_format = N2
wsd.freeze_panes = "A2"; fit(wsd, maxw=22)
SD = lambda c: f"Survey_Data!${c}$2:${c}${sl}"
we = wb.create_sheet("Engagement_Summary"); title(we, "Employee engagement summary (anonymous survey, 5-point Likert, Oct 2026)",
    "Departments with fewer than 10 respondents are suppressed to protect anonymity. Survey results show association, not causation.")
hdr(we, 4, ["Department", "Respondents", "Engagement score", "Manager support", "Role clarity", "Learning & development", "Communication", "Feel valued", "Recommend", "L&D gap vs org"])
cols = {"C": "K", "D": "E", "E": "F", "F": "G", "G": "H", "H": "I", "I": "J"}
for i, d in enumerate(DEPARTMENTS):
    r = 5 + i
    we.cell(r, 1, d); we.cell(r, 2, f"=COUNTIF({SD('C')},A{r})")
    for tgt, src in cols.items():
        we[f"{tgt}{r}"] = f'=IF($B{r}<10,"n<10",AVERAGEIFS({SD(src)},{SD("C")},$A{r}))'; we[f"{tgt}{r}"].number_format = N2
    we[f"J{r}"] = f'=IF($B{r}<10,"n<10",F{r}-$F$15)'; we[f"J{r}"].number_format = '+0.00;-0.00;0.00'
we["A15"] = "Organisation"; we["A15"].font = font(bold=True); we["B15"] = f"=COUNTA({SD('A')})"
for tgt, src in cols.items(): we[f"{tgt}15"] = f"=AVERAGE({SD(src)})"; we[f"{tgt}15"].number_format = N2; we[f"{tgt}15"].font = font(bold=True)
table_style(we, 5, 15, 1, 10)
we.conditional_formatting.add("J5:J14", CellIsRule(operator="lessThan", formula=["-0.15"], fill=RED))
we["A17"] = "Reading guide: red = learning & development at least 0.15 below the organisation average (Training Needs Analysis signal). Check with focus groups before acting."
we["A17"].font = font(italic=True, color="595959"); fit(we, maxw=26); we.column_dimensions["A"].width = 24; we.row_dimensions[4].height = 32

# ------------------------------------------------------------ Performance & learning (Module 6)
wpf = wb.create_sheet("Performance_Reviews"); rv = data["performance_reviews"]; put_df(wpf, rv); fit(wpf); wpf.freeze_panes = "B2"; wpf.auto_filter.ref = f"A1:I{len(rv)+1}"
for r in range(2, len(rv) + 2):
    for col in "CI": wpf[f"{col}{r}"].number_format = DATE
wg = wb.create_sheet("Goals_KPIs_KRAs"); gl = data["goals"]; put_df(wg, gl); fit(wg, maxw=50); wg.freeze_panes = "C2"; wg.auto_filter.ref = f"A1:L{len(gl)+1}"
for r in range(2, len(gl) + 2): wg[f"K{r}"].number_format = DATE
wta = wb.create_sheet("Training_Attendance"); ta = data["training_attendance"]; put_df(wta, ta); fit(wta); wta.freeze_panes = "A2"; wta.auto_filter.ref = f"A1:C{len(ta)+1}"
wt = wb.create_sheet("Training_Calendar"); ts = data["training_sessions"]; put_df(wt, ts); tl = len(ts) + 1
for j, t in enumerate(["Invited", "Attended", "Participation (%)"]):
    c = wt.cell(1, 9 + j, t); c.font = font(bold=True, color="FFFFFF"); c.fill = HDR
for r in range(2, tl + 1):
    wt[f"D{r}"].number_format = DATE
    wt.cell(r, 9, f"=COUNTIF(Training_Attendance!$A$2:$A${len(ta)+1},A{r})")
    wt.cell(r, 10, f'=COUNTIFS(Training_Attendance!$A$2:$A${len(ta)+1},A{r},Training_Attendance!$C$2:$C${len(ta)+1},"Y")')
    wt.cell(r, 11, f'=IF(I{r}=0,"Upcoming",J{r}/I{r}*100)').number_format = PCT
fit(wt, maxw=40); wt.freeze_panes = "B2"

# ------------------------------------------------------------ Attrition analysis (Module 7)
wat = wb.create_sheet("Attrition_Analysis"); title(wat, "Attrition analysis by department", "Attrition Rate = Employees Leaving / Average Headcount x 100; Average Headcount = (Opening + Closing) / 2. Period inputs are the blue cells.")
wat["A4"] = "Period start"; wat["B4"] = pd.Timestamp("2025-12-01").to_pydatetime(); wat["A5"] = "Period end"; wat["B5"] = AS_OF.to_pydatetime()
for r in (4, 5): wat[f"B{r}"].number_format = DATE; wat[f"B{r}"].font = font(color="0000FF"); wat[f"B{r}"].fill = INP; wat[f"A{r}"].font = font(bold=True)
hdr(wat, 7, ["Department", "Opening headcount", "Closing headcount", "Average headcount", "Employees leaving", "Attrition rate (%)"])
for i, d in enumerate(DEPARTMENTS):
    r = 8 + i
    wat.cell(r, 1, d)
    wat.cell(r, 2, "=" + hc("($B$4-1)", f"$A{r}")); wat.cell(r, 3, "=" + hc("$B$5", f"$A{r}")); wat.cell(r, 4, f"=(B{r}+C{r})/2")
    wat.cell(r, 5, f'=COUNTIFS({DEPT},$A{r},{EXIT},">="&$B$4,{EXIT},"<="&$B$5)')
    wat.cell(r, 6, f'=IFERROR(E{r}/D{r}*100,"")').number_format = PCT
tr = 8 + len(DEPARTMENTS)
wat.cell(tr, 1, "Organisation").font = font(bold=True)
for c in range(2, 6): wat.cell(tr, c, f"=SUM({L(c)}8:{L(c)}{tr-1})").font = font(bold=True)
wat.cell(tr, 6, f'=IFERROR(E{tr}/D{tr}*100,"")').number_format = PCT
table_style(wat, 8, tr, 1, 6)
wat["A21"] = "Exit reasons (all recorded exits)"; wat["A21"].font = font(bold=True, size=12)
hdr(wat, 22, ["Reason", "Exits"])
for i, rsn in enumerate(emp.exit_reason.dropna().value_counts().index):
    wat.cell(23 + i, 1, rsn); wat.cell(23 + i, 2, f"=COUNTIF({EM('Q')},A{23+i})")
fit(wat, maxw=40); wat.column_dimensions["A"].width = 38

# ------------------------------------------------------------------------ HR_Dashboard (Module 8)
title(dash, "PeoplePulse HRMS - Management Dashboard", "Synthetic data only. Change the yellow period cells and every KPI recalculates.")
dash["B4"] = "Reporting period start"; dash["B5"] = "Reporting period end (as-of)"
dash["C4"] = pd.Timestamp("2026-09-01").to_pydatetime(); dash["C5"] = AS_OF.to_pydatetime()
for r in (4, 5): dash[f"C{r}"].number_format = DATE; dash[f"C{r}"].font = font(color="0000FF", bold=True); dash[f"C{r}"].fill = INP; dash[f"B{r}"].font = font(bold=True)
hdr(dash, 7, ["KPI", "Value", "What it tells HR", "How it is calculated"], col=2)
rows = [
 ("Total employees", "=" + hc(E), "0", "Workforce size", "Employees employed on the period end date"),
 ("New joiners", f'=COUNTIFS({JOIN},">="&{S},{JOIN},"<="&{E})', "0", "Recruitment activity", "Joining date within the period"),
 ("Employee exits", f'=COUNTIFS({EXIT},">="&{S},{EXIT},"<="&{E})', "0", "Workforce movement", "Exit date within the period"),
 ("Attrition rate (period)", f'=IFERROR(C10/((' + hc(f"({S}-1)") + f'+C8)/2)*100,"")', PCT, "Employee retention", "Exits / ((opening + closing headcount) / 2) x 100"),
 ("Average tenure (years)", f'=IFERROR(AVERAGE({EM("R")}),"")', N2, "Workforce experience", "Mean tenure of employees active at period end"),
 ("Attendance rate (Sep-Nov window)", "=Attendance_Monthly!$H$8", PCT, "Attendance trends", "Days present / scheduled working days x 100"),
 ("Leave utilisation (Sep-Nov window)", f"={LEAVE_TOTAL}", PCT, "Leave patterns", "Leave days (excl. maternity) / pro-rated entitlement"),
 ("Open vacancies", f"=SUM(Requisitions!$K$2:$K${len(req)+1})", "0", "Recruitment workload", "Unfilled openings on open requisitions"),
 ("Time-to-hire (days)", f'=IFERROR(AVERAGEIFS({RT("S")},{RT("N")},">="&{S},{RT("N")},"<="&{E}),"n/a")', N1, "Recruitment efficiency", "Application to offer acceptance, for offers accepted in the period"),
 ("Engagement score (of 5)", f"=AVERAGE({SD('K')})", N2, "Employee experience", "Mean of six Likert items, Oct 2026 survey (anonymous)")]
for i, (kpi, f_, fmt, why, how) in enumerate(rows):
    r = 8 + i
    dash.cell(r, 2, kpi).font = font(bold=True); c = dash.cell(r, 3, f_); c.number_format = fmt; c.font = font(bold=True, size=12, color="1F4E79")
    c.alignment = Alignment(horizontal="center"); dash.cell(r, 4, why).font = font(); dash.cell(r, 5, how).font = font(color="595959")
table_style(dash, 8, 17, 2, 5)
dash["B20"] = "Department view (for the selected period)"; dash["B20"].font = font(bold=True, size=12)
hdr(dash, 21, ["Department", "Headcount (period end)", "Exits in period", "Attrition rate (%)"], col=2)
for i, d in enumerate(DEPARTMENTS):
    r = 22 + i
    dash.cell(r, 2, d).font = font()
    dash.cell(r, 3, "=" + hc(E, f"$B{r}")); dash.cell(r, 4, f'=COUNTIFS({DEPT},$B{r},{EXIT},">="&{S},{EXIT},"<="&{E})')
    dash.cell(r, 5, f'=IFERROR(D{r}/((' + hc(f"({S}-1)", f"$B{r}") + f'+C{r})/2)*100,"")').number_format = PCT
table_style(dash, 22, 31, 2, 5)
ch = BarChart(); ch.type = "bar"; ch.title = "Headcount by department"; ch.style = 10; ch.roundedCorners = False
ch.add_data(Reference(dash, min_col=3, min_row=21, max_row=31), titles_from_data=True); ch.set_categories(Reference(dash, min_col=2, min_row=22, max_row=31))
ch.legend = None; ch.x_axis.delete = False; ch.y_axis.delete = False; ch.height, ch.width = 10.5, 16
dash.add_chart(ch, "G7")
lc = LineChart(); lc.title = "Monthly attendance rate (%)"; lc.roundedCorners = False; lc.style = 12
lc.add_data(Reference(wa, min_col=8, min_row=4, max_row=7), titles_from_data=True); lc.set_categories(Reference(wa, min_col=1, min_row=5, max_row=7))
lc.legend = None; lc.x_axis.delete = False; lc.y_axis.delete = False; lc.y_axis.scaling.min = 90; lc.y_axis.scaling.max = 100; lc.height, lc.width = 7.5, 16
lc.series[0].marker.symbol = "circle"; lc.series[0].smooth = False
dash.add_chart(lc, "G30")
dash.column_dimensions["A"].width = 2; dash.column_dimensions["B"].width = 34; dash.column_dimensions["C"].width = 16; dash.column_dimensions["D"].width = 24; dash.column_dimensions["E"].width = 52
dash.sheet_view.showGridLines = False

# ------------------------------------------------------------------------------- Guide
g = ws0; title(g, "PeoplePulse HRMS - HR Workbook", "Employee lifecycle management and people analytics. ALL DATA IS SYNTHETIC (no real employee or company data).")
guide = [("Sheet", "Purpose", "Module"),
 ("HR_Dashboard", "10 management KPIs + charts; yellow cells set the reporting period", "8"),
 ("Employee_Master", "500-record master database with dropdowns, duplicate-ID highlighting, tenure formula", "1"),
 ("Requisitions / Recruitment_Tracker / Recruitment_Summary", "Job requisitions, candidate pipeline (stages 3-11), funnel, source performance, offer acceptance", "2"),
 ("Onboarding_Checklist / Offboarding_Checklist", "Editable process checklists with owners and status dropdowns", "3"),
 ("Joining_Tracker / Probation_Tracker", "New-joiner task completion and probation review monitoring", "3"),
 ("Onboarding_Tasks / Offboarding_Tasks", "Task-level records (HR, IT, Manager, Finance ownership)", "3"),
 ("Attendance_Monthly / Leave_Summary", "Monthly and department attendance, leave utilisation", "4"),
 ("Survey_Data / Engagement_Summary", "Anonymous Likert survey and department scores (n<10 suppressed)", "5"),
 ("Performance_Reviews / Goals_KPIs_KRAs / Training_Calendar / Training_Attendance", "Reviews, SMART goals with KRA/KPI, training sessions and attendance", "6"),
 ("Attrition_Analysis", "Attrition by department (editable period) and exit reasons", "7")]
for i, row in enumerate(guide):
    for j, v in enumerate(row):
        c = g.cell(4 + i, 1 + j, v); c.font = font(bold=(i == 0), color="FFFFFF" if i == 0 else "000000")
        if i == 0: c.fill = HDR
table_style(g, 5, 4 + len(guide) - 1, 1, 3)
notes = ["Legend: blue text on yellow = input you can edit; black = formula; grey rows in Employee_Master = exited employees; red = needs attention.",
         "Assumptions: work week Sunday-Thursday; late = check-in after 09:30; leave entitlements 18 annual / 14 sick / 10 casual days per year (edit on Leave_Summary).",
         "Attendance_Monthly values are aggregated from the daily CSV (27,965 rows) by src/attendance_analysis.py; rates on top are formulas.",
         "Late arrivals and absences are data points that need context (approved leave, shifts, emergencies), not conclusions about conduct.",
         "The survey is anonymous: no employee ID is stored, so results are reported by department and groups under 10 are suppressed.",
         "Reporting date: 30 Nov 2026."]
for i, t in enumerate(notes): g.cell(17 + i, 1, t).font = font(color="404040")
g.column_dimensions["A"].width = 68; g.column_dimensions["B"].width = 95; g.column_dimensions["C"].width = 9

order = ["Guide", "HR_Dashboard", "Employee_Master", "Requisitions", "Recruitment_Tracker", "Recruitment_Summary", "Onboarding_Checklist", "Offboarding_Checklist",
         "Joining_Tracker", "Probation_Tracker", "Onboarding_Tasks", "Offboarding_Tasks", "Attendance_Monthly", "Leave_Summary", "Survey_Data", "Engagement_Summary",
         "Performance_Reviews", "Goals_KPIs_KRAs", "Training_Calendar", "Training_Attendance", "Attrition_Analysis"]
wb._sheets = [wb[n] for n in order]
colors = {"HR_Dashboard": "C00000", "Guide": "7F7F7F"}
for w_ in wb.worksheets: w_.sheet_properties.tabColor = colors.get(w_.title, "1F4E79")
out = ROOT / "excel" / "PeoplePulse_HR_Workbook.xlsx"
wb.save(out); print("saved", out)
