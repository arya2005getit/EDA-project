"""ETL pipeline: split hospital_clean.csv into eight tables and load PostgreSQL atomically."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text
from sqlalchemy.exc import SQLAlchemyError


BASE_DIR = Path(__file__).resolve().parent
CSV_FILE, SCHEMA_FILE = BASE_DIR / "hospital_clean.csv", BASE_DIR / "schema.sql"

# Parent tables must be loaded before their dependent child tables.
TABLES = [
    "cities", "departments", "diseases", "doctors", "insurance_providers",
    "patients", "admissions", "billing",
]
IDENTITY_COLUMNS = {
    "cities": "city_id", "departments": "department_id",
    "diseases": "disease_id", "doctors": "doctor_id",
    "insurance_providers": "provider_id", "admissions": "admission_id",
}
SOURCE_COLUMNS = [
    "patient_id", "patient_name", "age", "gender", "disease", "department",
    "doctor", "admission_date", "discharge_date", "stay_days", "bill_amount",
    "insurance", "insurance_provider", "city", "payment_status",
]


def make_engine():
    """Load .env credentials, create the PostgreSQL engine, and test connectivity."""
    load_dotenv(BASE_DIR / ".env")
    required = ["PGHOST", "PGDATABASE", "PGUSER", "PGPASSWORD"]
    missing = [key for key in required if not os.getenv(key)]
    if missing:
        raise RuntimeError(
            "Database settings are missing: " + ", ".join(missing)
            + ". Copy .env.example to .env and fill in your PostgreSQL settings."
        )

    url = URL.create(
        "postgresql+psycopg2", username=os.environ["PGUSER"],
        password=os.environ["PGPASSWORD"], host=os.environ["PGHOST"],
        port=int(os.getenv("PGPORT", "5432")), database=os.environ["PGDATABASE"],
    )
    engine = create_engine(url, future=True)
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        engine.dispose()
        raise RuntimeError(
            "Could not connect to PostgreSQL. Check that the server is running "
            "and that PGHOST, PGPORT, PGDATABASE, PGUSER, and PGPASSWORD are correct.\n"
            f"Database error: {error}"
        ) from error
    print("Connected to PostgreSQL.")
    return engine


def extract_csv():
    """Read the cleaned CSV and validate its structure and patient keys."""
    print("\n=== EXTRACT ===")
    if not CSV_FILE.exists():
        raise FileNotFoundError(f"CSV file not found: {CSV_FILE}")

    data = pd.read_csv(
        CSV_FILE, dtype={"patient_id": "string"},
        parse_dates=["admission_date", "discharge_date"],
    )
    if list(data.columns) != SOURCE_COLUMNS:
        raise ValueError(f"CSV columns do not match expected columns: {list(data.columns)}")
    if len(data) != 300:
        raise ValueError(f"Expected 300 CSV rows, found {len(data)}. Nothing was loaded.")
    if data["patient_id"].isna().any() or data["patient_id"].str.strip().eq("").any():
        raise ValueError("patient_id contains a missing or blank value. Nothing was loaded.")
    if data["patient_id"].duplicated().any():
        duplicates = data.loc[data["patient_id"].duplicated(False), "patient_id"].tolist()
        raise ValueError(f"patient_id is not unique: {duplicates}. Nothing was loaded.")

    data["insurance_provider"] = data["insurance_provider"].replace(
        r"^\s*$", pd.NA, regex=True
    )
    print(f"Read {len(data)} rows. patient_id is present and unique in every row.")
    return data


def assign_sorted_ids(values):
    """Return repeatable alphabetical IDs beginning at 1."""
    return {value: i for i, value in enumerate(sorted(set(values)), 1)}


def map_required(series, lookup, description):
    """Map values to IDs and fail early if any lookup value is missing."""
    mapped = series.map(lookup)
    if mapped.isna().any():
        missing = series.loc[mapped.isna()].drop_duplicates().tolist()
        raise ValueError(f"Unmapped {description} values: {missing}")
    return mapped.astype("int64")


def transform(data):
    """Normalise the CSV into the eight database tables."""
    print("\n=== TRANSFORM ===")

    # Lookup tables and their stable IDs.
    city_ids = assign_sorted_ids(data["city"].dropna())
    cities = pd.DataFrame({"city_id": city_ids.values(), "city_name": city_ids.keys()})

    department_ids = assign_sorted_ids(data["department"].dropna())
    departments = pd.DataFrame({
        "department_id": department_ids.values(),
        "department_name": department_ids.keys(),
    })

    disease_pairs = data[["disease", "department"]].drop_duplicates()
    dept_counts = disease_pairs.groupby("disease")["department"].nunique(dropna=False)
    if not dept_counts.eq(1).all():
        invalid = dept_counts[dept_counts.ne(1)].to_dict()
        raise ValueError(f"A disease maps to more than one department: {invalid}")

    disease_names = sorted(disease_pairs["disease"].dropna().unique())
    disease_ids = {name: i for i, name in enumerate(disease_names, 1)}
    disease_to_dept = disease_pairs.drop_duplicates("disease").set_index("disease")["department"]
    diseases = pd.DataFrame({
        "disease_id": [disease_ids[name] for name in disease_names],
        "disease_name": disease_names,
        "department_id": [department_ids[disease_to_dept[name]] for name in disease_names],
    })

    doctor_ids = assign_sorted_ids(data["doctor"].dropna())
    doctors = pd.DataFrame({"doctor_id": doctor_ids.values(), "doctor_name": doctor_ids.keys()})

    provider_names = sorted(data["insurance_provider"].dropna().unique())
    provider_ids = {name: i for i, name in enumerate(provider_names, 1)}
    providers = pd.DataFrame({
        "provider_id": provider_ids.values(), "provider_name": provider_names,
    })

    # Core tables with foreign keys replacing descriptive text.
    patients = (data[["patient_id", "patient_name", "age", "gender", "city"]]
                .drop_duplicates("patient_id").sort_values("patient_id").copy())
    patients["city_id"] = map_required(patients["city"], city_ids, "city")
    patients = patients[["patient_id", "patient_name", "age", "gender", "city_id"]]
    patients["age"] = pd.to_numeric(patients["age"], errors="raise").astype("int64")

    admissions = (data[[
        "patient_id", "doctor", "disease", "admission_date",
        "discharge_date", "stay_days",
    ]].sort_values("patient_id").reset_index(drop=True).copy())
    admissions.insert(0, "admission_id", range(1, len(admissions) + 1))
    admissions["doctor_id"] = map_required(admissions["doctor"], doctor_ids, "doctor")
    admissions["disease_id"] = map_required(admissions["disease"], disease_ids, "disease")
    admissions["stay_days"] = pd.to_numeric(
        admissions["stay_days"], errors="raise"
    ).astype("int64")
    admissions = admissions[[
        "admission_id", "patient_id", "doctor_id", "disease_id",
        "admission_date", "discharge_date", "stay_days",
    ]]

    admission_lookup = dict(zip(admissions["patient_id"], admissions["admission_id"]))
    billing = data[[
        "patient_id", "insurance_provider", "bill_amount", "payment_status",
    ]].copy()
    billing["admission_id"] = map_required(billing["patient_id"], admission_lookup, "admission")
    has_provider = billing["insurance_provider"].notna()
    billing["provider_id"] = pd.Series(index=billing.index, dtype="object")
    billing.loc[has_provider, "provider_id"] = map_required(
        billing.loc[has_provider, "insurance_provider"], provider_ids, "insurance provider"
    )
    billing["bill_amount"] = pd.to_numeric(billing["bill_amount"], errors="raise")
    billing = billing[[
        "admission_id", "provider_id", "bill_amount", "payment_status",
    ]].sort_values("admission_id").reset_index(drop=True)

    tables = dict(zip(TABLES, [
        cities, departments, diseases, doctors, providers,
        patients, admissions, billing,
    ]))
    for name, frame in tables.items():
        tables[name] = frame.astype(object).where(pd.notna(frame), None)
        print(f"  Prepared '{name}': {len(frame)} rows")
    return tables


def get_table_presence(connection):
    """Return whether each required public table exists."""
    return {
        table: connection.execute(
            text("SELECT to_regclass(:table_name) IS NOT NULL"),
            {"table_name": f"public.{table}"},
        ).scalar_one()
        for table in TABLES
    }


def get_row_counts(connection):
    """Return the current row count in each required table."""
    return {
        table: connection.execute(text(f'SELECT COUNT(*) FROM "{table}"')).scalar_one()
        for table in TABLES
    }


def execute_schema(connection):
    """Split schema.sql at real semicolons, respecting quotes and line comments."""
    if not SCHEMA_FILE.exists():
        raise FileNotFoundError(f"Schema file not found: {SCHEMA_FILE}")
    print("Running schema.sql inside the load transaction.")
    source = SCHEMA_FILE.read_text(encoding="utf-8")
    statements, current = [], []
    single = double = comment = False
    i = 0

    while i < len(source):
        char = source[i]
        nxt = source[i + 1] if i + 1 < len(source) else ""

        if comment:
            current.append(char)
            if char == "\n":
                comment = False
        elif single:
            current.append(char)
            if char == "'":
                if nxt == "'":
                    current.append(nxt)
                    i += 1
                else:
                    single = False
        elif double:
            current.append(char)
            if char == '"':
                if nxt == '"':
                    current.append(nxt)
                    i += 1
                else:
                    double = False
        elif char == "-" and nxt == "-":
            current.extend((char, nxt))
            i += 1
            comment = True
        elif char in ("'", '"'):
            current.append(char)
            single = char == "'"
            double = char == '"'
        elif char == ";":
            statement = "".join(current).strip()
            if statement:
                statements.append(statement)
            current = []
        else:
            current.append(char)
        i += 1

    if single or double:
        raise ValueError("schema.sql contains an unterminated quoted value or identifier")
    tail = "".join(current).strip()
    if tail:
        statements.append(tail)

    for statement in statements:
        executable = "\n".join(
            line for line in statement.splitlines()
            if line.strip() and not line.lstrip().startswith("--")
        ).strip()
        if executable:
            connection.exec_driver_sql(statement)


def advance_identity_sequences(connection):
    """Advance explicit-ID identity sequences so future inserts do not collide."""
    for table, column in IDENTITY_COLUMNS.items():
        connection.execute(text(
            "SELECT setval(pg_get_serial_sequence(:qualified_table, :column_name), "
            f'(SELECT COALESCE(MAX("{column}"), 1) FROM "{table}"), '
            f'EXISTS (SELECT 1 FROM "{table}"))'
        ), {"qualified_table": f"public.{table}", "column_name": column})


def write_load_report(row_counts):
    """Write a Markdown summary of the latest successful load."""
    rows = "\n".join(f"| `{table}` | {count} |" for table, count in row_counts.items())
    report = (
        "# ETL and database load report\n\n"
        "## What the ETL does\n\n"
        "Reads the cleaned CSV, validates the patient key, builds lookup tables with "
        "repeatable IDs, and loads parent tables before child tables. "
        "The entire load runs in one transaction — an error rolls everything back.\n\n"
        "## Rows inserted in the latest successful load\n\n"
        "| Table | Rows inserted |\n|---|---:|\n"
        f"{rows}\n\n"
        "## Validation\n\n"
        "Validation has not run yet. After loading, run `python 04_validate_load.py`; "
        "that script updates this section with the check results.\n"
    )
    (BASE_DIR / "etl_report.md").write_text(report, encoding="utf-8")


def load_tables(engine, tables, reset=False, create_schema=False):
    """Optionally prepare the schema, then insert all eight tables atomically."""
    print("\n=== LOAD ===")
    try:
        with engine.begin() as connection:
            presence = get_table_presence(connection)
            existing = sum(presence.values())

            if create_schema:
                if existing and not reset:
                    raise RuntimeError(
                        "--create-schema will DROP existing tables via schema.sql. "
                        "Add --reset to confirm you want to replace existing data."
                    )
                execute_schema(connection)
                presence = get_table_presence(connection)

            missing = [name for name, exists in presence.items() if not exists]
            if missing:
                raise RuntimeError(
                    "Required tables are missing: " + ", ".join(missing)
                    + ". Run with --create-schema to create them."
                )

            current = get_row_counts(connection)
            if reset:
                print("--reset supplied: clearing existing rows and restarting identity counters.")
                connection.exec_driver_sql(
                    "TRUNCATE TABLE billing, admissions, patients, diseases, "
                    "insurance_providers, doctors, departments, cities "
                    "RESTART IDENTITY CASCADE"
                )
            elif any(current.values()):
                populated = {name: count for name, count in current.items() if count}
                raise RuntimeError(
                    "Tables already contain data: " + str(populated)
                    + ". Use --reset only if you intend to replace that data."
                )

            inserted = {}
            for name in TABLES:
                frame = tables[name]
                frame.to_sql(
                    name, con=connection, if_exists="append", index=False,
                    method="multi", chunksize=500,
                )
                inserted[name] = len(frame)
                print(f"  Inserted {inserted[name]} rows into '{name}'.")

            advance_identity_sequences(connection)

        print("Transaction committed successfully.")
        write_load_report(inserted)
        print(f"Load report written to {BASE_DIR / 'etl_report.md'}")
        return inserted
    except Exception as error:
        print(f"Load failed; the transaction was rolled back. Reason: {error}")
        raise


def main():
    parser = argparse.ArgumentParser(
        description="Split and load hospital_clean.csv into PostgreSQL."
    )
    parser.add_argument(
        "--reset", action="store_true",
        help="Clear existing rows before loading. Required if tables already have data.",
    )
    parser.add_argument(
        "--create-schema", action="store_true",
        help="Run schema.sql before loading (add --reset if tables already exist).",
    )
    args = parser.parse_args()

    data = extract_csv()
    tables = transform(data)
    engine = make_engine()
    try:
        load_tables(engine, tables, reset=args.reset, create_schema=args.create_schema)
    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        raise SystemExit(f"ETL stopped: {error}") from error
