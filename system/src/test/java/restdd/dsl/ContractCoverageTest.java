package restdd.dsl;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import restdd.spec.SpecNormaliser;
import restdd.spec.SpecNormaliser.NormalisedSpec;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Follow-up protocol 4.6, part 1: the validator and normaliser behaviours that protocol 4.2 / 4.3 mark as implemented or
 * not implemented (SILENT). Each test pins one claim, so a change of behaviour fails here before any held-out run.
 * The SC-rule fixtures (4.5, "each SC rule with one positive and one negative synthetic fixture") are part 2.
 */
class ContractCoverageTest {

    private static final ObjectMapper JSON = new ObjectMapper();

    private static JsonNode j(String s) {
        try {
            return JSON.readTree(s);
        } catch (Exception e) {
            throw new IllegalArgumentException(s, e);
        }
    }

    private static List<String> issues(String value, String schema) {
        List<String> out = new ArrayList<>();
        StaticValidator.checkValue(j(value), j(schema), "body", out, 0);
        return out;
    }

    // ---- nullable --------------------------------------------------------------------------------------
    @Test
    void nullableTrueAcceptsNull() {
        assertEquals(List.of(), issues("{\"a\":null}", "{\"type\":\"object\",\"properties\":{\"a\":{\"type\":\"string\",\"nullable\":true}}}"));
    }

    @Test
    void nullableAbsentFlagsNull() {
        assertEquals(List.of("body.a should be string"),
                issues("{\"a\":null}", "{\"type\":\"object\",\"properties\":{\"a\":{\"type\":\"string\"}}}"));
    }

    @Test
    void xNullableThroughSwagger2Conversion(@TempDir Path dir) throws Exception {
        Path f = dir.resolve("s.json");
        Files.writeString(f, """
                {"swagger":"2.0","info":{"title":"t","version":"1"},"basePath":"/",
                 "paths":{"/c":{"get":{"produces":["application/json"],"responses":{"200":{"description":"ok",
                   "schema":{"$ref":"#/definitions/C"}}}}}},
                 "definitions":{"C":{"type":"object","properties":{"name":{"type":"string","x-nullable":true}}}}}""");
        NormalisedSpec spec = SpecNormaliser.normalise(f);
        JsonNode name = spec.find("GET", "/c").slice().path("responses").path("200").path("content")
                .path("application/json").path("schema").path("properties").path("name");
        assertTrue(name.isObject(), "property kept: " + name);
        assertFalse(name.has("x-nullable"), "vendor key dropped by the normaliser");
        // Protocol 4.2 states "x-nullable lost". Observed (13 Dec 2026): swagger-parser's Swagger 2.0 converter maps
        // x-nullable: true to nullable: true before the normaliser drops x-* keys, so null IS accepted. Pinned here:
        List<String> out = new ArrayList<>();
        StaticValidator.checkValue(j("{\"name\":null}"), spec.find("GET", "/c").slice().path("responses").path("200")
                .path("content").path("application/json").path("schema"), "body", out, 0);
        assertEquals(name.path("nullable").asBoolean(false) ? List.of() : List.of("body.name should be string"), out);
        assertEquals(X_NULLABLE_SURVIVES, name.path("nullable").asBoolean(false),
                "x-nullable conversion differs from the recorded behaviour; update protocol evidence before any held-out run");
    }

    /** Observed behaviour of the pinned swagger-parser for x-nullable (13 Dec 2026; contradicts protocol 4.2, see DEVIATIONS). */
    static final boolean X_NULLABLE_SURVIVES = true;

    // ---- additionalProperties: SILENT in every form ----------------------------------------------------
    @Test
    void additionalPropertiesIsSilent() {
        String v = "{\"a\":1,\"extra\":\"x\",\"m\":{\"k\":\"not-int\"}}";
        for (String ap : List.of("", ",\"additionalProperties\":true", ",\"additionalProperties\":false",
                ",\"additionalProperties\":{\"type\":\"integer\"}")) {
            assertEquals(List.of(), issues(v, "{\"type\":\"object\",\"properties\":{\"a\":{\"type\":\"integer\"}}" + ap + "}"), ap);
        }
        assertEquals(List.of(), issues("{\"k\":\"x\"}", "{\"type\":\"object\",\"additionalProperties\":{\"type\":\"integer\"}}"));
    }

    // ---- composition -----------------------------------------------------------------------------------
    @Test
    void oneOfAnyOfNeedAtLeastOneBranchExclusivityNotEnforced() {
        for (String alt : List.of("oneOf", "anyOf")) {
            String s = "{\"" + alt + "\":[{\"type\":\"integer\"},{\"type\":\"number\"}]}";
            assertEquals(List.of(), issues("1", s), alt + " two branches match");
            assertEquals(List.of(), issues("1.5", s), alt + " one branch matches");
            assertEquals(List.of("body matches none of the " + alt + " alternatives"), issues("\"x\"", s), alt + " none");
        }
    }

    @Test
    void allOfSplitRequired() {
        String s = "{\"allOf\":[{\"type\":\"object\",\"required\":[\"a\"]},{\"type\":\"object\",\"required\":[\"b\"]}]}";
        assertEquals(List.of(), issues("{\"a\":1,\"b\":2}", s));
        assertEquals(List.of("body.b is required"), issues("{\"a\":1}", s));
    }

    // ---- required ---------------------------------------------------------------------------------------
    @Test
    void requiredPresentAbsentNullPresent() {
        String s = "{\"type\":\"object\",\"required\":[\"a\"],\"properties\":{\"a\":{\"type\":\"string\"}}}";
        assertEquals(List.of(), issues("{\"a\":\"x\"}", s));
        assertEquals(List.of("body.a is required"), issues("{}", s));
        assertEquals(List.of("body.a should be string"), issues("{\"a\":null}", s), "null-present is a type issue, not missing");
    }

    // ---- formats, numbers, enum ------------------------------------------------------------------------
    @Test
    void invalidFormatsGiveNoIssue() {
        for (String fmt : List.of("date-time", "email", "uuid")) {
            assertEquals(List.of(), issues("\"not-a-" + fmt + "\"", "{\"type\":\"string\",\"format\":\"" + fmt + "\"}"), fmt);
        }
    }

    @Test
    void floatFiveIsNotInteger() {
        assertEquals(List.of("body should be integer"), issues("5.0", "{\"type\":\"integer\"}"));
        assertEquals(List.of(), issues("5", "{\"type\":\"integer\"}"));
    }

    @Test
    void enumIsLenientOnTextForm() {
        assertEquals(List.of(), issues("1", "{\"enum\":[\"1\",\"2\"]}"));
        assertEquals(List.of(), issues("\"1\"", "{\"enum\":[1,2]}"));
        assertEquals(List.of("body is not one of the enum values"), issues("3", "{\"enum\":[\"1\",\"2\"]}"));
    }

    // ---- paths and depth ---------------------------------------------------------------------------------
    @Test
    void nestedObjectArrayObjectMismatchPath() {
        String s = "{\"type\":\"object\",\"properties\":{\"a\":{\"type\":\"array\",\"items\":{\"type\":\"object\","
                + "\"properties\":{\"b\":{\"type\":\"integer\"}}}}}}";
        assertEquals(List.of("body.a[1].b should be integer"), issues("{\"a\":[{\"b\":1},{\"b\":\"x\"}]}", s));
    }

    @Test
    void depthThirteenSkippedTwelveChecked() {
        // A mismatch reached at checkValue depth d: nest d objects, each level adds one.
        assertEquals(1, issues(nest(12, "\"x\""), nestSchema(12)).size(), "depth 12 is checked");
        assertEquals(0, issues(nest(13, "\"x\""), nestSchema(13)).size(), "depth 13 is skipped");
    }

    private static String nest(int d, String leaf) {
        return d == 0 ? leaf : "{\"p\":" + nest(d - 1, leaf) + "}";
    }

    private static String nestSchema(int d) {
        return d == 0 ? "{\"type\":\"integer\"}" : "{\"type\":\"object\",\"properties\":{\"p\":" + nestSchema(d - 1) + "}}";
    }

    // ---- normaliser: recursion and error-code schemas ----------------------------------------------------
    @Test
    void recursiveRefIsCutAndSkipped(@TempDir Path dir) throws Exception {
        Path f = dir.resolve("r.yaml");
        Files.writeString(f, """
                openapi: 3.0.3
                info: {title: t, version: '1'}
                paths:
                  /n:
                    get:
                      responses:
                        '200':
                          description: ok
                          content:
                            application/json:
                              schema: {$ref: '#/components/schemas/Node'}
                components:
                  schemas:
                    Node:
                      type: object
                      properties:
                        v: {type: integer}
                        next: {$ref: '#/components/schemas/Node'}
                """);
        NormalisedSpec spec = SpecNormaliser.normalise(f);
        JsonNode schema = spec.find("GET", "/n").slice().path("responses").path("200").path("content")
                .path("application/json").path("schema");
        assertEquals("Node", schema.path("properties").path("next").path("$recursive").asText());
        List<String> out = new ArrayList<>();
        StaticValidator.checkValue(j("{\"v\":1,\"next\":{\"v\":\"x\"}}"), schema, "body", out, 0);
        assertEquals(List.of(), out, "below the cut nothing is checked");
        out.clear();
        StaticValidator.checkValue(j("{\"v\":\"x\"}"), schema, "body", out, 0);
        assertEquals(List.of("body.v should be integer"), out, "above the cut is checked");
    }

    @Test
    void errorCodeSchemaAbsentFromSlice(@TempDir Path dir) throws Exception {
        Path f = dir.resolve("e.yaml");
        Files.writeString(f, """
                openapi: 3.0.3
                info: {title: t, version: '1'}
                paths:
                  /x:
                    get:
                      responses:
                        '200':
                          description: ok
                          content: {application/json: {schema: {type: object}}}
                        '404':
                          description: not found
                          content: {application/json: {schema: {type: object, properties: {message: {type: string}}}}}
                """);
        JsonNode r = SpecNormaliser.normalise(f).find("GET", "/x").slice().path("responses");
        assertTrue(r.path("200").has("content"));
        assertFalse(r.path("404").has("content"), "error-code schema dropped");
        assertEquals("not found", r.path("404").path("description").asText(), "error-code description kept");
    }
}
