#!/usr/bin/env bash
# Rebuild everything from scratch: synthetic data -> analyses -> Excel workbook -> monthly report
set -e
cd "$(dirname "$0")/src"
python generate_data.py
python validate_employees.py
python recruitment_analysis.py
python attendance_analysis.py
python engagement_analysis.py
python attrition_analysis.py
python attrition_model.py > /dev/null
python generate_monthly_report.py > /dev/null
python build_excel.py
echo "Done. Launch the dashboard with:  streamlit run app/streamlit_app.py"
