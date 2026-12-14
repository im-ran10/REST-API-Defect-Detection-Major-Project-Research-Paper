package restdd.diagnose;

import com.fasterxml.jackson.databind.JsonNode;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

/**
 * Walks an assertion path over a (normalised, $ref-inlined) response schema (design rev. 3, section 4; D78 #7, B1).
 * <ul>
 *   <li>field segment → {@code properties}; index or {@code [*]} → {@code items};</li>
 *   <li>{@code allOf} merged (conjunction); {@code oneOf}/{@code anyOf} walked by branch (disjunction); any
 *       composition on the path or at the leaf sets {@code composition};</li>
 *   <li>documented = every segment documented (in at least one branch); required = every field segment required in
 *       its parent and no array-element segment, in every branch;</li>
 *   <li>an object without {@code properties} (or no schema at all) documents no field;</li>
 *   <li>SILENT (protocol 4.3) for map values ({@code additionalProperties} not false, name not in properties),
 *       {@code $recursive}/{@code $truncated}/{@code $unresolved}, depth &gt; 12.</li>
 * </ul>
 */
public final class SchemaPath {

    static final int MAX_DEPTH = 12;

    public record Result(boolean silent, String silentReason, boolean documented, boolean required, boolean composition,
                         Set<String> types, boolean typeUnconstrained, boolean nullable, List<JsonNode> enumValues,
                         List<JsonNode> leafSchemas) {
        static Result silent(String why) {
            return new Result(true, why, false, false, false, Set.of(), true, false, null, List.of());
        }
    }

    private static final class Silent extends RuntimeException {
        Silent(String m) {
            super(m, null, false, false);
        }
    }

    private record Term(List<JsonNode> nodes, boolean documented, boolean required) {}

    private SchemaPath() {}

    /** @param schema the response body schema, or null / missing node when there is none */
    public static Result walk(JsonNode schema, List<String> segments) {
        boolean[] comp = {false};
        try {
            List<Term> terms = new ArrayList<>();
            if (schema == null || schema.isMissingNode() || schema.isNull()) {
                terms.add(new Term(List.of(), false, false));
            } else {
                for (List<JsonNode> c : dnf(List.of(schema), comp, 0)) {
                    terms.add(new Term(c, true, true));
                }
            }
            int depth = 0;
            for (String seg : segments) {
                depth++;
                if (depth > MAX_DEPTH) {
                    throw new Silent("depth > 12");
                }
                List<Term> next = new ArrayList<>();
                for (Term t : terms) {
                    next.addAll(step(t, seg, comp, depth));
                }
                terms = next;
            }
            return summarise(terms, comp[0]);
        } catch (Silent s) {
            return Result.silent(s.getMessage());
        }
    }

    private static List<Term> step(Term t, String seg, boolean[] comp, int depth) {
        if (!t.documented()) {
            return List.of(new Term(List.of(), false, false));
        }
        List<JsonNode> child = new ArrayList<>();
        boolean required = t.required();
        if (seg.startsWith("[")) {
            for (JsonNode n : t.nodes()) {
                if (n.has("items")) {
                    child.add(n.get("items"));
                }
            }
            required = false;                       // array elements are never required (B1)
        } else {
            boolean req = false;
            boolean map = false;
            for (JsonNode n : t.nodes()) {
                if (n.path("properties").has(seg)) {
                    child.add(n.path("properties").get(seg));
                }
                for (JsonNode r : n.path("required")) {
                    req |= r.asText().equals(seg);
                }
                JsonNode ap = n.get("additionalProperties");
                map |= ap != null && !(ap.isBoolean() && !ap.asBoolean());
            }
            if (child.isEmpty() && map) {
                throw new Silent("map value (additionalProperties)");
            }
            required &= req;
        }
        if (child.isEmpty()) {
            return List.of(new Term(List.of(), false, false));
        }
        List<Term> out = new ArrayList<>();
        for (List<JsonNode> c : dnf(child, comp, depth)) {
            out.add(new Term(c, true, required));
        }
        return out;
    }

    /** Disjunctive normal form of a conjunction of schemas: allOf → conjunction, oneOf/anyOf → alternatives. */
    private static List<List<JsonNode>> dnf(List<JsonNode> conj, boolean[] comp, int depth) {
        List<List<JsonNode>> terms = new ArrayList<>();
        terms.add(new ArrayList<>());
        for (JsonNode n : conj) {
            terms = cross(terms, dnfOne(n, comp, depth));
        }
        return terms;
    }

    private static List<List<JsonNode>> dnfOne(JsonNode n, boolean[] comp, int depth) {
        if (depth > MAX_DEPTH) {
            throw new Silent("depth > 12");
        }
        if (n.has("$recursive") || n.has("$truncated") || n.has("$unresolved")) {
            throw new Silent("recursive or unresolved schema");
        }
        List<List<JsonNode>> terms = new ArrayList<>();
        terms.add(new ArrayList<>(List.of(n)));
        if (n.has("allOf")) {
            comp[0] = true;
            for (JsonNode b : n.get("allOf")) {
                terms = cross(terms, dnfOne(b, comp, depth + 1));
            }
        }
        for (String alt : List.of("anyOf", "oneOf")) {
            if (n.has(alt)) {
                comp[0] = true;
                List<List<JsonNode>> alts = new ArrayList<>();
                for (JsonNode b : n.get(alt)) {
                    alts.addAll(dnfOne(b, comp, depth + 1));
                }
                terms = cross(terms, alts);
            }
        }
        return terms;
    }

    private static List<List<JsonNode>> cross(List<List<JsonNode>> a, List<List<JsonNode>> b) {
        List<List<JsonNode>> out = new ArrayList<>();
        for (List<JsonNode> x : a) {
            for (List<JsonNode> y : b) {
                List<JsonNode> z = new ArrayList<>(x);
                z.addAll(y);
                out.add(z);
            }
        }
        return out;
    }

    private static Result summarise(List<Term> terms, boolean composition) {
        boolean documented = false;
        boolean required = !terms.isEmpty();
        boolean unconstrained = false;
        boolean nullable = false;
        boolean everyHasEnum = true;
        Set<String> types = new LinkedHashSet<>();
        List<JsonNode> enums = new ArrayList<>();
        List<JsonNode> leaves = new ArrayList<>();
        for (Term t : terms) {
            required &= t.documented() && t.required();
            if (!t.documented()) {
                continue;
            }
            documented = true;
            leaves.addAll(t.nodes());
            Set<String> conj = null;
            boolean hasEnum = false;
            for (JsonNode n : t.nodes()) {
                JsonNode ty = n.get("type");
                if (ty != null) {
                    Set<String> s = new LinkedHashSet<>();
                    if (ty.isArray()) {
                        ty.forEach(x -> s.add(x.asText()));
                    } else {
                        s.add(ty.asText());
                    }
                    if (conj == null) {
                        conj = s;
                    } else {
                        conj.retainAll(s);
                    }
                }
                nullable |= n.path("nullable").asBoolean(false);
                if (n.has("enum")) {
                    hasEnum = true;
                    n.get("enum").forEach(enums::add);
                }
            }
            if (conj == null) {
                unconstrained = true;
            } else {
                types.addAll(conj);
            }
            everyHasEnum &= hasEnum;
        }
        if (types.contains("null")) {          // a 3.1 type array naming null: kept as a type name (D78 #9), and null allowed
            nullable = true;
        }
        return new Result(false, null, documented, documented && required, composition, Set.copyOf(types),
                unconstrained || !documented, nullable, documented && everyHasEnum ? List.copyOf(enums) : null,
                List.copyOf(leaves));
    }

    /**
     * Protocol 7's L1 shape (applied to the normalised slice, D78 #4): after allOf merge an object with at least one
     * typed property, or an array whose items are such an object; oneOf/anyOf → every branch must qualify (least
     * detailed branch decides); recursion/unresolved → not L1.
     */
    public static boolean isLevel1(JsonNode schema) {
        return level1(schema, 0);
    }

    private static boolean level1(JsonNode n, int depth) {
        if (n == null || n.isMissingNode() || depth > MAX_DEPTH
                || n.has("$recursive") || n.has("$truncated") || n.has("$unresolved")) {
            return false;
        }
        for (String alt : List.of("anyOf", "oneOf")) {
            if (n.has(alt)) {
                for (JsonNode b : n.get(alt)) {
                    if (!level1(merged(b, n), depth + 1)) {
                        return false;
                    }
                }
                return n.get(alt).size() > 0;
            }
        }
        List<JsonNode> parts = new ArrayList<>(List.of(n));
        n.path("allOf").forEach(parts::add);
        String type = null;
        JsonNode items = null;
        boolean typedProperty = false;
        for (JsonNode p : parts) {
            if (p.has("$recursive") || p.has("$truncated") || p.has("$unresolved")) {
                return false;
            }
            if (p.has("type") && p.get("type").isTextual()) {
                type = type == null ? p.get("type").asText() : type;
            }
            if (p.has("items")) {
                items = p.get("items");
            }
            for (JsonNode prop : p.path("properties")) {
                typedProperty |= prop.has("type") || prop.has("$ref") || prop.has("$recursive") || prop.has("properties")
                        || prop.has("items") || prop.has("allOf") || prop.has("anyOf") || prop.has("oneOf");
            }
        }
        if ("array".equals(type) || (type == null && items != null)) {
            return items != null && level1(items, depth + 1);
        }
        return typedProperty && (type == null || "object".equals(type));
    }

    /** Branch of a oneOf/anyOf together with the parent's own (non-composition) keys. */
    private static JsonNode merged(JsonNode branch, JsonNode parent) {
        com.fasterxml.jackson.databind.node.ObjectNode o = branch.isObject()
                ? ((com.fasterxml.jackson.databind.node.ObjectNode) branch).deepCopy()
                : com.fasterxml.jackson.databind.node.JsonNodeFactory.instance.objectNode();
        var allOf = o.withArray("allOf");
        com.fasterxml.jackson.databind.node.ObjectNode base = ((com.fasterxml.jackson.databind.node.ObjectNode) parent).deepCopy();
        base.remove("anyOf");
        base.remove("oneOf");
        if (base.size() > 0) {
            allOf.add(base);
        }
        if (allOf.isEmpty()) {
            o.remove("allOf");
        }
        return o;
    }
}
