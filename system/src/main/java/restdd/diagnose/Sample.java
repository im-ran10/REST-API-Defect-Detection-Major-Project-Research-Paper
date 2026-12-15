package restdd.diagnose;

/**
 * One LLM sample (D80 (2)). {@code label} is null exactly when the sample is invalid; {@code invalid} then names the
 * reason (truncated, thinking, json, schema, label). Costs are those of the original call, also when it is served
 * from the cache.
 */
public record Sample(long seed, String label, String invalid, String reason, int promptTokens, int evalTokens,
                     double seconds, boolean fromCache) {

    public boolean valid() {
        return label != null;
    }
}
