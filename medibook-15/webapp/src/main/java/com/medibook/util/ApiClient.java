package com.medibook.util;

import com.medibook.config.AppConfig;
import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

public final class ApiClient {
    public record ApiResponse(int statusCode, String body) {
        public boolean is2xx() {
            return statusCode >= 200 && statusCode < 300;
        }
    }

    private static final HttpClient CLIENT = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(AppConfig.REQUEST_TIMEOUT_SECONDS))
            .build();

    private ApiClient() {}

    public static ApiResponse get(String url) {
        HttpRequest request = HttpRequest.newBuilder()
                .uri(URI.create(url))
                .timeout(Duration.ofSeconds(AppConfig.REQUEST_TIMEOUT_SECONDS))
                .header("Accept", "application/json")
                .GET()
                .build();
        return send(request);
    }

    public static ApiResponse postJson(String url, String jsonBody) {
        HttpRequest request = HttpRequest.newBuilder()
                .uri(URI.create(url))
                .timeout(Duration.ofSeconds(AppConfig.REQUEST_TIMEOUT_SECONDS))
                .header("Content-Type", "application/json")
                .header("Accept", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(jsonBody))
                .build();
        return send(request);
    }

    private static ApiResponse send(HttpRequest request) {
        try {
            HttpResponse<String> response = CLIENT.send(request, HttpResponse.BodyHandlers.ofString());
            return new ApiResponse(response.statusCode(), response.body());
        } catch (IOException e) {
            return new ApiResponse(503, "{\"error\":{\"code\":\"SERVICE_UNAVAILABLE\",\"message\":\"Unable to reach backend service: " + escapeJson(e.getMessage()) + "\"}}");
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return new ApiResponse(503, "{\"error\":{\"code\":\"SERVICE_UNAVAILABLE\",\"message\":\"Request interrupted\"}}");
        }
    }

    private static String escapeJson(String s) {
        if (s == null) return "";
        return s.replace("\\", "\\\\").replace("\"", "\\\"");
    }
}
