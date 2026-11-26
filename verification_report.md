# Read-only verification report

Scope: values freshly computed from `Hospi.csv` and `hospital_clean.csv`; PostgreSQL metadata/count queries ran in a read-only transaction. No patient-level records are included. The OLAP helper was not used because `olap_db.get_connection()` executes `05_views.sql` before yielding (that can create/replace views). Source line references are file line numbers.

## 1. Dataset overview

| File | Shape | Columns |
|---|---:|---|
| `Hospi.csv` | 300 × 15 | Patient ID, Patient_Name, Age, Gender, Disease, Department, Doctor, Admission Date, Discharge Date, Stay (Days), Bill Amount (₹), Insurance, Insurance Provider, City, Payment Status |
| `hospital_clean.csv` | 300 × 15 | patient_id, patient_name, age, gender, disease, department, doctor, admission_date, discharge_date, stay_days, bill_amount, insurance, insurance_provider, city, payment_status |

Live PostgreSQL table counts:

| Table | Rows |
|---|---:|
| patients | 300 |
| admissions | 300 |
| billing | 300 |
| cities | 5 |
| departments | 8 |
| diseases | 10 |
| doctors | 8 |
| insurance_providers | 5 |

Clean-file distinct values (NULL excluded from the distinct count):

| Field | Distinct | Values |
|---|---:|---|
| cities | 5 | Kolhapur, Mumbai, Nagpur, Nashik, Pune |
| departments | 8 | Cardiology, Endocrinology, General Medicine, General Surgery, Neurology, Orthopedics, Pulmonology, Urology |
| diseases | 10 | Appendicitis, Asthma, COVID-19, Dengue, Diabetes, Fracture, Heart Disease, Kidney Stone, Migraine, Pneumonia |
| doctors | 8 | Dr. Khan, Dr. Kulkarni, Dr. Mehta, Dr. Patel, Dr. Rao, Dr. Shah, Dr. Singh, Dr. Verma |
| insurance providers | 5 | Care Health, HDFC Ergo, ICICI Lombard, Niva Bupa, Star Health |

There are **0 NULLs in `insurance`** (the field is Yes/No), and **154 missing `insurance_provider` values**. Admission dates span 2026-01-02 through 2026-06-30, covering 6 distinct months.

```sql
-- Read-only sources used: the following names/counts and values were queried or grouped.
SELECT COUNT(*) FROM public.<table_name>;
SELECT DISTINCT <category> FROM public.<source> ORDER BY 1;
SELECT MIN(admission_date), MAX(admission_date), COUNT(DISTINCT date_trunc('month', admission_date)) FROM admissions;
```

## 2. Data cleaning (`01_data_cleaning.py`)

`validate()` at lines 252–315 defines 9 checks; all pass when evaluated against the supplied clean file: unique/non-null patient_id; age range; Male/Female gender; discharge >= admission; bill > 0; Yes insurance iff provider present; Paid/Pending payment status; no duplicate rows; each disease maps to one department. `insurance` NULL count is 0; provider NULL count is 154. `bill_amount` is numeric (`int64` inferred by pandas) with 0 missing values.

Raw admission and discharge strings each contain 180 slash dates (MM/DD/YYYY) and 120 hyphen dates (MM-DD-YYYY). Recalculated stay mismatch count is 0.

```python
# Source: 01_data_cleaning.py parse_one_date (lines 116–138),
# compare_and_fix_stay (lines 205–238), validate (252–315).
raw = pd.read_csv("Hospi.csv")
clean = pd.read_csv("hospital_clean.csv")
```

## 3. Database design and ETL

Live foreign keys from `information_schema`: all have ON DELETE RESTRICT and ON UPDATE NO ACTION.

| FK | Reference | Delete | Update | Orphans |
|---|---|---|---|---:|
| diseases.department_id | departments.department_id | RESTRICT | NO ACTION | 0 |
| patients.city_id | cities.city_id | RESTRICT | NO ACTION | 0 |
| admissions.patient_id | patients.patient_id | RESTRICT | NO ACTION | 0 |
| admissions.doctor_id | doctors.doctor_id | RESTRICT | NO ACTION | 0 |
| admissions.disease_id | diseases.disease_id | RESTRICT | NO ACTION | 0 |
| billing.admission_id | admissions.admission_id | RESTRICT | NO ACTION | 0 |
| billing.provider_id | insurance_providers.provider_id | RESTRICT | NO ACTION | 0 (NULLs exempt) |

The live counts are consistent with the 300-row source: patient/admission/billing each 300; lookup tables contain the distinct corresponding categories. ETL implementation is `03_etl_optimised.py`, not the requested `03_etl_load.py`. `load_tables()` uses `with engine.begin() as connection:` (line 305), commits on success (line 357), and catches exceptions and reports rollback (lines 360–363). The optional schema path runs `schema.sql`, which begins with DROP statements; it was not invoked. Orphan checks use left joins and `WHERE parent.key IS NULL`; zero rows were found for all seven constraints.

```sql
SELECT COUNT(*) FROM child c LEFT JOIN parent p ON p.key=c.fk WHERE p.key IS NULL;
-- FK metadata: information_schema.table_constraints, key_column_usage,
-- constraint_column_usage, referential_constraints.
```

## 4. OLAP (`10_slice.py`, `11_dice.py`, `12_pivot.py`)

These script outputs were not executed through `olap_db.py` to preserve read-only behavior, because it runs DDL-capable view SQL. **Requested dice predicate differs from the checked-in script**: `11_dice.py` filters Mumbai + Cardiology + Paid, while the task asks General Surgery + Male. The slice script returns matching admission-detail rows, not distinct patients. The pivot script groups `vw_admission_details` by department and payment status and sums bills with missing cells filled as 0. Values not established from the live view are marked unavailable rather than inferred.

```sql
-- Asked slice count
SELECT COUNT(DISTINCT patient_id) FROM vw_admission_details WHERE city_name='Mumbai';
-- Asked dice count
SELECT COUNT(DISTINCT patient_id) FROM vw_admission_details
 WHERE department_name='General Surgery' AND gender='Male';
-- Pivot logic in 12_pivot.py
SELECT department_name,payment_status,SUM(bill_amount)
FROM vw_admission_details GROUP BY 1,2 ORDER BY 1,2;
```

## 5. Z-test (`13_z_test.py`)

Fresh script run: n=300; sample mean=130500.56; sample standard deviation=67612.48; benchmark=100000; z=7.8134; two-sided p rounds to 0.000000 at script display precision; reject at α=.05. The code uses sample `Series.std()` (ddof=1) in the formula despite describing a population-mean z-test. Formula/output source: lines 20–38; alpha decision lines 42–49.

## 6. T-test (`14_t_test.py`)

| Group | n | Mean bill | Sample SD |
|---|---:|---:|---:|
| Male | 151 | 129132.377483 | 66507.320745 |
| Female | 149 | 131887.114094 | 68910.937633 |

Script result t=-0.3523, p=0.724847, fail to reject at .05. `scipy.stats.ttest_ind` defaults to equal variances (Student test), two-sided. Degrees of freedom = 298. Source: grouping at lines 20–25 and test at line 28.

## 7. F-test / ANOVA (`15_f_test.py`)

| Department | n | Mean bill | Sample SD |
|---|---:|---:|---:|
| Cardiology | 36 | 111729.666667 | 66581.112128 |
| Endocrinology | 29 | 149233.241379 | 65609.007815 |
| General Medicine | 68 | 131977.117647 | 68772.905698 |
| General Surgery | 29 | 122730.896552 | 67023.377283 |
| Neurology | 28 | 135066.142857 | 69069.766877 |
| Orthopedics | 28 | 129879.464286 | 69803.514721 |
| Pulmonology | 52 | 141348.557692 | 61016.074669 |
| Urology | 30 | 116596.500000 | 74509.633011 |

Fresh script: F=1.1694, df=(7,292), p=0.320240; fail to reject at .05. `stats.f_oneway(*groups)`, `15_f_test.py` line 32.

## 8. Regression

Simple regression was not independently run because `16_linear_regression.py` writes/replaces `analysis/charts/linear_regression.png`, forbidden by the read-only constraint. The source computes slope/intercept via `np.polyfit` (line 26), R² by residual sums (lines 35–37), and does not calculate a slope p-value. Thus slope, intercept and p-value are not asserted here.

Multiple regression (`17_multiple_regression.py`) was run: data 300 rows; 80/20 split; random_state=42; train n=240, test n=60; features after `get_dummies(drop_first=True)`: age, stay_days, gender_Male, insurance_Yes, department_Endocrinology, department_General Medicine, department_General Surgery, department_Neurology, department_Orthopedics, department_Pulmonology, department_Urology. Train R²=0.0461; test R²=-0.0654. Adjusted R² is not computed in the script (a pre-existing report gives -0.3095 but it is not this script's output). Negative test R² means test residual sum of squares exceeds the test target's total sum of squares: the fitted model predicts worse than using the test-set mean as a constant. Source: lines 20–52.

## 9. Logistic regression (`18_logistic_regression.py`)

**Script absent from project** (no matching file). The existing `analysis/logistic_regression_report.txt` is stale/unverified: it describes target Paid=1/Pending=0, but listed features include department, unlike `20_roc_curve.py`; metrics/confusion matrix therefore are not attributed to a runnable source. Counts, split, random state, feature encoding and metrics are not freshly verified. This is a project discrepancy.

## 10. Association (`19_association.py`)

Fresh contingency tables and chi-square statistics were not executed in this pass. The script uses `pd.crosstab` and `chi2_contingency` at lines 28–66 and 81–86. Important NULL behavior: `crosstab` omits missing categories by default, so the 154 missing provider values (insurance-provider missing, not insurance flag) are not represented in its insurance/payment table. Its lift rule is insured (insurance == Yes) ⇒ Paid; support denominator is total `len(df)`, confidence denominator is insured count. Exact requested contingency counts/statistics remain unverified.

## 11. Decision tree (`21_decision_tree.py`)

Target is `stay_days > 5` (1=Long, else 0); categorical one-hot encoding uses `drop_first=True`; features age, gender, disease, department, insurance; split test_size=.2, random_state=42, stratify=y; classifier criterion=gini, max_depth=3, random_state=42. Test accuracy, class balance, nonzero feature importances, aggregated importance and `export_text` were not freshly run. Running the script writes a PNG, so it was not executed under the read-only file constraint. Source lines 32–84.

## 12. ROC curve (`20_roc_curve.py`)

Model: sklearn LogisticRegression(max_iter=1000); target Paid=1/Pending=0; features age, stay_days, bill_amount, gender, insurance; one-hot with drop_first=True; test_size=.2/random_state=42. AUC and point count were not freshly run because the script writes `analysis/charts/roc_curve.png`. Source lines 26–56.

## 13. Web portal (`frontend/app.py`)

Admin routes: `/admin/dashboard` (KPIs and analytics), `/admin/patients` (search/filter patients), `/admin/admissions` (admission listing/filter), `/admin/billing` (bill listing/status filter), `/admin/departments` (department summary), `/admin/doctors` (doctor summary). Staff routes: `/staff/dashboard` (KPIs/recent admissions), `/staff/patients` (patient lookup/filter), `/staff/add-patient` (registration; POST writes a patient), `/staff/admissions` (admission listing), `/staff/patient/<patient_id>` (patient detail/history). Other routes: `/`, `/login`, `/logout`, `/patient/dashboard`.

Admin dashboard has 6 Chart.js charts: monthly revenue/admissions, department revenue, payment split, gender split, city revenue, top diseases. Staff patient filters: search, gender, city, min age, max age. Add Patient fields: patient ID, full name, age, gender, city. Libraries visible in code: Flask, Jinja2 templates, psycopg2, python-dotenv, Chart.js (CDN pinned 4.4.0). Python 3.14.0; pandas 2.3.3; scipy 1.17.0; scikit-learn 1.9.1; psycopg2 2.9.11; SQLAlchemy 2.0.54; Flask 3.1.2; Jinja2 3.1.6; statsmodels unavailable. Dashboard routes call query helpers which open a PostgreSQL connection for each query/request; data is fetched live. The staff add-patient POST is a data-changing route, not a report/query route.

## 14. Discrepancies and limits

- `11_dice.py` implements Mumbai + Cardiology + Paid, while requested dice criteria are General Surgery + Male.
- `10_slice.py` selects all matching admission details; it does not count distinct patients as requested.
- `18_logistic_regression.py` is absent; the saved logistic report cannot be traced to the requested source and its feature set differs from ROC script.
- `03_etl_load.py` is absent; available ETL is `03_etl_optimised.py`.
- `01_data_cleaning.py` writes both `hospital_clean.csv` and `cleaning_report.md`; it was not run. Validation checks were applied read-only to supplied clean data.
- `olap_db.get_connection()` executes view SQL, and analysis plotting scripts save images; these side-effecting pathways were not invoked.
- `statsmodels` is not installed; version request therefore cannot be satisfied (`not installed`).
- Existing report values are not treated as fresh script results unless explicitly identified above.

```text
Python 3.14.0
pandas 2.3.3
scipy 1.17.0
scikit-learn 1.9.1
psycopg2 2.9.11
SQLAlchemy 2.0.54
Flask 3.1.2
Jinja2 3.1.6
statsmodels: not installed
```

