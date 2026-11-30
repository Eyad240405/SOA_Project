import mysql.connector
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

import config

SERVICE = "notification"
app = Flask(__name__)


def err(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


@app.errorhandler(HTTPException)
def handle_http(e):
    code = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED", 400: "VALIDATION_ERROR"}.get(e.code, "ERROR")
    return err(code, e.description, e.code)


@app.errorhandler(Exception)
def handle_any(e):
    return err("INTERNAL_ERROR", "Unexpected server error", 500)


def get_conn():
    return mysql.connector.connect(config.DB)


@app.route("/health")
def health():
    return jsonify({"service": SERVICE, "status": "UP"})



if __name__ == "__main__":
    app.run(port=config.PORT, debug=False)
