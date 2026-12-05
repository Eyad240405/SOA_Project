
<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.List, java.util.Map, java.net.URLEncoder" %>

<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>MediBook - Doctors & Slots</title>
</head>
<body>

    <h2>Doctors Directory</h2>

    <% if (session.getAttribute("patient_name") != null) { %>
        <p>
            Signed in as:
            <strong><%= session.getAttribute("patient_name") %></strong>
            (ID: <%= session.getAttribute("patient_id") %>)
        </p>
    <% } %>

    <% if (request.getAttribute("errorMessage") != null) { %>
        <p style="color:red;">
            <%= request.getAttribute("errorMessage") %>
        </p>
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

    <br/>

    <%
        List<Map<String, Object>> doctors =
            (List<Map<String, Object>>) request.getAttribute("doctors");

        String selectedSpecialty =
            request.getAttribute("specialty") != null
                ? request.getAttribute("specialty").toString()
                : "";
    %>

    <table border="1" cellpadding="6" cellspacing="0">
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

            <input
                type="hidden"
                name="doctorId"
                value="<%= selectedDoctorId %>"
            />

            <% if (!selectedSpecialty.isEmpty()) { %>

                <input
                    type="hidden"
                    name="specialty"
                    value="<%= selectedSpecialty %>"
                />

            <% } %>

            <label>Filter by Date:</label>

            <input
                type="date"
                name="date"
                value="<%= request.getAttribute("selectedDate") != null ? request.getAttribute("selectedDate") : "" %>"
            />

            <button type="submit">Load Slots</button>

        </form>

        <br/>

        <% if (request.getAttribute("slotErrorMessage") != null) { %>

            <p style="color:red;">
                <%= request.getAttribute("slotErrorMessage") %>
            </p>

        <% } %>

        <%
            List<Map<String, Object>> slots =
                (List<Map<String, Object>>) request.getAttribute("slots");
        %>

        <table border="1" cellpadding="6" cellspacing="0">

            <thead>
                <tr>
                    <th>Slot ID</th>
                    <th>Date</th>
                    <th>Start Time</th>
                    <th>Status</th>
                </tr>
            </thead>

            <tbody>

            <% if (slots != null && !slots.isEmpty()) { %>

                <% for (Map<String, Object> slot : slots) { %>

                    <tr>
                        <td><%= slot.get("slot_id") %></td>
                        <td><%= slot.get("slot_date") %></td>
                        <td><%= slot.get("start_time") %></td>
                        <td><%= slot.get("status") %></td>
                    </tr>

                <% } %>

            <% } else { %>

                <tr>
                    <td colspan="4">
                        No slots available for this selection.
                    </td>
                </tr>

            <% } %>

            </tbody>

        </table>

    <% } %>

</body>
</html>
