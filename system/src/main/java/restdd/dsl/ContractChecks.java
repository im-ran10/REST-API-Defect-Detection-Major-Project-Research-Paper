package restdd.dsl;

import com.fasterxml.jackson.databind.JsonNode;

import java.util.ArrayList;
import java.util.List;

/**
 * Follow-up study (protocol 4.5/4.6, design 2026-12-13 rev. 3): public, read-only access to the validator semantics
 * that protocol 4.2 marks as verified ([V] {@code StaticValidator.checkValue}, {@code scalarProblem}). Pure
 * delegation; no behaviour of its own, so the SC rules use exactly the runner's checks.
 */
public final class ContractChecks {

    private ContractChecks() {}

    /** Issues of {@code value} against {@code schema}, exactly as {@code StaticValidator.checkValue} reports them. */
    public static List<String> valueIssues(JsonNode value, JsonNode schema, String at) {
        List<String> out = new ArrayList<>();
        StaticValidator.checkValue(value, schema, at, out, 0);
        return List.copyOf(out);
    }

    /** Problem of a textual parameter value against its schema (null = none), as the validator checks parameters. */
    public static String scalarProblem(String value, JsonNode schema) {
        return StaticValidator.scalarProblem(value, schema);
    }
}
