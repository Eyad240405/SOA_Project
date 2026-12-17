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
    List<Map<String, Object>> doctors = (List<Map<String, Object>>) request.getAttribute("doctors");
    List<Map<String, Object>> appointments = (List<Map<String, Object>>) request.getAttribute("appointments");
    String selectedDoctorId = String.valueOf(request.getAttribute("selectedDoctorId") == null ? "" : request.getAttribute("selectedDoctorId"));
    String selectedDate = String.valueOf(request.getAttribute("selectedDate") == null ? "" : request.getAttribute("selectedDate"));
    Object notice = session.getAttribute("dashboardNotice");
    if (notice != null) session.removeAttribute("dashboardNotice");
%>
<!DOCTYPE html>
<html><head><meta charset="UTF-8"><title>Doctor Dashboard - MediBook</title>
<style>
body{font-family:Arial,sans-serif;margin:32px;background:#f4f7fb;color:#263238}h1{color:#176b87}nav a{margin-right:16px;color:#176b87}
form.filter{background:white;padding:16px;border-radius:8px;margin:20px 0}input,select,button{padding:8px;margin-right:8px}
table{border-collapse:collapse;background:white;margin-top:20px;width:100%}th,td{border:1px solid #ccd5df;padding:10px;text-align:left}th{background:#eaf2f7}
.notice{padding:12px;background:#e8f7ee;color:#176b43;border-radius:6px}.complete{background:#21845b;color:white;border:0;padding:8px 12px;border-radius:4px;cursor:pointer}
</style></head><body>
<h1>Doctor Dashboard</h1><nav><a href="<%= request.getContextPath() %>/doctors">Doctors</a><a href="<%= request.getContextPath() %>/appointments">My appointments</a></nav>
<% if (notice != null) { %><p class="notice"><%= html(notice) %></p><% } %>
<form class="filter" method="get" action="<%= request.getContextPath() %>/doctor-dashboard">
<label for="doctorId">Doctor</label><select id="doctorId" name="doctorId" required>
<option value="">Select a doctor</option>
<% if (doctors != null) for (Map<String, Object> doctor : doctors) { String id = String.valueOf(doctor.get("doctor_id")); %>
<option value="<%= html(id) %>" <%= id.equals(selectedDoctorId) ? "selected" : "" %>><%= html(doctor.get("name")) %> — <%= html(doctor.get("specialty")) %></option>
<% } %></select>
<label for="date">Date</label><input id="date" type="date" name="date" value="<%= html(selectedDate) %>" required><button type="submit">Show appointments</button>
</form>
<% if (!selectedDoctorId.isEmpty() && !selectedDate.isEmpty()) { %>
<h2>Appointments for <%= html(selectedDate) %></h2><table><thead><tr><th>Appointment</th><th>Time</th><th>Patient</th><th>Reason</th><th>Status</th><th>Action</th></tr></thead><tbody>
<% if (appointments == null || appointments.isEmpty()) { %><tr><td colspan="6">No appointments for this doctor on that date.</td></tr>
<% } else for (Map<String, Object> appointment : appointments) { %><tr>
<td>#<%= html(appointment.get("appointment_id")) %></td><td><%= html(appointment.get("start_time")) %></td>
<td><%= html(appointment.get("patient_name")) %></td><td><%= html(appointment.get("reason")) %></td><td><%= html(appointment.get("status")) %></td><td>
<% if ("CONFIRMED".equals(appointment.get("status"))) { %>
<form method="post" action="<%= request.getContextPath() %>/complete"><input type="hidden" name="appointmentId" value="<%= html(appointment.get("appointment_id")) %>">
<input type="hidden" name="doctorId" value="<%= html(selectedDoctorId) %>"><input type="hidden" name="date" value="<%= html(selectedDate) %>"><button class="complete" type="submit">Mark completed</button></form>
<% } else { %>—<% } %></td></tr><% } %>
</tbody></table><% } %>
</body></html>
