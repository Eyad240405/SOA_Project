import os

TEAM_NUMBER=15
CLINIC_NAME=f"MediBook-{TEAM_NUMBER}"
SERVICE_NAME="doctor"
PORT=5002
DB_CONFIG={
    "host":"localhost",
    "port":3306,
    "user":"clinic_user",
    "password": os.environ.get("MEDIBOOK_DB_PASSWORD", ""),
    "database":"clinic_system",
}

SERVICES = {
    "appointment": "http://127.0.0.1:5001",
    "doctor": "http://127.0.0.1:5002",
    "billing": "http://127.0.0.1:5003",
    "patient": "http://127.0.0.1:5004",
    "notification": "http://127.0.0.1:5005",
}
