# PeoplePulse HRMS
### Employee Lifecycle Management & People Analytics Platform

A small, end-to-end HR operations and people-analytics system that follows the employee lifecycle: **recruitment -> onboarding -> attendance & leave ->
performance & learning -> engagement -> attrition -> offboarding**, with a management dashboard on top.

> **All data is synthetic.** 500 fictional employees generated with a fixed random seed. No real employee or company data is used or required.
> Policies (work week, late cut-off, leave entitlements, probation length) are illustrative assumptions and are listed below.

Built by **Jerin Romijah Tuli** (CSE, RUET) as a portfolio project for HR operations roles.

---

## What it demonstrates
| Skill | Evidence in this repo |
|---|---|
| HR operations | Onboarding/offboarding checklists with clear ownership (HR, IT, Manager, Finance), joining tracker, probation tracker |
| Data accuracy & confidentiality | Validation script (duplicates, missing fields, date logic), anonymous survey design, small-group suppression |
| Reporting & Excel | 21-sheet workbook with formulas, dropdowns, conditional formatting, dashboard and charts |
| Analytics (Python/SQL) | pandas pipelines, MySQL schema + views + KPI queries, attrition analysis, exploratory model with a fairness check |
| Business communication | Process documentation, sample monthly HR report with cautious, evidence-based recommendations |

## Repository layout
```
peoplepulse-hrms/
  src/                      Python (pandas, NumPy, Matplotlib, Seaborn, scikit-learn)
    common.py               paths, constants, loaders
    generate_data.py        creates all synthetic datasets (seed 42)
    validate_employees.py   Module 1  data validation and duplicate detection
    recruitment_analysis.py Module 2  funnel, time-to-hire, source performance
    attendance_analysis.py  Module 4  monthly/department summaries, anomaly flags
    engagement_analysis.py  Module 5  scores, TNA signal
    attrition_analysis.py   Module 7  attrition, tenure, charts
    attrition_model.py      Module 7+ exploratory model with limitations and fairness audit
    kpis.py                 metric functions shared by scripts, Excel and the dashboard
    build_excel.py          Module 8  Excel workbook builder (formula-driven)
    generate_monthly_report.py        sample monthly HR report
  app/streamlit_app.py      interactive dashboard
  sql/                      schema.sql, load_data.sql, queries.sql
  excel/PeoplePulse_HR_Workbook.xlsx
  data/                     generated CSVs (employees_raw_dirty.csv is a deliberately messy export for the validation demo)
  docs/                     HR_Process_Documentation.md, Sample_Monthly_HR_Report_Nov-2026.md
  outputs/                  generated reports, CSV summaries, figures
```

## Quick start
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
./run_all.sh                                            # or run the scripts in src/ one by one
streamlit run app/streamlit_app.py
```
Open `excel/PeoplePulse_HR_Workbook.xlsx` in Excel or LibreOffice (formulas calculate on open).

### MySQL
```bash
mysql --local-infile=1 -u <user> -p < sql/schema.sql
mysql --local-infile=1 -u <user> -p peoplepulse < sql/load_data.sql      # run from the project root
mysql -u <user> -p peoplepulse < sql/queries.sql
```
The schema, loader and queries were tested on MariaDB 10.11 (MySQL-compatible) and the query results match the pandas results. If your MySQL server blocks
`LOAD DATA LOCAL`, enable `local_infile` on the server and client.

## The eight modules
1. **Employee information** - master database, controlled vocabularies, duplicate and missing-field detection.
2. **Recruitment tracker** - 36 requisitions, 1,049 candidates through stages 3-11 (stages 1-2 are tracked per requisition), conversion and source analysis.
3. **Onboarding & offboarding** - 9-step checklists, joining tracker, probation tracker, task ownership.
4. **Attendance & leave** - about 28,000 daily records for Sep-Nov 2026, monthly and department reports, context-aware anomaly flags.
5. **Engagement** - anonymous 6-item Likert survey (342 responses), department scores, learning-gap signal.
6. **Performance & learning** - reviews, KRA/KPI goals with SMART statements, training calendar and attendance.
7. **Attrition analytics** - attrition, tenure, first-year exits, engagement vs retention (department level), exploratory model.
8. **Reporting** - Excel dashboard, Streamlit dashboard, SQL views, monthly report.

## KPI definitions
| KPI | Definition |
|---|---|
| Total employees | Employees employed on the period end date |
| Attrition rate | Leavers / ((Opening + Closing headcount) / 2) x 100 |
| Average tenure | Mean years of service of current employees at the period end |
| Attendance rate | Days present (on time or late) / scheduled working days x 100 |
| Leave utilisation | Leave days excluding maternity / (employees x pro-rated annual + sick + casual entitlement) x 100 |
| Open vacancies | Unfilled openings on requisitions with status Open |
| Time-to-hire | Application date to offer-acceptance date, in days |
| Offer acceptance rate | Accepted offers / total offers x 100 |
| Engagement score | Mean of the six survey items (1-5) |

## Sample findings (synthetic data, reporting date 30 Nov 2026)
* 438 active employees; 7 exits in Sep-Nov (1.6% for the quarter), 6.2% over the trailing 12 months; average tenure 2.35 years.
* Offer acceptance rate 79.1%; average time-to-hire 30.2 days; referrals had the strongest conversion (17 accepted offers from 200 applications).
* Attendance rate 94.7% (about 99% once approved leave is excluded); leave utilisation 21.9% of the pro-rated entitlement.
* Engagement 3.66 / 5. Engineering's learning & development score (3.30) is below the organisation average (3.51); a structured mentoring or training
  initiative could be piloted and re-measured. This is an association in a survey, not proof of cause.
* Exploratory model: held-out ROC AUC 0.64 with 43 exits, i.e. weak. It is reported to show method and limitations, not to predict people.

![Attrition by department](outputs/figures/attrition_by_department.png)

## Design decisions and limits (please read)
* **Context before conclusions.** Late arrivals and absences are flagged for review, never for blame. Leave, shifts, health and emergencies explain most of them.
* **Anonymous means anonymous.** The survey has no employee ID. Engagement and retention are therefore compared by department, with 10 departments only, so no strong claim is made.
* **No individual risk lists.** The attrition model outputs aggregate coefficients and a group fairness check only. Gender is excluded as a feature and audited afterwards.
  Proxies can still carry group differences, and synthetic data cannot prove real-world behaviour.
* **Synthetic relationships are built in.** The generator makes some departments, roles and ratings more likely to leave. Findings demonstrate method, not real trends.
* The recruitment tracker is a standalone ATS-style dataset and is not reconciled to the employee master (joiners there come from many sources).
* Power BI is not included. The CSVs in `data/` and the SQL views can be connected directly if you want a Power BI version.

## Assumptions to replace with real policy
Work week Sunday-Thursday - late after 09:30 - probation 3 months - leave entitlements 18 annual / 14 sick / 10 casual days per year - no public holidays
configured (`HOLIDAYS` in `src/common.py`) - notice period 30 days (full-time).

## Possible extensions
Real company policy parameters - public holiday calendar - exit-interview theme coding - a recruitment-requisition approval workflow - Power BI report on the SQL views.

## Author
Jerin Romijah Tuli - CSE, Rajshahi University of Engineering & Technology (RUET).
