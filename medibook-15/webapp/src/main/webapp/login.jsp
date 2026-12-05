<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<!DOCTYPE html>
<html>
<head>
    <title>MediBook - Login</title>
</head>
<body>
    <h2>Patient Login</h2>
    <% if (request.getAttribute("successMessage") != null) { %>
        <p style="color:green;"><%= request.getAttribute("successMessage") %></p>
    <% } %>
    <% if (request.getAttribute("errorMessage") != null) { %>
        <p style="color:red;"><%= request.getAttribute("errorMessage") %></p>
    <% } %>
    <form action="<%= request.getContextPath() %>/login" method="post">
        <label>Email:</label><br/>
        <input type="email" name="email" value="<%= request.getAttribute("email") != null ? request.getAttribute("email") : "" %>" required/><br/><br/>

        <label>Password:</label><br/>
        <input type="password" name="password" required/><br/><br/>

        <button type="submit">Login</button>
    </form>
    <p>New patient? <a href="<%= request.getContextPath() %>/register">Create an account</a></p>
</body>
</html>
