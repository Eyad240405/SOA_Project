<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="org.json.JSONObject" %>

<%!
    private String escapeHtml(Object value) {
        if (value == null) return "";
        return value.toString()
                .replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace("\"", "&quot;")
                .replace("'", "&#39;");
    }
%>

<%
    JSONObject booking = (JSONObject) request.getAttribute("booking");
    JSONObject doctor = (JSONObject) request.getAttribute("doctor");
    JSONObject slot = (JSONObject) request.getAttribute("slot");
    JSONObject invoice = (JSONObject) request.getAttribute("invoice");

    boolean valid = booking != null && doctor != null && slot != null && invoice != null;
%>

<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Booking Confirmation - MediBook</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #f4f7fb;
            margin: 0;
            padding: 30px;
            color: #263238;
        }
        .container {
            max-width: 650px;
            margin: 30px auto;
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 3px 12px rgba(0,0,0,0.08);
        }
        h1 { color: #21845b; }
        h2 { color: #176b87; font-size: 20px; }
        .success {
            background: #e8f7ee;
            color: #176b43;
            padding: 15px;
            border-radius: 8px;
            margin: 18px 0;
        }
        .details {
            background: #f4f8fb;
            padding: 16px;
            border-radius: 8px;
            margin: 18px 0;
            line-height: 1.9;
        }
        a.button {
            display: inline-block;
            background: #176b87;
            color: white;
            text-decoration: none;
            padding: 12px 20px;
            border-radius: 6px;
            margin-top: 15px;
        }
    </style>
</head>
<body>
<div class="container">

    <% if (valid) { %>
        <h1>Booking Confirmed!</h1>

        <div class="success">
            Your appointment has been booked successfully.
        </div>

        <div class="details">
            <h2>Appointment Details</h2>

            <strong>Appointment ID:</strong>
            <%= escapeHtml(booking.opt("appointment_id")) %><br>

            <strong>Status:</strong>
            <%= escapeHtml(booking.opt("status")) %><br>

            <strong>Doctor:</strong>
            <%= escapeHtml(doctor.opt("name")) %><br>

            <strong>Room:</strong>
            <%= escapeHtml(doctor.opt("room")) %><br>

            <strong>Date:</strong>
            <%= escapeHtml(slot.opt("slot_date")) %><br>

            <strong>Time:</strong>
            <%= escapeHtml(slot.opt("start_time")) %>
        </div>

        <div class="details">
            <h2>Payment Summary</h2>

            <strong>Insurance Covered:</strong>
            <%= escapeHtml(invoice.opt("insurance_covered")) %><br>

            <strong>Booking Fee:</strong>
            <%= escapeHtml(invoice.opt("booking_fee")) %><br>

            <strong>Total Amount:</strong>
            <%= escapeHtml(invoice.opt("total")) %>
        </div>

        <p>
            <strong>Notification Status:</strong>
            <%= escapeHtml(booking.opt("notification")) %>
        </p>

        <a class="button" href="<%= request.getContextPath() %>/doctors">
            Back to Doctors
        </a>

    <% } else { %>
        <h1>Confirmation Unavailable</h1>
        <p>We could not display the booking details. Please check your appointments or contact the clinic.</p>
        <a class="button" href="<%= request.getContextPath() %>/doctors">
            Back to Doctors
        </a>
    <% } %>

</div>
</body>
</html>
