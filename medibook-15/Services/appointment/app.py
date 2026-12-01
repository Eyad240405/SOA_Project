from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

import config

SERVICE = config.SERVICE_NAME
app = Flask(__name__)


def err(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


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


if __name__ == "__main__":
    app.run(port=config.PORT, debug=False)
