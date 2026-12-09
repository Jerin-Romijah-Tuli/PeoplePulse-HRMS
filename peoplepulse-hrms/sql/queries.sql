USE peoplepulse;
-- 1. Headcount by department
SELECT * FROM v_headcount_by_department ORDER BY headcount DESC;
-- 2. Trailing-12-month attrition by department  (Leavers / ((Opening + Closing)/2) x 100)
SELECT * FROM v_attrition_12m_by_department ORDER BY attrition_rate_pct DESC;
-- 3. Average tenure of current employees (years), as of 2026-11-30
SELECT ROUND(AVG(DATEDIFF('2026-11-30', joining_date)) / 365.25, 2) AS avg_tenure_years FROM employees WHERE exit_date IS NULL;
-- 4. First-year attrition for cohorts that joined at least a year before the reporting date
-- COALESCE: employees who never left count as 0 (otherwise AVG skips NULLs and measures only the exited)
SELECT ROUND(100 * AVG(COALESCE(DATEDIFF(exit_date, joining_date) <= 365, 0)), 1) AS first_year_attrition_pct
FROM employees WHERE joining_date <= '2025-11-30';
-- 5. Recruitment: source performance and offer acceptance
SELECT * FROM v_recruitment_source_performance ORDER BY accepted DESC;
-- 6. Time-to-hire (application -> offer acceptance)
SELECT ROUND(AVG(DATEDIFF(offer_accept_date, application_date)), 1) AS avg_time_to_hire_days FROM candidates WHERE offer_accept_date IS NOT NULL;
-- 7. Open vacancies (unfilled openings on open requisitions)
SELECT SUM(openings - hires_accepted) AS open_vacancies FROM requisitions WHERE status = 'Open';
-- 8. Monthly attendance rate = days present / scheduled days
SELECT DATE_FORMAT(`date`, '%Y-%m') AS month, COUNT(*) AS scheduled_days,
       SUM(attendance_status IN ('Present','Late')) AS days_present,
       ROUND(100 * SUM(attendance_status IN ('Present','Late')) / COUNT(*), 1) AS attendance_rate_pct
FROM attendance GROUP BY month ORDER BY month;
-- 9. Department engagement (suppress groups with fewer than 10 respondents)
SELECT department, COUNT(*) AS respondents,
       ROUND((AVG(q1_manager_support)+AVG(q2_role_clarity)+AVG(q3_learning_opportunities)+AVG(q4_communication)+AVG(q5_feel_valued)+AVG(q6_recommend_workplace))/6, 2) AS engagement_score,
       ROUND(AVG(q3_learning_opportunities), 2) AS learning_dev
FROM survey_responses GROUP BY department HAVING respondents >= 10 ORDER BY engagement_score;
-- 10. Probation reviews due in the next 45 days
SELECT employee_id, department, reporting_manager, probation_end_date FROM employees
WHERE employment_status = 'Probation' AND probation_end_date BETWEEN '2026-11-30' AND DATE_ADD('2026-11-30', INTERVAL 45 DAY) ORDER BY probation_end_date;
-- 11. Overdue onboarding tasks by owner
SELECT responsible, COUNT(*) AS overdue_tasks FROM onboarding_tasks WHERE status = 'Overdue' GROUP BY responsible;
-- 12. Duplicate detection on the employee master
SELECT email, COUNT(*) AS n FROM employees GROUP BY email HAVING n > 1;
