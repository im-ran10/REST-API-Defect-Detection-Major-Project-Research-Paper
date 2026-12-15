package restdd.diagnose;

import org.junit.jupiter.api.Test;
import restdd.llm.ChatResult;

import static org.junit.jupiter.api.Assertions.*;

/** D80 (2) sample validity. */
class SamplerTest {

    static ChatResult r(String content, String done, int thinking) {
        return new ChatResult("k", false, content, done, 100, 20, 2_000_000_000L, 0, 0, 0, thinking);
    }

    @Test
    void validSample() {
        Sample s = Sampler.fromResult(2, r("{\"reason\":\"404 on a fresh id\",\"label\":\"R1\"}", "stop", 0));
        assertTrue(s.valid());
        assertEquals("R1", s.label());
        assertEquals(2, s.seed());
        assertEquals(2.0, s.seconds(), 1e-9);
        assertEquals(100, s.promptTokens());
    }

    @Test
    void invalidReasonsInOrder() {
        assertEquals("truncated", Sampler.fromResult(1, r("{\"reason\":\"x\",\"label\":\"R1\"}", "length", 5)).invalid());
        assertEquals("thinking", Sampler.fromResult(1, r("{\"reason\":\"x\",\"label\":\"R1\"}", "stop", 5)).invalid());
        assertEquals("thinking", Sampler.fromResult(1, r("<think>x</think>{}", "stop", 0)).invalid());
        assertEquals("json", Sampler.fromResult(1, r("{\"reason\":", "stop", 0)).invalid());
        assertEquals("schema", Sampler.fromResult(1, r("{\"label\":\"R1\"}", "stop", 0)).invalid());
        assertEquals("schema", Sampler.fromResult(1, r("{\"reason\":\"x\",\"label\":\"R1\",\"extra\":1}", "stop", 0)).invalid());
        assertEquals("schema", Sampler.fromResult(1, r("{\"reason\":\"" + "x".repeat(601) + "\",\"label\":\"R1\"}", "stop", 0)).invalid());
        assertEquals("schema", Sampler.fromResult(1, r("[1]", "stop", 0)).invalid());
        assertEquals("label", Sampler.fromResult(1, r("{\"reason\":\"x\",\"label\":\"U\"}", "stop", 0)).invalid());
        Sample bad = Sampler.fromResult(1, r("{\"reason\":\"x\",\"label\":\"R9\"}", "stop", 0));
        assertFalse(bad.valid());
        assertNull(bad.label());
    }
}
