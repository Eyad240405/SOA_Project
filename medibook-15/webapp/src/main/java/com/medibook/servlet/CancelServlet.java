package com.medibook.servlet;

import com.medibook.config.AppConfig;
import com.medibook.util.ApiClient;
import com.medibook.util.ApiClient.ApiResponse;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import java.io.IOException;
import org.json.JSONException;
import org.json.JSONObject;

@WebServlet("/cancel")
public class CancelServlet extends HttpServlet {
    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        HttpSession session = request.getSession(false);
        if (session == null || session.getAttribute("patient_id") == null) {
            response.sendRedirect(request.getContextPath() + "/login");
            return;
        }

        String id = request.getParameter("appointmentId");
        if (id == null || !id.matches("[1-9][0-9]*")) {
            request.setAttribute("errorMessage", "Choose a valid appointment to cancel.");
            request.getRequestDispatcher("/error.jsp").forward(request, response);
            return;
        }

        ApiResponse appointment = ApiClient.get(AppConfig.APPOINTMENT_SERVICE_URL
                + "/api/appointments/" + id);
        if (!appointment.is2xx()) {
            request.setAttribute("errorMessage", errorMessage(appointment));
            request.getRequestDispatcher("/error.jsp").forward(request, response);
            return;
        }
        try {
            int ownerId = new JSONObject(appointment.body()).optInt("patient_id", -1);
            int sessionPatientId = Integer.parseInt(String.valueOf(session.getAttribute("patient_id")));
            if (ownerId != sessionPatientId) {
                request.setAttribute("errorMessage", "That appointment was not found in your account.");
                request.getRequestDispatcher("/error.jsp").forward(request, response);
                return;
            }
        } catch (JSONException | NumberFormatException ex) {
            request.setAttribute("errorMessage", "The service returned appointment data we could not read.");
            request.getRequestDispatcher("/error.jsp").forward(request, response);
            return;
        }

        ApiResponse result = ApiClient.put(AppConfig.APPOINTMENT_SERVICE_URL
                + "/api/appointments/" + id + "/cancel");
        if (!result.is2xx()) {
            request.setAttribute("errorMessage", errorMessage(result));
            request.getRequestDispatcher("/error.jsp").forward(request, response);
            return;
        }

        session.setAttribute("appointmentNotice", "Appointment #" + id + " was cancelled.");
        response.sendRedirect(request.getContextPath() + "/appointments");
    }

    private String errorMessage(ApiResponse result) {
        try {
            JSONObject error = new JSONObject(result.body()).optJSONObject("error");
            if (error != null && !error.optString("message").isBlank()) return error.getString("message");
        } catch (JSONException ignored) { }
        return result.statusCode() == 503
                ? "This service is temporarily unavailable, please try again"
                : "Could not cancel appointment (HTTP " + result.statusCode() + ").";
    }
}
