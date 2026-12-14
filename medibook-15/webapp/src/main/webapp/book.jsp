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
    JSONObject doctor = (JSONObject) request.getAttribute("doctor");
    JSONObject slot = (JSONObject) request.getAttribute("slot");
    JSONObject quote = (JSONObject) request.getAttribute("quote");

    String errorMessage = (String) request.getAttribute("errorMessage");
    String reason = (String) request.getAttribute("reason");

    String doctorId = (String) request.getAttribute("doctorId");
    String slotId = (String) request.getAttribute("slotId");

    boolean ready = doctor != null && slot != null && quote != null;
    if (reason == null) reason = "";
%>

<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Book Appointment - MediBook</title>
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
        h1 { color: #176b87; margin-top: 0; }
        h2 { color: #176b87; font-size: 20px; }
        .details, .price-box {
            background: #f4f8fb;
            padding: 16px;
            border-radius: 8px;
            margin: 18px 0;
            line-height: 1.8;
        }
        .price-box { background: #eef7f5; }
        label {
            display: block;
            font-weight: bold;
            margin: 15px 0 7px;
        }
        textarea {
            width: 100%;
            box-sizing: border-box;
            min-height: 100px;
            padding: 11px;
            border: 1px solid #ccd5df;
            border-radius: 6px;
            font-size: 15px;
            resize: vertical;
        }
        button {
            background: #176b87;
            color: white;
            border: 0;
            padding: 12px 22px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 16px;
            margin-top: 15px;
        }
        button:hover { background: #10536b; }
        .error {
            background: #fdecec;
            color: #a12626;
            padding: 12px;
            border-radius: 6px;
            margin: 15px 0;
        }
        a { color: #176b87; }
        .back { display: inline-block; margin-top: 20px; }
    </style>
</head>
<body>
<div class="container">
    <h1>Book an Appointment</h1>

    <% if (errorMessage != null) { %>
        <div class="error"><%= escapeHtml(errorMessage) %></div>
    <% } %>

    <% if (ready) { %>
        <h2>Doctor Details</h2>
        <div class="details">
            <strong>Doctor:</strong> <%= escapeHtml(doctor.opt("name")) %><br>
            <strong>Specialty:</strong> <%= escapeHtml(doctor.opt("specialty")) %><br>
            <strong>Room:</strong> <%= escapeHtml(doctor.opt("room")) %><br>
            <strong>Appointment Date:</strong> <%= escapeHtml(slot.opt("slot_date")) %><br>
            <strong>Appointment Time:</strong> <%= escapeHtml(slot.opt("start_time")) %>
        </div>

        <h2>Price Summary</h2>
        <div class="price-box">
            <strong>Consultation Fee:</strong>
            <%= escapeHtml(quote.opt("consultation_fee")) %><br>

            <strong>Loyalty Discount:</strong>
            <%= escapeHtml(quote.opt("loyalty_discount")) %><br>

            <strong>Insurance Plan:</strong>
            <%= escapeHtml(quote.opt("insurance_plan")) %><br>

            <strong>Insurance Covered:</strong>
            <%= escapeHtml(quote.opt("insurance_covered")) %><br>

            <strong>Booking Fee:</strong>
            <%= escapeHtml(quote.opt("booking_fee")) %><br>

            <hr>
            <strong>Total:</strong>
            <%= escapeHtml(quote.opt("total")) %>
        </div>

        <form method="post" action="<%= request.getContextPath() %>/book">
            <input type="hidden" name="doctorId" value="<%= escapeHtml(doctorId) %>">
            <input type="hidden" name="slotId" value="<%= escapeHtml(slotId) %>">

            <label for="reason">Reason for Visit</label>
            <textarea id="reason" name="reason" maxlength="255"
                      required placeholder="Describe the reason for your visit..."><%= escapeHtml(reason) %></textarea>

            <button type="submit">Confirm Booking</button>
        </form>
    <% } else { %>
        <p>Booking details are unavailable. Please return to the doctors page and select an available slot.</p>
    <% } %>

    <a class="back" href="<%= request.getContextPath() %>/doctors">Back to Doctors</a>
</div>
</body>
</html>
