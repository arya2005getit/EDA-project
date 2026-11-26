# ETL and database load report

## What the ETL does

It reads the cleaned CSV, checks the patient key, builds lookup tables with repeatable IDs, and loads parent tables before their child tables. The load uses one database transaction, so an error rolls back the whole load.

## Rows inserted in the latest successful load

| Table | Rows inserted |
|---|---:|
| `cities` | 5 |
| `departments` | 8 |
| `diseases` | 10 |
| `doctors` | 8 |
| `insurance_providers` | 5 |
| `patients` | 300 |
| `admissions` | 300 |
| `billing` | 300 |

## Validation

Overall result: **ALL CHECKS PASSED**. Round-trip mismatched rows: **0**.

| Check | Result | Details |
|---|---|---|
| cities row count | PASS | expected 5, found 5 |
| departments row count | PASS | expected 8, found 8 |
| diseases row count | PASS | expected 10, found 10 |
| doctors row count | PASS | expected 8, found 8 |
| insurance_providers row count | PASS | expected 5, found 5 |
| patients row count | PASS | expected 300, found 300 |
| admissions row count | PASS | expected 300, found 300 |
| billing row count | PASS | expected 300, found 300 |
| no orphans: patients.city_id -> cities.city_id | PASS | orphan rows: 0 |
| no orphans: diseases.department_id -> departments.department_id | PASS | orphan rows: 0 |
| no orphans: admissions.patient_id -> patients.patient_id | PASS | orphan rows: 0 |
| no orphans: admissions.doctor_id -> doctors.doctor_id | PASS | orphan rows: 0 |
| no orphans: admissions.disease_id -> diseases.disease_id | PASS | orphan rows: 0 |
| no orphans: billing.admission_id -> admissions.admission_id | PASS | orphan rows: 0 |
| no orphans: billing.provider_id -> insurance_providers.provider_id | PASS | orphan rows: 0 |
| total bill amount | PASS | CSV 39150169.00; database 39150169.00 |
| Paid payment count | PASS | CSV 157; database 157 |
| Pending payment count | PASS | CSV 143; database 143 |
| uninsured bills match CSV insurance = No | PASS | CSV 154; database 154 |
| round trip matches all 15 CSV fields | PASS | mismatched rows: 0 |
