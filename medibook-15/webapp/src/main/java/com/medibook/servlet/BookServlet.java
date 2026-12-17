package com.medibook.servlet;

import com.medibook.config.AppConfig;
import com.medibook.util.ApiClient;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import org.json.JSONArray;
import org.json.JSONObject;

import java.io.IOException;

@WebServlet("/book")
public class BookServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        Integer patientId = getPatientId(request);
        if (patientId == null) {
            response.sendRedirect(request.getContextPath() + "/login");
            return;
        }

        String doctorId = request.getParameter("doctorId");
        String slotId = request.getParameter("slotId");

        request.setAttribute("reason", "");

        if (!loadBookingData(request, patientId, doctorId, slotId)) {
            forwardError(request, response, String.valueOf(request.getAttribute("errorMessage")));
            return;
        }

        request.getRequestDispatcher("/book.jsp").forward(request, response);
    }

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        Integer patientId = getPatientId(request);
        if (patientId == null) {
            response.sendRedirect(request.getContextPath() + "/login");
            return;
        }

        request.setCharacterEncoding("UTF-8");

        String doctorId = request.getParameter("doctorId");
        String slotId = request.getParameter("slotId");
        String reason = request.getParameter("reason");

        request.setAttribute("reason", reason == null ? "" : reason);

        if (reason == null || reason.trim().isEmpty()) {
            request.setAttribute("errorMessage", "Please enter the reason for your visit.");
            if (!loadBookingData(request, patientId, doctorId, slotId)) {
                forwardError(request, response, String.valueOf(request.getAttribute("errorMessage")));
                return;
            }
            request.getRequestDispatcher("/book.jsp").forward(request, response);
            return;
        }

        if (reason.trim().length() > 255) {
            request.setAttribute("errorMessage", "The reason must not exceed 255 characters.");
            if (!loadBookingData(request, patientId, doctorId, slotId)) {
                forwardError(request, response, String.valueOf(request.getAttribute("errorMessage")));
                return;
            }
            request.getRequestDispatcher("/book.jsp").forward(request, response);
            return;
        }

        if (!loadBookingData(request, patientId, doctorId, slotId)) {
            forwardError(request, response, String.valueOf(request.getAttribute("errorMessage")));
            return;
        }

        try {
            JSONObject payload = new JSONObject()
                    .put("patient_id", patientId)
                    .put("doctor_id", Integer.parseInt(doctorId))
                    .put("slot_id", Integer.parseInt(slotId))
                    .put("reason", reason.trim());

            ApiClient.ApiResponse result = ApiClient.postJson(
                    AppConfig.APPOINTMENT_SERVICE_URL + "/api/appointments/book",
                    payload.toString()
            );

            if (result.statusCode() != 201) {
                forwardError(request, response, extractErrorMessage(result));
                return;
            }

            JSONObject booking = new JSONObject(result.body());

            request.setAttribute("booking", booking);
            request.setAttribute("doctor", booking.optJSONObject("doctor"));
            request.setAttribute("slot", booking.optJSONObject("slot"));
            request.setAttribute("invoice", booking.optJSONObject("invoice"));

            request.getRequestDispatcher("/confirmation.jsp").forward(request, response);

        } catch (Exception e) {
            forwardError(request, response, "Unable to complete the booking. Please try again.");
        }
    }

    private Integer getPatientId(HttpServletRequest request) {
        HttpSession session = request.getSession(false);

        if (session == null || session.getAttribute("patient_id") == null) {
            return null;
        }

        try {
            return Integer.parseInt(String.valueOf(session.getAttribute("patient_id")));
        } catch (NumberFormatException e) {
            return null;
        }
    }

    private boolean loadBookingData(
            HttpServletRequest request,
            int patientId,
            String doctorId,
            String slotId
    ) {
        request.setAttribute("doctorId", doctorId);
        request.setAttribute("slotId", slotId);

        try {
            int doctorNumber = Integer.parseInt(doctorId);
            int slotNumber = Integer.parseInt(slotId);

            ApiClient.ApiResponse doctorsResponse = ApiClient.get(
                    AppConfig.DOCTOR_SERVICE_URL + "/api/doctors"
            );

            if (doctorsResponse.statusCode() != 200) {
                request.setAttribute("errorMessage", extractErrorMessage(doctorsResponse));
                return false;
            }

            JSONArray doctors = new JSONArray(doctorsResponse.body());
            JSONObject selectedDoctor = null;

            for (int i = 0; i < doctors.length(); i++) {
                JSONObject doctor = doctors.getJSONObject(i);

                if (doctor.optInt("doctor_id") == doctorNumber) {
                    selectedDoctor = doctor;
                    break;
                }
            }

            if (selectedDoctor == null) {
                request.setAttribute("errorMessage", "Doctor not found.");
                return false;
            }

            ApiClient.ApiResponse slotsResponse = ApiClient.get(
                    AppConfig.DOCTOR_SERVICE_URL + "/api/doctors/" +
                            doctorNumber + "/slots"
            );

            if (slotsResponse.statusCode() != 200) {
                request.setAttribute("errorMessage", extractErrorMessage(slotsResponse));
                return false;
            }

            JSONArray slots = new JSONArray(slotsResponse.body());
            JSONObject selectedSlot = null;

            for (int i = 0; i < slots.length(); i++) {
                JSONObject slot = slots.getJSONObject(i);

                if (slot.optInt("slot_id") == slotNumber) {
                    selectedSlot = slot;
                    break;
                }
            }

            if (selectedSlot == null ||
                    !"AVAILABLE".equalsIgnoreCase(selectedSlot.optString("status"))) {
                request.setAttribute("errorMessage", "This appointment slot is no longer available.");
                return false;
            }

            JSONObject quotePayload = new JSONObject()
                    .put("patient_id", patientId)
                    .put("doctor_id", doctorNumber);

            ApiClient.ApiResponse quoteResponse = ApiClient.postJson(
                    AppConfig.BILLING_SERVICE_URL + "/api/billing/quote",
                    quotePayload.toString()
            );

            if (quoteResponse.statusCode() != 200) {
                request.setAttribute("errorMessage", extractErrorMessage(quoteResponse));
                return false;
            }

            request.setAttribute("doctor", selectedDoctor);
            request.setAttribute("slot", selectedSlot);
            request.setAttribute("quote", new JSONObject(quoteResponse.body()));
            request.setAttribute("patientId", patientId);

            return true;

        } catch (NumberFormatException e) {
            request.setAttribute("errorMessage", "Invalid doctor or slot ID.");
            return false;
        } catch (Exception e) {
            request.setAttribute("errorMessage", "Unable to load booking details. Please try again.");
            return false;
        }
    }

    private String extractErrorMessage(ApiClient.ApiResponse result) {
        try {
            JSONObject json = new JSONObject(result.body());
            JSONObject error = json.optJSONObject("error");

            if (error != null) {
                return error.optString("message", "Request failed.");
            }

            return json.optString("message", "Request failed.");
        } catch (Exception e) {
            return "Request failed with status code " + result.statusCode() + ".";
        }
    }

    private void forwardError(HttpServletRequest request, HttpServletResponse response, String message)
            throws ServletException, IOException {
        request.setAttribute("errorMessage", message);
        request.getRequestDispatcher("/error.jsp").forward(request, response);
    }
}
