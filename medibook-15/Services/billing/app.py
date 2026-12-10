
from decimal import Decimal, ROUND_HALF_UP

import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

import config

SERVICE = config.SERVICE_NAME
app = Flask(__name__)

LOYALTY_RATE = Decimal(str(config.LOYALTY_DISCOUNT_PERCENT))
BOOKING_FEE = Decimal(str(config.BOOKING_FEE))


class ServiceUnavailable(Exception):
    def __init__(self, service):
        self.service = service


class NotFound(Exception):
    def __init__(self, message):
        self.message = message


def err(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


def money(value):
    return float(
        Decimal(str(value)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    )


def get_connection():
    return mysql.connector.connect(**config.DB)


def positive_int(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def call_service(service, path):
    url = config.SERVICES[service] + path
    try:
        response = requests.get(url, timeout=config.REQUEST_TIMEOUT)
    except requests.exceptions.RequestException:
        raise ServiceUnavailable(service)
    return response


def get_patient(patient_id):
    response = call_service("patient", f"/api/patients/{patient_id}")
    if response.status_code == 404:
        raise NotFound(f"Patient {patient_id} not found")
    if response.status_code != 200:
        raise ServiceUnavailable("patient")
    return response.json()


def get_doctor(doctor_id):
    response = call_service("doctor", f"/api/doctors/{doctor_id}")
    if response.status_code == 404:
        raise NotFound(f"Doctor {doctor_id} not found")
    if response.status_code != 200:
        raise ServiceUnavailable("doctor")
    return response.json()


def get_insurance_plan(plan_code):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT plan_code, plan_name, coverage_percent, max_coverage "
            "FROM insurance_plans WHERE plan_code = %s",
            (plan_code,)
        )
        row = cursor.fetchone()
        cursor.close()
    finally:
        conn.close()
    return row


def invoice_to_json(row):
    return {
        "invoice_id": row["invoice_id"],
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "consultation_fee": money(row["consultation_fee"]),
        "loyalty_discount": money(row["loyalty_discount"]),
        "insurance_covered": money(row["insurance_covered"]),
        "booking_fee": money(row["booking_fee"]),
        "total": money(row["total"]),
        "status": row["status"],
        "created_at": row["created_at"].strftime("%Y-%m-%d %H:%M:%S"),
    }


def calculate(patient_id, doctor_id):
    patient = get_patient(patient_id)
    doctor = get_doctor(doctor_id)

    fee = Decimal(str(doctor["consultation_fee"]))
    visits = int(patient.get("completed_visits") or 0)

    if visits >= config.LOYALTY_THRESHOLD:
        loyalty = (fee * LOYALTY_RATE).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    else:
        loyalty = Decimal("0.00")

    after_discount = fee - loyalty

    plan_code = patient.get("insurance_plan_code")
    plan = get_insurance_plan(plan_code) if plan_code else None

    covered = Decimal("0.00")
    if plan is not None:
        percent = Decimal(str(plan["coverage_percent"]))
        max_coverage = Decimal(str(plan["max_coverage"]))

        covered = (after_discount * percent / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

        if covered > max_coverage:
            covered = max_coverage.quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )

    total = (after_discount - covered + BOOKING_FEE).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )

    return {
        "patient_id": patient_id,
        "doctor_id": doctor_id,
        "consultation_fee": fee,
        "loyalty_discount": loyalty,
        "insurance_plan": plan["plan_code"] if plan else None,
        "insurance_covered": covered,
        "booking_fee": BOOKING_FEE,
        "total": total,
    }


def quote_json(quote):
    return {
        "patient_id": quote["patient_id"],
        "doctor_id": quote["doctor_id"],
        "consultation_fee": money(quote["consultation_fee"]),
        "loyalty_discount": money(quote["loyalty_discount"]),
        "insurance_plan": quote["insurance_plan"],
        "insurance_covered": money(quote["insurance_covered"]),
        "booking_fee": money(quote["booking_fee"]),
        "total": money(quote["total"]),
    }


@app.errorhandler(ServiceUnavailable)
def handle_service_unavailable(e):
    return err(
        "SERVICE_UNAVAILABLE",
        f"{e.service} service is unavailable",
        503
    )


@app.errorhandler(NotFound)
def handle_not_found(e):
    return err("NOT_FOUND", e.message, 404)


@app.route("/health")
def health():
    return jsonify({"service": SERVICE, "status": "UP"})


@app.route("/api/billing/plans/<string:plan_code>")
def get_plan_route(plan_code):
    try:
        plan = get_insurance_plan(plan_code.upper())
    except mysql.connector.Error:
        return err(
            "SERVICE_UNAVAILABLE",
            f"{SERVICE} database is unavailable",
            503
        )

    if plan is None:
        return err(
            "NOT_FOUND",
            f"Insurance plan {plan_code} does not exist",
            404
        )

    return jsonify({
        "plan_code": plan["plan_code"],
        "plan_name": plan["plan_name"],
        "coverage_percent": money(plan["coverage_percent"]),
        "max_coverage": money(plan["max_coverage"])
    }), 200


@app.route("/api/billing/quote", methods=["POST"])
def quote():
    data = request.get_json(silent=True)

    if not data:
        return err(
            "VALIDATION_ERROR",
            "Request body must be valid JSON",
            400
        )

    patient_id = data.get("patient_id")
    doctor_id = data.get("doctor_id")

    if not positive_int(patient_id):
        return err(
            "VALIDATION_ERROR",
            "patient_id must be a positive integer",
            400
        )

    if not positive_int(doctor_id):
        return err(
            "VALIDATION_ERROR",
            "doctor_id must be a positive integer",
            400
        )

    return jsonify(
        quote_json(calculate(patient_id, doctor_id))
    ), 200


@app.route("/api/billing/invoices", methods=["POST"])
def create_invoice():
    data = request.get_json(silent=True)

    if not data:
        return err(
            "VALIDATION_ERROR",
            "Request body must be valid JSON",
            400
        )

    appointment_id = data.get("appointment_id")
    patient_id = data.get("patient_id")
    doctor_id = data.get("doctor_id")

    if not positive_int(appointment_id):
        return err(
            "VALIDATION_ERROR",
            "appointment_id must be a positive integer",
            400
        )

    if not positive_int(patient_id):
        return err(
            "VALIDATION_ERROR",
            "patient_id must be a positive integer",
            400
        )

    if not positive_int(doctor_id):
        return err(
            "VALIDATION_ERROR",
            "doctor_id must be a positive integer",
            400
        )

    price = calculate(patient_id, doctor_id)

    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)

        try:
            cursor.execute(
                "INSERT INTO invoices (appointment_id, patient_id, consultation_fee, "
                "loyalty_discount, insurance_covered, booking_fee, total) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (
                    appointment_id,
                    patient_id,
                    price["consultation_fee"],
                    price["loyalty_discount"],
                    price["insurance_covered"],
                    price["booking_fee"],
                    price["total"],
                )
            )
            conn.commit()

        except mysql.connector.IntegrityError:
            conn.rollback()
            return err(
                "INVOICE_EXISTS",
                f"Appointment {appointment_id} already has an invoice",
                409
            )

        cursor.execute(
            "SELECT * FROM invoices WHERE appointment_id = %s",
            (appointment_id,)
        )
        row = cursor.fetchone()
        cursor.close()

    finally:
        conn.close()

    return jsonify(invoice_to_json(row)), 201


@app.route("/api/billing/invoices/<int:appointment_id>", methods=["GET"])
def get_invoice(appointment_id):
    try:
        conn=get_connection()
    except mysql.connector.Error:
        return err(
            "SERVICE_UNAVAILABLE",
            f"{SERVICE} database is unavailable",
            503
        )
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM invoices WHERE appointment_id = %s",
            (appointment_id,)
        )
        row = cursor.fetchone()
        cursor.close()
    except mysql.connector.Error:
        return err(
            "SERVICE_UNAVAILABLE",
            f"{SERVICE} database is unavailable",
            503
        )
    finally:
        conn.close()
    if row is None:
        return err(
            "NOT_FOUND",
            f"Invoice for appointment {appointment_id} not found",
            404
        )
    return jsonify(invoice_to_json(row)), 200


@app.route("/api/billing/invoices/<int:appointment_id>/cancel", methods=["PUT"])
def cancel_invoice(appointment_id):
    try:
        conn=get_connection()
    except mysql.connector.Error:
        return err(
            "SERVICE_UNAVAILABLE",
            f"{SERVICE} database is unavailable",
            503
        )
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "UPDATE invoices SET status = 'CANCELLED' "
            "WHERE appointment_id = %s AND status = 'ISSUED'",
            (appointment_id,)
        )
        conn.commit()
        changed = cursor.rowcount
        cursor.execute(
            "SELECT * FROM invoices WHERE appointment_id = %s",
            (appointment_id,)
        )
        row = cursor.fetchone()
        cursor.close()
    except mysql.connector.Error:
        return err(
            "SERVICE_UNAVAILABLE",
            f"{SERVICE} database is unavailable",
            503
        )
    finally:
        conn.close()

    if changed==0:
        if row is None:
            return err(
                "NOT_FOUND",
                f"Invoice for appointment {appointment_id} not found",
                404
            )
        return err(
            "INVALID_STATUS",
            f"Invoice for appointment {appointment_id} is already cancelled",
            409
        )
    return jsonify(invoice_to_json(row)), 200


@app.errorhandler(HTTPException)
def handle_http(e):
    code = {
        400: "VALIDATION_ERROR",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
        415: "VALIDATION_ERROR"
    }.get(e.code, "ERROR")

    return err(code, e.description, e.code)


@app.errorhandler(Exception)
def handle_any(e):
    app.logger.exception("Unhandled error in %s", SERVICE)
    return err(
        "INTERNAL_ERROR",
        "Unexpected server error",
        500
    )


if __name__ == "__main__":
    app.run(port=config.PORT, debug=False)
