import mysql.connector
from decimal import Decimal
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

import config

SERVICE = config.SERVICE_NAME
app = Flask(__name__)


def err(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


def money(value):
    return float(Decimal(str(value)).quantize(Decimal("0.01")))


def get_connection():
    return mysql.connector.connect(**config.DB)


@app.route("/health")
def health():
    return jsonify({"service": SERVICE, "status": "UP"})


@app.route("/api/billing/plans/<string:plan_code>")
def get_plan(plan_code):
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT plan_code, plan_name, coverage_percent, max_coverage "
            "FROM insurance_plans WHERE plan_code = %s",
            (plan_code.upper(),)
        )
        plan = cursor.fetchone()
        cursor.close()
        conn.close()
    except mysql.connector.Error:
        return err(
            "SERVICE_UNAVAILABLE",
            f"{SERVICE} database is unavailable",
            503
        )

    if plan is None:
        return err("NOT_FOUND", f"Insurance plan {plan_code} does not exist", 404)

    return jsonify({
        "plan_code": plan["plan_code"],
        "plan_name": plan["plan_name"],
        "coverage_percent": money(plan["coverage_percent"]),
        "max_coverage": money(plan["max_coverage"])
    }), 200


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
    return err("INTERNAL_ERROR", "Unexpected server error", 500)


if __name__ == "__main__":
    app.run(port=config.PORT, debug=False)
