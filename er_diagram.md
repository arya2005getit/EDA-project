# Entity relationship diagram

One row in `patients` can connect to many admissions over time. Each admission has one disease and one doctor, and each disease belongs to one department. A bill is linked one-to-one with its admission; its insurance provider is optional.

```mermaid
erDiagram
    CITIES ||--o{ PATIENTS : "patient lives in"
    DEPARTMENTS ||--o{ DISEASES : "department treats"
    PATIENTS ||--o{ ADMISSIONS : "patient has"
    DOCTORS ||--o{ ADMISSIONS : "doctor handles"
    DISEASES ||--o{ ADMISSIONS : "disease recorded for"
    ADMISSIONS ||--o| BILLING : "admission billed by"
    INSURANCE_PROVIDERS ||--o{ BILLING : "provider covers"

    CITIES {
        bigint city_id PK
        varchar city_name UK
    }
    DEPARTMENTS {
        bigint department_id PK
        varchar department_name UK
    }
    DISEASES {
        bigint disease_id PK
        varchar disease_name UK
        bigint department_id FK
    }
    DOCTORS {
        bigint doctor_id PK
        varchar doctor_name UK
    }
    INSURANCE_PROVIDERS {
        bigint provider_id PK
        varchar provider_name UK
    }
    PATIENTS {
        varchar patient_id PK
        varchar patient_name
        smallint age
        varchar gender
        bigint city_id FK
    }
    ADMISSIONS {
        bigint admission_id PK
        varchar patient_id FK
        bigint doctor_id FK
        bigint disease_id FK
        date admission_date
        date discharge_date
        integer stay_days
    }
    BILLING {
        bigint bill_id PK
        bigint admission_id FK, UK
        bigint provider_id FK
        numeric bill_amount
        varchar payment_status
    }
```

The database allows an admission to have no bill while it is being recorded, hence `ADMISSIONS ||--o| BILLING`. When a bill exists, its unique `admission_id` means it belongs to exactly one admission. `provider_id` in billing is optional for uninsured patients.
