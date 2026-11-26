# Hospital database design

## Why split the flat file?

The CSV repeats city, disease, department, doctor, and provider names on many rows. Repeated text takes space and can drift into spelling variants. Correcting a name in a single flat file means finding every admission row, and deleting an admission could also erase the only copy of a lookup value. Separate tables store each shared fact once and connect it with keys.

## Tables

| Table | What it stores | Key and important link |
|---|---|---|
| `cities` | The five city names | `city_id` is the primary key; city name is unique. |
| `departments` | The eight department names | `department_id` is the primary key; department name is unique. |
| `diseases` | The ten disease names | `disease_id` is the primary key; `department_id` points to the disease's department. |
| `doctors` | The eight doctor names | `doctor_id` is the primary key; doctor name is unique. |
| `insurance_providers` | The five provider names | `provider_id` is the primary key; provider name is unique. |
| `patients` | A person's name, age, gender, and city | Original `patient_id` is the primary key; `city_id` points to `cities`. |
| `admissions` | Dates, stay, disease, doctor, and patient for one visit | Generated `admission_id` is the primary key; three foreign keys point to the patient, doctor, and disease. |
| `billing` | Amount, payment status, and optional insurer for an admission | `bill_id` is the primary key; unique `admission_id` links one bill to one admission. `provider_id` can be NULL. |

The schema uses identity keys for lookup, admission, and bill rows. It keeps the source patient IDs as `VARCHAR`, so IDs such as `P001` stay intact. Constraints protect required values and the valid age, gender, date, stay, amount, and payment-status ranges. Foreign keys use `ON DELETE RESTRICT`: a referenced city, disease, doctor, patient, or provider cannot be deleted while another row depends on it. This prevents accidental loss of linked hospital history.

## Relationships in plain English

- One city can be linked to many patients; each patient has one city.
- One department can treat many diseases; each disease maps to one department.
- One patient can have many admissions over time; each admission belongs to one patient.
- One doctor can handle many admissions; each admission records one doctor.
- One disease can appear in many admissions; each admission records one disease.
- An admission can have zero or one bill while records are being entered; each bill belongs to exactly one admission.
- One insurance provider can appear on many bills; an uninsured bill has no provider.

## Design decisions

- **Doctors have no department column.** Profiling shows each doctor appears with all eight departments. A single department on a doctor would misrepresent those records.
- **Admissions have no department column.** Each disease maps to exactly one department, so the department can be reached by joining `admissions` to `diseases` and then `departments`. Storing it again would repeat a fact and could create disagreement.
- **Billing has no Yes/No insurance column.** A provider ID means the bill has insurance; a NULL provider means no insurance. Keeping both would allow contradictory values.
- **Patients and admissions are separate.** The current file has one admission per patient, but a person can return for future care. Keeping identity separate supports that without copying name, age, gender, and city on every visit.
- **Billing is separate from admissions.** Amount and payment status describe the bill, and the one-to-one key allows billing details to remain distinct from the clinical visit.
- **Delete behavior is RESTRICT.** Lookup and history records cannot be removed while referenced, preserving referential integrity.

## Normalization

- **First Normal Form (1NF):** Each field stores one value, and each table has a primary key. Lists of providers, diseases, or visits are not packed into one cell.
- **Second Normal Form (2NF):** Every table uses a single-column primary key, and its non-key columns describe that whole key. The patient details are kept with `patient_id`, while visit details use `admission_id`.
- **Third Normal Form (3NF):** Lookup details are kept in their own tables. For example, department name depends on disease via `disease_id`, so it is stored in `departments` and linked through `diseases`, not repeated in every admission. City and provider names are handled the same way.

## Original CSV column mapping

| Original CSV column | New location |
|---|---|
| `patient_id` | `patients.patient_id` |
| `patient_name` | `patients.patient_name` |
| `age` | `patients.age` |
| `gender` | `patients.gender` |
| `disease` | `diseases.disease_name`; referenced by `admissions.disease_id` |
| `department` | `departments.department_name`; referenced by `diseases.department_id` |
| `doctor` | `doctors.doctor_name`; referenced by `admissions.doctor_id` |
| `admission_date` | `admissions.admission_date` |
| `discharge_date` | `admissions.discharge_date` |
| `stay_days` | `admissions.stay_days` |
| `bill_amount` | `billing.bill_amount` |
| `insurance` | Removed; presence of `billing.provider_id` represents insurance |
| `insurance_provider` | `insurance_providers.provider_name`; optional `billing.provider_id` references it |
| `city` | `cities.city_name`; referenced by `patients.city_id` |
| `payment_status` | `billing.payment_status` |

No data is loaded by this step. The schema and sample queries are design artifacts only.
