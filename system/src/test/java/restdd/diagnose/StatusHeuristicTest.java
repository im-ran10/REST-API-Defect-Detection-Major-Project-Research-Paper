package restdd.diagnose;

import com.fasterxml.jackson.databind.JsonNode;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

/** D80 (4) status-code heuristic: every branch. Synthetic items only. */
class StatusHeuristicTest {

    static JsonNode item(Integer status, String kind, String type, String op) {
        String resp = status == null ? "" : ",\"response\":{\"status\":" + status + ",\"body\":\"{}\"}";
        String marked = kind.equals("assertion")
                ? "{\"kind\":\"assertion\",\"step\":2,\"assertion\":1,\"type\":\"" + type + "\",\"op\":\"" + op + "\"}"
                : "{\"kind\":\"extraction\",\"step\":2}";
        return ScEngineTest.j("{\"marked\":" + marked + ",\"steps\":[{\"step\":1,\"response\":{\"status\":500}},"
                + "{\"step\":2,\"request\":{\"method\":\"GET\",\"url\":\"http://api.local/x\"}" + resp + "}]}");
    }

    static String h(Integer status, String type, String op) {
        return StatusHeuristic.label(item(status, "assertion", type, op));
    }

    @Test
    void requestSideAndServerByStatusOfTheFailingStepOnly() {
        assertEquals("E1", h(null, "status", "in"));
        assertEquals("S2", h(500, "status", "in"));
        assertEquals("S2", h(503, "body", "equals"));
        assertEquals("R4", h(401, "status", "in"));
        assertEquals("R4", h(403, "body", "exists"));
        assertEquals("R1", h(404, "status", "equals"));
        assertEquals("R5", h(405, "status", "equals"));
        assertEquals("R2", h(409, "status", "equals"));
        assertEquals("R3b", h(400, "status", "equals"));
        assertEquals("R3b", h(422, "body", "equals"));
        assertEquals("R3b", h(429, "status", "in"));
    }

    @Test
    void successSideByMarkedAssertion() {
        assertEquals("A1", h(200, "status", "in"));
        assertEquals("A1", h(302, "status", "equals"));
        for (String op : new String[]{"exists", "notExists", "isEmpty", "isNotEmpty", "isType"}) {
            assertEquals("A2", h(200, "body", op), op);
        }
        assertEquals("A2", h(201, "responseSchema", "conforms"));
        assertEquals("A3", h(200, "body", "equals"));
        assertEquals("A3", h(200, "body", "contains"));
        assertEquals("A3", h(200, "compare", "equals"));
        assertEquals("A3", h(200, "header", "exists"));
        assertEquals("A2", StatusHeuristic.label(item(200, "extraction", null, null)));
        assertEquals("R1", StatusHeuristic.label(item(404, "extraction", null, null)));
    }

    @Test
    void noMarkedStepOrZeroStatusIsE1() {
        assertEquals("E1", StatusHeuristic.label(ScEngineTest.j("{\"marked\":{\"kind\":\"assertion\",\"step\":3},\"steps\":[]}")));
        assertEquals("E1", h(0, "status", "in"));
    }
}
