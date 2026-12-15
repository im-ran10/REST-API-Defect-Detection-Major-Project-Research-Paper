package restdd.diagnose;

import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.JsonNodeFactory;
import com.fasterxml.jackson.databind.node.ObjectNode;
import restdd.spec.SpecNormaliser.NormalisedSpec;

import java.util.ArrayList;
import java.util.List;

/**
 * Runs the SC engine, the status-code heuristic, the LLM samples and the D80 routing for one method input, and returns
 * the item's prediction record. With no prompt/sampler (SC-only mode) only the SC summary, status heuristic and rules
 * only are produced.
 */
public final class Diagnoser {

    private static final JsonNodeFactory F = JsonNodeFactory.instance;

    private final NormalisedSpec spec;
    private final ScEngine engine;
    private final DiagnosisPrompt prompt;
    private final Sampler sampler;
    private final Routing.Adjust adjust;

    public Diagnoser(NormalisedSpec spec, ScEngine engine, DiagnosisPrompt prompt, Sampler sampler, Routing.Adjust adjust) {
        if ((prompt == null) != (sampler == null)) {
            throw new IllegalArgumentException("prompt and sampler go together");
        }
        this.spec = spec;
        this.engine = engine;
        this.prompt = prompt;
        this.sampler = sampler;
        this.adjust = adjust == null ? Routing.Adjust.NONE : adjust;
    }

    public List<Long> seeds() {
        return adjust == Routing.Adjust.A2 ? List.of(1L, 2L, 3L, 4L, 5L) : List.of(1L, 2L, 3L);
    }

    public ObjectNode run(String id, ScInput in) {
        ScResult sc = engine.evaluate(in);
        String status = StatusHeuristic.label(in.item());
        ObjectNode out = F.objectNode();
        out.put("id", id);
        out.set("sc", scSummary(sc));
        out.put("status", status);
        if (sampler == null) {
            Routing.Decision d = Routing.decide(sc, status, null, null, adjust);
            out.put("rulesOnly", d.rulesOnly());
            putDecisive(out, d);
            return out;
        }
        ObjectNode cost = F.objectNode();
        DiagnosisPrompt.Built plainPrompt = prompt.user(in, spec, null);
        List<Sample> plain = draw(plainPrompt, id + "|plain", cost);
        List<Sample> verdict = null;
        DiagnosisPrompt.Built verdictPrompt = null;
        if (Routing.decisive(sc) == null) {
            verdictPrompt = prompt.user(in, spec, sc);
            verdict = verdictPrompt.verdictBlock() ? draw(verdictPrompt, id + "|verdict", cost) : plain;
        }
        Routing.Decision d = Routing.decide(sc, status, plain, verdict, adjust);
        out.put("rulesOnly", d.rulesOnly());
        putDecisive(out, d);
        ObjectNode s = out.putObject("samples");
        s.set("plain", samples(plain));
        if (verdict == null) {
            s.putNull("verdict");
        } else if (verdict == plain) {
            s.put("verdict", "same-as-plain");
        } else {
            s.set("verdict", samples(verdict));
        }
        ObjectNode llm = out.putObject("llmOnly");
        llm.put("label", d.llmOnly().label()).put("rule", d.llmOnly().rule()).put("threeWaySplit", d.llmOnly().threeWaySplit());
        out.putObject("hybridNoChecks").put("label", d.hybridNoChecks().label()).put("answered", d.hybridNoChecks().answered());
        ObjectNode h = out.putObject("hybrid");
        h.put("label", d.hybrid().label()).put("answered", d.hybrid().answered()).put("branch", d.hybridBranch());
        if (d.hybridForced() != null) {
            h.put("rule", d.hybridForced().rule()).put("threeWaySplit", d.hybridForced().threeWaySplit());
        }
        ObjectNode p = out.putObject("prompt");
        ArrayNode caps = p.putArray("capsApplied");
        plainPrompt.capsApplied().forEach(caps::add);
        p.put("specOperations", plainPrompt.specOperations()).put("specOperationsOmitted", plainPrompt.specOperationsOmitted())
                .put("failingOperationMatched", plainPrompt.failingOperationMatched())
                .put("verdictBlock", verdictPrompt != null && verdictPrompt.verdictBlock());
        out.set("cost", cost);
        return out;
    }

    private List<Sample> draw(DiagnosisPrompt.Built b, String tag, ObjectNode cost) {
        List<Sample> out = new ArrayList<>();
        for (long seed : seeds()) {
            Sample x = sampler.sample(b.system(), b.user(), seed, tag + "|" + seed);
            out.add(x);
            cost.put("calls", cost.path("calls").asInt() + 1);
            cost.put("cacheHits", cost.path("cacheHits").asInt() + (x.fromCache() ? 1 : 0));
            cost.put("promptTokens", cost.path("promptTokens").asLong() + x.promptTokens());
            cost.put("evalTokens", cost.path("evalTokens").asLong() + x.evalTokens());
            cost.put("seconds", cost.path("seconds").asDouble() + x.seconds());
        }
        return out;
    }

    private static void putDecisive(ObjectNode out, Routing.Decision d) {
        if (d.decisiveRule() == null) {
            out.putNull("decisiveRule");
        } else {
            out.put("decisiveRule", d.decisiveRule());
        }
        out.put("decisiveLabels", d.decisiveLabels());
    }

    private static ArrayNode samples(List<Sample> list) {
        ArrayNode a = F.arrayNode();
        for (Sample x : list) {
            ObjectNode o = a.addObject();
            o.put("seed", x.seed());
            if (x.valid()) {
                o.put("label", x.label());
            } else {
                o.putNull("label");
                o.put("invalid", x.invalid());
            }
            if (x.reason() != null) {
                o.put("reason", x.reason());
            }
            o.put("promptTokens", x.promptTokens()).put("evalTokens", x.evalTokens()).put("seconds", x.seconds())
                    .put("fromCache", x.fromCache());
        }
        return a;
    }

    static ObjectNode scSummary(ScResult sc) {
        ObjectNode o = F.objectNode();
        if (sc.operation() == null) {
            o.putNull("operation");
        } else {
            o.put("operation", sc.operation());
        }
        o.put("route", sc.route() == null ? null : sc.route().name());
        putBool(o, "p1", sc.p1());
        putBool(o, "p2", sc.p2());
        putBool(o, "p3", sc.p3());
        o.put("p4", sc.p4());
        ArrayNode fs = o.putArray("findings");
        for (ScResult.Finding f : sc.findings()) {
            ObjectNode x = fs.addObject().put("rule", f.rule()).put("verdict", f.verdict().name()).put("decisive", f.decisive());
            if (f.label() != null) {
                x.put("label", f.label());
            }
        }
        o.put("provenanceLiterals", sc.provenance().size());
        o.put("provenanceUngrounded", (int) sc.provenance().stream().filter(ScResult.Pv::ungrounded).count());
        return o;
    }

    private static void putBool(ObjectNode o, String k, Boolean v) {
        if (v == null) {
            o.putNull(k);
        } else {
            o.put(k, v);
        }
    }
}
