package restdd.diagnose;

import com.fasterxml.jackson.databind.JsonNode;
import restdd.llm.GenerationOptions;
import restdd.llm.OllamaClient;

import java.util.Map;

/** Sampler over the project's Ollama client (cache, call log, context guard). Tags go to the call log only. */
public final class OllamaSampler implements Sampler {

    private final OllamaClient client;
    private final GenerationOptions options;
    private final String modelDigest;
    private final JsonNode schema;

    public OllamaSampler(OllamaClient client, GenerationOptions options, String modelDigest) {
        this.client = client;
        this.options = options;
        this.modelDigest = modelDigest;
        this.schema = DiagnosisPrompt.schema();
    }

    @Override
    public Sample sample(String system, String user, long seed, String tag) {
        return Sampler.fromResult(seed, client.chat(system, user, schema, options, seed, modelDigest, Map.of("diagnosis", tag)));
    }
}
