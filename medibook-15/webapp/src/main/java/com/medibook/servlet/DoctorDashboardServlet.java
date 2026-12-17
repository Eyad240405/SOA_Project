package com.medibook.servlet;

import com.medibook.config.AppConfig;
import com.medibook.util.ApiClient;
import com.medibook.util.ApiClient.ApiResponse;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

@WebServlet("/doctor-dashboard")
public class DoctorDashboardServlet extends HttpServlet {
    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        String doctorId = request.getParameter("doctorId") == null ? "" : request.getParameter("doctorId").trim();
        String date = request.getParameter("date") == null ? "" : request.getParameter("date").trim();

        ApiResponse doctorsResponse = ApiClient.get(AppConfig.DOCTOR_SERVICE_URL + "/api/doctors");
        if (!doctorsResponse.is2xx()) {
            forwardError(request, response, message(doctorsResponse));
            return;
        }
        List<Map<String, Object>> doctors = new ArrayList<>();
        try {
            JSONArray array = new JSONArray(doctorsResponse.body());
            for (int i = 0; i < array.length(); i++) {
                JSONObject doctor = array.getJSONObject(i);
                Map<String, Object> row = new LinkedHashMap<>();
                row.put("doctor_id", doctor.optInt("doctor_id"));
                row.put("name", doctor.optString("name", ""));
                row.put("specialty", doctor.optString("specialty", ""));
                doctors.add(row);
            }
        } catch (JSONException ex) {
            forwardError(request, response, "The Doctor service returned data we could not read.");
            return;
        }

        request.setAttribute("doctors", doctors);
        request.setAttribute("selectedDoctorId", doctorId);
        request.setAttribute("selectedDate", date);
        if (!doctorId.isEmpty() && !date.isEmpty()) {
            if (!doctorId.matches("[1-9][0-9]*")) {
                forwardError(request, response, "Choose a valid doctor.");
                return;
            }
            String url = AppConfig.APPOINTMENT_SERVICE_URL + "/api/appointments?doctor_id="
                    + URLEncoder.encode(doctorId, StandardCharsets.UTF_8) + "&date="
                    + URLEncoder.encode(date, StandardCharsets.UTF_8);
            ApiResponse appointmentsResponse = ApiClient.get(url);
            if (!appointmentsResponse.is2xx()) {
                forwardError(request, response, message(appointmentsResponse));
                return;
            }
            try {
                JSONArray array = new JSONArray(appointmentsResponse.body());
                List<Map<String, Object>> appointments = new ArrayList<>();
                for (int i = 0; i < array.length(); i++) {
                    JSONObject appointment = array.getJSONObject(i);
                    Map<String, Object> row = new LinkedHashMap<>();
                    row.put("appointment_id", appointment.optInt("appointment_id"));
                    row.put("patient_name", appointment.optString("patient_name", ""));
                    row.put("start_time", appointment.optString("start_time", ""));
                    row.put("status", appointment.optString("status", ""));
                    row.put("reason", appointment.optString("reason", ""));
                    appointments.add(row);
                }
                request.setAttribute("appointments", appointments);
            } catch (JSONException ex) {
                forwardError(request, response, "The Appointment service returned data we could not read.");
                return;
            }
        }
        request.getRequestDispatcher("/doctor.jsp").forward(request, response);
    }

    private void forwardError(HttpServletRequest request, HttpServletResponse response, String message)
            throws ServletException, IOException {
        request.setAttribute("errorMessage", message);
        request.getRequestDispatcher("/error.jsp").forward(request, response);
    }

    private String message(ApiResponse result) {
        try {
            JSONObject error = new JSONObject(result.body()).optJSONObject("error");
            if (error != null && !error.optString("message").isBlank()) return error.getString("message");
        } catch (JSONException ignored) { }
        return result.statusCode() == 503
                ? "This service is temporarily unavailable, please try again"
                : "Request failed (HTTP " + result.statusCode() + ").";
    }
}
