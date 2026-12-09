"""Shared paths, constants and loaders for PeoplePulse HRMS.
All data in this project is SYNTHETIC. No real employee or company data is used."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "outputs"
FIG = OUT / "figures"
for _p in (DATA, OUT, FIG):
    _p.mkdir(parents=True, exist_ok=True)

AS_OF = pd.Timestamp("2026-11-30")            # reporting (snapshot) date
ATT_START = pd.Timestamp("2026-09-01")        # 3-month attendance window
ATT_END = pd.Timestamp("2026-11-30")
HOLIDAYS = []                                  # add official public holidays (Timestamps) to exclude them
WORK_WEEKDAYS = (6, 0, 1, 2, 3)               # Sun-Thu (pandas: Mon=0 ... Sun=6)
LATE_AFTER_MIN = 9 * 60 + 30                   # check-in after 09:30 counts as late (policy assumption)

DEPARTMENTS = ["Engineering", "QA", "Product & Design", "Business Analysis", "DevOps",
               "Sales & Marketing", "HR", "Finance", "Admin & Operations", "Customer Support"]

LEAVE_ENTITLEMENT = {"Annual Leave": 18, "Sick Leave": 14, "Casual Leave": 10}  # days/year (assumption)

STAGES = {3: "Application received", 4: "CV screening", 5: "Initial HR interview",
          6: "Technical assessment", 7: "Technical interview", 8: "Final interview",
          9: "Offer issued", 10: "Offer accepted", 11: "Joining"}

_DATES = {
    "employees": ["joining_date", "probation_end_date", "exit_date", "resignation_date"],
    "requisitions": ["requisition_date", "advertised_date", "filled_date"],
    "candidates": ["application_date", "cv_screening_date", "hr_interview_date", "assessment_date",
                   "tech_interview_date", "final_interview_date", "offer_date", "offer_accept_date",
                   "joining_date"],
    "onboarding_tasks": ["joining_date", "due_date"],
    "offboarding_tasks": ["exit_date", "due_date"],
    "attendance": ["date"],
    "performance_reviews": ["review_date", "next_review_date"],
    "goals": ["due_date"],
    "training_sessions": ["date"],
}

def load(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA / f"{name}.csv", parse_dates=_DATES.get(name, []), dtype={"phone": str})

def load_all() -> dict:
    names = ["employees", "requisitions", "candidates", "onboarding_tasks", "offboarding_tasks",
             "attendance", "survey", "performance_reviews", "goals", "training_sessions",
             "training_attendance"]
    return {n: load(n) for n in names}

def scheduled_days(start=ATT_START, end=ATT_END):
    return [d for d in pd.date_range(start, end)
            if d.weekday() in WORK_WEEKDAYS and d not in HOLIDAYS]
