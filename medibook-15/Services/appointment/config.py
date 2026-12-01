T = 15

CLINIC_NAME = f"MediBook-{T}"

BOOKING_FEE = 20 + T                
LOYALTY_THRESHOLD = 3 + (T % 3)     
LOYALTY_DISCOUNT_PERCENT = 0.1      

SERVICE_NAME = "appointment"
PORT = 5001

DB = {
    "host": "localhost",
    "user": "",
    "password": "",
    "database": "clinic_system",
}

SERVICES = {
    "appointment": "http://localhost:5001",
    "doctor": "http://localhost:5002",
    "billing": "http://localhost:5003",
    "patient": "http://localhost:5004",
    "notification": "http://localhost:5005",
}

REQUEST_TIMEOUT = 3
