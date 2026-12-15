package restdd.diagnose;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import restdd.llm.ChatResult;

/**
 * Draws one LLM sample for a prompt and seed. Implementations stop the run (throw) on infrastructure failures;
 * they never turn them into invalid samples (D80 (2)).
 */
public interface Sampler {

    Sample sample(String system, String user, long seed, String tag);

    ObjectMapper JSON = new ObjectMapper();

    /** D80 (2) validity, in this order: truncated, thinking, json, schema, label. */
    static Sample fromResult(long seed, ChatResult r) {
        double sec = r.totalNs() / 1e9;
        if (r.outputTruncated()) {
            return new Sample(seed, null, "truncated", null, r.promptEvalCount(), r.evalCount(), sec, r.fromCache());
        }
        if (r.thinkingDetected()) {
            return new Sample(seed, null, "thinking", null, r.promptEvalCount(), r.evalCount(), sec, r.fromCache());
        }
        JsonNode n;
        try {
            n = JSON.readTree(r.content());
        } catch (Exception e) {
            return new Sample(seed, null, "json", null, r.promptEvalCount(), r.evalCount(), sec, r.fromCache());
        }
        if (n == null || !n.isObject() || n.size() != 2 || !n.path("reason").isTextual() || !n.path("label").isTextual()
                || n.get("reason").asText().length() > DiagnosisPrompt.REASON_MAX) {
            return new Sample(seed, null, "schema", null, r.promptEvalCount(), r.evalCount(), sec, r.fromCache());
        }
        String label = n.get("label").asText();
        if (!Labels.valid(label)) {
            return new Sample(seed, null, "label", n.get("reason").asText(), r.promptEvalCount(), r.evalCount(), sec, r.fromCache());
        }
        return new Sample(seed, label, null, n.get("reason").asText(), r.promptEvalCount(), r.evalCount(), sec, r.fromCache());
    }
}
