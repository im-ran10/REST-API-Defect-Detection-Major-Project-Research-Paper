package restdd.diagnose;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.JsonNodeFactory;
import com.fasterxml.jackson.databind.node.ObjectNode;
import restdd.spec.SpecNormaliser.NormalisedSpec;
import restdd.spec.SpecNormaliser.OperationSlice;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

/**
 * Prompts of the LLM component (D80 (1)). System prompt: a fixed header, guide v2 sections 3, 4, 5 and 8 verbatim
 * (the guide file must be the frozen guide v2), and the answer format. User prompt: the method input item with the
 * prompt-only size limits, the authored assertions, the normalised specification of every executed operation (failing
 * step first), and, for verdict samples only, the SC findings and provenance. An empty SC block is omitted, so the
 * verdict prompt then equals the plain prompt byte for byte. The item's opaque id never enters a prompt.
 *
 * <p>Provenance rendering (D81): {@link PvRendering#V0} is the original rendering (one fixed gloss for every UNGROUNDED
 * literal, which names a specification enum/example/default search even where none was made; kept unchanged for the
 * exploratory method hybrid-v0). {@link PvRendering#SCOPED} renders each UNGROUNDED literal with the source
 * categories actually searched for it ({@link ScResult.Pv#scope()}, {@link ScResult.Pv#searched()}). Tag values, the
 * findings lines, grounded lines, the system prompt and the plain prompt are identical under both.
 */
public final class DiagnosisPrompt {

    /** SHA-256 of the frozen guide v2 (`followup/guide/ANNOTATION_GUIDE_v2.md`, tag followup-guide-v2). */
    public static final String GUIDE_V2_SHA256 = "6d5b063708bf0dc83507513003d0854a26ee29b92d45314e9293d0e37e22f065";

    public static final int FAILING_BODY_CAP = 6_000;
    public static final int OTHER_BODY_CAP = 1_500;
    public static final int REQUEST_BODY_CAP = 2_000;
    public static final int OPERATION_SPEC_CAP = 8_000;
    public static final int TOTAL_SPEC_CAP = 14_000;
    public static final int REASON_MAX = 600;

    private static final ObjectMapper JSON = new ObjectMapper();

    static final String HEADER = """
            You diagnose why one generated REST API test failed. A language model wrote the test; a runner executed it \
            against the API and stopped at the first failing step. You read the evidence of this one test and choose \
            the single label that the evidence best supports. Use the labels, evidence rules, decision sequence and \
            worked examples below, which were written for human annotators: apply them in the same way. In them, "the \
            sheet" means the evidence you are given; the specification is given to you as a normalised extract of the \
            operations the test executed.
            """;

    static final String ANSWER = """
            YOUR ANSWER
            - Choose exactly one label from: A1 A2 A3 E1 R1 R2 R3a R3b R4 R5 S1 S2.
            - U and U-disagree are not available to you. When the evidence is thin, choose the label it supports best.
            - Answer with one JSON object {"reason": "...", "label": "..."} and nothing else. "reason" (at most 600 \
            characters) states the decisive evidence in your own words.
            """;

    /** D81: how UNGROUNDED provenance lines are worded. Every other byte of every prompt is the same for both. */
    public enum PvRendering { V0, SCOPED }

    static final String V0_UNGROUNDED = "UNGROUNDED (not found in the test's own requests, earlier responses or extractions, "
            + "the specification's enum/example/default values, or the fixture configuration)";

    public record Built(String system, String user, boolean verdictBlock, List<String> capsApplied, int specOperations,
                        int specOperationsOmitted, boolean failingOperationMatched) {}

    private final String system;
    private final String guideSha256;
    private final PvRendering rendering;

    /** Production: the guide must be the frozen guide v2; the rendering is always stated (no default). */
    public DiagnosisPrompt(byte[] guide, PvRendering rendering) {
        this(guide, true, rendering);
    }

    DiagnosisPrompt(byte[] guide, boolean checkHash, PvRendering rendering) {
        if (rendering == null) {
            throw new IllegalArgumentException("provenance rendering must be stated");
        }
        this.rendering = rendering;
        this.guideSha256 = sha256(guide);
        if (checkHash && !GUIDE_V2_SHA256.equals(guideSha256)) {
            throw new IllegalArgumentException("guide file is not the frozen guide v2 (SHA-256 " + guideSha256 + ")");
        }
        String text = new String(guide, StandardCharsets.UTF_8);
        this.system = HEADER + "\n=== ANNOTATION GUIDE v2, SECTIONS 3, 4, 5 AND 8 (VERBATIM) ===\n\n"
                + section(text, "## 3.", "## 6.") + "\n\n" + section(text, "## 8.", "## 9.")
                + "\n=== END OF GUIDE EXTRACT ===\n\n" + ANSWER;
    }

    public String system() {
        return system;
    }

    public String guideSha256() {
        return guideSha256;
    }

    public PvRendering rendering() {
        return rendering;
    }

    /** JSON schema of the answer; "reason" comes before "label" so the model states the evidence first. */
    public static ObjectNode schema() {
        ObjectNode s = JsonNodeFactory.instance.objectNode();
        s.put("type", "object");
        ObjectNode props = s.putObject("properties");
        props.putObject("reason").put("type", "string").put("maxLength", REASON_MAX);
        ObjectNode label = props.putObject("label");
        label.put("type", "string");
        ArrayNode e = label.putArray("enum");
        Labels.FINE.forEach(e::add);
        s.putArray("required").add("reason").add("label");
        s.put("additionalProperties", false);
        return s;
    }

    /** Lines from the first line starting with {@code from} up to (excluding) the first later line starting with {@code to}. */
    static String section(String guide, String from, String to) {
        String[] lines = guide.split("\n", -1);
        int a = -1;
        int b = lines.length;
        for (int i = 0; i < lines.length; i++) {
            if (a < 0 && lines[i].startsWith(from)) {
                a = i;
            } else if (a >= 0 && lines[i].startsWith(to)) {
                b = i;
                break;
            }
        }
        if (a < 0 || b == lines.length) {
            throw new IllegalArgumentException("guide section " + from + " .. " + to + " not found");
        }
        return String.join("\n", java.util.Arrays.asList(lines).subList(a, b)).stripTrailing();
    }

    /** The user prompt; sc == null gives the plain prompt. */
    public Built user(ScInput in, NormalisedSpec spec, ScResult sc) {
        List<String> caps = new ArrayList<>();
        JsonNode item = capItem(in.item(), caps);
        StringBuilder u = new StringBuilder();
        u.append("EVIDENCE FOR ONE FAILING TEST\n");
        u.append("The base URL is shown as http://api.local. Text cut from this prompt for length is marked \"[... N characters omitted from this prompt ...]\".\n\n");
        u.append("ITEM (title, operations, starting state, the runner's failure reason, the marked failing assertion, other failed assertions, executed steps):\n");
        u.append(pretty(item)).append("\n\n");
        u.append("AUTHORED ASSERTIONS (structured form of each executed assertion, by step and 0-based index):\n");
        u.append(pretty(in.authored())).append("\n\n");
        int[] specCounts = new int[2];
        boolean matched = appendSpec(u, in.item(), spec, specCounts, caps);
        boolean block = sc != null && (!sc.findings().isEmpty() || !sc.provenance().isEmpty());
        if (block) {
            u.append("\nDETERMINISTIC CONTRACT AND PROVENANCE CHECKS (evidence only; none of them is decisive for this item):\n");
            for (ScResult.Finding f : sc.findings()) {
                u.append("- ").append(f.rule()).append(' ').append(f.verdict()).append(": ").append(f.reason()).append('\n');
            }
            for (ScResult.Pv p : sc.provenance()) {
                u.append("- provenance of expected literal ").append(p.literal()).append(" (").append(p.operand()).append("): ")
                        .append(p.ungrounded() ? ungrounded(p, rendering)
                                : String.join(", ", p.sources().stream().map(Enum::name).sorted().toList()))
                        .append('\n');
            }
        }
        u.append("\nWhich label does the evidence best support?\n");
        return new Built(system, u.toString(), block, List.copyOf(caps), specCounts[0], specCounts[1], matched);
    }

    /**
     * D81. V0: the original fixed gloss. SCOPED: only the source categories actually searched for this literal, in
     * the order of protocol 4.5 (own request, earlier response or extraction, specification, fixture configuration).
     */
    static String ungrounded(ScResult.Pv p, PvRendering r) {
        if (r == PvRendering.V0) {
            return V0_UNGROUNDED;
        }
        return switch (p.scope()) {
            case NULL_LITERAL -> "UNGROUNDED (null literal; no source was searched)";
            case REFERENCE -> "UNGROUNDED (the literal contains a ${...} reference; only its reference names were looked up, "
                    + "and none names a fixture value or a value extracted in an earlier step; the literal's text was not "
                    + "compared with any other source)";
            case TEXT -> {
                List<String> s = new ArrayList<>();
                if (p.searched().contains(ScResult.Source.OWN_REQUEST)) {
                    s.add("the failing step's request (path segments, query values, header values, body values)");
                }
                if (p.searched().contains(ScResult.Source.EARLIER_RESPONSE_OR_EXTRACTION)) {
                    s.add("the bodies of earlier responses and the values extracted in earlier steps");
                }
                if (p.searched().contains(ScResult.Source.SPEC_ENUM_EXAMPLE_DEFAULT)) {
                    s.add("the specification's enum/example/default values for the asserted field");
                }
                if (p.searched().contains(ScResult.Source.FIXTURE_CONFIG)) {
                    s.add("the fixture values of the target configuration");
                }
                yield "UNGROUNDED (not found in the sources searched for this literal: " + String.join("; ", s) + ")";
            }
        };
    }

    private static JsonNode capItem(JsonNode item, List<String> caps) {
        ObjectNode copy = item.deepCopy();
        int failing = item.path("marked").path("step").asInt(-1);
        for (JsonNode s : copy.path("steps")) {
            boolean isFailing = s.path("step").asInt() == failing;
            JsonNode rs = s.path("response");
            if (rs.isObject() && rs.path("body").isTextual()) {
                cap((ObjectNode) rs, "body", isFailing ? FAILING_BODY_CAP : OTHER_BODY_CAP,
                        isFailing ? "failing-response-body" : "other-response-body", caps);
            }
            JsonNode rq = s.path("request");
            if (rq.isObject() && rq.path("body").isTextual()) {
                cap((ObjectNode) rq, "body", REQUEST_BODY_CAP, "request-body", caps);
            }
        }
        return copy;
    }

    private static void cap(ObjectNode o, String field, int max, String what, List<String> caps) {
        String t = o.get(field).asText();
        if (t.length() > max) {
            o.put(field, cut(t, max));
            caps.add(what);
        }
    }

    static String cut(String t, int max) {
        return t.substring(0, max) + "[... " + (t.length() - max) + " characters omitted from this prompt ...]";
    }

    private static boolean appendSpec(StringBuilder u, JsonNode item, NormalisedSpec spec, int[] counts, List<String> caps) {
        int failing = item.path("marked").path("step").asInt(-1);
        Set<String> keys = new LinkedHashSet<>();
        List<OperationSlice> ops = new ArrayList<>();
        boolean matched = false;
        List<JsonNode> steps = new ArrayList<>();
        item.path("steps").forEach(steps::add);
        steps.sort((x, y) -> Boolean.compare(y.path("step").asInt() == failing, x.path("step").asInt() == failing));
        for (JsonNode s : steps) {
            JsonNode rq = s.path("request");
            RouteMatcher.Match m = RouteMatcher.match(spec, rq.path("method").asText(), rq.path("url").asText());
            if (m.operation() != null && keys.add(m.operation().key())) {
                ops.add(m.operation());
            }
            if (s.path("step").asInt() == failing) {
                matched = m.operation() != null;
            }
        }
        u.append("API SPECIFICATION (normalised extract; operations executed by the test, failing step first):\n");
        if (!matched) {
            u.append("(No operation of the specification matches the request of the failing step.)\n");
        }
        int used = 0;
        int included = 0;
        for (int i = 0; i < ops.size(); i++) {
            OperationSlice op = ops.get(i);
            String text = op.text();
            if (text.length() > OPERATION_SPEC_CAP) {
                text = cut(text, OPERATION_SPEC_CAP);
                caps.add("operation-spec");
            }
            int room = TOTAL_SPEC_CAP - used;
            if (room <= 0) {
                u.append("[").append(ops.size() - i).append(" further operations omitted from this prompt]\n");
                caps.add("total-spec");
                counts[1] = ops.size() - i;
                break;
            }
            int kept = Math.min(text.length(), OPERATION_SPEC_CAP);   // spec characters kept (markers not counted)
            if (kept > room) {
                text = cut(op.text(), room);
                kept = room;
                caps.add("total-spec");
            }
            u.append(op.key()).append('\n').append(text).append('\n');
            used += kept;
            included++;
        }
        counts[0] = included;
        return matched;
    }

    private static String pretty(JsonNode n) {
        try {
            return JSON.writerWithDefaultPrettyPrinter().writeValueAsString(n);
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }

    static String sha256(byte[] b) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }
}
