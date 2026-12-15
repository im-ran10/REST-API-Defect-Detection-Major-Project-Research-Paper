package restdd.cli;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import restdd.diagnose.DiagnosisPrompt;
import restdd.diagnose.Diagnoser;
import restdd.diagnose.OllamaSampler;
import restdd.diagnose.Routing;
import restdd.diagnose.Sampler;
import restdd.diagnose.ScEngine;
import restdd.diagnose.ScInput;
import restdd.llm.GenerationOptions;
import restdd.llm.ModelDefaults;
import restdd.llm.OllamaClient;
import restdd.spec.SpecNormaliser;

import java.io.BufferedWriter;
import java.io.IOException;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;

/**
 * Follow-up Day 4 (D79, D80): diagnosis methods on the method-input file. Own entry point, so that no existing class
 * (including {@link Main}) changes: {@code java -cp target/restdd.jar restdd.cli.Diagnose ...}
 * <pre>
 *   restdd.cli.Diagnose --inputs diag_inputs.jsonl --spec SPEC --target TARGET.json --out DIR
 *            [--guide followup/guide/ANNOTATION_GUIDE_v2.md] [--ids FILE] [--sc-only] [--adjust none|A1|A2]
 *            --pv-rendering scoped|v0  (required unless --sc-only; D81: v0 = original gloss, hybrid-v0)
 *            [--model NAME] [--ollama URL] [--num-ctx 16384] [--num-predict 512]
 * </pre>
 * Reads only the {@code input} object of each line (through {@link ScInput#parse}), the specification, the fixture
 * names/values and the auth header NAME from the target file (never a secret or an environment variable) and the
 * frozen guide v2. Writes {@code predictions.jsonl} (or {@code sc-only.jsonl}) and {@code manifest.json} (or
 * {@code manifest-sc-only.json}) in DIR; LLM cache and call log in DIR. Infrastructure failures stop the run; a rerun
 * reuses the cache.
 */
public final class Diagnose {

    private static final ObjectMapper JSON = new ObjectMapper();

    private Diagnose() {}

    public static void main(String[] args) throws Exception {
        Map<String, String> a = new java.util.HashMap<>();
        for (int i = 0; i < args.length; i++) {
            if (args[i].startsWith("--")) {
                a.put(args[i].substring(2), i + 1 < args.length && !args[i + 1].startsWith("--") ? args[++i] : "true");
            }
        }
        run(a);
    }

    public static void run(Map<String, String> a) throws Exception {
        Path inputs = Path.of(Main.need(a, "inputs"));
        Path specFile = Path.of(Main.need(a, "spec"));
        Path out = Path.of(Main.need(a, "out"));
        Files.createDirectories(out);
        boolean scOnly = a.containsKey("sc-only");
        Routing.Adjust adjust = Routing.Adjust.valueOf(a.getOrDefault("adjust", "none").toUpperCase());
        if (scOnly && adjust != Routing.Adjust.NONE) {
            throw new IllegalArgumentException("--adjust has no meaning with --sc-only");
        }
        if (scOnly && a.containsKey("pv-rendering")) {
            throw new IllegalArgumentException("--pv-rendering has no meaning with --sc-only");
        }

        SpecNormaliser.NormalisedSpec spec = SpecNormaliser.normalise(specFile);
        ScEngine engine = new ScEngine(spec, targetConfig(Path.of(Main.need(a, "target"))));
        Set<String> ids = a.containsKey("ids") ? new LinkedHashSet<>(Files.readAllLines(Path.of(a.get("ids"))).stream()
                .map(String::strip).filter(s -> !s.isEmpty()).toList()) : null;

        ObjectNode manifest = JSON.createObjectNode();
        manifest.put("command", scOnly ? "diagnose --sc-only" : "diagnose");
        manifest.put("startedAt", Instant.now().toString());
        manifest.put("gitCommit", Generate.sh("git", "rev-parse", "HEAD"));
        manifest.put("gitDirty", !Generate.sh("git", "status", "--porcelain").isBlank());
        manifest.put("javaVersion", System.getProperty("java.version"));
        manifest.put("inputsFile", inputs.getFileName().toString());
        manifest.put("inputsSha256", sha256(Files.readAllBytes(inputs)));
        manifest.put("specFile", specFile.getFileName().toString());
        manifest.put("specSha256", spec.sourceSha256());
        manifest.put("adjust", adjust.name());

        Diagnoser diagnoser;
        if (scOnly) {
            diagnoser = new Diagnoser(spec, engine, null, null, Routing.Adjust.NONE);
        } else {
            if (!a.containsKey("pv-rendering")) {
                throw new IllegalArgumentException("--pv-rendering scoped|v0 is required (D81)");
            }
            DiagnosisPrompt.PvRendering rendering = DiagnosisPrompt.PvRendering.valueOf(a.get("pv-rendering").toUpperCase());
            DiagnosisPrompt prompt = new DiagnosisPrompt(Files.readAllBytes(Path.of(a.getOrDefault("guide",
                    "../followup/guide/ANNOTATION_GUIDE_v2.md"))), rendering);
            manifest.put("pvRendering", rendering.name());
            String model = a.getOrDefault("model", "qwen3:4b-instruct-2507-q4_K_M");
            ModelDefaults d = ModelDefaults.forModel(model);                         // D48, D52
            GenerationOptions o = new GenerationOptions(model, Integer.parseInt(a.getOrDefault("num-ctx", "16384")),
                    Integer.parseInt(a.getOrDefault("num-predict", "512")), d.temperature(), d.topP(), d.topK(),
                    d.repeatPenalty(), null, "30m", d.presencePenalty());
            OllamaClient client = new OllamaClient(URI.create(a.getOrDefault("ollama", "http://127.0.0.1:11434")),
                    out.resolve("cache"), out.resolve("ollama-calls.jsonl"), Duration.ofMinutes(15));
            String digest = client.modelDigest(model);
            client.preflight(o);
            Sampler sampler = new OllamaSampler(client, o, digest);
            diagnoser = new Diagnoser(spec, engine, prompt, sampler, adjust);
            manifest.put("model", model).put("modelDigest", digest).put("ollamaVersion", client.version());
            manifest.set("options", JSON.valueToTree(o));
            manifest.put("seeds", diagnoser.seeds().toString());
            manifest.put("guideSha256", prompt.guideSha256());
            manifest.put("systemPromptSha256", sha256(prompt.system().getBytes(StandardCharsets.UTF_8)));
            manifest.put("schemaSha256", sha256(JSON.writeValueAsBytes(DiagnosisPrompt.schema())));
            manifest.put("ollamaServerEnvironment", Generate.sh("systemctl", "--no-pager", "show", "ollama", "-p", "Environment"));
            manifest.put("gpu", Generate.sh("nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"));
        }

        Path pred = out.resolve(scOnly ? "sc-only.jsonl" : "predictions.jsonl");
        Map<String, Integer> counts = new TreeMap<>();
        Set<String> seen = new LinkedHashSet<>();
        List<String> idOrder = new ArrayList<>();
        try (BufferedWriter w = Files.newBufferedWriter(pred, StandardCharsets.UTF_8)) {
            for (String line : Files.readAllLines(inputs, StandardCharsets.UTF_8)) {
                if (line.isBlank()) {
                    continue;
                }
                JsonNode row = JSON.readTree(line);
                for (Iterator<String> it = row.fieldNames(); it.hasNext(); ) {
                    String k = it.next();
                    if (!k.equals("id") && !k.equals("input")) {
                        throw new IllegalArgumentException("input line has an unknown key: " + k);
                    }
                }
                String id = row.path("id").asText();
                if (!seen.add(id)) {
                    throw new IllegalArgumentException("duplicate id " + id);
                }
                if (ids != null && !ids.contains(id)) {
                    continue;
                }
                ObjectNode r = diagnoser.run(id, ScInput.parse(row.path("input")));
                count(counts, r);
                idOrder.add(id);
                w.write(JSON.writeValueAsString(r));
                w.write('\n');
                w.flush();
                System.out.printf("%s done (%d)%n", id, idOrder.size());
            }
        }
        if (ids != null && !seen.containsAll(ids)) {
            throw new IllegalArgumentException("ids not in the input file: " + ids.stream().filter(i -> !seen.contains(i)).toList());
        }
        manifest.put("items", idOrder.size());
        manifest.set("counts", JSON.valueToTree(counts));
        manifest.put("predictionsSha256", sha256(Files.readAllBytes(pred)));
        manifest.put("finishedAt", Instant.now().toString());
        Files.writeString(out.resolve(scOnly ? "manifest-sc-only.json" : "manifest.json"),
                JSON.writerWithDefaultPrettyPrinter().writeValueAsString(manifest) + "\n");
        System.out.println(JSON.writerWithDefaultPrettyPrinter().writeValueAsString(counts));
        System.out.println("predictions SHA-256 " + manifest.get("predictionsSha256").asText());
    }

    /** ScEngine.Config from the target file: fixture names/values and the auth header NAME only; no secret is read. */
    static ScEngine.Config targetConfig(Path file) throws IOException {
        JsonNode t = JSON.readTree(file.toFile());
        Map<String, String> fixtures = new LinkedHashMap<>();
        for (Iterator<Map.Entry<String, JsonNode>> it = t.path("fixtures").fields(); it.hasNext(); ) {
            Map.Entry<String, JsonNode> e = it.next();
            fixtures.put(e.getKey(), e.getValue().asText());
        }
        JsonNode auth = t.path("auth");
        String header = "header".equals(auth.path("kind").asText()) ? auth.path("name").asText(null) : null;
        return new ScEngine.Config(Map.copyOf(fixtures), header);
    }

    /** D80 (7) counts, aggregated over items (no ids). */
    static void count(Map<String, Integer> c, JsonNode r) {
        inc(c, "items");
        inc(c, "status:" + r.path("status").asText());
        inc(c, "rulesOnly:" + r.path("rulesOnly").asText());
        if (!r.path("decisiveRule").isNull()) {
            inc(c, "decisive:" + r.path("decisiveRule").asText());
        }
        if (r.path("decisiveLabels").asInt() > 1) {
            inc(c, "decisiveLabelsDisagree");
        }
        for (JsonNode f : r.path("sc").path("findings")) {
            inc(c, "finding:" + f.path("rule").asText() + ":" + f.path("verdict").asText());
        }
        if (r.path("sc").path("provenanceUngrounded").asInt() > 0) {
            inc(c, "itemsWithUngroundedLiteral");
        }
        if (!r.has("samples")) {
            return;
        }
        for (String kind : List.of("plain", "verdict")) {
            JsonNode s = r.path("samples").path(kind);
            if (s.isArray()) {
                for (JsonNode x : s) {
                    inc(c, "samples:" + kind);
                    if (x.path("label").isNull()) {
                        inc(c, "invalid:" + kind + ":" + x.path("invalid").asText());
                    }
                }
            }
        }
        if ("same-as-plain".equals(r.path("samples").path("verdict").asText())) {
            inc(c, "verdictSameAsPlain");
        }
        if ("c".equals(r.path("llmOnly").path("rule").asText())) {
            inc(c, "fallbackC:llmOnly");
        }
        if ("c".equals(r.path("hybrid").path("rule").asText())) {
            inc(c, "fallbackC:hybrid");
        }
        if (r.path("llmOnly").path("threeWaySplit").asBoolean()) {
            inc(c, "threeWaySplit:plain");
        }
        if (r.path("hybrid").path("threeWaySplit").asBoolean()) {
            inc(c, "threeWaySplit:verdict");
        }
        inc(c, "hybrid:" + r.path("hybrid").path("branch").asText() + ":" + (r.path("hybrid").path("answered").asBoolean() ? "answered" : "abstained"));
        inc(c, "hybridNoChecks:" + (r.path("hybridNoChecks").path("answered").asBoolean() ? "answered" : "abstained"));
        for (JsonNode cap : r.path("prompt").path("capsApplied")) {
            inc(c, "cap:" + cap.asText());
        }
        if (!r.path("prompt").path("failingOperationMatched").asBoolean()) {
            inc(c, "promptFailingOperationUnmatched");
        }
        c.merge("cost:calls", r.path("cost").path("calls").asInt(), Integer::sum);
        c.merge("cost:cacheHits", r.path("cost").path("cacheHits").asInt(), Integer::sum);
    }

    private static void inc(Map<String, Integer> c, String k) {
        c.merge(k, 1, Integer::sum);
    }

    static String sha256(byte[] b) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(b));
    }
}
