from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
import mysql.connector
import requests
from datetime import datetime

import config

SERVICE = config.SERVICE_NAME
app = Flask(__name__)


def err(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


def get_db():
    return mysql.connector.connect(**config.DB)


def revert_status(appointment_id, from_status, to_status):
    """Compensation helper: move an appointment back (only if it is still in from_status)."""
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute(
            "UPDATE appointments SET status = %s WHERE appointment_id = %s AND status = %s",
            (to_status, appointment_id, from_status),
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()


def format_appointment(row):
    return {
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "doctor_id": row["doctor_id"],
        "slot_id": row["slot_id"],
        "reason": row["reason"],
        "status": row["status"],
        "created_at": row["created_at"].strftime("%Y-%m-%d %H:%M:%S") if row.get("created_at") else None,
        "updated_at": row["updated_at"].strftime("%Y-%m-%d %H:%M:%S") if row.get("updated_at") else None,
    }


@app.errorhandler(HTTPException)
def handle_http(e):
    code = {
        400: "VALIDATION_ERROR",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
        415: "VALIDATION_ERROR"
    }.get(e.code, "ERROR")

    message = e.description
    if e.code == 404:
        message = f"No route matches {request.method} {request.path}"

    return err(code, message, e.code)


@app.errorhandler(Exception)
def handle_any(e):
    app.logger.exception("Unhandled error in %s", SERVICE)
    return err("INTERNAL_ERROR", "Unexpected server error", 500)


@app.route("/health")
def health():
    return jsonify({"service": SERVICE, "status": "UP"})


@app.route("/api/appointments/<int:appointment_id>", methods=["GET"])
def get_appointment(appointment_id):
    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM appointments WHERE appointment_id = %s", (appointment_id,))
        row = cursor.fetchone()
        if not row:
            return err("NOT_FOUND", f"Appointment {appointment_id} not found", 404)
        return jsonify(format_appointment(row)), 200
    finally:
        cursor.close()
        conn.close()


@app.route("/api/appointments", methods=["GET"])
def get_patient_appointments():
    # --- F1: doctor branch (added) ---
    if not request.args.get("doctor_id") and not request.args.get("patient_id"):
        return err("VALIDATION_ERROR", "patient_id or doctor_id is required", 400)
    if request.args.get("doctor_id") and request.args.get("patient_id"):
        return err("VALIDATION_ERROR", "send either patient_id or doctor_id, not both", 400)
    if request.args.get("doctor_id"):
        return list_by_doctor(request.args.get("doctor_id"), request.args.get("date"))
    # --- end F1 ---

    patient_id_str = request.args.get("patient_id")
    if not patient_id_str or not patient_id_str.isdigit() or int(patient_id_str) <= 0:
        return err("VALIDATION_ERROR", "Valid positive integer patient_id is required", 400)

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT * FROM appointments WHERE patient_id = %s ORDER BY created_at DESC, appointment_id DESC",
            (int(patient_id_str),),
        )
        rows = cursor.fetchall()
        return jsonify([format_appointment(r) for r in rows]), 200
    finally:
        cursor.close()
        conn.close()


def list_by_doctor(doctor_id_str, date_str):
    if not doctor_id_str.isdigit() or int(doctor_id_str) <= 0:
        return err("VALIDATION_ERROR", "doctor_id must be a positive integer", 400)

    if date_str:
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            return err("VALIDATION_ERROR", "date must be YYYY-MM-DD", 400)

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT * FROM appointments WHERE doctor_id = %s",
            (int(doctor_id_str),),
        )
        rows = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    timeout = config.REQUEST_TIMEOUT
    doctor_url = config.SERVICES["doctor"]
    patient_url = config.SERVICES["patient"]
    patient_names = {}
    result = []

    try:
        for r in rows:
            s_resp = requests.get(f"{doctor_url}/api/slots/{r['slot_id']}", timeout=timeout)
            if s_resp.status_code == 404:
                continue
            if s_resp.status_code != 200:
                return err("SERVICE_UNAVAILABLE", "Doctor service error", 503)
            slot = s_resp.json()

            if date_str and slot.get("slot_date") != date_str:
                continue

            pid = r["patient_id"]
            if pid not in patient_names:
                p_resp = requests.get(f"{patient_url}/api/patients/{pid}", timeout=timeout)
                if p_resp.status_code == 404:
                    patient_names[pid] = ""
                elif p_resp.status_code != 200:
                    return err("SERVICE_UNAVAILABLE", "Patient service error", 503)
                else:
                    patient_names[pid] = p_resp.json().get("name", "")

            item = format_appointment(r)
            item["patient_name"] = patient_names[pid]
            item["slot_date"] = slot.get("slot_date")
            item["start_time"] = slot.get("start_time")
            result.append(item)
    except (requests.exceptions.RequestException, ValueError):
        return err("SERVICE_UNAVAILABLE", "A dependent service is unavailable", 503)

    result.sort(key=lambda x: (x["slot_date"] or "", x["start_time"] or ""))
    return jsonify(result), 200


def is_positive_int(val):
    return isinstance(val, int) and not isinstance(val, bool) and val > 0


@app.route("/api/appointments/book", methods=["POST"])
def book_appointment():
    data = request.get_json(silent=True)
    if not data:
        return err("VALIDATION_ERROR", "Request body must be valid JSON", 400)

    
    for field in ["patient_id", "doctor_id", "slot_id", "reason"]:
        if field not in data or data[field] is None:
            return err("VALIDATION_ERROR", f"Missing required field: {field}", 400)

    patient_id = data["patient_id"]
    doctor_id = data["doctor_id"]
    slot_id = data["slot_id"]
    reason = str(data["reason"]).strip()
    if len(reason) > 255:
        return err("VALIDATION_ERROR", "reason must be at most 255 characters", 400)
    

    if not (is_positive_int(patient_id) and is_positive_int(doctor_id) and is_positive_int(slot_id)):
        return err("VALIDATION_ERROR", "patient_id, doctor_id, and slot_id must be positive integers", 400)

    timeout = config.REQUEST_TIMEOUT
    patient_url = config.SERVICES["patient"]
    doctor_url = config.SERVICES["doctor"]
    billing_url = config.SERVICES["billing"]
    notif_url = config.SERVICES["notification"]


    try:
        p_resp = requests.get(f"{patient_url}/api/patients/{patient_id}", timeout=timeout)
        if p_resp.status_code == 404:
            return err("NOT_FOUND", f"Patient {patient_id} not found", 404)
        if p_resp.status_code >= 400:
            return err("SERVICE_UNAVAILABLE", "Patient service error", 503)
    except requests.exceptions.RequestException:
        return err("SERVICE_UNAVAILABLE", "Patient service is unavailable", 503)

    try:
        s_resp = requests.get(f"{doctor_url}/api/slots/{slot_id}", timeout=timeout)
        if s_resp.status_code == 404:
            return err("NOT_FOUND", f"Slot {slot_id} not found", 404)
        if s_resp.status_code >= 400:
            return err("SERVICE_UNAVAILABLE", "Doctor service error", 503)
        slot_data = s_resp.json()
    except requests.exceptions.RequestException:
        return err("SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503)

    if slot_data.get("doctor_id") != doctor_id:
        return err("VALIDATION_ERROR", f"Slot {slot_id} does not belong to doctor {doctor_id}", 400)

    
    try:
        res_resp = requests.put(f"{doctor_url}/api/slots/{slot_id}/reserve", timeout=timeout)
        if res_resp.status_code == 409:
            return err("SLOT_NOT_AVAILABLE", f"Slot {slot_id} is already booked", 409)
        if res_resp.status_code >= 400:
            return err("SERVICE_UNAVAILABLE", "Failed to reserve slot", 503)
    except requests.exceptions.RequestException:
        return err("SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503)

    
    conn = None
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO appointments (patient_id, doctor_id, slot_id, reason, status) "
            "VALUES (%s, %s, %s, %s, 'CONFIRMED')",
            (patient_id, doctor_id, slot_id, reason),
        )
        conn.commit()
        appointment_id = cursor.lastrowid
        cursor.close()
    except Exception:
        try:
            requests.put(f"{doctor_url}/api/slots/{slot_id}/release", timeout=timeout)
        except requests.exceptions.RequestException:
            pass
        raise
    finally:
        if conn:
            conn.close()

   
    invoice_data = None
    billing_failed = False
    try:
        b_resp = requests.post(
            f"{billing_url}/api/billing/invoices",
            json={"appointment_id": appointment_id, "patient_id": patient_id, "doctor_id": doctor_id},
            timeout=timeout,
        )
        if b_resp.status_code in (200, 201):
            invoice_data = b_resp.json()
        else:
            billing_failed = True
    except requests.exceptions.RequestException:
        billing_failed = True

    if billing_failed:
        slot_released = False
        try:
            release_resp = requests.put(
                f"{doctor_url}/api/slots/{slot_id}/release", timeout=timeout
            )
            slot_released = release_resp.status_code == 200
        except requests.exceptions.RequestException:
            slot_released = False

        try:
            requests.put(f"{billing_url}/api/billing/invoices/{appointment_id}/cancel", timeout=timeout)
        except requests.exceptions.RequestException:
            pass

        comp_conn = get_db()
        comp_cursor = comp_conn.cursor()
        try:
            comp_cursor.execute("UPDATE appointments SET status = 'CANCELLED' WHERE appointment_id = %s", (appointment_id,))
            comp_conn.commit()
        finally:
            comp_cursor.close()
            comp_conn.close()

        if slot_released:
            return err("SERVICE_UNAVAILABLE", "Billing service failed; booking was compensated", 503)
        return err(
            "SERVICE_UNAVAILABLE",
            "Billing service failed and the reserved slot could not be released; manual recovery is required",
            503,
        )

   
    notif_status = "SENT"
    try:
        n_resp = requests.post(
            f"{notif_url}/api/notifications/send",
            json={"appointment_id": appointment_id, "type": "CONFIRMED"},
            timeout=timeout,
        )
        if n_resp.status_code not in (200, 201):
            notif_status = "FAILED"
    except requests.exceptions.RequestException:
        notif_status = "FAILED"

   
    doctor_info = {"doctor_id": doctor_id, "name": "", "room": ""}
    try:
        d_resp = requests.get(f"{doctor_url}/api/doctors/{doctor_id}", timeout=timeout)
        if d_resp.status_code == 200:
            d_json = d_resp.json()
            doctor_info = {
                "doctor_id": d_json.get("doctor_id", doctor_id),
                "name": d_json.get("name", ""),
                "room": d_json.get("room", ""),
            }
    except requests.exceptions.RequestException:
        pass

    return jsonify({
        "appointment_id": appointment_id,
        "status": "CONFIRMED",
        "doctor": doctor_info,
        "slot": {
            "slot_id": slot_data.get("slot_id", slot_id),
            "slot_date": slot_data.get("slot_date"),
            "start_time": slot_data.get("start_time"),
        },
        "invoice": {
            "total": invoice_data.get("total"),
            "insurance_covered": invoice_data.get("insurance_covered"),
            "booking_fee": invoice_data.get("booking_fee"),
        },
        "notification": notif_status,
    }), 201
@app.route("/api/appointments/<int:appointment_id>/cancel", methods=["PUT"])
def cancel_appointment(appointment_id):
    timeout = config.REQUEST_TIMEOUT
    doctor_url = config.SERVICES["doctor"]
    billing_url = config.SERVICES["billing"]
    notif_url = config.SERVICES["notification"]

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM appointments WHERE appointment_id = %s", (appointment_id,))
        appointment = cursor.fetchone()
        if not appointment:
            return err("NOT_FOUND", f"Appointment {appointment_id} not found", 404)
        if appointment["status"] != "CONFIRMED":
            return err("INVALID_STATUS", "Only CONFIRMED appointments can be cancelled", 409)

        cursor2 = conn.cursor()
        cursor2.execute(
            "UPDATE appointments SET status = 'CANCELLED' WHERE appointment_id = %s AND status = 'CONFIRMED'",
            (appointment_id,),
        )
        conn.commit()
        if cursor2.rowcount == 0:
            cursor2.close()
            return err("INVALID_STATUS", "Only CONFIRMED appointments can be cancelled", 409)
        cursor2.close()
    finally:
        cursor.close()
        conn.close()

    try:
        rel_resp = requests.put(
            f"{doctor_url}/api/slots/{appointment['slot_id']}/release",
            timeout=timeout,
        )
        if rel_resp.status_code != 200:
            rollback_conn = get_db()
            rollback_cursor = rollback_conn.cursor()
            try:
                rollback_cursor.execute(
                    "UPDATE appointments SET status = 'CONFIRMED' WHERE appointment_id = %s AND status = 'CANCELLED'",
                    (appointment_id,),
                )
                rollback_conn.commit()
            finally:
                rollback_cursor.close()
                rollback_conn.close()
            return err("SERVICE_UNAVAILABLE", "Doctor service failed to release slot", 503)
    except requests.exceptions.RequestException:
        rollback_conn = get_db()
        rollback_cursor = rollback_conn.cursor()
        try:
            rollback_cursor.execute(
                "UPDATE appointments SET status = 'CONFIRMED' WHERE appointment_id = %s AND status = 'CANCELLED'",
                (appointment_id,),
            )
            rollback_conn.commit()
        finally:
            rollback_cursor.close()
            rollback_conn.close()
        return err("SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503)

    billing_ok = True
    try:
        b_resp = requests.put(
            f"{billing_url}/api/billing/invoices/{appointment_id}/cancel",
            timeout=timeout,
        )
        billing_ok = b_resp.status_code == 200
    except requests.exceptions.RequestException:
        billing_ok = False

    if not billing_ok:
        # Compensation: undo step 3 (re-reserve the slot) and step 2 (status back to CONFIRMED),
        # so a failed cancel leaves appointment, slot and invoice consistent.
        slot_restored = False
        try:
            back = requests.put(
                f"{doctor_url}/api/slots/{appointment['slot_id']}/reserve",
                timeout=timeout,
            )
            slot_restored = back.status_code == 200
        except requests.exceptions.RequestException:
            slot_restored = False

        if slot_restored:
            revert_status(appointment_id, "CANCELLED", "CONFIRMED")
            return err(
                "SERVICE_UNAVAILABLE",
                "Billing service is unavailable; the appointment was not cancelled",
                503,
            )
        # Rare: the slot could not be taken back (someone else booked it, or Doctor is down).
        # Re-confirming would risk a double booking, so the cancellation stands.
        return err(
            "SERVICE_UNAVAILABLE",
            "Billing service is unavailable; the invoice must be cancelled later",
            503,
        )

    try:
        requests.post(
            f"{notif_url}/api/notifications/send",
            json={"appointment_id": appointment_id, "type": "CANCELLED"},
            timeout=timeout,
        )
    except requests.exceptions.RequestException:
        pass

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM appointments WHERE appointment_id = %s", (appointment_id,))
        row = cursor.fetchone()
        return jsonify(format_appointment(row)), 200
    finally:
        cursor.close()
        conn.close()


@app.route("/api/appointments/<int:appointment_id>/complete", methods=["PUT"])
def complete_appointment(appointment_id):
    timeout = config.REQUEST_TIMEOUT
    patient_url = config.SERVICES["patient"]
    notif_url = config.SERVICES["notification"]

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM appointments WHERE appointment_id = %s", (appointment_id,))
        appointment = cursor.fetchone()
        if not appointment:
            return err("NOT_FOUND", f"Appointment {appointment_id} not found", 404)
        if appointment["status"] != "CONFIRMED":
            return err("INVALID_STATUS", "Only CONFIRMED appointments can be completed", 409)

        cursor2 = conn.cursor()
        cursor2.execute(
            "UPDATE appointments SET status = 'COMPLETED' WHERE appointment_id = %s AND status = 'CONFIRMED'",
            (appointment_id,),
        )
        conn.commit()
        if cursor2.rowcount == 0:
            cursor2.close()
            return err("INVALID_STATUS", "Only CONFIRMED appointments can be completed", 409)
        cursor2.close()
    finally:
        cursor.close()
        conn.close()

    try:
        v_resp = requests.put(
            f"{patient_url}/api/patients/{appointment['patient_id']}/visits",
            timeout=timeout,
        )
        if v_resp.status_code != 200:
            rollback_conn = get_db()
            rollback_cursor = rollback_conn.cursor()
            try:
                rollback_cursor.execute(
                    "UPDATE appointments SET status = 'CONFIRMED' WHERE appointment_id = %s AND status = 'COMPLETED'",
                    (appointment_id,),
                )
                rollback_conn.commit()
            finally:
                rollback_cursor.close()
                rollback_conn.close()
            return err("SERVICE_UNAVAILABLE", "Patient service failed to record visit", 503)
    except requests.exceptions.RequestException:
        rollback_conn = get_db()
        rollback_cursor = rollback_conn.cursor()
        try:
            rollback_cursor.execute(
                "UPDATE appointments SET status = 'CONFIRMED' WHERE appointment_id = %s AND status = 'COMPLETED'",
                (appointment_id,),
            )
            rollback_conn.commit()
        finally:
            rollback_cursor.close()
            rollback_conn.close()
        return err("SERVICE_UNAVAILABLE", "Patient service is unavailable", 503)

    try:
        requests.post(
            f"{notif_url}/api/notifications/send",
            json={"appointment_id": appointment_id, "type": "COMPLETED"},
            timeout=timeout,
        )
    except requests.exceptions.RequestException:
        pass

    conn = get_db()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM appointments WHERE appointment_id = %s", (appointment_id,))
        row = cursor.fetchone()
        return jsonify(format_appointment(row)), 200
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    app.run(port=config.PORT, debug=False)
