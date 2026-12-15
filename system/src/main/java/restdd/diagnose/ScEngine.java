package restdd.diagnose;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.JsonNodeFactory;
import com.fasterxml.jackson.databind.node.TextNode;
import restdd.diagnose.ScResult.Finding;
import restdd.diagnose.ScResult.Pv;
import restdd.diagnose.ScResult.Source;
import restdd.diagnose.ScResult.Verdict;
import restdd.dsl.ContractChecks;
import restdd.dsl.JsonPathLite;
import restdd.dsl.StaticValidator;
import restdd.exec.AssertionSemantics;
import restdd.spec.SpecNormaliser.NormalisedSpec;
import restdd.spec.SpecNormaliser.OperationSlice;

import java.util.ArrayList;
import java.util.EnumSet;
import java.util.HashMap;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Follow-up protocol 4.5: the SC rules and provenance (PV) of the hybrid's deterministic layer, on one diagnosis input
 * (design 2026-12-13 rev. 3, owner-approved; D78, DEV-3). Rules are evaluated on the anchor only (D78 #1).
 * Descriptions are never read. Preconditions P1-P4 gate decisiveness, not whether a verdict fires (D78 #6).
 */
public final class ScEngine {

    /** Target configuration (from the target config file, never from run records). */
    public record Config(Map<String, String> fixtures, String authHeaderName) {
        public static final Config NONE = new Config(Map.of(), null);
    }

    static final Set<String> TYPE_NAMES = Set.of("string", "integer", "number", "boolean", "array", "object", "null");
    /** Ops that compare the field with expected value(s) (SC-B5; D78 B3). */
    static final Set<String> VALUE_OPS = Set.of("equals", "notEquals", "in", "notIn", "contains", "notContains", "matches",
            "gt", "gte", "lt", "lte");
    private static final Pattern WHOLE_REF = Pattern.compile("\\$\\{([A-Za-z0-9_.\\-]+)}");
    private static final Pattern REF = Pattern.compile("\\$\\{([A-Za-z0-9_.\\-]+)}");
    private static final ObjectMapper JSON = new ObjectMapper();

    private enum Doc { EXPLICIT, RANGE, DEFAULT, NONE }

    private record Lookup(Doc kind, JsonNode response) {}

    private final NormalisedSpec spec;
    private final Config config;

    public ScEngine(NormalisedSpec spec, Config config) {
        this.spec = spec;
        this.config = config == null ? Config.NONE : config;
    }

    public ScResult evaluate(ScInput in) {
        JsonNode item = in.item();
        JsonNode marked = item.path("marked");
        int stepNo = marked.path("step").asInt(-1);
        JsonNode failing = null;
        Map<String, JsonNode> earlierExtracted = new LinkedHashMap<>();
        List<JsonNode> earlierSteps = new ArrayList<>();
        for (JsonNode s : item.path("steps")) {
            if (s.path("step").asInt() == stepNo) {
                failing = s;
            } else if (s.path("step").asInt() < stepNo) {
                earlierSteps.add(s);
                for (Iterator<Map.Entry<String, JsonNode>> it = s.path("extracted").fields(); it.hasNext(); ) {
                    Map.Entry<String, JsonNode> e = it.next();
                    earlierExtracted.put(e.getKey(), e.getValue());
                }
            }
        }
        if (failing == null) {
            throw new IllegalArgumentException("marked step not in the item");
        }
        JsonNode req = failing.path("request");
        JsonNode resp = failing.path("response");
        int status = resp.path("status").asInt(-1);
        JsonNode body = completeJsonBody(resp);
        boolean p4 = body != null;

        JsonNode anchor = null;
        if ("assertion".equals(marked.path("kind").asText())) {
            anchor = authoredAssertion(in.authored(), stepNo, marked.path("assertion").asInt() - 1);
            if (!anchor.path("type").asText().equals(marked.path("type").asText())
                    || !anchor.path("op").asText().equals(marked.path("op").asText())) {
                throw new IllegalArgumentException("authored anchor does not match the marked assertion");
            }
        }
        String type = anchor == null ? null : anchor.path("type").asText();
        String op = anchor == null ? null : anchor.path("op").asText();

        RouteMatcher.Match m = RouteMatcher.match(spec, req.path("method").asText(), req.path("url").asText());
        boolean consult = status < 500;
        List<Finding> findings = new ArrayList<>();

        // ---- SC-S3: needs only the actual status (D78 #12) -------------------------------------------------------
        if (!consult) {
            findings.add(new Finding("SC-S3", Verdict.NOT_CONSULTED, false, null, "status " + status + ": specification not consulted"));
        }
        OperationSlice operation = m.route() == RouteMatcher.Route.MATCHED ? m.operation() : null;
        Lookup lk = operation == null ? new Lookup(Doc.NONE, null) : lookup(operation, status);
        JsonNode statusSchema = lk.response() == null ? null : schemaOf(lk.response());
        SchemaPath.Result walk = null;
        JsonPathLite.Parsed parsed = null;
        if ("body".equals(type)) {
            parsed = JsonPathLite.parse(anchor.path("path").asText(null));
            if (parsed != null && operation != null && consult) {
                walk = SchemaPath.walk(statusSchema, parsed.segments());
            }
        }

        List<Pv> pv = provenance(anchor, type, op, req, earlierSteps, earlierExtracted,
                consult && walk != null && !walk.silent() ? walk.leafSchemas() : List.of());

        if (!consult || operation == null) {               // SC-S3 only / no unique operation (D78 #12)
            return new ScResult(operation == null ? null : operation.key(), m.route(), null, null, null, p4,
                    List.copyOf(findings), pv);
        }

        boolean p1 = lk.kind() == Doc.EXPLICIT;
        boolean p3 = requestIssues(operation, req, m).isEmpty();
        boolean level1 = p1 && statusSchema != null && SchemaPath.isLevel1(statusSchema);
        boolean p2 = level1 && (walk == null || (!walk.silent() && !walk.composition()));

        // ---- SC-S2 ----------------------------------------------------------------------------------------------
        if (lk.kind() == Doc.NONE) {
            findings.add(new Finding("SC-S2", Verdict.EVIDENCE, false, null, "status " + status + " is not documented for " + operation.key()));
        }
        if ("status".equals(type)) {
            s1(anchor, op, operation, status, p1, p3, earlierExtracted, findings);
        } else if ("body".equals(type) && p4 && walk != null && !walk.silent()) {
            bodyRules(anchor, op, parsed, walk, body, p1 && p2 && p3 && p4, earlierExtracted, findings);
        } else if ("responseSchema".equals(type)) {
            b6(lk, status, statusSchema, body, level1, p3, p4, findings);
        }
        return new ScResult(operation.key(), m.route(), p1, p2, p3, p4, List.copyOf(findings), pv);
    }

    // ---- status documentation (D78 #3: runner order explicit → range → default) -------------------------------
    private static Lookup lookup(OperationSlice op, int status) {
        JsonNode responses = op.slice().path("responses");
        String code = String.valueOf(status);
        if (responses.has(code)) {
            return new Lookup(Doc.EXPLICIT, responses.get(code));
        }
        if (code.length() == 3) {
            for (String r : List.of(code.charAt(0) + "XX", code.charAt(0) + "xx")) {
                if (responses.has(r)) {
                    return new Lookup(Doc.RANGE, responses.get(r));
                }
            }
        }
        if (responses.has("default")) {
            return new Lookup(Doc.DEFAULT, responses.get("default"));
        }
        return new Lookup(Doc.NONE, null);
    }

    private static JsonNode schemaOf(JsonNode response) {
        JsonNode s = StaticValidator.bodySchema(response.path("content"));
        return s.isMissingNode() ? null : s;
    }

    /** P4: complete JSON body (not truncated, not timed out, JSON); null otherwise. */
    private static JsonNode completeJsonBody(JsonNode resp) {
        if (resp.path("bodyRecordedTruncated").asBoolean(false) || resp.path("bodyReadTruncated").asBoolean(false)
                || resp.path("bodyTimedOut").asBoolean(false) || !resp.path("json").asBoolean(false)) {
            return null;
        }
        JsonNode b = resp.get("body");
        if (b == null || b.isNull()) {
            return null;
        }
        if (!b.isTextual()) {
            return b;
        }
        try {
            return JSON.readTree(b.asText());
        } catch (Exception e) {
            return null;
        }
    }

    private static JsonNode authoredAssertion(JsonNode authored, int stepNo, int index) {
        for (JsonNode s : authored.path("steps")) {
            if (s.path("step").asInt() == stepNo) {
                for (JsonNode a : s.path("assertions")) {
                    if (a.path("index").asInt(-1) == index) {
                        return a;
                    }
                }
            }
        }
        throw new IllegalArgumentException("anchor has no authored assertion");
    }

    // ---- P3 (D78 #5): request-defect evidence of type (a) on the executed request ----------------------------
    List<String> requestIssues(OperationSlice op, JsonNode req, RouteMatcher.Match m) {
        List<String> issues = new ArrayList<>();
        Map<String, String> headers = new HashMap<>();
        for (Iterator<Map.Entry<String, JsonNode>> it = req.path("headers").fields(); it.hasNext(); ) {
            Map.Entry<String, JsonNode> e = it.next();
            String v = e.getValue().asText();
            if (!v.startsWith("(not sent")) {
                headers.put(e.getKey().toLowerCase(Locale.ROOT), v);
            }
        }
        boolean authSent = config.authHeaderName() != null && !"none".equals(req.path("auth").asText("default"));
        for (JsonNode p : op.slice().path("parameters")) {
            String in = p.path("in").asText();
            String name = p.path("name").asText();
            boolean authHeader = in.equals("header") && authSent && name.equalsIgnoreCase(config.authHeaderName());
            String given = switch (in) {
                case "query" -> m.query().get(name);
                case "header" -> headers.get(name.toLowerCase(Locale.ROOT));
                case "path" -> m.pathParams().get(name);
                default -> null;
            };
            if (given == null && !authHeader && p.path("required").asBoolean(false) && !in.equals("cookie")) {
                issues.add("required " + in + " parameter '" + name + "' missing");
            }
            if (given != null && !given.contains("${")) {
                String problem = ContractChecks.scalarProblem(given, p.path("schema"));
                if (problem != null) {
                    issues.add(in + " parameter '" + name + "' " + problem);
                }
            }
        }
        JsonNode rb = op.slice().path("requestBody");
        JsonNode b = req.get("body");
        boolean hasBody = b != null && !b.isNull() && !(b.isTextual() && b.asText().isEmpty());
        if (rb.path("required").asBoolean(false) && !hasBody) {
            issues.add("required request body missing");
        }
        if (hasBody) {
            JsonNode schema = StaticValidator.bodySchema(rb.path("content"));
            if (!schema.isMissingNode()) {
                JsonNode v = b;
                if (b.isTextual()) {
                    try {
                        v = JSON.readTree(b.asText());
                    } catch (Exception e) {
                        v = b;
                    }
                }
                issues.addAll(ContractChecks.valueIssues(v, schema, "body"));
            }
        }
        return issues;
    }

    // ---- references (D78 #8) -------------------------------------------------------------------------------
    private Optional<JsonNode> resolve(JsonNode v, Map<String, JsonNode> extracted) {
        if (v == null || v.isMissingNode()) {
            return Optional.empty();
        }
        if (v.isTextual()) {
            String t = v.asText();
            Matcher w = WHOLE_REF.matcher(t);
            if (w.matches()) {
                return lookupRef(w.group(1), extracted);
            }
            Matcher r = REF.matcher(t);
            StringBuilder sb = new StringBuilder();
            while (r.find()) {
                Optional<JsonNode> x = lookupRef(r.group(1), extracted);
                if (x.isEmpty()) {
                    return Optional.empty();
                }
                r.appendReplacement(sb, Matcher.quoteReplacement(x.get().isValueNode() ? x.get().asText() : x.get().toString()));
            }
            r.appendTail(sb);
            return Optional.of(TextNode.valueOf(sb.toString()));
        }
        if (v.isArray()) {
            ArrayNode a = JsonNodeFactory.instance.arrayNode();
            for (JsonNode x : v) {
                Optional<JsonNode> y = resolve(x, extracted);
                if (y.isEmpty()) {
                    return Optional.empty();
                }
                a.add(y.get());
            }
            return Optional.of(a);
        }
        return Optional.of(v);
    }

    private Optional<JsonNode> lookupRef(String name, Map<String, JsonNode> extracted) {
        if (name.startsWith("fixture.")) {
            String f = config.fixtures().get(name.substring(8));
            return f == null ? Optional.empty() : Optional.of(TextNode.valueOf(f));
        }
        return Optional.ofNullable(extracted.get(name));
    }

    private static String text(JsonNode n) {
        return n.isValueNode() ? n.asText() : n.toString();
    }

    // ---- SC-S1 -------------------------------------------------------------------------------------------
    private void s1(JsonNode anchor, String op, OperationSlice operation, int status, boolean p1, boolean p3,
                    Map<String, JsonNode> extracted, List<Finding> out) {
        if (!op.equals("equals") && !op.equals("in")) {
            return;
        }
        Optional<JsonNode> v = resolve(anchor.get("value"), extracted);
        if (v.isEmpty()) {
            return;
        }
        List<Integer> codes = new ArrayList<>();
        for (JsonNode x : v.get().isArray() ? v.get() : JsonNodeFactory.instance.arrayNode().add(v.get())) {
            try {
                codes.add(Integer.parseInt(text(x).trim()));
            } catch (NumberFormatException e) {
                return;
            }
        }
        if (codes.isEmpty()) {
            return;
        }
        boolean noneDocumented = codes.stream().allMatch(c -> lookup(operation, c).kind() == Doc.NONE);
        boolean actualExplicit2xx = p1 && status >= 200 && status < 300;
        if (noneDocumented && actualExplicit2xx && p3) {
            out.add(new Finding("SC-S1", Verdict.CONTRA, true, "A1",
                    "expected " + codes + " not documented; actual " + status + " explicitly documented"));
        }
    }

    // ---- SC-B1..B5 ---------------------------------------------------------------------------------------
    private void bodyRules(JsonNode anchor, String op, JsonPathLite.Parsed parsed, SchemaPath.Result w, JsonNode body,
                           boolean allP, Map<String, JsonNode> extracted, List<Finding> out) {
        List<JsonNode> values = JsonPathLite.evaluate(body, parsed).stream().filter(x -> !x.isMissingNode()).toList();
        boolean decisiveBase = allP && !w.composition();
        if (values.isEmpty()) {
            if (!w.documented()) {
                out.add(new Finding("SC-B1", Verdict.UNSUPPORTED, false, null, "asserted field undocumented and absent"));
            } else if (w.required()) {
                boolean decisive = decisiveBase && op.equals("exists");          // DEV-3: exists only
                out.add(new Finding("SC-B2", Verdict.DEVIATES, decisive, decisive ? "S1" : null,
                        "documented required field absent" + (op.equals("exists") ? "" : " (decisive only for exists, DEV-3)")));
            } else {
                out.add(new Finding("SC-B3", Verdict.UNSUPPORTED, false, null, "documented optional field absent"));
            }
            return;
        }
        if (!w.documented()) {
            return;
        }
        if (op.equals("isType")) {
            b4(anchor, values, w, decisiveBase, extracted, out);
        } else if (VALUE_OPS.contains(op) && w.enumValues() != null) {
            b5(anchor, op, values, w, decisiveBase, extracted, out);
        }
    }

    /** Every value of JSON type {@code allowed} passes {@code isType asserted} (integer ⊂ number). */
    private static boolean subsumed(String allowed, String asserted) {
        return allowed.equals(asserted) || (allowed.equals("integer") && asserted.equals("number"));
    }

    /** Some value of JSON type {@code allowed} passes {@code isType asserted} (integer and number overlap). */
    private static boolean overlaps(String allowed, String asserted) {
        return subsumed(allowed, asserted) || (allowed.equals("number") && asserted.equals("integer"));
    }

    private void b4(JsonNode anchor, List<JsonNode> values, SchemaPath.Result w, boolean decisiveBase,
                    Map<String, JsonNode> extracted, List<Finding> out) {
        Optional<JsonNode> tv = resolve(anchor.get("value"), extracted);
        if (tv.isEmpty() || w.typeUnconstrained() || w.types().isEmpty()) {
            return;
        }
        String t = text(tv.get());
        if (!TYPE_NAMES.contains(t)) {
            return;
        }
        Set<String> allowed = new LinkedHashSet<>(w.types());
        if (w.nullable()) {
            allowed.add("null");
        }
        List<JsonNode> violating = values.stream().filter(v -> !matchesDocumented(v, w)).toList();
        boolean equal = w.types().contains(t);          // D78 #9: type-name comparison (3.0 nullable is not a type name)
        if (equal) {
            if (violating.isEmpty()) {
                return;
            }
            List<JsonNode> plain = violating.stream()
                    .filter(v -> !v.isNull() && !(w.types().contains("integer") && v.isNumber() && !v.isIntegralNumber())).toList();
            boolean entail = allowed.stream().allMatch(a -> subsumed(a, t));   // compliant value necessarily passes
            boolean decisive = decisiveBase && entail && !plain.isEmpty();
            out.add(new Finding("SC-B4", Verdict.DEVIATES, decisive, decisive ? "S1" : null,
                    "asserted type = documented type " + w.types() + "; response violates it"
                            + (plain.isEmpty() ? " (null / integer-float only: evidence only)" : "")));
        } else if (violating.isEmpty()) {
            boolean entail = allowed.stream().noneMatch(a -> overlaps(a, t));  // spec excludes the asserted type
            boolean decisive = decisiveBase && entail;
            out.add(new Finding("SC-B4", Verdict.CONTRA, decisive, decisive ? "A2" : null,
                    "asserted type " + t + " differs from documented " + w.types() + "; response matches documented"));
        }
    }

    private static boolean matchesDocumented(JsonNode v, SchemaPath.Result w) {
        if (v.isNull() && w.nullable()) {
            return true;
        }
        return w.types().stream().anyMatch(t -> AssertionSemantics.isType(v, t));
    }

    private static boolean inEnum(JsonNode v, List<JsonNode> en) {
        return en.stream().anyMatch(e -> e.equals(v) || e.asText().equals(v.asText()));
    }

    private void b5(JsonNode anchor, String op, List<JsonNode> values, SchemaPath.Result w, boolean decisiveBase,
                    Map<String, JsonNode> extracted, List<Finding> out) {
        List<JsonNode> en = w.enumValues();
        if (values.stream().anyMatch(v -> !v.isNull() && !inEnum(v, en))) {
            out.add(new Finding("SC-B5", Verdict.DEVIATES, false, null, "actual value outside the documented enum (evidence only)"));
            return;
        }
        Optional<JsonNode> exp = resolve(anchor.get("value"), extracted);
        if (exp.isEmpty()) {
            return;
        }
        List<JsonNode> expected = new ArrayList<>();
        if ((op.equals("in") || op.equals("notIn")) && exp.get().isArray()) {
            exp.get().forEach(expected::add);
        } else {
            expected.add(exp.get());
        }
        boolean allOutside = !expected.isEmpty()
                && expected.stream().allMatch(x -> en.stream().noneMatch(e -> e.asText().equals(text(x))));
        boolean actualInside = values.stream().allMatch(v -> !v.isNull() && inEnum(v, en));
        if (allOutside && actualInside) {
            boolean entail = en.stream().allMatch(e -> AssertionSemantics.apply(op, e, exp.get()) != null);
            boolean decisive = decisiveBase && entail;
            out.add(new Finding("SC-B5", Verdict.CONTRA, decisive, decisive ? "A3" : null,
                    "expected value(s) outside the documented enum; actual inside"));
        }
    }

    // ---- SC-B6 -------------------------------------------------------------------------------------------
    private static final Pattern TYPE_ISSUE = Pattern.compile("^(body(?:\\.[^.\\[\\]]+|\\[\\d+])*) should be (.+)$");
    private static final Pattern REQUIRED_ISSUE = Pattern.compile("^(body(?:\\.[^.\\[\\]]+|\\[\\d+])*)\\.([^.\\[\\]]+) is required$");

    private void b6(Lookup lk, int status, JsonNode statusSchema, JsonNode body, boolean level1, boolean p3, boolean p4,
                    List<Finding> out) {
        if (lk.kind() == Doc.NONE) {
            out.add(new Finding("SC-B6", Verdict.EVIDENCE, false, null, "fails only because the status is undocumented (as SC-S2)"));
            return;
        }
        // Option A (owner, 14 Dec 2026; D78 #10): explicitly documented 2xx only; range/default-only → no finding.
        if (lk.kind() != Doc.EXPLICIT || status < 200 || status >= 300 || statusSchema == null || !p4) {
            return;
        }
        List<String> issues = StaticValidator.schemaIssues(body, statusSchema);
        if (issues.isEmpty()) {
            return;
        }
        int qualifying = 0;
        for (String issue : issues) {
            qualifying += qualifies(issue, statusSchema, body) ? 1 : 0;
        }
        boolean decisive = level1 && p3 && p4 && qualifying > 0;
        out.add(new Finding("SC-B6", Verdict.DEVIATES, decisive, decisive ? "S1" : null,
                issues.size() + " issue(s), " + qualifying + " plain type/required on a composition-free path"
                        + (decisive ? "" : " (evidence only)")));
    }

    /** A plain type mismatch (not null, not integer-float) or a missing required field, on a composition-free path. */
    static boolean qualifies(String issue, JsonNode schema, JsonNode body) {
        Matcher t = TYPE_ISSUE.matcher(issue);
        Matcher r = REQUIRED_ISSUE.matcher(issue);
        List<String> segs;
        boolean typeIssue;
        if (r.matches()) {
            segs = segments(r.group(1));
            segs.add(r.group(2));
            typeIssue = false;
        } else if (t.matches()) {
            segs = segments(t.group(1));
            typeIssue = true;
        } else {
            return false;                                                     // enum or composition issue
        }
        SchemaPath.Result w = SchemaPath.walk(schema, segs);
        if (w.silent() || w.composition()) {
            return false;
        }
        if (typeIssue) {
            List<JsonNode> v = JsonPathLite.evaluate(body, new JsonPathLite.Parsed(segs, false));
            if (v.size() != 1) {
                return false;
            }
            JsonNode x = v.get(0);
            boolean intFloat = t.group(2).contains("integer") && x.isNumber() && !x.isIntegralNumber();
            return !x.isNull() && !intFloat;
        }
        return true;
    }

    private static List<String> segments(String at) {
        List<String> out = new ArrayList<>();
        Matcher m = Pattern.compile("\\.([^.\\[\\]]+)|(\\[\\d+])").matcher(at.substring("body".length()));
        while (m.find()) {
            out.add(m.group(1) != null ? m.group(1) : m.group(2));
        }
        return out;
    }

    // ---- PV (D78 #11) ------------------------------------------------------------------------------------
    private List<Pv> provenance(JsonNode anchor, String type, String op, JsonNode req, List<JsonNode> earlierSteps,
                                Map<String, JsonNode> extracted, List<JsonNode> specLeaves) {
        List<Pv> out = new ArrayList<>();
        if (anchor == null || type == null) {
            return out;
        }
        List<Map.Entry<String, JsonNode>> literals = new ArrayList<>();
        if (type.equals("compare")) {
            if (anchor.has("right")) {
                literals.add(Map.entry("right", anchor.get("right")));
            }
        } else if (!type.equals("responseSchema") && !op.equals("isType") && anchor.has("value")) {
            JsonNode v = anchor.get("value");
            if (v.isArray() && (op.equals("in") || op.equals("notIn"))) {
                for (int i = 0; i < v.size(); i++) {
                    literals.add(Map.entry("value[" + i + "]", v.get(i)));
                }
            } else {
                literals.add(Map.entry("value", v));
            }
        }
        if (literals.isEmpty()) {
            return out;
        }
        Set<String> own = new LinkedHashSet<>();
        String url = req.path("url").asText("");
        String rest = url.startsWith(RouteMatcher.NEUTRAL_BASE) ? url.substring(RouteMatcher.NEUTRAL_BASE.length()) : url;
        int q = rest.indexOf('?');
        own.addAll(RouteMatcher.segments(q >= 0 ? rest.substring(0, q) : rest));
        if (q >= 0) {
            for (String kv : rest.substring(q + 1).split("&")) {
                int eq = kv.indexOf('=');
                if (eq >= 0) {
                    own.add(java.net.URLDecoder.decode(kv.substring(eq + 1), java.nio.charset.StandardCharsets.UTF_8));
                }
            }
        }
        for (JsonNode h : req.path("headers")) {
            own.add(h.asText());
        }
        leaves(parseMaybe(req.get("body")), own);
        Set<String> earlier = new LinkedHashSet<>();
        for (JsonNode s : earlierSteps) {
            leaves(parseMaybe(s.path("response").get("body")), earlier);
            leaves(s.get("extracted"), earlier);
        }
        Set<String> specTexts = new LinkedHashSet<>();
        boolean specSearched = type.equals("body") && !specLeaves.isEmpty();   // D81: recorded for rendering only
        if (type.equals("body")) {
            for (JsonNode n : specLeaves) {
                leaves(n.get("enum"), specTexts);
                leaves(n.get("example"), specTexts);
                leaves(n.get("default"), specTexts);
            }
        }
        Set<String> fixtureValues = new LinkedHashSet<>(config.fixtures().values());
        for (Map.Entry<String, JsonNode> lit : literals) {
            JsonNode v = lit.getValue();
            Set<Source> src = EnumSet.noneOf(Source.class);
            String t = text(v);
            Matcher r = REF.matcher(v.isTextual() ? t : "");
            boolean hasRef = false;
            while (r.find()) {
                hasRef = true;
                String name = r.group(1);
                if (name.startsWith("fixture.")) {
                    src.add(Source.FIXTURE_CONFIG);
                } else if (extracted.containsKey(name)) {
                    src.add(Source.EARLIER_RESPONSE_OR_EXTRACTION);
                }
            }
            if (!hasRef && !v.isNull()) {
                if (fixtureValues.contains(t)) src.add(Source.FIXTURE_CONFIG);
                if (own.contains(t)) src.add(Source.OWN_REQUEST);
                if (earlier.contains(t)) src.add(Source.EARLIER_RESPONSE_OR_EXTRACTION);
                if (specTexts.contains(t)) src.add(Source.SPEC_ENUM_EXAMPLE_DEFAULT);
            }
            // D81: record what was searched (rendering only; the tag above is unchanged)
            ScResult.Scope scope;
            Set<Source> searched = EnumSet.noneOf(Source.class);
            if (hasRef) {
                scope = ScResult.Scope.REFERENCE;
                searched.add(Source.FIXTURE_CONFIG);
                searched.add(Source.EARLIER_RESPONSE_OR_EXTRACTION);
            } else if (v.isNull()) {
                scope = ScResult.Scope.NULL_LITERAL;
            } else {
                scope = ScResult.Scope.TEXT;
                searched.add(Source.OWN_REQUEST);
                searched.add(Source.EARLIER_RESPONSE_OR_EXTRACTION);
                searched.add(Source.FIXTURE_CONFIG);
                if (specSearched) {
                    searched.add(Source.SPEC_ENUM_EXAMPLE_DEFAULT);
                }
            }
            out.add(new Pv(lit.getKey(), t, Set.copyOf(src), scope, Set.copyOf(searched)));
        }
        return out;
    }

    private static JsonNode parseMaybe(JsonNode b) {
        if (b == null || b.isNull() || b.isMissingNode()) {
            return null;
        }
        if (!b.isTextual()) {
            return b;
        }
        try {
            return JSON.readTree(b.asText());
        } catch (Exception e) {
            return b;
        }
    }

    private static void leaves(JsonNode n, Set<String> out) {
        if (n == null || n.isNull() || n.isMissingNode()) {
            return;
        }
        if (n.isContainerNode()) {
            n.forEach(x -> leaves(x, out));
        } else {
            out.add(n.asText());
        }
    }
}
