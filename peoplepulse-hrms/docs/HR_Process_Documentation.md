# HR Process Documentation - PeoplePulse HRMS

Purpose: describe how each HR process works in this project, who owns each step, and how the data supports it.
All data is synthetic. Policies below are **illustrative assumptions** (a real company's policy always takes precedence).

## 1. Roles and responsibility (RACI)
HR coordinates every lifecycle process. Other functions own the steps only they can approve or execute.

| Process step | HR | Hiring manager | IT | Finance | Employee |
|---|:-:|:-:|:-:|:-:|:-:|
| Job requisition approval | C | R | | A/C | |
| Job advertisement, screening, scheduling | R/A | C | | | |
| Technical assessment / interview | C | R | | | |
| Offer approval and issue | R/A | C | | C | |
| Document collection | R/A | | | | R |
| Email account, laptop, access | C | | R/A | | |
| Team introduction, 30-60-90 plan | C | R/A | | | |
| Probation review | R (scheduling, records) | R/A (assessment) | | | |
| Exit clearance, final settlement | R (coordination) | C | R (access, assets) | R/A (dues) | R |
R = responsible, A = accountable, C = consulted.

## 2. Employee master data (Module 1)
* One record per employee; ID format `EMP-###`; controlled lists for department, employment type, status and location.
* Validation (`src/validate_employees.py`): missing mandatory fields, duplicate IDs (identical and conflicting), possible duplicate persons (same email),
  invalid ID/email/phone formats, department spelling variants, date logic (probation or exit before joining) and status/exit-date conflicts.
* **Data confidentiality:** restrict access on a need-to-know basis; share aggregated outputs; never put real data in a public repository;
  remove personal identifiers from analytics extracts; keep survey data separate from employee identifiers.

## 3. Recruitment workflow (Module 2)
Stages: 1 Job requisition -> 2 Job advertisement -> 3 Application received -> 4 CV screening -> 5 Initial HR interview -> 6 Technical assessment ->
7 Technical interview -> 8 Final interview -> 9 Offer issued -> 10 Offer accepted -> 11 Joining.

| Activity | What good looks like |
|---|---|
| Job description | Role purpose, responsibilities, must-have vs nice-to-have skills, reporting line, location, employment type |
| CV screening criteria | Written criteria agreed with the hiring manager before screening starts; applied the same way to every candidate |
| Scheduling and communication | Acknowledge every application; confirm interview slots in writing; tell rejected candidates the outcome |
| Interview feedback | Structured form per interviewer (skills, evidence, concerns, recommendation), stored with the candidate record |
| Offer tracking | Offer date, approval, acceptance date, expected joining date, notice-period status |

Metrics: Offer Acceptance Rate = Accepted Offers / Total Offers x 100; Time-to-hire = offer acceptance date - application date; Time-to-fill = requisition
date - filled date; stage conversion; source performance (accepted offers and acceptance rate by source).

## 4. Onboarding checklist (Module 3)
| # | Task | Owner | Timing |
|---|---|---|---|
| 1 | Offer letter issued | HR | before joining |
| 2 | Required documents collected | HR | day 0 |
| 3 | Employee information entered in master data | HR | day 1 |
| 4 | Email account created | IT | day 0 |
| 5 | Laptop assigned | IT | day 1 |
| 6 | Team introduction | Manager | day 2 |
| 7 | Company orientation | HR | day 3 |
| 8 | Policy acknowledgement | Employee | day 5 |
| 9 | Probation review scheduled | HR / Manager | by day 14 |

Tracking: a task is Complete, Pending or Overdue (due date passed and not complete). Overdue items are escalated to the **task owner**, not assumed to be an HR miss.

## 5. Offboarding checklist (Module 3)
Resignation received -> acknowledgement -> notice-period tracking -> exit interview -> knowledge transfer (manager) -> assets returned (IT/Admin) ->
access revocation (IT) -> final clearance (Finance/HR) -> employee record updated (HR).
Exit-interview themes are summarised across many cases; individual comments are kept confidential.

## 6. Probation monitoring
Probation end = joining date + 3 months (assumption). The tracker shows days remaining and a suggested action: more than 45 days = on track;
31-45 = remind manager; 30 or fewer = schedule the review now; negative = review overdue. HR schedules and records; the manager assesses.

## 7. Attendance and leave (Module 4)
* Work week Sunday-Thursday; late = check-in after 09:30 (assumption); statuses Present, Late, Absent, Leave.
* Attendance Rate = Days Present / Scheduled Working Days x 100 (a second view excludes approved leave from the denominator).
* Leave entitlements (assumption): annual 18, sick 14, casual 10 days/year; maternity and unpaid leave tracked separately.
* **Interpretation rule:** a late arrival or absence is a data point, not misconduct. The anomaly report lists missed punches, very short days, repeated late arrivals
  and consecutive unplanned absences *for context review*. First step is a supportive conversation and checking approvals, shifts, remote work, health or emergencies.

## 8. Engagement survey (Module 5)
Six items on a 5-point Likert scale (1 = strongly disagree, 5 = strongly agree): manager support, role clarity, learning opportunities, internal communication,
feeling valued, recommending the workplace. Anonymous: no employee ID, results by department only, groups under 10 suppressed.
Reporting: average engagement score, department scores, manager support, learning & development and communication satisfaction.
**Evidence rule:** a survey shows association, not causation. Recommendations are phrased as options to test (e.g. a mentoring pilot) and re-measured later.

## 9. Performance and learning (Module 6)
* **KRA** (Key Result Area): the broad area of accountability. **KPI**: the measure of success within it. **SMART goal**: Specific, Measurable, Achievable, Relevant, Time-bound.
* Appraisal: a rating (1-5) with goal completion, manager feedback theme and a development plan; next review date is scheduled six months out.
* **Training Needs Analysis (TNA):** combine survey learning scores, appraisal development plans and training participation to decide where training is needed.
* Training calendar and attendance records show sessions, invited vs attended, and participation by department.

## 10. Attrition analytics (Module 7)
* Attrition Rate = Employees Leaving / Average Headcount x 100, where Average Headcount = (Opening + Closing) / 2.
* First-year attrition uses only cohorts that joined at least a year before the reporting date, so every employee has had a full year to leave.
* Engagement vs retention is examined at department level only (the survey is anonymous), with a small-n warning.
* The exploratory model is a learning exercise on synthetic data: no individual scores, gender excluded as a feature but audited, limitations documented.
  It must never be used to label or act against employees.

## 11. Reporting calendar (suggested)
| When | Report | Audience |
|---|---|---|
| Weekly | Open vacancies, onboarding overdue list, probation due list | HR team |
| Monthly | KPI dashboard and monthly HR report | HR head, department heads |
| Quarterly | Attrition, engagement pulse, training participation | Leadership |
