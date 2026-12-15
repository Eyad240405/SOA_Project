import re
import requests
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, request, jsonify
from config import PORT, DB_CONFIG, BILLING_URL,APPOINTMENT_URL




app = Flask(__name__)

def error_response(code,message,status):
    return jsonify({
        "error":{
            "code":code,
            "message":message
        }
        
    }),status
    
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service":"patient","status":"UP"}),200

@app.errorhandler(404)
def handle_404(e):
    return error_response("NOT_FOUND", "Resource not found", 404)


@app.errorhandler(405)
def handle_405(e):
    return error_response("VALIDATION_ERROR", "Method not allowed", 405)


@app.errorhandler(500)
def handle_500(e):
    return error_response("INTERNAL_ERROR", "Internal server error", 500)

def get_db():
    return mysql.connector.connect(**DB_CONFIG)


@app.route("/api/patients/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)
    if not data:
        return error_response("VALIDATION_ERROR", "Request body must be valid JSON", 400)

    name = str(data.get("name") or "").strip()
    email = str(data.get("email") or "").strip()
    phone = str(data.get("phone") or "").strip()
    password = str(data.get("password") or "")
    plan_code = data.get("insurance_plan_code")

    if not name:
        return error_response("VALIDATION_ERROR", "Name is required", 400)
    if "@" not in email:
        return error_response("VALIDATION_ERROR", "Email must contain @", 400)
    if not re.fullmatch(r"01\d{9}", phone):
        return error_response("VALIDATION_ERROR", "Phone must be 11 digits starting with 01", 400)
    if len(password) < 6:
        return error_response("VALIDATION_ERROR", "Password must be at least 6 characters", 400)

    

    if plan_code:
        plan_code = str(plan_code).strip()
        try:
            resp = requests.get(
                f"{BILLING_URL}/api/billing/plans/{plan_code}", timeout=3
            )
        except requests.exceptions.RequestException:
            return error_response(
                "SERVICE_UNAVAILABLE", "Billing service is unavailable", 503
            )
        if resp.status_code == 404:
            return error_response(
                "VALIDATION_ERROR", f"Insurance plan {plan_code} not found", 400
            )
        if resp.status_code != 200:
            return error_response(
                "SERVICE_UNAVAILABLE", "Billing service returned an error", 503
            )
    else:
        plan_code = None

  
    password_hash = generate_password_hash(password)

    
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO patients (name, email, phone, password_hash, insurance_plan_code) "
            "VALUES (%s, %s, %s, %s, %s)",
            (name, email, phone, password_hash, plan_code),
        )
        conn.commit()
        patient_id = cursor.lastrowid
    except mysql.connector.IntegrityError:
        return error_response("EMAIL_EXISTS", f"Email {email} is already registered", 409)
    finally:
        cursor.close()
        conn.close()

    return jsonify({
        "patient_id": patient_id,
        "name": name,
        "email": email,
        "phone": phone,
        "insurance_plan_code": plan_code,
        "completed_visits": 0,
    }), 201 
    
    
##login 
    
@app.route("/api/patients/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)
    if not data:
        return error_response("VALIDATION_ERROR", "Request body must be valid JSON", 400)

    email = str(data.get("email") or "").strip()
    password = str(data.get("password") or "")

    if not email or not password:
        return error_response("VALIDATION_ERROR", "Email and password are required", 400)

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT patient_id, name, password_hash FROM patients WHERE email = %s",
            (email,),
        )
        patient = cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

    if patient is None or not check_password_hash(patient["password_hash"], password):
        return error_response("INVALID_CREDENTIALS", "Invalid email or password", 401)

    return jsonify({"patient_id": patient["patient_id"], "name": patient["name"]}), 200


##profile

@app.route("/api/patients/<int:patient_id>", methods=["GET"])
def get_patient(patient_id):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits "
            "FROM patients WHERE patient_id = %s",
            (patient_id,),
        )
        patient = cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

    if patient is None:
        return error_response("NOT_FOUND", f"Patient {patient_id} not found", 404)

    return jsonify(patient), 200

@app.route("/api/patients/<int:patient_id>/visits", methods=["PUT"])
def add_visit(patient_id):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE patients SET completed_visits = completed_visits + 1 "
            "WHERE patient_id = %s",
            (patient_id,),
        )
        conn.commit()
        updated = cursor.rowcount
    finally:
        cursor.close()
        conn.close()

    if updated == 0:
        return error_response("NOT_FOUND", f"Patient {patient_id} not found", 404)

    return jsonify({"patient_id": patient_id, "message": "Visit recorded"}), 200


@app.route("/api/patients/<int:patient_id>/appointments", methods=["GET"])
def get_patient_with_appointments(patient_id):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT patient_id, name, email, phone, insurance_plan_code, completed_visits "
            "FROM patients WHERE patient_id = %s",
            (patient_id,),
        )
        patient = cursor.fetchone()
    finally:
        cursor.close()
        conn.close()

    if patient is None:
        return error_response("NOT_FOUND", f"Patient {patient_id} not found", 404)

    try:
        resp = requests.get(
            f"{APPOINTMENT_URL}/api/appointments",
            params={"patient_id": patient_id},
            timeout=3,
        )
        if resp.status_code != 200:
            return error_response("SERVICE_UNAVAILABLE", "Appointment service returned an error", 503)
        appointments = resp.json()
    except (requests.exceptions.RequestException, ValueError):
        return error_response("SERVICE_UNAVAILABLE", "Appointment service is unavailable", 503)

    patient["appointments"] = appointments
    return jsonify(patient), 200


if __name__ == "__main__":
    app.run(port=PORT)