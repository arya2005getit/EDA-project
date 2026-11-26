# Hospital data cleaning report

Input: `Hospi.csv` (original file left unchanged)
Output: `hospital_clean.csv`

## Problems found and actions

- Source size: 300 rows × 15 columns.
- Mixed month-first date formats were parsed using `%m-%d-%Y` and `%m/%d/%Y`; parse failures: 0.
- Currency text was stripped and converted to numeric; conversion failures: 0.
- Text trimming/capitalization and missing-provider cleanup affected 154 row(s).
- `-` in `insurance_provider` was replaced with a missing value (154 missing provider values after cleaning).
- Exact duplicate rows in source: 0; removed: 0.
- Stay length mismatches: 0.
- Stay lengths matched the date differences and were recalculated from the dates.

## Validation results

- PASS — patient_id is unique and not null
- PASS — age is between 0 and 120
- PASS — gender is only Male/Female
- PASS — discharge_date >= admission_date
- PASS — bill_amount > 0
- PASS — insurance == "Yes" iff insurance_provider is present
- PASS — payment_status is only Paid/Pending
- PASS — no fully duplicated rows
- PASS — each disease maps to exactly one department

Disease to department mapping:

- Appendicitis: General Surgery
- Asthma: Pulmonology
- COVID-19: General Medicine
- Dengue: General Medicine
- Diabetes: Endocrinology
- Fracture: Orthopedics
- Heart Disease: Cardiology
- Kidney Stone: Urology
- Migraine: Neurology
- Pneumonia: Pulmonology

## Before vs after summary

```text
                           before           after
row_count                     300             300
nulls: patient_id               0               0
nulls: patient_name             0               0
nulls: age                      0               0
nulls: gender                   0               0
nulls: disease                  0               0
nulls: department               0               0
nulls: doctor                   0               0
nulls: admission_date           0               0
nulls: discharge_date           0               0
nulls: stay_days                0               0
nulls: bill_amount              0               0
nulls: insurance                0               0
nulls: insurance_provider       0             154
nulls: city                     0               0
nulls: payment_status           0               0
dtype: patient_id          object          object
dtype: patient_name        object          object
dtype: age                  int64           int64
dtype: gender              object          object
dtype: disease             object          object
dtype: department          object          object
dtype: doctor              object          object
dtype: admission_date      object  datetime64[ns]
dtype: discharge_date      object  datetime64[ns]
dtype: stay_days            int64           int64
dtype: bill_amount         object         Float64
dtype: insurance           object          object
dtype: insurance_provider  object          object
dtype: city                object          object
dtype: payment_status      object          object
```

All validation checks passed.