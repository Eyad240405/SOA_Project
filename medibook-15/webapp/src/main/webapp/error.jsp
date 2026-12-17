<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%!
    private String html(Object value) {
        if (value == null) return "";
        return value.toString().replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;").replace("\"", "&quot;").replace("'", "&#39;");
    }
%>
<!DOCTYPE html><html><head><meta charset="UTF-8"><title>Request Error - MediBook</title>
<style>body{font-family:Arial,sans-serif;margin:0;background:#f4f7fb;color:#263238}.card{max-width:620px;margin:12vh auto;background:white;padding:32px;border-radius:10px;box-shadow:0 3px 12px #00000014}h1{color:#b42318}a{color:#176b87}</style>
</head><body><main class="card"><h1>We couldn't complete that request</h1>
<p><%= html(request.getAttribute("errorMessage") == null ? "Please try again." : request.getAttribute("errorMessage")) %></p>
<p><a href="<%= request.getContextPath() %>/login">Sign in</a> · <a href="<%= request.getContextPath() %>/register">Register</a> · <a href="<%= request.getContextPath() %>/doctors">Back to doctors</a> · <a href="<%= request.getContextPath() %>/appointments">My appointments</a></p>
</main></body></html>
