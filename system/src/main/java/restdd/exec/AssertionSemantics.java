package restdd.exec;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.TextNode;

/**
 * Follow-up study (protocol 4.5, design 2026-12-13 rev. 3): public, read-only access to the runner's assertion
 * semantics ({@code AssertionEvaluator.apply}). Pure delegation, so the SC rules judge "would this value pass the
 * assertion" exactly as the runner does.
 */
public final class AssertionSemantics {

    private AssertionSemantics() {}

    /** Null if {@code actual op expected} holds under the runner's semantics, otherwise the runner's reason. */
    public static String apply(String op, JsonNode actual, JsonNode expected) {
        return AssertionEvaluator.apply(op, actual, expected);
    }

    /** The runner's {@code isType}. */
    public static boolean isType(JsonNode value, String type) {
        return AssertionEvaluator.apply("isType", value, TextNode.valueOf(type)) == null;
    }
}
