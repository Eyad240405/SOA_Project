import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

import config

SERVICE = "notification"
app = Flask(__name__)

VALID_TYPES = ("CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED")


class ApiError(Exception):
    def __init__(self, code, message, status):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


def err(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


@app.errorhandler(ApiError)
def handle_api(e):
    return err(e.code, e.message, e.status)


@app.errorhandler(HTTPException)
def handle_http(e):
    code = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED", 400: "VALIDATION_ERROR", 415: "VALIDATION_ERROR"}.get(e.code, "ERROR")
    return err(code, e.description, e.code)


@app.errorhandler(Exception)
def handle_any(e):
    app.logger.exception("Unhandled error in %s", SERVICE)
    return err("INTERNAL_ERROR", "Unexpected server error", 500)


def get_conn():
    return mysql.connector.connect(**config.DB)


def call_service(service, path):
    url = config.SERVICES[service] + path
    try:
        r = requests.get(url, timeout=config.REQUEST_TIMEOUT)
    except requests.exceptions.RequestException:
        raise ApiError("SERVICE_UNAVAILABLE", f"{service} service is unavailable", 503)

    if r.status_code == 404:
        raise ApiError("NOT_FOUND", f"{service}: resource not found ({path})", 404)
    if r.status_code != 200:
        raise ApiError("SERVICE_UNAVAILABLE", f"{service} service returned {r.status_code}", 503)
    try:
        return r.json()
    except ValueError:
        raise ApiError("SERVICE_UNAVAILABLE", f"{service} service returned invalid JSON", 503)


def is_positive_int(v):
    return isinstance(v, int) and not isinstance(v, bool) and v > 0


def build_messages(ntype, appt_id, patient, doctor, slot, total):
    clinic = config.CLINIC_NAME
    name = patient["name"]
    dr = doctor["name"]
    room = doctor.get("room", "")
    date = slot["slot_date"]
    time = slot["start_time"]
    word = ntype.lower()

    subject = f"[{clinic}] Appointment #{appt_id} {word}"

    if ntype == "CONFIRMED":
        email = (f"Dear {name}, your appointment with {dr} is on {date} at {time}, "
                 f"room {room}. Amount due: {total:.2f} EGP.")
        sms = f"{clinic}: Appt #{appt_id} confirmed {date} {time}. Pay {total:.2f} EGP."
    elif ntype == "CANCELLED":
        email = (f"Dear {name}, your appointment #{appt_id} with {dr} on {date} "
                 f"at {time} has been cancelled.")
        sms = f"{clinic}: Appt #{appt_id} cancelled ({date} {time})."
    elif ntype == "COMPLETED":
        email = (f"Dear {name}, your visit with {dr} on {date} at {time} is completed. "
                 f"Thank you for choosing {clinic}.")
        sms = f"{clinic}: Appt #{appt_id} completed. Thank you."
    else:
        email = (f"Dear {name}, your appointment #{appt_id} with {dr} has been moved to "
                 f"{date} at {time}, room {room}.")
        sms = f"{clinic}: Appt #{appt_id} rescheduled to {date} {time}."

    return subject, email, sms


@app.route("/health")
def health():
    return jsonify({"service": SERVICE, "status": "UP"})


@app.route("/api/notifications/send", methods=["POST"])
def send_notification():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("VALIDATION_ERROR", "Body must be a JSON object", 400)

    appt_id = data.get("appointment_id")
    ntype = data.get("type")

    if not is_positive_int(appt_id):
        raise ApiError("VALIDATION_ERROR", "appointment_id must be a positive integer", 400)
    if ntype not in VALID_TYPES:
        raise ApiError("VALIDATION_ERROR", f"type must be one of {', '.join(VALID_TYPES)}", 400)

    appt = call_service("appointment", f"/api/appointments/{appt_id}")
    patient = call_service("patient", f"/api/patients/{appt['patient_id']}")
    doctor = call_service("doctor", f"/api/doctors/{appt['doctor_id']}")
    slot = call_service("doctor", f"/api/slots/{appt['slot_id']}")
    total = None
    if ntype == "CONFIRMED":
        invoice = call_service("billing", f"/api/billing/invoices/{appt_id}")
        total = float(invoice["total"])

    subject, email_body, sms_body = build_messages(ntype, appt_id, patient, doctor, slot, total)

    print(f"EMAIL TO: {patient['email']}\nSubject: {subject}\nBody: {email_body}\n", flush=True)
    print(f"SMS TO: {patient['phone']} | {sms_body}\n", flush=True)

    email_msg = f"Subject: {subject}\n{email_body}"
    conn = get_conn()
    try:
        cur = conn.cursor()
        sql = ("INSERT INTO notification_log "
               "(appointment_id, patient_id, channel, type, message) "
               "VALUES (%s, %s, %s, %s, %s)")
        cur.execute(sql, (appt_id, appt["patient_id"], "EMAIL", ntype, email_msg))
        cur.execute(sql, (appt_id, appt["patient_id"], "SMS", ntype, sms_body))
        conn.commit()
    finally:
        conn.close()

    return jsonify({"logged": 2}), 201


@app.route("/api/notifications")
def list_notifications():
    pid = request.args.get("patient_id", "")
    if not pid.isdigit() or int(pid) <= 0:
        raise ApiError("VALIDATION_ERROR", "patient_id is required and must be a positive integer", 400)

    conn = get_conn()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT notification_id, appointment_id, patient_id, channel, type, message, sent_at "
            "FROM notification_log WHERE patient_id=%s "
            "ORDER BY sent_at DESC, notification_id DESC", (int(pid),))
        rows = cur.fetchall()
    finally:
        conn.close()

    for r in rows:
        r["sent_at"] = r["sent_at"].strftime("%Y-%m-%d %H:%M:%S")
    return jsonify(rows)


if __name__ == "__main__":
    app.run(port=config.PORT, debug=False)