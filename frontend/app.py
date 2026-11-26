"""
Flask frontend for Hospital Management System.
Connects to the same PostgreSQL database used by the EDA pipeline.
Two roles: Admin (full dashboard + analytics) and Staff (patient & admission lookup + add patient).
"""

import csv
import os
from datetime import datetime
from pathlib import Path
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash
from dotenv import load_dotenv
import psycopg2
import psycopg2.extras

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

app = Flask(__name__)
app.secret_key = "hospital-mgmt-secret-key-change-in-prod"


# ── DB helpers ──────────────────────────────────────────────────
def get_db():
    return psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "hospital_db"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD", ""),
    )


def query(sql, params=None):
    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(sql, params)
    rows = cur.fetchall()
    cur.close(); conn.close()
    return rows


def query_one(sql, params=None):
    rows = query(sql, params)
    return rows[0] if rows else None


# ── Auth ────────────────────────────────────────────────────────
def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if "role" not in session:
                return redirect(url_for("login"))
            if role and session["role"] != role:
                flash("Access denied.")
                return redirect(url_for("login"))
            return f(*args, **kwargs)
        return wrapped
    return decorator


# ── Root / Login / Logout ───────────────────────────────────────
@app.route("/")
def index():
    if "role" in session:
        endpoints = {
            "admin": "admin_dashboard",
            "staff": "staff_dashboard",
            "patient": "patient_dashboard",
        }
        endpoint = endpoints.get(session["role"])
        if endpoint:
            return redirect(url_for(endpoint))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        role = request.form.get("role")
        if role in ("admin", "staff", "patient"):
            session["role"] = role
            endpoints = {
                "admin": "admin_dashboard",
                "staff": "staff_dashboard",
                "patient": "patient_dashboard",
            }
            return redirect(url_for(endpoints[role]))
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/patient/dashboard")
@login_required(role="patient")
def patient_dashboard():
    csv_path = BASE_DIR / "hospital_clean.csv"
    with csv_path.open(newline="", encoding="utf-8") as csv_file:
        record = next(
            (row for row in csv.DictReader(csv_file) if row["patient_id"] == "P001"),
            None,
        )
    if record is None:
        raise RuntimeError(f"Demo patient P001 was not found in {csv_path.name}.")

    admission_date = datetime.strptime(record["admission_date"], "%Y-%m-%d")
    discharge_date = datetime.strptime(record["discharge_date"], "%Y-%m-%d")
    admission = {
        "disease": record["disease"],
        "department": record["department"],
        "doctor": record["doctor"],
        "admission_date": admission_date.strftime("%b %d, %Y"),
        "discharge_date": discharge_date.strftime("%b %d, %Y"),
        "stay_days": record["stay_days"],
    }
    patient = {
        "id": record["patient_id"],
        "name": record["patient_name"],
        "age": record["age"],
        "gender": record["gender"],
        "city": record["city"],
    }
    bill = {
        "date": admission["admission_date"],
        "description": admission["disease"],
        "amount": f"₹{float(record['bill_amount']):,.2f}",
        "insurance_provider": record["insurance_provider"] or "Self-Pay",
        "status": record["payment_status"],
    }
    return render_template(
        "patient_dashboard.html",
        patient=patient,
        admissions=[admission],
        bills=[bill],
        latest_admission=admission,
        latest_bill=bill,
    )


# ═══════════════════════════════════════════════════════════════
#  ADMIN ROUTES
# ═══════════════════════════════════════════════════════════════

@app.route("/admin/dashboard")
@login_required(role="admin")
def admin_dashboard():
    stats = {
        "total_patients":   query_one("SELECT COUNT(*) AS c FROM patients")["c"],
        "total_admissions": query_one("SELECT COUNT(*) AS c FROM admissions")["c"],
        "total_revenue":    query_one("SELECT COALESCE(SUM(bill_amount),0) AS c FROM billing")["c"],
        "avg_bill":         query_one("SELECT ROUND(AVG(bill_amount),2) AS c FROM billing")["c"],
        "avg_stay":         query_one("SELECT ROUND(AVG(stay_days),1) AS c FROM admissions")["c"],
        "pending_bills":    query_one("SELECT COUNT(*) AS c FROM billing WHERE payment_status='Pending'")["c"],
        "insured":          query_one("SELECT COUNT(*) AS c FROM billing WHERE provider_id IS NOT NULL")["c"],
    }
    dept_summary  = query("SELECT department_name, total_admissions, total_revenue, avg_bill, avg_stay_days FROM vw_department_summary ORDER BY total_revenue DESC")
    gender_split  = query("SELECT gender, COUNT(*) AS cnt FROM patients GROUP BY gender ORDER BY gender")
    payment_split = query("SELECT payment_status, COUNT(*) AS cnt, SUM(bill_amount) AS total FROM billing GROUP BY payment_status")
    monthly       = query("""
        SELECT TO_CHAR(a.admission_date,'YYYY-MM') AS month,
               COUNT(*) AS admissions, SUM(b.bill_amount) AS revenue
        FROM admissions a JOIN billing b ON b.admission_id = a.admission_id
        GROUP BY month ORDER BY month
    """)
    top_diseases  = query("""
        SELECT d.disease_name, COUNT(*) AS cnt
        FROM admissions a JOIN diseases d ON d.disease_id = a.disease_id
        GROUP BY d.disease_name ORDER BY cnt DESC LIMIT 5
    """)
    city_revenue  = query("""
        SELECT c.city_name, SUM(b.bill_amount) AS revenue
        FROM billing b JOIN admissions a ON a.admission_id = b.admission_id
        JOIN patients p ON p.patient_id = a.patient_id
        JOIN cities c ON c.city_id = p.city_id
        GROUP BY c.city_name ORDER BY revenue DESC
    """)
    return render_template("admin_dashboard.html",
        stats=stats, dept_summary=dept_summary, gender_split=gender_split,
        payment_split=payment_split, monthly=monthly, top_diseases=top_diseases,
        city_revenue=city_revenue)


@app.route("/admin/patients")
@login_required(role="admin")
def admin_patients():
    search   = request.args.get("q", "").strip()
    gender_f = request.args.get("gender", "")
    city_f   = request.args.get("city", "")
    age_min  = request.args.get("age_min", "")
    age_max  = request.args.get("age_max", "")

    sql    = """SELECT p.patient_id, p.patient_name, p.age, p.gender, c.city_name
                FROM patients p JOIN cities c ON c.city_id = p.city_id WHERE 1=1"""
    params = []
    if search:
        sql += " AND (p.patient_name ILIKE %s OR p.patient_id ILIKE %s)"
        params += [f"%{search}%", f"%{search}%"]
    if gender_f:
        sql += " AND p.gender = %s"; params.append(gender_f)
    if city_f:
        sql += " AND c.city_name = %s"; params.append(city_f)
    if age_min:
        sql += " AND p.age >= %s"; params.append(age_min)
    if age_max:
        sql += " AND p.age <= %s"; params.append(age_max)
    sql += " ORDER BY p.patient_id"

    rows   = query(sql, params or None)
    cities = query("SELECT city_name FROM cities ORDER BY city_name")
    return render_template("admin_patients.html", patients=rows, search=search,
                           gender_f=gender_f, city_f=city_f, age_min=age_min,
                           age_max=age_max, cities=cities)


@app.route("/admin/admissions")
@login_required(role="admin")
def admin_admissions():
    dept_filter   = request.args.get("dept", "")
    status_filter = request.args.get("status", "")
    doctor_filter = request.args.get("doctor", "")

    sql    = "SELECT * FROM vw_admission_details WHERE 1=1"
    params = []
    if dept_filter:
        sql += " AND department_name = %s"; params.append(dept_filter)
    if status_filter:
        sql += " AND payment_status = %s"; params.append(status_filter)
    if doctor_filter:
        sql += " AND doctor_name = %s"; params.append(doctor_filter)
    sql += " ORDER BY admission_date DESC"

    rows        = query(sql, params or None)
    departments = query("SELECT department_name FROM departments ORDER BY department_name")
    doctors     = query("SELECT doctor_name FROM doctors ORDER BY doctor_name")
    return render_template("admin_admissions.html", admissions=rows,
                           departments=departments, doctors=doctors,
                           dept_filter=dept_filter, status_filter=status_filter,
                           doctor_filter=doctor_filter)


@app.route("/admin/billing")
@login_required(role="admin")
def admin_billing():
    status_filter = request.args.get("status", "")
    if status_filter:
        rows = query("""
            SELECT v.patient_id, v.patient_name, v.disease_name, v.department_name,
                   v.bill_amount, v.insurance_provider, v.payment_status
            FROM vw_admission_details v WHERE v.payment_status = %s
            ORDER BY v.bill_amount DESC
        """, (status_filter,))
    else:
        rows = query("""
            SELECT v.patient_id, v.patient_name, v.disease_name, v.department_name,
                   v.bill_amount, v.insurance_provider, v.payment_status
            FROM vw_admission_details v ORDER BY v.bill_amount DESC
        """)
    return render_template("admin_billing.html", bills=rows, status_filter=status_filter)


@app.route("/admin/departments")
@login_required(role="admin")
def admin_departments():
    rows = query("SELECT * FROM vw_department_summary ORDER BY total_revenue DESC")
    return render_template("admin_departments.html", departments=rows)


@app.route("/admin/doctors")
@login_required(role="admin")
def admin_doctors():
    rows = query("SELECT * FROM vw_doctor_summary ORDER BY total_revenue DESC")
    return render_template("admin_doctors.html", doctors=rows)


# ═══════════════════════════════════════════════════════════════
#  STAFF ROUTES
# ═══════════════════════════════════════════════════════════════

@app.route("/staff/dashboard")
@login_required(role="staff")
def staff_dashboard():
    stats = {
        "total_patients": query_one("SELECT COUNT(*) AS c FROM patients")["c"],
        "pending_bills":  query_one("SELECT COUNT(*) AS c FROM billing WHERE payment_status='Pending'")["c"],
        "total_admissions": query_one("SELECT COUNT(*) AS c FROM admissions")["c"],
    }
    recent = query("SELECT * FROM vw_admission_details ORDER BY admission_date DESC LIMIT 10")
    return render_template("staff_dashboard.html", stats=stats, recent=recent)


@app.route("/staff/patients")
@login_required(role="staff")
def staff_patients():
    search   = request.args.get("q", "").strip()
    gender_f = request.args.get("gender", "")
    city_f   = request.args.get("city", "")
    age_min  = request.args.get("age_min", "")
    age_max  = request.args.get("age_max", "")

    sql    = """SELECT p.patient_id, p.patient_name, p.age, p.gender, c.city_name
                FROM patients p JOIN cities c ON c.city_id = p.city_id WHERE 1=1"""
    params = []
    if search:
        sql += " AND (p.patient_name ILIKE %s OR p.patient_id ILIKE %s)"
        params += [f"%{search}%", f"%{search}%"]
    if gender_f:
        sql += " AND p.gender = %s"; params.append(gender_f)
    if city_f:
        sql += " AND c.city_name = %s"; params.append(city_f)
    if age_min:
        sql += " AND p.age >= %s"; params.append(age_min)
    if age_max:
        sql += " AND p.age <= %s"; params.append(age_max)
    sql += " ORDER BY p.patient_id"

    rows   = query(sql, params or None)
    cities = query("SELECT city_name FROM cities ORDER BY city_name")
    return render_template("staff_patients.html", patients=rows, search=search,
                           gender_f=gender_f, city_f=city_f, age_min=age_min,
                           age_max=age_max, cities=cities)


@app.route("/staff/add-patient", methods=["GET", "POST"])
@login_required(role="staff")
def staff_add_patient():
    cities = query("SELECT city_id, city_name FROM cities ORDER BY city_name")
    if request.method == "POST":
        pid     = request.form.get("patient_id", "").strip().upper()
        name    = request.form.get("patient_name", "").strip()
        age     = request.form.get("age", "").strip()
        gender  = request.form.get("gender", "")
        city_id = request.form.get("city_id", "")
        if not all([pid, name, age, gender, city_id]):
            flash("All fields are required.")
            return render_template("staff_add_patient.html", cities=cities)
        try:
            conn = get_db()
            cur  = conn.cursor()
            cur.execute(
                "INSERT INTO patients (patient_id, patient_name, age, gender, city_id) VALUES (%s,%s,%s,%s,%s)",
                (pid, name, int(age), gender, int(city_id))
            )
            conn.commit(); cur.close(); conn.close()
            flash(f"Patient {name} ({pid}) added successfully!")
            return redirect(url_for("staff_patients"))
        except Exception as e:
            flash(f"Error saving patient: {e}")
    return render_template("staff_add_patient.html", cities=cities)


@app.route("/staff/admissions")
@login_required(role="staff")
def staff_admissions():
    rows = query("SELECT * FROM vw_admission_details ORDER BY admission_date DESC")
    return render_template("staff_admissions.html", admissions=rows)


@app.route("/staff/patient/<patient_id>")
@login_required(role="staff")
def staff_patient_detail(patient_id):
    patient = query_one("""
        SELECT p.patient_id, p.patient_name, p.age, p.gender, c.city_name
        FROM patients p JOIN cities c ON c.city_id = p.city_id
        WHERE p.patient_id = %s
    """, (patient_id,))
    if not patient:
        flash("Patient not found.")
        return redirect(url_for("staff_patients"))
    history = query("SELECT * FROM vw_admission_details WHERE patient_id = %s ORDER BY admission_date DESC", (patient_id,))
    return render_template("staff_patient_detail.html", patient=patient, history=history)


# ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=True, port=5000)
