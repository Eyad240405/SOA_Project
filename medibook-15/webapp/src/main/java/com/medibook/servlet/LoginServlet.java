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

@WebServlet("/login")
public class LoginServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.getRequestDispatcher("/login.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");

        String email = req.getParameter("email") != null ? req.getParameter("email").trim() : "";
        String password = req.getParameter("password") != null ? req.getParameter("password") : "";

        JSONObject payload = new JSONObject();
        payload.put("email", email);
        payload.put("password", password);

        ApiResponse apiResp = ApiClient.postJson(
                AppConfig.PATIENT_SERVICE_URL + "/api/patients/login",
                payload.toString()
        );

        if (apiResp.is2xx()) {
            try {
                JSONObject bodyJson = new JSONObject(apiResp.body());
                HttpSession session = req.getSession(true);
                if (bodyJson.has("patient_id")) {
                    session.setAttribute("patient_id", bodyJson.get("patient_id"));
                }
                if (bodyJson.has("name")) {
                    session.setAttribute("patient_name", bodyJson.getString("name"));
                }
                session.setAttribute("patient_email", email);

                resp.sendRedirect(req.getContextPath() + "/doctors");
                return;
            } catch (JSONException e) {
                req.setAttribute("errorMessage", "Unexpected login response format from Patient service.");
                req.setAttribute("email", email);
                req.getRequestDispatcher("/login.jsp").forward(req, resp);
                return;
            }
        }

        req.setAttribute("errorMessage", extractErrorMessage(apiResp.body(), apiResp.statusCode()));
        req.setAttribute("email", email);
        req.getRequestDispatcher("/login.jsp").forward(req, resp);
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
        return "Login failed (HTTP " + statusCode + ").";
    }
}
