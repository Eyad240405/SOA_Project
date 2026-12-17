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

@WebServlet("/complete")
public class CompleteServlet extends HttpServlet {
    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        HttpSession session = request.getSession(false);
        if (session == null || session.getAttribute("patient_id") == null) {
            response.sendRedirect(request.getContextPath() + "/login");
            return;
        }
        String id = request.getParameter("appointmentId");
        String doctorId = request.getParameter("doctorId");
        String date = request.getParameter("date");
        if (id == null || !id.matches("[1-9][0-9]*")) {
            request.setAttribute("errorMessage", "Choose a valid appointment to complete.");
            request.getRequestDispatcher("/error.jsp").forward(request, response);
            return;
        }

        ApiResponse result = ApiClient.put(AppConfig.APPOINTMENT_SERVICE_URL
                + "/api/appointments/" + id + "/complete");
        if (!result.is2xx()) {
            request.setAttribute("errorMessage", message(result));
            request.getRequestDispatcher("/error.jsp").forward(request, response);
            return;
        }
        session.setAttribute("dashboardNotice", "Appointment #" + id + " was marked completed.");
        String redirect = request.getContextPath() + "/doctor-dashboard?doctorId=" +
                java.net.URLEncoder.encode(doctorId == null ? "" : doctorId, java.nio.charset.StandardCharsets.UTF_8) +
                "&date=" + java.net.URLEncoder.encode(date == null ? "" : date, java.nio.charset.StandardCharsets.UTF_8);
        response.sendRedirect(redirect);
    }

    private String message(ApiResponse result) {
        try {
            JSONObject error = new JSONObject(result.body()).optJSONObject("error");
            if (error != null && !error.optString("message").isBlank()) return error.getString("message");
        } catch (JSONException ignored) { }
        return result.statusCode() == 503
                ? "This service is temporarily unavailable, please try again"
                : "Could not complete appointment (HTTP " + result.statusCode() + ").";
    }
}
