<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.List, java.util.Map, java.net.URLEncoder" %>

<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>MediBook - Doctors & Slots</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 30px;
            background: #f4f7fb;
            color: #263238;
        }
        h2, h3 { color: #176b87; }
        table {
            border-collapse: collapse;
            background: white;
            margin-top: 15px;
            min-width: 650px;
        }
        th, td {
            border: 1px solid #ccd5df;
            padding: 10px;
            text-align: left;
        }
        th { background: #eaf2f7; }
        a { color: #176b87; }
        .book-button {
            display: inline-block;
            background: #21845b;
            color: white;
            padding: 7px 13px;
            border-radius: 5px;
            text-decoration: none;
        }
        .book-button:hover { background: #176b43; }
        input, button {
            padding: 7px;
            margin: 5px;
        }
        .error { color: #b42318; }
        .available { color: #21845b; font-weight: bold; }
    </style>
</head>
<body>

    <h2>Doctors Directory</h2>

    <% if (session.getAttribute("patient_name") != null) { %>
        <p>
            Signed in as:
            <strong><%= session.getAttribute("patient_name") %></strong>
            (ID: <%= session.getAttribute("patient_id") %>)
        </p>
        <nav>
            <a href="<%= request.getContextPath() %>/appointments">My Appointments</a>
            <a href="<%= request.getContextPath() %>/doctor-dashboard">Doctor Dashboard</a>
        </nav>
    <% } %>

    <% if (request.getAttribute("errorMessage") != null) { %>
        <p class="error"><%= request.getAttribute("errorMessage") %></p>
    <% } %>

    <form action="<%= request.getContextPath() %>/doctors" method="get">
        <label>Filter by Specialty:</label>
        <input
            type="text"
            name="specialty"
            value="<%= request.getAttribute("specialty") != null ? request.getAttribute("specialty") : "" %>"
            placeholder="e.g. Cardiology"
        />
        <button type="submit">Filter</button>
        <a href="<%= request.getContextPath() %>/doctors">Reset</a>
    </form>

    <%
        List<Map<String, Object>> doctors =
            (List<Map<String, Object>>) request.getAttribute("doctors");

        String selectedSpecialty =
            request.getAttribute("specialty") != null
                ? request.getAttribute("specialty").toString()
                : "";
    %>

    <table>
        <thead>
            <tr>
                <th>ID</th>
                <th>Name</th>
                <th>Specialty</th>
                <th>Consultation Fee</th>
                <th>Room</th>
                <th>Slots</th>
            </tr>
        </thead>
        <tbody>
        <% if (doctors != null && !doctors.isEmpty()) { %>
            <% for (Map<String, Object> doc : doctors) {
                Object docId = doc.get("doctor_id");
            %>
                <tr>
                    <td><%= docId %></td>
                    <td><%= doc.get("name") %></td>
                    <td><%= doc.get("specialty") %></td>
                    <td><%= doc.get("consultation_fee") %></td>
                    <td><%= doc.get("room") %></td>
                    <td>
                        <a href="<%= request.getContextPath() %>/doctors?doctorId=<%= docId %><%= !selectedSpecialty.isEmpty() ? "&amp;specialty=" + URLEncoder.encode(selectedSpecialty, "UTF-8") : "" %>">
                            View Slots
                        </a>
                    </td>
                </tr>
            <% } %>
        <% } else { %>
            <tr>
                <td colspan="6">No doctors found.</td>
            </tr>
        <% } %>
        </tbody>
    </table>

    <%
        Object selectedDoctorId = request.getAttribute("selectedDoctorId");

        if (selectedDoctorId != null && !selectedDoctorId.toString().isEmpty()) {
    %>

        <h3>Slots for Doctor #<%= selectedDoctorId %></h3>

        <form action="<%= request.getContextPath() %>/doctors" method="get">
            <input type="hidden" name="doctorId" value="<%= selectedDoctorId %>" />

            <% if (!selectedSpecialty.isEmpty()) { %>
                <input type="hidden" name="specialty" value="<%= selectedSpecialty %>" />
            <% } %>

            <label>Filter by Date:</label>
            <input
                type="date"
                name="date"
                value="<%= request.getAttribute("selectedDate") != null ? request.getAttribute("selectedDate") : "" %>"
            />
            <button type="submit">Load Slots</button>
        </form>

        <% if (request.getAttribute("slotErrorMessage") != null) { %>
            <p class="error"><%= request.getAttribute("slotErrorMessage") %></p>
        <% } %>

        <%
            List<Map<String, Object>> slots =
                (List<Map<String, Object>>) request.getAttribute("slots");
        %>

        <table>
            <thead>
                <tr>
                    <th>Slot ID</th>
                    <th>Date</th>
                    <th>Start Time</th>
                    <th>Status</th>
                    <th>Action</th>
                </tr>
            </thead>
            <tbody>
            <% if (slots != null && !slots.isEmpty()) { %>
                <% for (Map<String, Object> slot : slots) {
                    String status = String.valueOf(slot.get("status"));
                %>
                    <tr>
                        <td><%= slot.get("slot_id") %></td>
                        <td><%= slot.get("slot_date") %></td>
                        <td><%= slot.get("start_time") %></td>
                        <td><%= status %></td>
                        <td>
                            <% if ("AVAILABLE".equalsIgnoreCase(status)) { %>
                                <a class="book-button"
                                   href="<%= request.getContextPath() %>/book?doctorId=<%= selectedDoctorId %>&amp;slotId=<%= slot.get("slot_id") %>">
                                    Book
                                </a>
                            <% } else { %>
                                -
                            <% } %>
                        </td>
                    </tr>
                <% } %>
            <% } else { %>
                <tr>
                    <td colspan="5">No slots available for this selection.</td>
                </tr>
            <% } %>
            </tbody>
        </table>

    <% } %>

</body>
</html>
