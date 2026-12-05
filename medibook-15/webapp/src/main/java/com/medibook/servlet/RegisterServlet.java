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

@WebServlet("/register")
public class RegisterServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.getRequestDispatcher("/register.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");

        String name = trimOrEmpty(req.getParameter("name"));
        String email = trimOrEmpty(req.getParameter("email"));
        String phone = trimOrEmpty(req.getParameter("phone"));
        String password = req.getParameter("password") != null ? req.getParameter("password") : "";
        String planCode = trimOrEmpty(req.getParameter("insurance_plan_code"));

        JSONObject payload = new JSONObject();
        payload.put("name", name);
        payload.put("email", email);
        payload.put("phone", phone);
        payload.put("password", password);
        if (!planCode.isEmpty()) {
            payload.put("insurance_plan_code", planCode);
        }

        ApiResponse apiResp = ApiClient.postJson(
                AppConfig.PATIENT_SERVICE_URL + "/api/patients/register",
                payload.toString()
        );

        if (apiResp.statusCode() == 201 || apiResp.is2xx()) {
            try {
                JSONObject bodyJson = new JSONObject(apiResp.body());
                HttpSession session = req.getSession(true);
                if (bodyJson.has("patient_id")) {
                    session.setAttribute("patient_id", bodyJson.get("patient_id"));
                }
                if (bodyJson.has("name")) {
                    session.setAttribute("patient_name", bodyJson.getString("name"));
                }
                req.setAttribute("successMessage", "Registration successful for " + bodyJson.optString("name", name) + ".");
                req.getRequestDispatcher("/login.jsp").forward(req, resp);
                return;
            } catch (JSONException ignored) {
                req.setAttribute("successMessage", "Registration successful. Please log in.");
                req.getRequestDispatcher("/login.jsp").forward(req, resp);
                return;
            }
        }

        req.setAttribute("errorMessage", extractErrorMessage(apiResp.body(), apiResp.statusCode()));
        req.setAttribute("name", name);
        req.setAttribute("email", email);
        req.setAttribute("phone", phone);
        req.setAttribute("insurance_plan_code", planCode);
        req.getRequestDispatcher("/register.jsp").forward(req, resp);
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
                // Fall back to raw status message
            }
        }
        return "Registration failed (HTTP " + statusCode + ").";
    }

    private static String trimOrEmpty(String val) {
        return val == null ? "" : val.trim();
    }
}
