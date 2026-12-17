# MediBook Clinic Appointment System – Team 15

## Team Members

| Name | Student ID | Contribution |
|---|---|---|
| Alaa Fathy | 20231025 | Notification Service |
| Habiba Fadl | 20240807 | Appointment Service and Patient Service |
| Abdullah Ibrahim | 20230223 | Billing Service |
| Nour Mohamed | 20240813 | Billing Service and Doctor Service |
| Eyad Mohamed | 20230075 | Java/JSP Web Interface |
| Ahmed Waleed | 20230039 | Java/JSP Web Interface |

## Technologies Used

- Python and Flask for the microservices.
- MySQL for database management.
- mysql-connector-python for database connectivity.
- Java Servlets and JSP for the web interface.
- Apache Maven for building the Java web application.
- Apache Tomcat for deployment.
- Postman for API testing.

The services use the official project approach: `mysql-connector-python` with hand-written, parameterized SQL. They do not use SQLAlchemy migrations.

## Project Structure

```text
medibook-15/
│
├── DataBase/
│   ├── Schema.sql
│   └── sampledata.sql
│
├── Services/
│   ├── appointment/
│   ├── billing/
│   ├── doctor/
│   ├── notification/
│   └── patient/
│
├── postman/
│   └── medibook-T.postman_collection.json
│
└── webapp/
    ├── pom.xml
    └── src/
        └── main/
            ├── java/
            └── webapp/
```

## Requirements

- Python
- MySQL / MariaDB
- Java JDK 17 or later (the web app compiles for Java 17)
- Apache Maven
- Apache Tomcat 10.1

## Database Setup

1. Start MySQL.
2. Execute the database schema:

```sql
SOURCE medibook-15/DataBase/Schema.sql;
```

3. Insert the sample data:

```sql
SOURCE medibook-15/DataBase/sampledata.sql;
```

4. Set the database password in the terminal before starting the services. All five services read the same `MEDIBOOK_DB_PASSWORD` environment variable:

```powershell
$env:MEDIBOOK_DB_PASSWORD = "your clinic_user MySQL password"
```

Keep the password out of source files. If this repository previously contained a real database password, change that password in MySQL before using the shared repository.

Create at least three test patients through the registration page: one without insurance, one with `BASIC`, and one with `GOLD`. Do not insert patient rows directly in SQL because registration hashes each password.

## Running the Microservices

The system contains five independent Flask services.

Install each service's dependencies and run it from its own directory:

| Service | Port | Command |
|---|---:|---|
| Appointment | 5001 | `python app.py` |
| Doctor | 5002 | `python app.py` |
| Billing | 5003 | `python app.py` |
| Patient | 5004 | `python app.py` |
| Notification | 5005 | `python app.py` |

Example:

```powershell
cd medibook-15\Services\doctor
pip install -r requirements.txt
python app.py
```

Repeat in a separate terminal for the other service directories. Set `MEDIBOOK_DB_PASSWORD` in each terminal before starting its service.

### Health Checks

Verify that each service is running:

- http://localhost:5001/health
- http://localhost:5002/health
- http://localhost:5003/health
- http://localhost:5004/health
- http://localhost:5005/health

Each service should return a healthy status.

## Running the Java Web Application

1. Make sure all five microservices and MySQL are running.
2. Navigate to the web application directory:

```powershell
cd medibook-15\webapp
```

3. Build the application using Maven:

```bash
mvn clean package
```

4. Copy the generated WAR file:

```text
target/medibook.war
```

to the Tomcat `webapps` directory.

5. Start Apache Tomcat.
6. Open the application:

```text
http://localhost:8080/medibook/
```

## Booking Features

- Viewing available doctors and appointment slots.
- Patient login and registration.
- Displaying booking details before confirmation.
- Retrieving price quotes from the Billing Service.
- Booking appointments through the Appointment Service.
- Generating invoices.
- Sending booking notifications through Email and SMS logging.
- Displaying the booking confirmation and payment breakdown.
- Viewing and cancelling a patient's confirmed appointments.
- Viewing appointments by doctor and date, and marking confirmed visits completed.

## Phase 3: End-to-End Flow

The web application routes backend calls through Servlets. After signing in, patients can use **My Appointments** to review or cancel a confirmed appointment. A cancelled slot is released for another booking. The **Doctor Dashboard** lets a user select a doctor and date, see patient names and appointment details, and mark a confirmed visit completed.

For team 15, the clinic name is `MediBook-15`, the booking fee is EGP 35, and the loyalty discount applies after 3 completed visits.

To demonstrate the full flow:

1. Start MySQL, load `medibook-15/DataBase/Schema.sql` and `sampledata.sql`, then set `MEDIBOOK_DB_PASSWORD` in each service terminal.
2. Start all five Flask services and confirm their `/health` endpoints return `UP`.
3. Build and deploy the WAR to Tomcat, then register or sign in to the web app.
4. Book an available slot, check the confirmation and invoice, cancel the appointment from **My Appointments**, then book the released slot again.
5. Open **Doctor Dashboard**, select that doctor and date, and mark the confirmed appointment completed. Confirm the patient visit count and notification log in MySQL.
6. For the unavailable-service demonstration, stop a dependent service and repeat its related action. The caller should return a JSON `503` response or show the friendly error page.

## API Testing

The Postman collection is available in:

```text
medibook-15/postman/medibook-T.postman_collection.json
```

Import this collection into Postman to test the available service endpoints.

Update the collection variables when using different local configurations or sample IDs.
