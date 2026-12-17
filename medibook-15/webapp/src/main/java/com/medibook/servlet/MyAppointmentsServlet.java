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
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

@WebServlet("/appointments")
public class MyAppointmentsServlet extends HttpServlet {
    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        HttpSession session = request.getSession(false);
        if (session == null || session.getAttribute("patient_id") == null) {
            response.sendRedirect(request.getContextPath() + "/login");
            return;
        }
        int patientId;
        try {
            patientId = Integer.parseInt(String.valueOf(session.getAttribute("patient_id")));
        } catch (NumberFormatException ex) {
            session.invalidate();
            response.sendRedirect(request.getContextPath() + "/login");
            return;
        }

        Object notice = session.getAttribute("appointmentNotice");
        if (notice != null) {
            request.setAttribute("notice", notice);
            session.removeAttribute("appointmentNotice");
        }

        ApiResponse patientResponse = ApiClient.get(
                AppConfig.PATIENT_SERVICE_URL + "/api/patients/" + patientId + "/appointments");
        if (!patientResponse.is2xx()) {
            forwardError(request, response, message(patientResponse));
            return;
        }

        try {
            JSONObject patient = new JSONObject(patientResponse.body());
            JSONArray appointments = patient.optJSONArray("appointments");
            List<Map<String, Object>> rows = new ArrayList<>();
            if (appointments != null) {
                for (int i = 0; i < appointments.length(); i++) {
                    JSONObject appointment = appointments.getJSONObject(i);
                    Map<String, Object> row = new LinkedHashMap<>();
                    row.put("appointment_id", appointment.optInt("appointment_id"));
                    row.put("doctor_id", appointment.optInt("doctor_id"));
                    row.put("slot_id", appointment.optInt("slot_id"));
                    row.put("reason", appointment.optString("reason", ""));
                    row.put("status", appointment.optString("status", ""));

                    ApiResponse doctorResponse = ApiClient.get(AppConfig.DOCTOR_SERVICE_URL
                            + "/api/doctors/" + appointment.optInt("doctor_id"));
                    ApiResponse slotResponse = ApiClient.get(AppConfig.DOCTOR_SERVICE_URL
                            + "/api/slots/" + appointment.optInt("slot_id"));
                    if (!doctorResponse.is2xx() || !slotResponse.is2xx()) {
                        forwardError(request, response,
                                !doctorResponse.is2xx() ? message(doctorResponse) : message(slotResponse));
                        return;
                    }
                    JSONObject doctor = new JSONObject(doctorResponse.body());
                    JSONObject slot = new JSONObject(slotResponse.body());
                    row.put("doctor_name", doctor.optString("name", "Doctor"));
                    row.put("room", doctor.optString("room", ""));
                    row.put("slot_date", slot.optString("slot_date", ""));
                    row.put("start_time", slot.optString("start_time", ""));
                    rows.add(row);
                }
            }
            request.setAttribute("appointments", rows);
            request.getRequestDispatcher("/my-appointments.jsp").forward(request, response);
        } catch (JSONException ex) {
            forwardError(request, response, "The service returned appointment data we could not read.");
        }
    }

    private void forwardError(HttpServletRequest request, HttpServletResponse response, String message)
            throws ServletException, IOException {
        request.setAttribute("errorMessage", message);
        request.getRequestDispatcher("/error.jsp").forward(request, response);
    }

    private String message(ApiResponse response) {
        try {
            JSONObject error = new JSONObject(response.body()).optJSONObject("error");
            if (error != null && !error.optString("message").isBlank()) return error.getString("message");
        } catch (JSONException ignored) { }
        return response.statusCode() == 503
                ? "This service is temporarily unavailable, please try again"
                : "Could not load appointments (HTTP " + response.statusCode() + ").";
    }
}
