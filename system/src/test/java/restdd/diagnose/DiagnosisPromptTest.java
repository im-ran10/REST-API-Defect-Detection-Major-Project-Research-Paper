package restdd.diagnose;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.junit.jupiter.api.Test;
import restdd.spec.SpecNormaliser.NormalisedSpec;
import restdd.spec.SpecNormaliser.OperationSlice;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.*;

/** D80 (1): guide extract and hash check, prompt-only caps, spec extract, SC block, schema. */
class DiagnosisPromptTest {

    static final Path GUIDE = Path.of("..", "followup", "guide", "ANNOTATION_GUIDE_v2.md");

    static byte[] guide() throws Exception {
        return Files.readAllBytes(GUIDE);
    }

    static DiagnosisPrompt prompt() throws Exception {
        return new DiagnosisPrompt(guide(), DiagnosisPrompt.PvRendering.SCOPED);
    }

    static DiagnosisPrompt promptV0() throws Exception {
        return new DiagnosisPrompt(guide(), DiagnosisPrompt.PvRendering.V0);
    }

    @Test
    void frozenGuideAcceptedAndSectionsThreeToFiveAndEightVerbatim() throws Exception {
        DiagnosisPrompt p = prompt();
        assertEquals(DiagnosisPrompt.GUIDE_V2_SHA256, p.guideSha256());
        String g = new String(guide(), StandardCharsets.UTF_8);
        String sys = p.system();
        for (String h : new String[]{"## 3.", "## 4.", "## 5.", "## 8."}) {
            String block = DiagnosisPrompt.section(g, h, h.equals("## 8.") ? "## 9." : "## " + (h.charAt(3) - '0' + 1) + ".");
            assertTrue(sys.contains(block), h + " verbatim");
        }
        for (String h : new String[]{"## 1.", "## 2.", "## 6.", "## 7.", "## 9."}) {
            assertFalse(sys.lines().anyMatch(l -> l.startsWith(h)), h + " must not be in the prompt");
        }
        assertTrue(sys.contains("U and U-disagree are not available to you"));
    }

    @Test
    void anyOtherGuideRefused() throws Exception {
        byte[] g = guide();
        byte[] changed = (new String(g, StandardCharsets.UTF_8) + " ").getBytes(StandardCharsets.UTF_8);
        assertThrows(IllegalArgumentException.class, () -> new DiagnosisPrompt(changed, DiagnosisPrompt.PvRendering.V0));
        assertThrows(IllegalArgumentException.class, () -> new DiagnosisPrompt(g, null));
    }

    static ScInput input(String failingBody, String otherBody, String reqBody) {
        ScEngineTest.Case c = ScEngineTest.a("{\"type\":\"status\",\"op\":\"equals\",\"value\":204}").body(failingBody);
        if (reqBody != null) {
            c.reqBody(reqBody);
        }
        if (otherBody != null) {
            c.earlierStep(otherBody, "{}");
        }
        return c.input();
    }

    static NormalisedSpec spec(int getLen, int postLen) {
        return new NormalisedSpec("3.0.3", "x", List.of(
                new OperationSlice("GET /orders/{id}", "GET", "/orders/{id}", (ObjectNode) ScEngineTest.j("{}"), "g".repeat(getLen), 0),
                new OperationSlice("POST /orders", "POST", "/orders", (ObjectNode) ScEngineTest.j("{}"), "p".repeat(postLen), 0)),
                0, 0, 0, List.of());
    }

    @Test
    void noCapsBelowTheLimits() throws Exception {
        DiagnosisPrompt.Built b = prompt().user(input("x".repeat(6000), "y".repeat(1500), "z".repeat(2000)), spec(100, 100), null);
        assertEquals(List.of(), b.capsApplied());
        assertFalse(java.util.regex.Pattern.compile("\\[\\.\\.\\. \\d+ characters omitted").matcher(b.user()).find());
        assertEquals(2, b.specOperations());
        assertTrue(b.failingOperationMatched());
        assertTrue(b.user().indexOf("GET /orders/{id}\n") < b.user().indexOf("POST /orders\n"), "failing step's operation first");
    }

    @Test
    void bodyCapsWithVisibleMarkers() throws Exception {
        DiagnosisPrompt.Built b = prompt().user(input("x".repeat(7000), "y".repeat(2000), "z".repeat(2500)), spec(100, 100), null);
        assertEquals(Set.of("failing-response-body", "other-response-body", "request-body"), Set.copyOf(b.capsApplied()));
        assertTrue(b.user().contains("x".repeat(6000) + "[... 1000 characters omitted from this prompt ...]"));
        assertFalse(b.user().contains("x".repeat(6001)));
        assertTrue(b.user().contains("y".repeat(1500) + "[... 500 characters omitted from this prompt ...]"));
        assertTrue(b.user().contains("z".repeat(2000) + "[... 500 characters omitted from this prompt ...]"));
    }

    @Test
    void specCapsPerOperationAndTotal() throws Exception {
        DiagnosisPrompt.Built b = prompt().user(input("{}", "{}", null), spec(9000, 9000), null);
        assertTrue(b.user().contains("g".repeat(8000) + "[... 1000 characters omitted from this prompt ...]"));
        assertTrue(b.user().contains("p".repeat(6000) + "[... 3000 characters omitted from this prompt ...]"));
        assertFalse(b.user().contains("p".repeat(6001)));
        assertTrue(b.capsApplied().containsAll(List.of("operation-spec", "total-spec")));
        // a third executed operation after 8,000 + 6,000 spec characters is omitted with a marker
        ScInput in = input("{}", "{}", null);
        ObjectNode item = in.item().deepCopy();
        ((com.fasterxml.jackson.databind.node.ArrayNode) item.get("steps")).add(ScEngineTest.j(
                "{\"step\":9,\"request\":{\"method\":\"GET\",\"url\":\"http://api.local/orders/search\"},\"assertions\":[]}"));
        NormalisedSpec three = new NormalisedSpec("3.0.3", "x", List.of(spec(9000, 9000).operations().get(0), spec(9000, 9000).operations().get(1),
                new OperationSlice("GET /orders/search", "GET", "/orders/search", (ObjectNode) ScEngineTest.j("{}"), "s", 0)), 0, 0, 0, List.of());
        DiagnosisPrompt.Built c = prompt().user(new ScInput(item, in.authored()), three, null);
        assertTrue(c.user().contains("[1 further operations omitted from this prompt]"));
        assertEquals(1, c.specOperationsOmitted());
        assertEquals(2, c.specOperations());
    }

    @Test
    void unmatchedFailingOperationSaidPlainly() throws Exception {
        ScInput in = ScEngineTest.a("{\"type\":\"status\",\"op\":\"equals\",\"value\":204}").at("GET", "/nowhere", 200).input();
        DiagnosisPrompt.Built b = prompt().user(in, spec(10, 10), null);
        assertFalse(b.failingOperationMatched());
        assertTrue(b.user().contains("No operation of the specification matches the request of the failing step."));
    }

    @Test
    void emptyScBlockGivesTheIdenticalPromptAndAFilledOneIsShown() throws Exception {
        DiagnosisPrompt p = prompt();
        ScInput in = input("{}", null, null);
        ScResult empty = new ScResult("GET /orders/{id}", RouteMatcher.Route.MATCHED, true, true, true, true, List.of(), List.of());
        DiagnosisPrompt.Built plain = p.user(in, spec(10, 10), null);
        DiagnosisPrompt.Built same = p.user(in, spec(10, 10), empty);
        assertEquals(plain.user(), same.user());
        assertFalse(same.verdictBlock());
        ScResult filled = new ScResult("GET /orders/{id}", RouteMatcher.Route.MATCHED, true, true, true, true,
                List.of(new ScResult.Finding("SC-B1", ScResult.Verdict.UNSUPPORTED, false, null, "field x undocumented and absent")),
                List.of(new ScResult.Pv("value", "made-up", Set.of(), ScResult.Scope.TEXT,
                        Set.of(ScResult.Source.OWN_REQUEST, ScResult.Source.EARLIER_RESPONSE_OR_EXTRACTION, ScResult.Source.FIXTURE_CONFIG))));
        DiagnosisPrompt.Built v = p.user(in, spec(10, 10), filled);
        assertTrue(v.verdictBlock());
        assertTrue(v.user().contains("- SC-B1 UNSUPPORTED: field x undocumented and absent"));
        assertTrue(v.user().contains("made-up (value): UNGROUNDED"));
        assertTrue(v.user().startsWith(plain.user().substring(0, plain.user().indexOf("\nWhich label"))));
    }

    // ---- D81: provenance rendering -------------------------------------------------------------------------
    static final String V0_LINE = "UNGROUNDED (not found in the test's own requests, earlier responses or extractions, "
            + "the specification's enum/example/default values, or the fixture configuration)";

    static ScResult withPv(ScResult.Pv... pv) {
        return new ScResult("GET /orders/{id}", RouteMatcher.Route.MATCHED, true, true, true, true, List.of(), List.of(pv));
    }

    @Test
    void v0RenderingIsTheOriginalGlossForEveryUngroundedLiteral() throws Exception {
        ScInput in = input("{}", null, null);
        ScResult status = ScEngineTest.a("{\"type\":\"status\",\"op\":\"equals\",\"value\":204}").run();
        String u = promptV0().user(in, spec(10, 10), status).user();
        assertTrue(u.contains("- provenance of expected literal 204 (value): " + V0_LINE + "\n"), u);
        ScResult.Pv ref = new ScResult.Pv("value", "${x}", Set.of(), ScResult.Scope.REFERENCE,
                Set.of(ScResult.Source.EARLIER_RESPONSE_OR_EXTRACTION, ScResult.Source.FIXTURE_CONFIG));
        ScResult.Pv nul = new ScResult.Pv("value", "null", Set.of(), ScResult.Scope.NULL_LITERAL, Set.of());
        assertEquals(V0_LINE, DiagnosisPrompt.ungrounded(ref, DiagnosisPrompt.PvRendering.V0));
        assertEquals(V0_LINE, DiagnosisPrompt.ungrounded(nul, DiagnosisPrompt.PvRendering.V0));
    }

    @Test
    void scopedRenderingNamesOnlyTheSourcesSearched() throws Exception {
        ScInput in = input("{}", null, null);
        ScResult status = ScEngineTest.a("{\"type\":\"status\",\"op\":\"equals\",\"value\":204}").run();
        String u = prompt().user(in, spec(10, 10), status).user();
        String line = u.lines().filter(l -> l.startsWith("- provenance of expected literal 204")).findFirst().orElseThrow();
        assertEquals("- provenance of expected literal 204 (value): UNGROUNDED (not found in the sources searched for this "
                + "literal: the failing step's request (path segments, query values, header values, body values); the bodies "
                + "of earlier responses and the values extracted in earlier steps; the fixture values of the target "
                + "configuration)", line);
        assertFalse(line.contains("specification"), "no specification search is claimed for a status literal");
        ScResult.Pv body = ScEngineTest.a("{\"type\":\"body\",\"op\":\"equals\",\"path\":\"$.note\",\"value\":\"made-up\"}").run()
                .provenance().get(0);
        assertTrue(DiagnosisPrompt.ungrounded(body, DiagnosisPrompt.PvRendering.SCOPED)
                .contains("; the specification's enum/example/default values for the asserted field; "));
        ScResult.Pv ref = new ScResult.Pv("value", "${x}", Set.of(), ScResult.Scope.REFERENCE,
                Set.of(ScResult.Source.EARLIER_RESPONSE_OR_EXTRACTION, ScResult.Source.FIXTURE_CONFIG));
        String r = DiagnosisPrompt.ungrounded(ref, DiagnosisPrompt.PvRendering.SCOPED);
        assertTrue(r.startsWith("UNGROUNDED (the literal contains a ${...} reference;") && !r.contains("specification"), r);
        assertEquals("UNGROUNDED (null literal; no source was searched)", DiagnosisPrompt.ungrounded(
                new ScResult.Pv("value", "null", Set.of(), ScResult.Scope.NULL_LITERAL, Set.of()), DiagnosisPrompt.PvRendering.SCOPED));
    }

    @Test
    void renderingChangesOnlyUngroundedLines() throws Exception {
        ScInput in = input("{}", null, null);
        DiagnosisPrompt v0 = promptV0();
        DiagnosisPrompt sc = prompt();
        assertEquals(v0.system(), sc.system());
        assertEquals(v0.user(in, spec(10, 10), null).user(), sc.user(in, spec(10, 10), null).user());
        ScResult grounded = withPv(new ScResult.Pv("value", "Q1", Set.of(ScResult.Source.OWN_REQUEST), ScResult.Scope.TEXT,
                Set.of(ScResult.Source.OWN_REQUEST, ScResult.Source.EARLIER_RESPONSE_OR_EXTRACTION, ScResult.Source.FIXTURE_CONFIG)));
        assertEquals(v0.user(in, spec(10, 10), grounded).user(), sc.user(in, spec(10, 10), grounded).user());
        ScResult status = ScEngineTest.a("{\"type\":\"status\",\"op\":\"equals\",\"value\":204}").run();
        List<String> a = v0.user(in, spec(10, 10), status).user().lines().toList();
        List<String> b = sc.user(in, spec(10, 10), status).user().lines().toList();
        assertEquals(a.size(), b.size());
        int diff = 0;
        for (int i = 0; i < a.size(); i++) {
            if (!a.get(i).equals(b.get(i))) {
                diff++;
                assertTrue(a.get(i).startsWith("- provenance of expected literal ") && a.get(i).contains(": UNGROUNDED ("));
            }
        }
        assertEquals(1, diff);
    }

    @Test
    void inputItemIsNotChangedAndSchemaIsTheFineLabelSet() throws Exception {
        ScInput in = input("x".repeat(7000), null, null);
        String before = in.item().toString();
        prompt().user(in, spec(10, 10), null);
        assertEquals(before, in.item().toString());
        JsonNode s = DiagnosisPrompt.schema();
        List<String> e = new ArrayList<>();
        s.path("properties").path("label").path("enum").forEach(x -> e.add(x.asText()));
        assertEquals(Labels.FINE, e);
        assertEquals(List.of("reason", "label"), List.of(s.path("properties").fieldNames().next(), "label"));
        assertEquals(600, s.path("properties").path("reason").path("maxLength").asInt());
        assertFalse(e.contains("U"));
    }
}
