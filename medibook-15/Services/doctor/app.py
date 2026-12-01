from datetime import datetime
from flask import Flask, jsonify, request , g
from werkzeug.exceptions import HTTPException
import mysql.connector
import config

app=Flask(__name__)

def get_db():
    """One connection per request, stored in Flask's g object"""
    if "db" not in g:
        g.db = mysql.connector.connect(**config.DB_CONFIG)
    return g.db


@app.teardown_appcontext
def close_db(exception):
    """Runs automatically at the end of every request, even after an error"""
    db = g.pop("db", None)
    if db is not None:
        db.close()

def error_response(status,code,message):
    """The one error format required by the project"""
    return jsonify({"error":{"code": code,"message": message}}), status

def doctor_to_json(row):
    """Convert one doctors row to the required JSON shape"""
    return{
        "doctor_id": row["doctor_id"],
        "name": row["name"],
        "specialty": row["specialty"],
        "consultation_fee": float (row["consultation_fee"]),
        "room": row["room"],
    }

def slot_to_json(row):
    """Convert one slots row to the required JSON shape"""
    return{
        "slot_id": row["slot_id"],
        "doctor_id": row["doctor_id"],
        "slot_date": row["slot_date"].isoformat(),
        "start_time": (datetime.min + row["start_time"]).strftime("%H:%M"),
        "status": row["status"],
    }

def find_slot(cursor,slot_id):
    """Return one slot row, or None if it doean't exsit"""
    cursor.execute(
        "SELECT * FROM slots WHERE slot_id = %s", (slot_id,)
        )
    return cursor.fetchone()

@app.route("/health",methods=["GET"])
def health():
    return jsonify({"service": config.SERVICE_NAME,"status":"UP"}),200

@app.route("/api/doctors",methods=["GET"])
def list_doctors():
    specialty=request.args.get("specialty")   #optional 
    conn=get_db()
    cursor=conn.cursor(dictionary=True)
    if specialty:
        cursor.execute(
            "SELECT * FROM doctors WHERE specialty=%s ORDER BY doctor_id",(specialty,),
        )
    else:
        cursor.execute(
            "SELECT * FROM doctors ORDER BY doctor_id"
        )
    rows=cursor.fetchall()
    cursor.close()
    return jsonify([doctor_to_json(r) for r in rows]),200    

@app.route("/api/doctors/<int:doctor_id>",methods=["GET"])
def get_doctor(doctor_id):
    conn=get_db()
    cursor=conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT * FROM doctors WHERE doctor_id=%s",(doctor_id,)
        ) 
    row=cursor.fetchone()
    cursor.close()
    if row is None:
        return error_response(404,"NOT_FOUND",f"Doctor {doctor_id} not found")
    return jsonify(doctor_to_json(row)),200 

@app.route("/api/doctors/<int:doctor_id>/slots",methods=["GET"]) 
def list_doctor_slots(doctor_id):
    date=request.args.get("date")  #optional
    if date:
        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
           return error_response(400,"VALIDATION_ERROR","date must be YYYY-MM-DD")
    conn=get_db()
    cursor=conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT doctor_id FROM doctors WHERE doctor_id = %s",(doctor_id,)
        )
    if cursor.fetchone()is None:
        cursor.close()
        return error_response(404,"NOT_FOUND",f"Doctor {doctor_id} not found")
    if date:
        cursor.execute(
            "SELECT * FROM slots "
            "WHERE doctor_id=%s AND status = 'AVAILABLE' AND slot_date=%s "
            "ORDER BY slot_date,start_time",(doctor_id,date),
        )
    else:
        cursor.execute(
            "SELECT * FROM slots "
            "WHERE doctor_id=%s AND status = 'AVAILABLE' "
            "ORDER BY slot_date,start_time",(doctor_id,),
        )
    rows=cursor.fetchall()
    cursor.close()
    return jsonify([slot_to_json(r) for r in rows]), 200

@app.route("/api/slots/<int:slot_id>", methods=["GET"])
def get_slot(slot_id):
    conn=get_db()
    cursor=conn.cursor(dictionary=True)
    row=find_slot(cursor,slot_id)
    cursor.close()
    if row is None:
        return error_response(404,"NOT_FOUND",f"Slot {slot_id} not found")
    return jsonify(slot_to_json(row)),200

@app.route("/api/slots/<int:slot_id>/reserve", methods=["PUT"])
def reserve_slot(slot_id):
    conn=get_db()
    cursor=conn.cursor(dictionary=True)
    cursor.execute(
        "UPDATE slots SET status='BOOKED' WHERE slot_id=%s AND status = 'AVAILABLE'" ,(slot_id,),
    )
    conn.commit()
    if cursor.rowcount==0:
        row=find_slot(cursor,slot_id)
        cursor.close()
        if row is None:
            return error_response(404,"NOT_FOUND",f"Slot {slot_id} not found")
        return error_response(409,"SLOT_NOT_AVAILABLE",f"Slot {slot_id} is already booked")
    row=find_slot(cursor,slot_id)
    cursor.close()
    return jsonify(slot_to_json(row)),200

@app.route("/api/slots/<int:slot_id>/release", methods=["PUT"])
def release_slot(slot_id):
    conn=get_db()
    cursor=conn.cursor(dictionary=True)
    cursor.execute(
        "UPDATE slots SET status='AVAILABLE' WHERE slot_id=%s AND status = 'BOOKED'" ,(slot_id,),
    )
    conn.commit()
    if cursor.rowcount==0:
        row=find_slot(cursor,slot_id)
        cursor.close()
        if row is None:
            return error_response(404,"NOT_FOUND",f"Slot {slot_id} not found")
        return error_response(409,"INVALID_STATUS",f"Slot {slot_id} is not booked")
    row=find_slot(cursor,slot_id)
    cursor.close()
    return jsonify(slot_to_json(row)),200


@app.errorhandler(404)
def handle_404(e):
    return error_response(404,"NOT_FOUND","Endpoint not found")

@app.errorhandler(405)
def handle_405(e):
    return error_response(405, "METHOD_NOT_ALLOWED", "Method not allowed")

@app.errorhandler(Exception)
def handle_any_error(e):
    if isinstance(e,HTTPException):
        return error_response(e.code,e.name.upper().replace(" ","_"),e.description)
    return error_response(500,"INTERNAL_ERROR",str(e))

if __name__=="__main__":
    app.run(port=config.PORT, debug=True)
    