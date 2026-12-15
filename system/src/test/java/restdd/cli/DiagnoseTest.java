package restdd.cli;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import restdd.diagnose.ScEngine;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/** Diagnose command: target config without secrets, input-line whitelist, SC-only end to end (no model). */
class DiagnoseTest {

    static final ObjectMapper JSON = new ObjectMapper();

    @Test
    void targetConfigReadsFixturesAndHeaderNameOnly(@TempDir Path dir) throws Exception {
        Path t = dir.resolve("t.json");
        Files.writeString(t, "{\"baseUrl\":\"http://h\",\"auth\":{\"kind\":\"header\",\"name\":\"DOLAPIKEY\",\"env\":\"NOT_SET_ANYWHERE_123\"},"
                + "\"fixtures\":{\"imageName\":\"alpine\"}}");
        ScEngine.Config c = Diagnose.targetConfig(t);           // no environment variable is needed
        assertEquals("DOLAPIKEY", c.authHeaderName());
        assertEquals(Map.of("imageName", "alpine"), c.fixtures());
        Files.writeString(t, "{\"auth\":{\"kind\":\"none\"}}");
        assertNull(Diagnose.targetConfig(t).authHeaderName());
    }

    static final String SPEC = """
            {"openapi":"3.0.3","info":{"title":"t","version":"1"},"paths":{"/orders/{id}":{"get":{
              "parameters":[{"name":"id","in":"path","required":true,"schema":{"type":"integer"}}],
              "responses":{"200":{"description":"ok","content":{"application/json":{"schema":{"type":"object",
                "properties":{"id":{"type":"integer"}}}}}},"404":{"description":"nf"}}}}}}""";

    static String line(String id, int status, String authored) {
        return "{\"id\":\"" + id + "\",\"input\":{\"item\":{\"title\":\"t\",\"operations\":[],\"starting_state\":\"s\",\"reason\":\"r\","
                + "\"marked\":{\"kind\":\"assertion\",\"step\":1,\"assertion\":1,\"type\":\"status\",\"op\":\"equals\"},\"other_failed\":[],"
                + "\"steps\":[{\"step\":1,\"request\":{\"method\":\"GET\",\"url\":\"http://api.local/orders/1\",\"auth\":\"default\",\"headers\":{}},"
                + "\"response\":{\"status\":" + status + ",\"headers\":{},\"body\":\"{\\\"id\\\":1}\",\"bodyBytes\":8,\"bodyRecordedTruncated\":false,"
                + "\"bodyReadTruncated\":false,\"bodyTimedOut\":false,\"json\":true,\"ms\":1},"
                + "\"assertions\":[{\"index\":0,\"type\":\"status\",\"op\":\"equals\",\"passed\":false,\"detail\":\"d\"}]}]},"
                + "\"authored\":{\"steps\":[{\"step\":1,\"assertions\":[{\"index\":0,\"type\":\"status\",\"op\":\"equals\",\"value\":" + authored + "}]}]}}}";
    }

    @Test
    void scOnlyEndToEnd(@TempDir Path dir) throws Exception {
        Path spec = dir.resolve("spec.json");
        Files.writeString(spec, SPEC);
        Path target = dir.resolve("t.json");
        Files.writeString(target, "{\"auth\":{\"kind\":\"none\"}}");
        Path in = dir.resolve("in.jsonl");
        Files.writeString(in, line("S0001", 200, "204") + "\n" + line("F0001", 404, "200") + "\n");
        Path out = dir.resolve("out");
        Diagnose.run(Map.of("inputs", in.toString(), "spec", spec.toString(), "target", target.toString(), "out", out.toString(), "sc-only", "true"));
        List<String> lines = Files.readAllLines(out.resolve("sc-only.jsonl"));
        assertEquals(2, lines.size());
        JsonNode a = JSON.readTree(lines.get(0));
        assertEquals("S0001", a.path("id").asText());
        assertEquals("SC-S1", a.path("decisiveRule").asText());
        assertEquals("A1", a.path("rulesOnly").asText());
        JsonNode b = JSON.readTree(lines.get(1));
        assertEquals("R1", b.path("rulesOnly").asText());
        JsonNode m = JSON.readTree(out.resolve("manifest-sc-only.json").toFile());
        assertEquals(2, m.path("items").asInt());
        assertEquals(1, m.path("counts").path("decisive:SC-S1").asInt());
        assertFalse(m.toString().contains("dolibarr|"));
    }

    @Test
    void idsFilterAndUnknownKeysRefused(@TempDir Path dir) throws Exception {
        Path spec = dir.resolve("spec.json");
        Files.writeString(spec, SPEC);
        Path target = dir.resolve("t.json");
        Files.writeString(target, "{}");
        Path in = dir.resolve("in.jsonl");
        Files.writeString(in, line("S0001", 200, "204") + "\n" + line("F0001", 404, "200") + "\n");
        Path ids = dir.resolve("ids.txt");
        Files.writeString(ids, "F0001\n");
        Path out = dir.resolve("out");
        Diagnose.run(Map.of("inputs", in.toString(), "spec", spec.toString(), "target", target.toString(), "out", out.toString(),
                "sc-only", "true", "ids", ids.toString()));
        assertEquals(1, Files.readAllLines(out.resolve("sc-only.jsonl")).size());
        Files.writeString(ids, "S9999\n");
        assertThrows(IllegalArgumentException.class, () -> Diagnose.run(Map.of("inputs", in.toString(), "spec", spec.toString(),
                "target", target.toString(), "out", out.toString(), "sc-only", "true", "ids", ids.toString())));
        Files.writeString(in, line("S0001", 200, "204").replaceFirst("\\{\"id\"", "{\"unitKey\":\"x\",\"id\"") + "\n");
        assertThrows(IllegalArgumentException.class, () -> Diagnose.run(Map.of("inputs", in.toString(), "spec", spec.toString(),
                "target", target.toString(), "out", out.toString(), "sc-only", "true")));
        Files.writeString(in, line("S0001", 200, "204") + "\n");
        assertThrows(IllegalArgumentException.class, () -> Diagnose.run(Map.of("inputs", in.toString(), "spec", spec.toString(),
                "target", target.toString(), "out", out.toString(), "sc-only", "true", "pv-rendering", "scoped")));
        assertThrows(IllegalArgumentException.class, () -> Diagnose.run(Map.of("inputs", in.toString(), "spec", spec.toString(),
                "target", target.toString(), "out", out.toString())), "D81: --pv-rendering is required for an LLM run");
        Files.writeString(in, line("S0001", 200, "204").replace("\"reason\":\"r\",", "\"reason\":\"r\",\"arm\":\"B\",") + "\n");
        assertThrows(IllegalArgumentException.class, () -> Diagnose.run(Map.of("inputs", in.toString(), "spec", spec.toString(),
                "target", target.toString(), "out", out.toString(), "sc-only", "true")));
    }
}
