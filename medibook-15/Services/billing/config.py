T = 15

CLINIC_NAME = f"MediBook-{T}"

BOOKING_FEE = 20 + T                
LOYALTY_THRESHOLD = 3 + (T % 3)     
LOYALTY_DISCOUNT_PERCENT = 0.1      

SERVICE_NAME = "billing"
PORT = 5003

DB = {
    "host": "localhost",
    "user": "patient_service",
    "password": "soa_assignment_1",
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
