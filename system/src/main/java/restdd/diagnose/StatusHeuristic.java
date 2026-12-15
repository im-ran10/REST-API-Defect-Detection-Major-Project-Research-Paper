package restdd.diagnose;

import com.fasterxml.jackson.databind.JsonNode;

import java.util.Set;

/**
 * Status-code heuristic (D80 (4)), from the method input item only. On the failing (marked) step: no response → E1;
 * 5xx → S2; 401/403 → R4; 404 → R1; 405 → R5; 409 → R2; other 4xx → R3b; below 400 (2xx/3xx), by the marked
 * assertion: status → A1; exists, notExists, isEmpty, isNotEmpty, isType or responseSchema → A2; any other body op,
 * compare or header → A3; extraction (SETUP_ERROR) → A2. Fixed before any development output was seen.
 */
public final class StatusHeuristic {

    static final Set<String> STRUCTURE_OPS = Set.of("exists", "notExists", "isEmpty", "isNotEmpty", "isType");

    private StatusHeuristic() {}

    public static String label(JsonNode item) {
        JsonNode marked = item.path("marked");
        JsonNode failing = failingStep(item);
        JsonNode resp = failing == null ? null : failing.path("response");
        int status = resp == null || !resp.path("status").canConvertToInt() ? -1 : resp.path("status").asInt(-1);
        if (status <= 0) {
            return "E1";
        }
        if (status >= 500) {
            return "S2";
        }
        if (status == 401 || status == 403) {
            return "R4";
        }
        if (status == 404) {
            return "R1";
        }
        if (status == 405) {
            return "R5";
        }
        if (status == 409) {
            return "R2";
        }
        if (status >= 400) {
            return "R3b";
        }
        if (!"assertion".equals(marked.path("kind").asText())) {
            return "A2";
        }
        String type = marked.path("type").asText();
        String op = marked.path("op").asText();
        if (type.equals("status")) {
            return "A1";
        }
        if (type.equals("responseSchema") || (type.equals("body") && STRUCTURE_OPS.contains(op))) {
            return "A2";
        }
        return "A3";
    }

    /** The marked step, or null when the item has no such step. */
    static JsonNode failingStep(JsonNode item) {
        int stepNo = item.path("marked").path("step").asInt(-1);
        for (JsonNode s : item.path("steps")) {
            if (s.path("step").asInt() == stepNo) {
                return s;
            }
        }
        return null;
    }
}
