import os

T = 15

CLINIC_NAME = f"MediBook-{T}"

BOOKING_FEE = 20 + T                
LOYALTY_THRESHOLD = 3 + (T % 3)     
LOYALTY_DISCOUNT_PERCENT = 0.1      

SERVICE_NAME = "appointment"
PORT = 5001

DB = {
    "host": "localhost",
    "user": "clinic_user",
    "password": os.environ.get("MEDIBOOK_DB_PASSWORD", ""),
    "database": "clinic_system",
}

SERVICES = {
    "appointment": "http://127.0.0.1:5001",
    "doctor": "http://127.0.0.1:5002",
    "billing": "http://127.0.0.1:5003",
    "patient": "http://127.0.0.1:5004",
    "notification": "http://127.0.0.1:5005",
}

REQUEST_TIMEOUT = 3

