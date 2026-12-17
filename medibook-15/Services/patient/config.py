import os

T = 15
PORT = 5004

DB_CONFIG = {
    "host": "localhost",
    "user": "clinic_user",
    "password": os.environ.get("MEDIBOOK_DB_PASSWORD", ""),
    "database": "clinic_system",
}

BILLING_URL = "http://127.0.0.1:5003"
APPOINTMENT_URL = "http://127.0.0.1:5001"
