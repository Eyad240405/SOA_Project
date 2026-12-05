<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<!DOCTYPE html>
<html>
<head>
    <title>MediBook - Register</title>
</head>
<body>
    <h2>Patient Registration</h2>
    <% if (request.getAttribute("errorMessage") != null) { %>
        <p style="color:red;"><%= request.getAttribute("errorMessage") %></p>
    <% } %>
    <form action="<%= request.getContextPath() %>/register" method="post">
        <label>Name:</label><br/>
        <input type="text" name="name" value="<%= request.getAttribute("name") != null ? request.getAttribute("name") : "" %>" required/><br/><br/>

        <label>Email:</label><br/>
        <input type="email" name="email" value="<%= request.getAttribute("email") != null ? request.getAttribute("email") : "" %>" required/><br/><br/>

        <label>Phone:</label><br/>
        <input type="text" name="phone" value="<%= request.getAttribute("phone") != null ? request.getAttribute("phone") : "" %>" required/><br/><br/>

        <label>Password:</label><br/>
        <input type="password" name="password" required/><br/><br/>

        <label>Insurance Plan Code (optional):</label><br/>
        <input type="text" name="insurance_plan_code" value="<%= request.getAttribute("insurance_plan_code") != null ? request.getAttribute("insurance_plan_code") : "" %>"/><br/><br/>

        <button type="submit">Register</button>
    </form>
    <p>Already registered? <a href="<%= request.getContextPath() %>/login">Log in</a></p>
</body>
</html>
