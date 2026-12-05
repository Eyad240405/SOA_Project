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
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

@WebServlet("/doctors")
public class DoctorServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");

        String specialty = trimOrEmpty(req.getParameter("specialty"));
        String doctorIdParam = trimOrEmpty(req.getParameter("doctorId"));
        String dateParam = trimOrEmpty(req.getParameter("date"));

        String doctorsUrl = AppConfig.DOCTOR_SERVICE_URL + "/api/doctors";
        if (!specialty.isEmpty()) {
            doctorsUrl += "?specialty=" + URLEncoder.encode(specialty, StandardCharsets.UTF_8);
        }

        ApiResponse doctorsResp = ApiClient.get(doctorsUrl);
        if (!doctorsResp.is2xx()) {
            req.setAttribute("errorMessage", extractErrorMessage(doctorsResp.body(), doctorsResp.statusCode()));
            req.setAttribute("doctors", List.of());
            req.setAttribute("specialty", specialty);
            req.getRequestDispatcher("/doctors.jsp").forward(req, resp);
            return;
        }

        List<Map<String, Object>> doctors = new ArrayList<>();
        try {
            JSONArray arr = new JSONArray(doctorsResp.body());
            for (int i = 0; i < arr.length(); i++) {
                JSONObject obj = arr.getJSONObject(i);
                Map<String, Object> doc = new HashMap<>();
                doc.put("doctor_id", obj.opt("doctor_id"));
                doc.put("name", obj.optString("name", ""));
                doc.put("specialty", obj.optString("specialty", ""));
                doc.put("consultation_fee", obj.opt("consultation_fee"));
                doc.put("room", obj.optString("room", ""));
                doctors.add(doc);
            }
        } catch (JSONException e) {
            req.setAttribute("errorMessage", "Invalid doctors response format from Doctor service.");
            req.setAttribute("doctors", List.of());
            req.getRequestDispatcher("/doctors.jsp").forward(req, resp);
            return;
        }

        req.setAttribute("doctors", doctors);
        req.setAttribute("specialty", specialty);
        req.setAttribute("selectedDoctorId", doctorIdParam);
        req.setAttribute("selectedDate", dateParam);

        if (!doctorIdParam.isEmpty()) {
            String slotsUrl = AppConfig.DOCTOR_SERVICE_URL + "/api/doctors/"
                    + URLEncoder.encode(doctorIdParam, StandardCharsets.UTF_8) + "/slots";
            if (!dateParam.isEmpty()) {
                slotsUrl += "?date=" + URLEncoder.encode(dateParam, StandardCharsets.UTF_8);
            }

            ApiResponse slotsResp = ApiClient.get(slotsUrl);
            if (!slotsResp.is2xx()) {
                req.setAttribute("slotErrorMessage", extractErrorMessage(slotsResp.body(), slotsResp.statusCode()));
                req.setAttribute("slots", List.of());
            } else {
                List<Map<String, Object>> slots = new ArrayList<>();
                try {
                    JSONArray slotArr = new JSONArray(slotsResp.body());
                    for (int i = 0; i < slotArr.length(); i++) {
                        JSONObject sObj = slotArr.getJSONObject(i);
                        Map<String, Object> slot = new HashMap<>();
                        slot.put("slot_id", sObj.opt("slot_id"));
                        slot.put("doctor_id", sObj.opt("doctor_id"));
                        slot.put("slot_date", sObj.optString("slot_date", ""));
                        slot.put("start_time", sObj.optString("start_time", ""));
                        slot.put("status", sObj.optString("status", ""));
                        slots.add(slot);
                    }
                    req.setAttribute("slots", slots);
                } catch (JSONException e) {
                    req.setAttribute("slotErrorMessage", "Invalid slots response format from Doctor service.");
                    req.setAttribute("slots", List.of());
                }
            }
        }

        req.getRequestDispatcher("/doctors.jsp").forward(req, resp);
    }

    private static String extractErrorMessage(String body, int statusCode) {
        if (body != null && !body.isBlank()) {
            try {
                JSONObject json = new JSONObject(body);
                if (json.has("error") && json.get("error") instanceof JSONObject errObj) {
                    String msg = errObj.optString("message", "");
                    if (!msg.isBlank()) return msg;
                }
                String msg = json.optString("message", "");
                if (!msg.isBlank()) return msg;
            } catch (JSONException ignored) {
                // Fall back to HTTP status
            }
        }
        return "Doctor service request failed (HTTP " + statusCode + ").";
    }

    private static String trimOrEmpty(String val) {
        return val == null ? "" : val.trim();
    }
}