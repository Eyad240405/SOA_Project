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
- Java JDK 21
- Apache Maven
- Apache Tomcat 10.1

## Database Setup

1. Start MySQL.
2. Execute the database schema:

```sql
SOURCE DataBase/Schema.sql;
```

3. Insert the sample data:

```sql
SOURCE DataBase/sampledata.sql;
```

4. Update the database connection settings in the service configuration files to match your local MySQL username and password.

## Running the Microservices

The system contains five independent Flask services.

Install the required Python packages:

```bash
pip install flask mysql-connector-python requests werkzeug
```

Run each service from its own directory:

| Service | Port | Command |
|---|---:|---|
| Appointment | 5001 | `python app.py` |
| Doctor | 5002 | `python app.py` |
| Billing | 5003 | `python app.py` |
| Patient | 5004 | `python app.py` |
| Notification | 5005 | `python app.py` |

Example:

```bash
cd Services/doctor
python app.py
```

Repeat for the other services.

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

```bash
cd webapp
```

3. Build the application using Maven:

```bash
mvn clean package
```

4. Copy the generated WAR file:

```text
webapp/target/medibook.war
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

## API Testing

The Postman collection is available in:

```text
postman/medibook-T.postman_collection.json
```

Import this collection into Postman to test the available service endpoints.

Update the collection variables when using different local configurations or sample IDs.