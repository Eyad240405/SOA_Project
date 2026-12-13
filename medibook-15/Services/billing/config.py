T = 15

CLINIC_NAME = f"MediBook-{T}"

BOOKING_FEE = 20 + T                
LOYALTY_THRESHOLD = 3 + (T % 3)     
LOYALTY_DISCOUNT_PERCENT = 0.1      

SERVICE_NAME = "billing"
PORT = 5003

DB = {
    "host": "localhost",
    "user": "clinic_user",
    "password": "habiba@mahmoud45",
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
