package restdd.diagnose;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import restdd.diagnose.ScResult.Finding;
import restdd.diagnose.ScResult.Source;
import restdd.diagnose.ScResult.Verdict;
import restdd.spec.SpecNormaliser;
import restdd.spec.SpecNormaliser.NormalisedSpec;
import restdd.spec.SpecNormaliser.OperationSlice;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Follow-up protocol 4.6 part 2: each SC rule (4.5) with one positive and one negative synthetic fixture, plus the
 * edge cases of design rev. 3 (D78, DEV-3) and the no-unique-operation cases (D78 #12). Synthetic specs and items only.
 */
class ScEngineTest {

    static final ObjectMapper JSON = new ObjectMapper();

    static JsonNode j(String s) {
        try {
            return JSON.readTree(s);
        } catch (Exception e) {
            throw new IllegalArgumentException(s, e);
        }
    }

    // ---- synthetic normalised spec ($ref already inlined, as SpecNormaliser emits) ----------------------------
    static final String ORDER = """
            {"type":"object","required":["id","status","owner"],"properties":{
              "id":{"type":"integer"},
              "status":{"type":"string","enum":["open","closed"]},
              "note":{"type":"string"},
              "price":{"type":"number"},
              "count":{"type":"integer"},
              "nick":{"type":"string","nullable":true},
              "mixed":{"type":["string","integer"]},
              "maybe":{"type":["string","null"]},
              "owner":{"type":"object","required":["name"],"properties":{"name":{"type":"string"}}},
              "data":{"type":"object","properties":{"ref":{"type":"string","example":"EX-1"}}},
              "tags":{"type":"array","items":{"type":"object","required":["k"],"properties":{"k":{"type":"string"}}}},
              "meta":{"type":"object","additionalProperties":{"type":"string"}},
              "free":{"type":"object"},
              "child":{"$recursive":"Order"},
              "either":{"oneOf":[{"type":"string"},{"type":"integer"}]}}}""";
    static final String COMPOSITE = """
            {"allOf":[{"type":"object","required":["id"],"properties":{"id":{"type":"integer"}}},
                      {"type":"object","properties":{"kind":{"type":"string","enum":["a","b"]}}}]}""";

    static OperationSlice op(String method, String path, String slice) {
        return new OperationSlice(method + " " + path, method, path, (ObjectNode) j(slice), "", 0);
    }

    static String json200(String schema) {
        return "{\"description\":\"ok\",\"content\":{\"application/json\":{\"schema\":" + schema + "}}}";
    }

    static final NormalisedSpec SPEC = new NormalisedSpec("3.0.3", "x", List.of(
            op("POST", "/orders", "{\"requestBody\":{\"required\":true,\"content\":{\"application/json\":{\"schema\":"
                    + "{\"type\":\"object\",\"required\":[\"item\"],\"properties\":{\"item\":{\"type\":\"string\"},\"qty\":{\"type\":\"integer\"}}}}}},"
                    + "\"responses\":{\"201\":" + json200(ORDER) + ",\"400\":{\"description\":\"bad\"}}}"),
            op("GET", "/orders/{id}", "{\"parameters\":[{\"name\":\"id\",\"in\":\"path\",\"required\":true,\"schema\":{\"type\":\"integer\"}},"
                    + "{\"name\":\"q\",\"in\":\"query\",\"schema\":{\"type\":\"string\"}}],"
                    + "\"responses\":{\"200\":" + json200(ORDER) + ",\"404\":{\"description\":\"not found\"}}}"),
            op("GET", "/orders/search", "{\"responses\":{\"200\":" + json200("{\"type\":\"array\",\"items\":" + ORDER + "}") + "}}"),
            op("GET", "/ranged", "{\"responses\":{\"2XX\":" + json200(ORDER) + "}}"),
            op("GET", "/donly", "{\"responses\":{\"default\":" + json200(ORDER) + "}}"),
            op("GET", "/dflt", "{\"responses\":{\"200\":" + json200(ORDER) + ",\"default\":{\"description\":\"any\"}}}"),
            op("GET", "/composite", "{\"responses\":{\"200\":" + json200(COMPOSITE) + "}}"),
            op("GET", "/tie/{a}", "{\"responses\":{\"200\":" + json200(ORDER) + "}}"),
            op("GET", "/tie/{b}", "{\"responses\":{\"200\":" + json200(ORDER) + "}}")),
            0, 0, 0, List.of());

    static final String OK = "{\"id\":1,\"status\":\"open\",\"owner\":{\"name\":\"a\"}}";

    // ---- item builder (keys exactly as evidence.method_item / authored_assertions emit them) -------------------
    static final class Case {
        String method = "GET", url = "http://api.local/orders/1", reqBody = null, body = OK, auth = "default";
        int status = 200;
        boolean truncated = false, setupError = false;
        String authored;                                   // {"type":..,"op":..,...}
        final List<ObjectNode> earlier = new ArrayList<>();

        Case(String authored) {
            this.authored = authored;
        }

        Case at(String method, String path, int status) {
            this.method = method;
            this.url = path.startsWith("http") ? path : "http://api.local" + path;
            this.status = status;
            return this;
        }

        Case body(String b) {
            this.body = b;
            return this;
        }

        Case reqBody(String b) {
            this.reqBody = b;
            return this;
        }

        Case truncated() {
            this.truncated = true;
            return this;
        }

        Case setupError() {
            this.setupError = true;
            return this;
        }

        Case earlierStep(String responseBody, String extracted) {
            ObjectNode s = JSON.createObjectNode();
            s.set("request", j("{\"method\":\"POST\",\"url\":\"http://api.local/orders\",\"auth\":\"default\",\"headers\":{}}"));
            s.set("response", response(201, responseBody, false));
            s.set("assertions", JSON.createArrayNode());
            s.set("extracted", j(extracted));
            earlier.add(s);
            return this;
        }

        static ObjectNode response(int status, String body, boolean truncated) {
            ObjectNode r = JSON.createObjectNode();
            r.put("status", status);
            r.set("headers", JSON.createObjectNode());
            r.put("body", body);
            r.put("bodyBytes", body.length());
            r.put("bodyRecordedTruncated", truncated);
            r.put("bodyReadTruncated", false);
            r.put("bodyTimedOut", false);
            r.put("json", !truncated);
            r.put("ms", 1);
            return r;
        }

        ScInput input() {
            JsonNode a = j(authored);
            int n = earlier.size() + 1;
            ObjectNode item = JSON.createObjectNode();
            item.put("title", "t");
            item.set("operations", JSON.createArrayNode());
            item.put("starting_state", "s");
            item.put("reason", "r");
            ObjectNode marked = item.putObject("marked");
            if (setupError) {
                marked.put("kind", "extraction").put("step", n);
            } else {
                marked.put("kind", "assertion").put("step", n).put("assertion", 1)
                        .put("type", a.path("type").asText()).put("op", a.path("op").asText());
            }
            item.set("other_failed", JSON.createArrayNode());
            ArrayNode steps = item.putArray("steps");
            ArrayNode authSteps = JSON.createArrayNode();
            for (int i = 0; i < earlier.size(); i++) {
                ObjectNode s = earlier.get(i).deepCopy();
                s.put("step", i + 1);
                steps.add(s);
                authSteps.add(j("{\"step\":" + (i + 1) + ",\"assertions\":[]}"));
            }
            ObjectNode s = steps.addObject();
            s.put("step", n);
            ObjectNode rq = s.putObject("request");
            rq.put("method", method).put("url", url).put("auth", auth);
            rq.set("headers", JSON.createObjectNode());
            if (reqBody != null) {
                rq.put("body", reqBody);
            }
            s.set("response", response(status, body, truncated));
            s.set("assertions", JSON.createArrayNode().add(j("{\"index\":0,\"type\":\"" + a.path("type").asText()
                    + "\",\"op\":\"" + a.path("op").asText() + "\",\"passed\":" + setupError + ",\"detail\":\"d\"}")));
            ObjectNode aa = ((ObjectNode) a).deepCopy();
            aa.put("index", 0);
            authSteps.add(JSON.createObjectNode().put("step", n).set("assertions", JSON.createArrayNode().add(aa)));
            ObjectNode root = JSON.createObjectNode();
            root.set("item", item);
            root.set("authored", JSON.createObjectNode().set("steps", authSteps));
            return ScInput.parse(root);
        }

        ScResult run() {
            return new ScEngine(SPEC, new ScEngine.Config(Map.of("orderRef", "FX-9"), null)).evaluate(input());
        }
    }

    static Case a(String authored) {
        return new Case(authored);
    }

    static Finding only(ScResult r, String rule) {
        List<Finding> f = r.rule(rule);
        assertEquals(1, f.size(), rule + " findings: " + r.findings());
        return f.get(0);
    }

    static void none(ScResult r, String rule) {
        assertTrue(r.rule(rule).isEmpty(), rule + " should not fire: " + r.findings());
    }

    static void decisive(Finding f, Verdict v, String label) {
        assertEquals(v, f.verdict());
        assertTrue(f.decisive(), "expected decisive: " + f);
        assertEquals(label, f.label());
    }

    static void notDecisive(Finding f, Verdict v) {
        assertEquals(v, f.verdict());
        assertFalse(f.decisive(), "expected not decisive: " + f);
        assertNull(f.label());
    }

    // =================================================================================================
    @Nested
    class StatusRules {
        @Test
        void s1Positive() {
            decisive(only(a("{\"type\":\"status\",\"op\":\"equals\",\"value\":204}").run(), "SC-S1"), Verdict.CONTRA, "A1");
        }

        @Test
        void s1NegativeExpectedCodeDocumented() {
            none(a("{\"type\":\"status\",\"op\":\"in\",\"value\":[404,410]}").run(), "SC-S1");
        }

        @Test
        void s1NegativeDefaultDocumentsEveryCode() {
            none(a("{\"type\":\"status\",\"op\":\"equals\",\"value\":204}").at("GET", "/dflt", 200).run(), "SC-S1");
        }

        @Test
        void s1BlockedByP3() {   // path parameter 'abc' violates the documented integer: request-defect evidence (a)
            ScResult r = a("{\"type\":\"status\",\"op\":\"equals\",\"value\":204}").at("GET", "/orders/abc", 200).run();
            assertEquals(Boolean.FALSE, r.p3());
            none(r, "SC-S1");
        }

        @Test
        void s1ResolvesReference() {
            ScResult r = a("{\"type\":\"status\",\"op\":\"equals\",\"value\":\"${code}\"}").earlierStep(OK, "{\"code\":204}").run();
            decisive(only(r, "SC-S1"), Verdict.CONTRA, "A1");
        }

        @Test
        void s2Positive() {
            notDecisive(only(a("{\"type\":\"status\",\"op\":\"equals\",\"value\":200}").at("GET", "/orders/1", 409).run(), "SC-S2"), Verdict.EVIDENCE);
        }

        @Test
        void s2NegativeDocumented() {
            none(a("{\"type\":\"status\",\"op\":\"equals\",\"value\":200}").at("GET", "/orders/1", 404).run(), "SC-S2");
        }

        @Test
        void s2NegativeRangeDocumented() {    // D78 B2: range / default count as documented
            none(a("{\"type\":\"status\",\"op\":\"equals\",\"value\":201}").at("GET", "/ranged", 204).run(), "SC-S2");
        }

        @Test
        void s3Positive() {
            ScResult r = a("{\"type\":\"status\",\"op\":\"equals\",\"value\":200}").at("GET", "/orders/1", 500).body("{}").run();
            notDecisive(only(r, "SC-S3"), Verdict.NOT_CONSULTED);
            assertEquals(1, r.findings().size(), "no other SC rule runs");
            assertNull(r.p1());                         // D78 #13: reporting only, spec not consulted
            assertNull(r.p2());
            assertNull(r.p3());
        }

        @Test
        void s3Negative() {
            none(a("{\"type\":\"status\",\"op\":\"equals\",\"value\":200}").at("GET", "/orders/1", 404).run(), "SC-S3");
        }

        @Test
        void setupErrorGetsStatusRulesOnly() {
            ScResult r = a("{\"type\":\"status\",\"op\":\"equals\",\"value\":409}").at("GET", "/orders/1", 409).setupError().run();
            assertEquals(List.of("SC-S2"), r.findings().stream().map(Finding::rule).toList());
            assertTrue(r.provenance().isEmpty());
        }
    }

    // =================================================================================================
    @Nested
    class PresenceRules {
        @Test
        void b1Positive() {
            notDecisive(only(a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.bogus\"}").run(), "SC-B1"), Verdict.UNSUPPORTED);
        }

        @Test
        void b1NegativeDocumentedField() {
            none(a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.note\"}").run(), "SC-B1");
        }

        @Test
        void b1ObjectWithoutPropertiesDocumentsNothing() {      // free = {"type":"object"}
            ScResult r = a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.free.k\"}")
                    .body("{\"id\":1,\"status\":\"open\",\"owner\":{\"name\":\"a\"},\"free\":{}}").run();
            notDecisive(only(r, "SC-B1"), Verdict.UNSUPPORTED);
        }

        @Test
        void b2PositiveExistsDecisive() {
            ScResult r = a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.id\"}").body("{\"status\":\"open\",\"owner\":{\"name\":\"a\"}}").run();
            assertEquals(Boolean.TRUE, r.p1());
            assertEquals(Boolean.TRUE, r.p2());
            assertEquals(Boolean.TRUE, r.p3());
            assertTrue(r.p4());
            decisive(only(r, "SC-B2"), Verdict.DEVIATES, "S1");
        }

        @Test
        void b2NegativeOptionalField() {
            none(a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.note\"}").run(), "SC-B2");
        }

        @Test
        void b2IsNotEmptyNeverDecisiveDev3() {
            notDecisive(only(a("{\"type\":\"body\",\"op\":\"isNotEmpty\",\"path\":\"$.id\"}")
                    .body("{\"status\":\"open\",\"owner\":{\"name\":\"a\"}}").run(), "SC-B2"), Verdict.DEVIATES);
        }

        @Test
        void b2RequiredParentAbsentRequiredChain() {   // D78 B1: owner and owner.name both required
            ScResult r = a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.owner.name\"}").body("{\"id\":1,\"status\":\"open\"}").run();
            decisive(only(r, "SC-B2"), Verdict.DEVIATES, "S1");
        }

        @Test
        void b3OptionalParentAbsentIsNotB2() {          // D78 B1: data optional → B3, not B2
            ScResult r = a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.data.ref\"}").run();
            none(r, "SC-B2");
            notDecisive(only(r, "SC-B3"), Verdict.UNSUPPORTED);
        }

        @Test
        void b3PositiveOptionalAbsent() {
            notDecisive(only(a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.note\"}").run(), "SC-B3"), Verdict.UNSUPPORTED);
        }

        @Test
        void b3NegativeFieldPresent() {
            ScResult r = a("{\"type\":\"body\",\"op\":\"isNotEmpty\",\"path\":\"$.note\"}")
                    .body("{\"id\":1,\"status\":\"open\",\"owner\":{\"name\":\"a\"},\"note\":\"\"}").run();
            none(r, "SC-B3");
            assertTrue(r.findings().isEmpty(), r.findings().toString());
        }

        @Test
        void arrayElementNeverRequired() {              // D78 B1: required k inside tags[*] → B3
            ScResult r = a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.tags[*].k\"}")
                    .body("{\"id\":1,\"status\":\"open\",\"owner\":{\"name\":\"a\"},\"tags\":[{}]}").run();
            none(r, "SC-B2");
            notDecisive(only(r, "SC-B3"), Verdict.UNSUPPORTED);
        }

        @Test
        void rangeOnlyStatusNoDecisiveVerdict() {       // P1 fails: verdict fires, never decisive
            ScResult r = a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.id\"}").at("GET", "/ranged", 200)
                    .body("{\"status\":\"open\",\"owner\":{\"name\":\"a\"}}").run();
            assertEquals(Boolean.FALSE, r.p1());
            notDecisive(only(r, "SC-B2"), Verdict.DEVIATES);
        }

        @Test
        void truncatedBodyNoBodyRules() {               // P4 fails: absence cannot be observed
            ScResult r = a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.id\"}").body("{\"status\":\"op").truncated().run();
            assertFalse(r.p4());
            assertTrue(r.findings().isEmpty(), r.findings().toString());
        }

        @Test
        void allOfOnPathFiresNotDecisive() {
            ScResult r = a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.id\"}").at("GET", "/composite", 200).body("{\"kind\":\"a\"}").run();
            assertEquals(Boolean.FALSE, r.p2());
            notDecisive(only(r, "SC-B2"), Verdict.DEVIATES);
        }

        @Test
        void mapValueIsSilent() {
            assertTrue(a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.meta.k\"}").run().findings().isEmpty());
        }

        @Test
        void recursionIsSilent() {
            assertTrue(a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.child.id\"}").run().findings().isEmpty());
        }
    }

    // =================================================================================================
    @Nested
    class TypeRules {
        static String withField(String field, String value) {
            return "{\"id\":1,\"status\":\"open\",\"owner\":{\"name\":\"a\"},\"" + field + "\":" + value + "}";
        }

        @Test
        void b4ContraPositive() {
            decisive(only(a("{\"type\":\"body\",\"op\":\"isType\",\"path\":\"$.id\",\"value\":\"string\"}").run(), "SC-B4"), Verdict.CONTRA, "A2");
        }

        @Test
        void b4ContraNegativeResponseViolatesDocumented() {
            none(a("{\"type\":\"body\",\"op\":\"isType\",\"path\":\"$.id\",\"value\":\"string\"}")
                    .body("{\"id\":[1],\"status\":\"open\",\"owner\":{\"name\":\"a\"}}").run(), "SC-B4");
        }

        @Test
        void b4ContraIntegerVsNumberFiresNotDecisive() {
            notDecisive(only(a("{\"type\":\"body\",\"op\":\"isType\",\"path\":\"$.price\",\"value\":\"integer\"}")
                    .body(withField("price", "5.5")).run(), "SC-B4"), Verdict.CONTRA);
        }

        @Test
        void b4DeviatesPositive() {
            decisive(only(a("{\"type\":\"body\",\"op\":\"isType\",\"path\":\"$.count\",\"value\":\"integer\"}")
                    .body(withField("count", "\"x\"")).run(), "SC-B4"), Verdict.DEVIATES, "S1");
        }

        @Test
        void b4DeviatesNegativeMatchesDocumented() {     // mixed = string|integer; "x" is documented
            none(a("{\"type\":\"body\",\"op\":\"isType\",\"path\":\"$.mixed\",\"value\":\"integer\"}")
                    .body(withField("mixed", "\"x\"")).run(), "SC-B4");
        }

        @Test
        void b4DeviatesNullIsEvidenceOnly() {
            notDecisive(only(a("{\"type\":\"body\",\"op\":\"isType\",\"path\":\"$.count\",\"value\":\"integer\"}")
                    .body(withField("count", "null")).run(), "SC-B4"), Verdict.DEVIATES);
        }

        @Test
        void b4DeviatesIntegerFloatIsEvidenceOnly() {
            notDecisive(only(a("{\"type\":\"body\",\"op\":\"isType\",\"path\":\"$.count\",\"value\":\"integer\"}")
                    .body(withField("count", "5.0")).run(), "SC-B4"), Verdict.DEVIATES);
        }

        @Test
        void b4DeviatesNullableNotEntailed() {          // nick may be null, so a compliant value can fail isType string
            notDecisive(only(a("{\"type\":\"body\",\"op\":\"isType\",\"path\":\"$.nick\",\"value\":\"string\"}")
                    .body(withField("nick", "5")).run(), "SC-B4"), Verdict.DEVIATES);
        }

        @Test
        void b4NullIsATypeNameOnlyInATypeArray() {      // D78 #9: nick is 3.0 nullable string; "null" is not a type name
            notDecisive(only(a("{\"type\":\"body\",\"op\":\"isType\",\"path\":\"$.nick\",\"value\":\"null\"}")
                    .body(withField("nick", "\"x\"")).run(), "SC-B4"), Verdict.CONTRA);
            none(a("{\"type\":\"body\",\"op\":\"isType\",\"path\":\"$.maybe\",\"value\":\"null\"}")   // [string, null]
                    .body(withField("maybe", "\"x\"")).run(), "SC-B4");
        }

        @Test
        void oneOfFieldWalkedNotDecisive() {             // D78 #7: either = string|integer via oneOf
            ScResult r = a("{\"type\":\"body\",\"op\":\"isType\",\"path\":\"$.either\",\"value\":\"boolean\"}")
                    .body(withField("either", "\"x\"")).run();
            assertEquals(Boolean.FALSE, r.p2());
            notDecisive(only(r, "SC-B4"), Verdict.CONTRA);
        }
    }

    // =================================================================================================
    @Nested
    class EnumRules {
        static String status(String s) {
            return "{\"id\":1,\"status\":\"" + s + "\",\"owner\":{\"name\":\"a\"}}";
        }

        @Test
        void b5ContraPositive() {
            decisive(only(a("{\"type\":\"body\",\"op\":\"equals\",\"path\":\"$.status\",\"value\":\"pending\"}").run(), "SC-B5"), Verdict.CONTRA, "A3");
        }

        @Test
        void b5ContraNegativeExpectedInsideEnum() {
            none(a("{\"type\":\"body\",\"op\":\"equals\",\"path\":\"$.status\",\"value\":\"closed\"}").run(), "SC-B5");
        }

        @Test
        void b5ContraContainsDecisiveOnlyWhenNoEnumValuePasses() {   // D78 B3
            decisive(only(a("{\"type\":\"body\",\"op\":\"contains\",\"path\":\"$.status\",\"value\":\"zzz\"}").run(), "SC-B5"), Verdict.CONTRA, "A3");
            notDecisive(only(a("{\"type\":\"body\",\"op\":\"contains\",\"path\":\"$.status\",\"value\":\"pe\"}")
                    .body(status("closed")).run(), "SC-B5"), Verdict.CONTRA);
        }

        @Test
        void b5DeviatesPositive() {
            notDecisive(only(a("{\"type\":\"body\",\"op\":\"equals\",\"path\":\"$.status\",\"value\":\"open\"}")
                    .body(status("weird")).run(), "SC-B5"), Verdict.DEVIATES);
        }

        @Test
        void b5DeviatesNegativeActualInsideEnum() {
            ScResult r = a("{\"type\":\"body\",\"op\":\"equals\",\"path\":\"$.status\",\"value\":\"closed\"}").run();
            assertTrue(r.rule("SC-B5").stream().noneMatch(f -> f.verdict() == Verdict.DEVIATES));
        }

        @Test
        void b5UnresolvedReferenceIsSilent() {
            none(a("{\"type\":\"body\",\"op\":\"equals\",\"path\":\"$.status\",\"value\":\"${missing}\"}").run(), "SC-B5");
        }
    }

    // =================================================================================================
    @Nested
    class SchemaRule {
        @Test
        void b6StatusPositive() {
            ScResult r = a("{\"type\":\"responseSchema\",\"op\":\"conformsToSpec\"}").at("GET", "/orders/1", 409).run();
            notDecisive(only(r, "SC-B6"), Verdict.EVIDENCE);
            notDecisive(only(r, "SC-S2"), Verdict.EVIDENCE);
        }

        @Test
        void b6StatusNegativeDocumented() {
            assertTrue(a("{\"type\":\"responseSchema\",\"op\":\"conformsToSpec\"}").run().rule("SC-B6").stream()
                    .noneMatch(f -> f.verdict() == Verdict.EVIDENCE));
        }

        @Test
        void b6DeviatesPositive() {
            decisive(only(a("{\"type\":\"responseSchema\",\"op\":\"conformsToSpec\"}")
                    .body("{\"id\":\"x\",\"status\":\"open\",\"owner\":{\"name\":\"a\"}}").run(), "SC-B6"), Verdict.DEVIATES, "S1");
        }

        @Test
        void b6DeviatesMissingRequiredDecisive() {
            decisive(only(a("{\"type\":\"responseSchema\",\"op\":\"conformsToSpec\"}")
                    .body("{\"id\":1,\"status\":\"open\"}").run(), "SC-B6"), Verdict.DEVIATES, "S1");
        }

        @Test
        void b6DeviatesNegativeNullOnly() {
            notDecisive(only(a("{\"type\":\"responseSchema\",\"op\":\"conformsToSpec\"}")
                    .body("{\"id\":null,\"status\":\"open\",\"owner\":{\"name\":\"a\"}}").run(), "SC-B6"), Verdict.DEVIATES);
        }

        @Test
        void b6EnumOrIntegerFloatOnlyEvidence() {
            notDecisive(only(a("{\"type\":\"responseSchema\",\"op\":\"conformsToSpec\"}")
                    .body("{\"id\":1,\"status\":\"weird\",\"owner\":{\"name\":\"a\"}}").run(), "SC-B6"), Verdict.DEVIATES);
            notDecisive(only(a("{\"type\":\"responseSchema\",\"op\":\"conformsToSpec\"}")
                    .body("{\"id\":5.0,\"status\":\"open\",\"owner\":{\"name\":\"a\"}}").run(), "SC-B6"), Verdict.DEVIATES);
        }

        @Test
        void b6CompositionOnlyEvidence() {
            notDecisive(only(a("{\"type\":\"responseSchema\",\"op\":\"conformsToSpec\"}").at("GET", "/composite", 200)
                    .body("{\"kind\":\"a\"}").run(), "SC-B6"), Verdict.DEVIATES);
        }

        @Test
        void b6DefaultOnlyDocumentedNoFinding() {        // option A (14 Dec): explicit 2xx only
            ScResult r = a("{\"type\":\"responseSchema\",\"op\":\"conformsToSpec\"}").at("GET", "/donly", 200)
                    .body("{\"id\":\"x\",\"status\":\"open\",\"owner\":{\"name\":\"a\"}}").run();
            none(r, "SC-B6");
            none(r, "SC-S2");
        }

        @Test
        void b6RangeDocumentedNoFinding() {
            none(a("{\"type\":\"responseSchema\",\"op\":\"conformsToSpec\"}").at("GET", "/ranged", 200)
                    .body("{\"id\":\"x\",\"status\":\"open\",\"owner\":{\"name\":\"a\"}}").run(), "SC-B6");
        }
    }

    // =================================================================================================
    @Nested
    class Provenance {
        @Test
        void pvPositiveSources() {
            ScResult r = a("{\"type\":\"body\",\"op\":\"in\",\"path\":\"$.data.ref\",\"value\":[\"Q1\",\"${ref}\",\"FX-9\",\"EX-1\",\"E9\"]}")
                    .at("GET", "/orders/1?q=Q1", 200).earlierStep("{\"ref\":\"E9\"}", "{\"ref\":\"E9\"}").run();
            assertEquals(Set.of(Source.OWN_REQUEST), r.provenance().get(0).sources());
            assertEquals(Set.of(Source.EARLIER_RESPONSE_OR_EXTRACTION), r.provenance().get(1).sources());
            assertEquals(Set.of(Source.FIXTURE_CONFIG), r.provenance().get(2).sources());
            assertEquals(Set.of(Source.SPEC_ENUM_EXAMPLE_DEFAULT), r.provenance().get(3).sources());
            assertEquals(Set.of(Source.EARLIER_RESPONSE_OR_EXTRACTION), r.provenance().get(4).sources());
        }

        @Test
        void pvNegativeUngrounded() {
            ScResult r = a("{\"type\":\"body\",\"op\":\"equals\",\"path\":\"$.note\",\"value\":\"made-up\"}").run();
            assertEquals(1, r.provenance().size());
            assertTrue(r.provenance().get(0).ungrounded());
        }

        @Test
        void pvCoversStatusAndCompareRightNotIsType() {
            assertEquals("204", a("{\"type\":\"status\",\"op\":\"equals\",\"value\":204}").run().provenance().get(0).literal());
            ScResult c = a("{\"type\":\"compare\",\"op\":\"equals\",\"left\":\"${a}\",\"right\":\"${b}\"}").earlierStep(OK, "{\"b\":1}").run();
            assertEquals("right", c.provenance().get(0).operand());
            assertEquals(Set.of(Source.EARLIER_RESPONSE_OR_EXTRACTION), c.provenance().get(0).sources());
            assertTrue(a("{\"type\":\"body\",\"op\":\"isType\",\"path\":\"$.id\",\"value\":\"string\"}").run().provenance().isEmpty());
        }

        // ---- D81: the sources searched are recorded (rendering only; tags as above) ------------------------
        @Test
        void pvScopeStatusLiteralNoSpecSearch() {
            ScResult.Pv p = a("{\"type\":\"status\",\"op\":\"equals\",\"value\":204}").run().provenance().get(0);
            assertTrue(p.ungrounded());
            assertEquals(ScResult.Scope.TEXT, p.scope());
            assertEquals(Set.of(Source.OWN_REQUEST, Source.EARLIER_RESPONSE_OR_EXTRACTION, Source.FIXTURE_CONFIG), p.searched());
        }

        @Test
        void pvScopeCompareRightLiteralNoSpecSearch() {
            ScResult.Pv p = a("{\"type\":\"compare\",\"op\":\"equals\",\"left\":\"${a}\",\"right\":5}").run().provenance().get(0);
            assertEquals(ScResult.Scope.TEXT, p.scope());
            assertFalse(p.searched().contains(Source.SPEC_ENUM_EXAMPLE_DEFAULT));
        }

        @Test
        void pvScopeBodyLiteralSpecSearchedOnlyOnAMatchedOperation() {
            ScResult.Pv m = a("{\"type\":\"body\",\"op\":\"equals\",\"path\":\"$.note\",\"value\":\"made-up\"}").run().provenance().get(0);
            assertTrue(m.ungrounded());
            assertEquals(Set.of(Source.values()), m.searched());
            ScResult.Pv u = a("{\"type\":\"body\",\"op\":\"equals\",\"path\":\"$.status\",\"value\":\"open\"}").at("GET", "/nope/open", 200)
                    .run().provenance().get(0);
            assertFalse(u.searched().contains(Source.SPEC_ENUM_EXAMPLE_DEFAULT));
            ScResult.Pv s5 = a("{\"type\":\"body\",\"op\":\"equals\",\"path\":\"$.status\",\"value\":\"zzz\"}").at("GET", "/orders/1", 503)
                    .run().provenance().get(0);
            assertFalse(s5.searched().contains(Source.SPEC_ENUM_EXAMPLE_DEFAULT), "spec not consulted for 5xx");
        }

        @Test
        void pvScopeReferenceAndNull() {
            ScResult.Pv r = a("{\"type\":\"body\",\"op\":\"equals\",\"path\":\"$.note\",\"value\":\"${nope}\"}").run().provenance().get(0);
            assertTrue(r.ungrounded());
            assertEquals(ScResult.Scope.REFERENCE, r.scope());
            assertEquals(Set.of(Source.EARLIER_RESPONSE_OR_EXTRACTION, Source.FIXTURE_CONFIG), r.searched());
            ScResult.Pv n = a("{\"type\":\"body\",\"op\":\"equals\",\"path\":\"$.note\",\"value\":null}").run().provenance().get(0);
            assertTrue(n.ungrounded());
            assertEquals(ScResult.Scope.NULL_LITERAL, n.scope());
            assertTrue(n.searched().isEmpty());
        }

        @Test
        void pvFoundSourceMustHaveBeenSearched() {
            assertThrows(IllegalArgumentException.class, () -> new ScResult.Pv("value", "x", Set.of(Source.SPEC_ENUM_EXAMPLE_DEFAULT),
                    ScResult.Scope.TEXT, Set.of(Source.OWN_REQUEST)));
        }
    }

    // =================================================================================================
    @Nested
    class NoUniqueOperation {        // D78 #12
        @Test
        void unmatched404NoS2() {
            ScResult r = a("{\"type\":\"status\",\"op\":\"equals\",\"value\":200}").at("GET", "/nope/1", 404).run();
            assertEquals(RouteMatcher.Route.UNMATCHED, r.route());
            assertNull(r.operation());
            assertNull(r.p1());
            assertNull(r.p2());
            assertNull(r.p3());
            assertTrue(r.findings().isEmpty(), r.findings().toString());
        }

        @Test
        void matchedUndocumented404GivesS2() {
            notDecisive(only(a("{\"type\":\"status\",\"op\":\"equals\",\"value\":200}").at("GET", "/ranged", 404).run(), "SC-S2"), Verdict.EVIDENCE);
        }

        @Test
        void unmatched500GivesS3() {
            ScResult r = a("{\"type\":\"status\",\"op\":\"equals\",\"value\":200}").at("GET", "/nope/1", 500).run();
            assertEquals(List.of("SC-S3"), r.findings().stream().map(Finding::rule).toList());
        }

        @Test
        void unmatched4xxNoS3() {
            assertTrue(a("{\"type\":\"status\",\"op\":\"equals\",\"value\":200}").at("GET", "/nope/1", 422).run().findings().isEmpty());
        }

        @Test
        void tieOnlyS3CanFire() {
            ScResult r = a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.id\"}").at("GET", "/tie/1", 200).body("{}").run();
            assertEquals(RouteMatcher.Route.AMBIGUOUS, r.route());
            assertTrue(r.findings().isEmpty(), r.findings().toString());
            assertNull(r.p1());
            ScResult r5 = a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.id\"}").at("GET", "/tie/1", 503).body("{}").run();
            assertEquals(List.of("SC-S3"), r5.findings().stream().map(Finding::rule).toList());
        }

        @Test
        void pvUnmatchedKeepsOwnRequestNoSpecSource() {
            ScResult r = a("{\"type\":\"body\",\"op\":\"equals\",\"path\":\"$.status\",\"value\":\"open\"}").at("GET", "/nope/open", 200).run();
            assertEquals(Set.of(Source.OWN_REQUEST), r.provenance().get(0).sources());
            ScResult m = a("{\"type\":\"body\",\"op\":\"equals\",\"path\":\"$.status\",\"value\":\"open\"}").at("GET", "/orders/1", 200).run();
            assertEquals(Set.of(Source.SPEC_ENUM_EXAMPLE_DEFAULT), m.provenance().get(0).sources());
        }
    }

    // =================================================================================================
    @Nested
    class Routes {
        @Test
        void literalBeatsTemplate() {
            assertEquals("GET /orders/search", RouteMatcher.match(SPEC, "GET", "http://api.local/orders/search").operation().key());
            assertEquals("GET /orders/{id}", RouteMatcher.match(SPEC, "GET", "http://api.local/orders/7").operation().key());
        }

        @Test
        void baseQueryAndTrailingSlash() {
            RouteMatcher.Match m = RouteMatcher.match(SPEC, "get", "http://api.local/orders/7/?q=x#f");
            assertEquals(RouteMatcher.Route.MATCHED, m.route());
            assertEquals(Map.of("id", "7"), m.pathParams());
            assertEquals("x", m.query().get("q"));
        }

        @Test
        void unmatchedAndWrongMethod() {
            assertEquals(RouteMatcher.Route.UNMATCHED, RouteMatcher.match(SPEC, "GET", "http://api.local/nope").route());
            assertEquals(RouteMatcher.Route.UNMATCHED, RouteMatcher.match(SPEC, "DELETE", "http://api.local/orders/7").route());
            assertEquals(RouteMatcher.Route.UNMATCHED, RouteMatcher.match(SPEC, "GET", "http://api.local/orders//").route());
        }
    }

    // =================================================================================================
    @Nested
    class Inputs {
        @Test
        void unknownTopLevelKeyRejected() {
            ObjectNode root = JSON.createObjectNode();
            root.set("item", j("{}"));
            root.set("authored", j("{\"steps\":[]}"));
            root.put("arm", "A");
            assertThrows(IllegalArgumentException.class, () -> ScInput.parse(root));
        }

        @Test
        void unknownItemOrAuthoredKeyRejected() {
            assertThrows(IllegalArgumentException.class, () -> ScInput.parse(j("{\"item\":{\"callId\":\"x\"},\"authored\":{\"steps\":[]}}")));
            assertThrows(IllegalArgumentException.class, () -> ScInput.parse(j(
                    "{\"item\":{},\"authored\":{\"steps\":[{\"step\":1,\"assertions\":[{\"index\":0,\"strategies\":[\"B1\"]}]}]}}")));
            assertThrows(IllegalArgumentException.class, () -> ScInput.parse(j("{\"item\":{},\"authored\":{\"steps\":[],\"prompt\":\"p\"}}")));
        }

        @Test
        void whitelistedInputAccepted() {
            assertNotNull(a("{\"type\":\"status\",\"op\":\"equals\",\"value\":200}").input());
        }

        @Test
        void anchorTypeOpMustMatchAuthored() {
            ScInput in = a("{\"type\":\"status\",\"op\":\"equals\",\"value\":200}").input();
            ((ObjectNode) in.item().path("marked")).put("op", "in");
            assertThrows(IllegalArgumentException.class, () -> new ScEngine(SPEC, null).evaluate(in));
        }
    }

    // ---- the real normaliser produces slices the engine reads ($ref inlined) ----------------------------------
    @Test
    void throughSpecNormaliser(@TempDir Path dir) throws Exception {
        Path f = dir.resolve("s.yaml");
        Files.writeString(f, """
                openapi: 3.0.3
                info: {title: t, version: '1'}
                paths:
                  /things/{id}:
                    get:
                      parameters: [{name: id, in: path, required: true, schema: {type: integer}}]
                      responses:
                        '200':
                          description: ok
                          content: {application/json: {schema: {$ref: '#/components/schemas/Thing'}}}
                components:
                  schemas:
                    Thing: {type: object, required: [id], properties: {id: {type: integer}, name: {type: string}}}
                """);
        NormalisedSpec spec = SpecNormaliser.normalise(f);
        Case c = a("{\"type\":\"body\",\"op\":\"exists\",\"path\":\"$.id\"}").at("GET", "/things/3", 200).body("{\"name\":\"n\"}");
        ScResult r = new ScEngine(spec, ScEngine.Config.NONE).evaluate(c.input());
        decisive(only(r, "SC-B2"), Verdict.DEVIATES, "S1");
    }
}
