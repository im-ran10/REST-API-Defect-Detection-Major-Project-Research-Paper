package restdd.diagnose;

import com.fasterxml.jackson.databind.JsonNode;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.function.BiFunction;

import static org.junit.jupiter.api.Assertions.*;

/** End to end over the SC engine, prompts and routing with a fake sampler (no model). */
class DiagnoserTest {

    /** Records every call; answers by (verdict prompt?, seed). */
    static final class Fake implements Sampler {
        final List<String> calls = new ArrayList<>();
        final BiFunction<Boolean, Long, String> answer;

        Fake(BiFunction<Boolean, Long, String> answer) {
            this.answer = answer;
        }

        @Override
        public Sample sample(String system, String user, long seed, String tag) {
            boolean verdict = user.contains("DETERMINISTIC CONTRACT AND PROVENANCE CHECKS");
            calls.add((verdict ? "verdict" : "plain") + seed + "|" + tag);
            String l = answer.apply(verdict, seed);
            return l == null ? new Sample(seed, null, "json", null, 1, 1, 0.5, false)
                    : new Sample(seed, l, null, "because", 100, 10, 0.5, seed == 1);
        }
    }

    static Diagnoser d(Sampler s, Routing.Adjust a) throws Exception {
        return new Diagnoser(ScEngineTest.SPEC, new ScEngine(ScEngineTest.SPEC, new ScEngine.Config(Map.of("orderRef", "FX-9"), null)),
                DiagnosisPromptTest.prompt(), s, a);
    }

    static final String DECISIVE = "{\"type\":\"status\",\"op\":\"equals\",\"value\":204}";        // SC-S1 → A1
    static final String UNGROUNDED = "{\"type\":\"body\",\"op\":\"equals\",\"path\":\"$.note\",\"value\":\"made-up\"}";

    @Test
    void decisiveItemDrawsOnlyPlainSamples() throws Exception {
        Fake f = new Fake((v, seed) -> seed == 2 ? "R1" : "A1");
        JsonNode r = d(f, Routing.Adjust.NONE).run("S0001", ScEngineTest.a(DECISIVE).input());
        assertEquals(3, f.calls.size());
        assertTrue(f.calls.stream().allMatch(c -> c.startsWith("plain")));
        assertTrue(r.path("samples").path("verdict").isNull());
        assertEquals("A1", r.path("hybrid").path("label").asText());
        assertTrue(r.path("hybrid").path("answered").asBoolean());
        assertEquals("decisive", r.path("hybrid").path("branch").asText());
        assertEquals("SC-S1", r.path("decisiveRule").asText());
        assertEquals("A1", r.path("rulesOnly").asText());
        assertEquals("A1", r.path("status").asText());
        assertFalse(r.path("hybridNoChecks").path("answered").asBoolean());
        assertEquals(3, r.path("cost").path("calls").asInt());
        assertEquals(1, r.path("cost").path("cacheHits").asInt());
        assertEquals(1.5, r.path("cost").path("seconds").asDouble(), 1e-9);
        assertTrue(f.calls.get(0).contains("|S0001|plain|1"));
    }

    @Test
    void nonDecisiveWithFindingsDrawsVerdictSamples() throws Exception {
        Fake f = new Fake((v, seed) -> v ? "A3" : (seed == 3 ? null : "A2"));
        JsonNode r = d(f, Routing.Adjust.NONE).run("S0002", ScEngineTest.a(UNGROUNDED).body("{\"id\":1,\"status\":\"open\",\"owner\":{\"name\":\"a\"},\"note\":\"other\"}").input());
        assertEquals(6, f.calls.size());
        assertEquals(3, r.path("samples").path("verdict").size());
        assertEquals(new String[]{"A3"}[0], r.path("hybrid").path("label").asText());
        assertTrue(r.path("hybrid").path("answered").asBoolean());
        assertEquals("A2", r.path("llmOnly").path("label").asText());
        assertFalse(r.path("hybridNoChecks").path("answered").asBoolean());   // one invalid plain sample
        assertEquals("json", r.path("samples").path("plain").get(2).path("invalid").asText());
        assertTrue(r.path("prompt").path("verdictBlock").asBoolean());
    }

    @Test
    void emptyScBlockReusesThePlainSamples() throws Exception {
        Fake f = new Fake((v, seed) -> "A1");
        // header presence at 200: no SC rule applies and there is no expected literal, so the SC result is empty
        ScInput in = ScEngineTest.a("{\"type\":\"header\",\"op\":\"exists\",\"name\":\"X-Trace\"}").at("GET", "/orders/1", 200).input();
        ScResult sc = new ScEngine(ScEngineTest.SPEC, ScEngine.Config.NONE).evaluate(in);
        JsonNode r = d(f, Routing.Adjust.NONE).run("S0003", in);
        assertTrue(sc.findings().isEmpty() && sc.provenance().isEmpty(), "fixture must give an empty SC result: " + sc);
        assertEquals("same-as-plain", r.path("samples").path("verdict").asText());
        assertEquals(3, f.calls.size());
        assertEquals("nondecisive", r.path("hybrid").path("branch").asText());
        assertTrue(r.path("hybrid").path("answered").asBoolean());
        assertEquals("A3", r.path("status").asText());
    }

    @Test
    void adjustmentA2DrawsFiveSeeds() throws Exception {
        Fake f = new Fake((v, seed) -> "A1");
        JsonNode r = d(f, Routing.Adjust.A2).run("S0004", ScEngineTest.a(DECISIVE).input());
        assertEquals(5, r.path("samples").path("plain").size());
        assertTrue(r.path("hybridNoChecks").path("answered").asBoolean());
    }

    @Test
    void scOnlyModeHasNoSamples() throws Exception {
        Diagnoser scOnly = new Diagnoser(ScEngineTest.SPEC, new ScEngine(ScEngineTest.SPEC, ScEngine.Config.NONE), null, null, null);
        JsonNode r = scOnly.run("F0001", ScEngineTest.a(DECISIVE).input());
        assertFalse(r.has("samples"));
        assertEquals("A1", r.path("rulesOnly").asText());
        assertEquals("SC-S1", r.path("decisiveRule").asText());
        assertThrows(IllegalArgumentException.class,
                () -> new Diagnoser(ScEngineTest.SPEC, new ScEngine(ScEngineTest.SPEC, ScEngine.Config.NONE), DiagnosisPromptTest.prompt(), null, null));
    }
}
