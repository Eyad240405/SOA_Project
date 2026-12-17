<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.List, java.util.Map" %>
<%!
    private String html(Object value) {
        if (value == null) return "";
        return value.toString().replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;").replace("\"", "&quot;").replace("'", "&#39;");
    }
%>
<%
    List<Map<String, Object>> appointments = (List<Map<String, Object>>) request.getAttribute("appointments");
%>
<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>My Appointments - MediBook</title>
<style>
body{font-family:Arial,sans-serif;margin:32px;background:#f4f7fb;color:#263238}h1{color:#176b87}
nav a{margin-right:16px;color:#176b87}table{border-collapse:collapse;background:white;margin-top:20px;width:100%}
th,td{border:1px solid #ccd5df;padding:10px;text-align:left}th{background:#eaf2f7}
.notice{padding:12px;background:#e8f7ee;color:#176b43;border-radius:6px}.cancel{background:#b42318;color:white;border:0;padding:8px 12px;border-radius:4px;cursor:pointer}
</style></head><body>
<h1>My Appointments</h1>
<nav><a href="<%= request.getContextPath() %>/doctors">Doctors</a><a href="<%= request.getContextPath() %>/doctor-dashboard">Doctor dashboard</a></nav>
<% if (request.getAttribute("notice") != null) { %><p class="notice"><%= html(request.getAttribute("notice")) %></p><% } %>
<table><thead><tr><th>Appointment</th><th>Doctor</th><th>Date</th><th>Time</th><th>Reason</th><th>Status</th><th>Action</th></tr></thead><tbody>
<% if (appointments == null || appointments.isEmpty()) { %>
<tr><td colspan="7">You have no appointments yet.</td></tr>
<% } else { for (Map<String, Object> appointment : appointments) { %>
<tr><td>#<%= html(appointment.get("appointment_id")) %></td>
<td><%= html(appointment.get("doctor_name")) %> (Room <%= html(appointment.get("room")) %>)</td>
<td><%= html(appointment.get("slot_date")) %></td><td><%= html(appointment.get("start_time")) %></td>
<td><%= html(appointment.get("reason")) %></td><td><%= html(appointment.get("status")) %></td><td>
<% if ("CONFIRMED".equals(appointment.get("status"))) { %>
<form method="post" action="<%= request.getContextPath() %>/cancel" onsubmit="return confirm('Cancel this appointment?');">
<input type="hidden" name="appointmentId" value="<%= html(appointment.get("appointment_id")) %>"><button class="cancel" type="submit">Cancel</button></form>
<% } else { %>—<% } %></td></tr>
<% } } %>
</tbody></table></body></html>
