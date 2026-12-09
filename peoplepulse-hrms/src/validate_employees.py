"""Module 1 - Employee master data validation.
Checks missing fields, duplicate IDs/people, format errors, date logic and status consistency.
Usage:  python src/validate_employees.py [path_to_csv]      (default: data/employees_raw_dirty.csv)"""
import re, sys
import pandas as pd
from common import *

REQUIRED = ["employee_id", "employee_name", "department", "designation", "employment_type", "joining_date",
            "reporting_manager", "employment_status", "work_location", "email", "phone"]
ID_RE = re.compile(r"^EMP-\d{3,4}$")
EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")
PHONE_RE = re.compile(r"^\+8801\d{9}$")

def validate(df: pd.DataFrame, as_of=AS_OF) -> pd.DataFrame:
    df = df.copy()
    df["line_no"] = df.index + 2                                     # CSV line number (header = line 1)
    issues = []
    def add(mask, rule, severity, detail=""):
        for r in df[mask].itertuples():
            issues.append(dict(csv_row=r.line_no, employee_id=r.employee_id, rule=rule, severity=severity,
                               detail=detail if isinstance(detail, str) else detail(r)))
    for c in REQUIRED:                                              # 1. missing fields
        add(df[c].isna() | (df[c].astype(str).str.strip() == ""), "Missing required field", "High", f"'{c}' is empty")
    add(df.employee_id.notna() & ~df.employee_id.astype(str).str.match(ID_RE), "Invalid employee ID format", "High", "Expected EMP-### ")
    dup = df.employee_id.notna() & df.employee_id.duplicated(keep=False)                   # 2. duplicates
    ident = df.drop(columns="line_no").duplicated(keep=False)
    add(dup & ident, "Duplicate employee ID (identical row)", "High", "Exact duplicate record")
    add(dup & ~ident, "Duplicate employee ID (different data)", "High", "Same ID used by different records")
    pdup = df.email.notna() & df.email.duplicated(keep=False) & ~dup
    add(pdup, "Possible duplicate person", "Medium", "Same email under different employee IDs")
    add(df.email.notna() & ~df.email.astype(str).str.match(EMAIL_RE), "Invalid email format", "Medium", lambda r: str(r.email))   # 3. formats
    add(df.phone.notna() & ~df.phone.astype(str).str.match(PHONE_RE), "Invalid phone format", "Low", "Expected +8801XXXXXXXXX")
    dept = df.department.astype(str)                                # 4. controlled vocabulary
    add(df.department.notna() & ~dept.isin(DEPARTMENTS), "Department not in approved list / inconsistent spelling", "Medium", lambda r: repr(r.department))
    jd, pe, ex = (pd.to_datetime(df[c], errors="coerce") for c in ("joining_date", "probation_end_date", "exit_date"))
    add(jd > as_of, "Joining date after reporting date", "Low", "Future joiner - confirm")        # 5. date logic
    add(pe.notna() & jd.notna() & (pe < jd), "Probation end before joining date", "High", "Date logic error")
    add(ex.notna() & jd.notna() & (ex < jd), "Exit date before joining date", "High", "Date logic error")
    st = df.employment_status.astype(str)                           # 6. status consistency
    add((st == "Active") & ex.notna(), "Status 'Active' but exit date present", "High", "Status/exit-date conflict")
    add((st == "Exited") & ex.isna(), "Status 'Exited' but no exit date", "High", "Status/exit-date conflict")
    return pd.DataFrame(issues).sort_values(["severity", "csv_row"]) if issues else pd.DataFrame(
        columns=["csv_row", "employee_id", "rule", "severity", "detail"])

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else DATA / "employees_raw_dirty.csv"
    raw = pd.read_csv(path, dtype=str)
    rep = validate(raw)
    rep.to_csv(OUT / "data_quality_report.csv", index=False)
    print(f"Records checked: {len(raw)} | issues found: {len(rep)}")
    print(rep.groupby(["severity", "rule"]).size().to_string() if len(rep) else "No issues - master data is clean.")
    print("\nDepartment-wise classification (valid values only):")
    print(raw.department.where(raw.department.isin(DEPARTMENTS)).value_counts().to_string())
    print(f"\nFull report saved to {OUT / 'data_quality_report.csv'}")
