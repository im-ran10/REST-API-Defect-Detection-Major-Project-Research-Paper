package restdd.diagnose;

import com.fasterxml.jackson.databind.JsonNode;

import java.util.Iterator;
import java.util.Set;

/**
 * One diagnosis input (D79): exactly {@code {"item": ..., "authored": ...}}, as built by
 * {@code followup/analysis/authored_assertions.diagnosis_input}. Second whitelist on the Java side: any key outside
 * the known sets is rejected, so nothing else (arm, strategy, prompt, call ID, ...) can be passed in by mistake.
 */
public record ScInput(JsonNode item, JsonNode authored) {

    static final Set<String> TOP = Set.of("item", "authored");
    static final Set<String> ITEM = Set.of("title", "operations", "starting_state", "reason", "marked", "other_failed", "steps");
    static final Set<String> AUTHORED = Set.of("steps");
    static final Set<String> AUTHORED_STEP = Set.of("step", "assertions");
    static final Set<String> AUTHORED_ASSERTION = Set.of("index", "type", "op", "path", "name", "value", "left", "right");

    public static ScInput parse(JsonNode root) {
        if (root == null || !root.isObject()) {
            throw new IllegalArgumentException("diagnosis input must be a JSON object");
        }
        only(root, TOP, "diagnosis input");
        JsonNode item = root.path("item");
        JsonNode authored = root.path("authored");
        if (!item.isObject() || !authored.isObject()) {
            throw new IllegalArgumentException("diagnosis input needs object 'item' and 'authored'");
        }
        only(item, ITEM, "item");
        only(authored, AUTHORED, "authored");
        for (JsonNode s : authored.path("steps")) {
            only(s, AUTHORED_STEP, "authored step");
            for (JsonNode a : s.path("assertions")) {
                only(a, AUTHORED_ASSERTION, "authored assertion");
            }
        }
        return new ScInput(item, authored);
    }

    private static void only(JsonNode n, Set<String> allowed, String where) {
        if (!n.isObject()) {
            throw new IllegalArgumentException(where + " must be an object");
        }
        for (Iterator<String> it = n.fieldNames(); it.hasNext(); ) {
            String k = it.next();
            if (!allowed.contains(k)) {
                throw new IllegalArgumentException("unknown key in " + where + ": " + k);
            }
        }
    }
}
