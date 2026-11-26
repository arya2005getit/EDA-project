-- =============================================================================
-- 05_views.sql  –  Reusable views for the hospital analysis (Step 4)
-- =============================================================================
-- These views do the heavy-lifting joins once so that analysis queries stay
-- short and readable.  We only CREATE OR REPLACE here; no data is changed.
-- =============================================================================


-- -----------------------------------------------------------------------------
-- View 1: vw_admission_details
-- One wide row for every admission joining ALL eight tables.
-- NULL provider_id (= no insurance) is shown as 'Self-Pay'.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_admission_details AS
SELECT
    a.admission_id,

    -- Patient information
    p.patient_id,
    p.patient_name,
    p.age,
    p.gender,

    -- City the patient lives in
    c.city_name,

    -- Clinical information
    di.disease_name,
    dep.department_name,
    doc.doctor_name,

    -- Stay dates and duration
    a.admission_date,
    a.discharge_date,
    a.stay_days,

    -- Billing information
    b.bill_amount,
    COALESCE(ip.provider_name, 'Self-Pay') AS insurance_provider,
    b.payment_status

FROM admissions AS a
INNER JOIN patients          AS p   ON p.patient_id   = a.patient_id
INNER JOIN cities            AS c   ON c.city_id      = p.city_id
INNER JOIN diseases          AS di  ON di.disease_id  = a.disease_id
INNER JOIN departments       AS dep ON dep.department_id = di.department_id
INNER JOIN doctors           AS doc ON doc.doctor_id  = a.doctor_id
INNER JOIN billing           AS b   ON b.admission_id = a.admission_id
LEFT  JOIN insurance_providers AS ip ON ip.provider_id = b.provider_id;


-- -----------------------------------------------------------------------------
-- View 2: vw_department_summary
-- One row per department: key performance numbers rolled up.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_department_summary AS
SELECT
    dep.department_name,
    COUNT(a.admission_id)          AS total_admissions,
    SUM(b.bill_amount)             AS total_revenue,
    ROUND(AVG(b.bill_amount), 2)   AS avg_bill,
    ROUND(AVG(a.stay_days), 2)     AS avg_stay_days
FROM departments AS dep
INNER JOIN diseases   AS di ON di.department_id = dep.department_id
INNER JOIN admissions AS a  ON a.disease_id     = di.disease_id
INNER JOIN billing    AS b  ON b.admission_id   = a.admission_id
GROUP BY dep.department_name;


-- -----------------------------------------------------------------------------
-- View 3: vw_doctor_summary
-- One row per doctor: admissions, revenue, and average stay.
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_doctor_summary AS
SELECT
    doc.doctor_name,
    COUNT(a.admission_id)          AS total_admissions,
    SUM(b.bill_amount)             AS total_revenue,
    ROUND(AVG(a.stay_days), 2)     AS avg_stay_days
FROM doctors      AS doc
INNER JOIN admissions AS a ON a.doctor_id   = doc.doctor_id
INNER JOIN billing    AS b ON b.admission_id = a.admission_id
GROUP BY doc.doctor_name;
