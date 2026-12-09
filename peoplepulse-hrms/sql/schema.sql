-- PeoplePulse HRMS - MySQL 8.0 schema (synthetic data only)
CREATE DATABASE IF NOT EXISTS peoplepulse CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE peoplepulse;

DROP VIEW  IF EXISTS v_headcount_by_department, v_attrition_12m_by_department, v_recruitment_source_performance, v_onboarding_status;
DROP TABLE IF EXISTS training_attendance, training_sessions, goals, performance_reviews, survey_responses,
                     attendance, offboarding_tasks, onboarding_tasks, candidates, requisitions, employees;

CREATE TABLE employees (                       -- Module 1: employee master data
  employee_id        VARCHAR(10)  PRIMARY KEY,
  employee_name      VARCHAR(80)  NOT NULL,
  gender             ENUM('Female','Male') NOT NULL,   -- used for fairness auditing only
  department         VARCHAR(40)  NOT NULL,
  designation        VARCHAR(60)  NOT NULL,
  employment_type    ENUM('Full-time','Contract','Intern') NOT NULL,
  joining_date       DATE NOT NULL,
  reporting_manager  VARCHAR(40)  NOT NULL,
  employment_status  ENUM('Active','Probation','Exited') NOT NULL,
  probation_end_date DATE NULL,
  work_location      VARCHAR(30)  NOT NULL,
  email              VARCHAR(120) NOT NULL UNIQUE,
  phone              VARCHAR(16)  NOT NULL,
  resignation_date   DATE NULL,
  exit_date          DATE NULL,
  exit_type          VARCHAR(30)  NULL,
  exit_reason        VARCHAR(60)  NULL,
  CONSTRAINT chk_dates CHECK (probation_end_date IS NULL OR probation_end_date >= joining_date),
  CONSTRAINT chk_exit  CHECK (exit_date IS NULL OR exit_date >= joining_date),
  INDEX idx_dept (department), INDEX idx_status (employment_status), INDEX idx_join (joining_date), INDEX idx_exit (exit_date)
) ENGINE=InnoDB;

CREATE TABLE requisitions (                    -- Module 2: job requisitions
  requisition_id   VARCHAR(16) PRIMARY KEY,
  position         VARCHAR(60) NOT NULL,
  department       VARCHAR(40) NOT NULL,
  openings         TINYINT UNSIGNED NOT NULL,
  hiring_manager   VARCHAR(40) NOT NULL,
  requisition_date DATE NOT NULL,
  advertised_date  DATE NULL,
  status           ENUM('Open','Filled','Cancelled') NOT NULL,
  hires_accepted   TINYINT UNSIGNED NOT NULL DEFAULT 0,
  filled_date      DATE NULL
) ENGINE=InnoDB;

CREATE TABLE candidates (                      -- Module 2: ATS-style pipeline (stage_number 3..11)
  candidate_id        VARCHAR(10) PRIMARY KEY,
  candidate_name      VARCHAR(40) NOT NULL,
  requisition_id      VARCHAR(16) NOT NULL,
  position            VARCHAR(60) NOT NULL,
  department          VARCHAR(40) NOT NULL,
  source              VARCHAR(30) NOT NULL,
  application_date    DATE NOT NULL,
  cv_screening_date   DATE NULL, hr_interview_date DATE NULL, assessment_date DATE NULL,
  tech_interview_date DATE NULL, final_interview_date DATE NULL,
  offer_date          DATE NULL, offer_accept_date DATE NULL, joining_date DATE NULL,
  stage_number        TINYINT UNSIGNED NOT NULL,
  furthest_stage      VARCHAR(30) NOT NULL,
  status              VARCHAR(20) NOT NULL,
  FOREIGN KEY (requisition_id) REFERENCES requisitions(requisition_id),
  INDEX idx_source (source), INDEX idx_stage (stage_number)
) ENGINE=InnoDB;

CREATE TABLE onboarding_tasks (                -- Module 3
  employee_id VARCHAR(10) NOT NULL, task_no TINYINT UNSIGNED NOT NULL, task VARCHAR(60) NOT NULL,
  responsible VARCHAR(20) NOT NULL, joining_date DATE NOT NULL, due_date DATE NOT NULL,
  status ENUM('Complete','Pending','Overdue') NOT NULL,
  PRIMARY KEY (employee_id, task_no), FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
) ENGINE=InnoDB;

CREATE TABLE offboarding_tasks (
  employee_id VARCHAR(10) NOT NULL, task_no TINYINT UNSIGNED NOT NULL, task VARCHAR(60) NOT NULL,
  responsible VARCHAR(20) NOT NULL, exit_date DATE NOT NULL, due_date DATE NOT NULL,
  status ENUM('Complete','Pending','Overdue') NOT NULL,
  PRIMARY KEY (employee_id, task_no), FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
) ENGINE=InnoDB;

CREATE TABLE attendance (                      -- Module 4
  employee_id VARCHAR(10) NOT NULL, `date` DATE NOT NULL,
  check_in TIME NULL, check_out TIME NULL, working_hours DECIMAL(4,2) NULL,
  attendance_status ENUM('Present','Late','Absent','Leave') NOT NULL,
  late_arrival CHAR(1) NOT NULL, absence CHAR(1) NOT NULL,
  leave_type VARCHAR(20) NULL,
  PRIMARY KEY (employee_id, `date`), FOREIGN KEY (employee_id) REFERENCES employees(employee_id),
  INDEX idx_date (`date`)
) ENGINE=InnoDB;

CREATE TABLE survey_responses (                -- Module 5: ANONYMOUS - deliberately no employee_id
  respondent_id VARCHAR(8) PRIMARY KEY, survey_date DATE NOT NULL, department VARCHAR(40) NOT NULL, tenure_band VARCHAR(12) NOT NULL,
  q1_manager_support TINYINT NOT NULL, q2_role_clarity TINYINT NOT NULL, q3_learning_opportunities TINYINT NOT NULL,
  q4_communication TINYINT NOT NULL, q5_feel_valued TINYINT NOT NULL, q6_recommend_workplace TINYINT NOT NULL,
  CONSTRAINT chk_likert CHECK (q1_manager_support BETWEEN 1 AND 5 AND q2_role_clarity BETWEEN 1 AND 5 AND q3_learning_opportunities BETWEEN 1 AND 5
    AND q4_communication BETWEEN 1 AND 5 AND q5_feel_valued BETWEEN 1 AND 5 AND q6_recommend_workplace BETWEEN 1 AND 5)
) ENGINE=InnoDB;

CREATE TABLE performance_reviews (             -- Module 6
  employee_id VARCHAR(10) NOT NULL, review_cycle VARCHAR(10) NOT NULL, review_date DATE NOT NULL,
  rating TINYINT NOT NULL, rating_label VARCHAR(30) NOT NULL, goal_completion_pct TINYINT UNSIGNED NOT NULL,
  manager_feedback VARCHAR(100), development_plan VARCHAR(60), next_review_date DATE,
  PRIMARY KEY (employee_id, review_cycle), FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
) ENGINE=InnoDB;

CREATE TABLE goals (
  goal_id VARCHAR(8) PRIMARY KEY, employee_id VARCHAR(10) NOT NULL, review_cycle VARCHAR(10) NOT NULL, kra VARCHAR(40), kpi VARCHAR(80),
  unit VARCHAR(10), target DECIMAL(8,1), actual DECIMAL(8,1), completion_pct SMALLINT, goal_statement VARCHAR(200),
  due_date DATE, status VARCHAR(12), FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
) ENGINE=InnoDB;

CREATE TABLE training_sessions (
  session_id VARCHAR(8) PRIMARY KEY, title VARCHAR(80) NOT NULL, category VARCHAR(20), `date` DATE NOT NULL, hours TINYINT UNSIGNED,
  target_department VARCHAR(40), mandatory BOOLEAN, trainer VARCHAR(12)
) ENGINE=InnoDB;

CREATE TABLE training_attendance (
  session_id VARCHAR(8) NOT NULL, employee_id VARCHAR(10) NOT NULL, attended CHAR(1) NOT NULL,
  PRIMARY KEY (session_id, employee_id), FOREIGN KEY (session_id) REFERENCES training_sessions(session_id),
  FOREIGN KEY (employee_id) REFERENCES employees(employee_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------- views
CREATE VIEW v_headcount_by_department AS
SELECT department, COUNT(*) AS headcount FROM employees WHERE employment_status <> 'Exited' GROUP BY department;

CREATE VIEW v_attrition_12m_by_department AS            -- period 2025-12-01 .. 2026-11-30
SELECT e.department,
       SUM(e.exit_date BETWEEN '2025-12-01' AND '2026-11-30') AS leavers,
       (SUM(e.joining_date <= '2025-11-30' AND (e.exit_date IS NULL OR e.exit_date > '2025-11-30'))
        + SUM(e.joining_date <= '2026-11-30' AND (e.exit_date IS NULL OR e.exit_date > '2026-11-30'))) / 2 AS avg_headcount,
       ROUND(100 * SUM(e.exit_date BETWEEN '2025-12-01' AND '2026-11-30') /
        NULLIF((SUM(e.joining_date <= '2025-11-30' AND (e.exit_date IS NULL OR e.exit_date > '2025-11-30'))
              + SUM(e.joining_date <= '2026-11-30' AND (e.exit_date IS NULL OR e.exit_date > '2026-11-30'))) / 2, 0), 2) AS attrition_rate_pct
FROM employees e GROUP BY e.department;

CREATE VIEW v_recruitment_source_performance AS
SELECT source, COUNT(*) AS applications, SUM(stage_number >= 9) AS offers, SUM(stage_number >= 10) AS accepted,
       ROUND(100 * SUM(stage_number >= 10) / NULLIF(SUM(stage_number >= 9), 0), 1) AS offer_acceptance_rate_pct,
       ROUND(AVG(DATEDIFF(offer_accept_date, application_date)), 1) AS avg_time_to_hire_days
FROM candidates GROUP BY source;

CREATE VIEW v_onboarding_status AS
SELECT responsible, status, COUNT(*) AS tasks FROM onboarding_tasks GROUP BY responsible, status;
