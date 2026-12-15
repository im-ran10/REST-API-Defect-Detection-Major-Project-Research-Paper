package restdd.diagnose;

import java.util.Comparator;
import java.util.List;

/**
 * D80 (4) and (6): rules only, LLM only, hybrid without checks and hybrid, from the SC result, the status-code
 * heuristic and the samples. Forced labels always come from seeds 1-3; the adjustment changes only answer/abstain in
 * the no-decisive branch and for hybrid without checks, never the decisive branch or any forced label.
 */
public final class Routing {

    /** Operating-point rule: NONE = 3/3 (protocol default); A1 = two of three share a label; A2 = 5/5 (seeds 1-5). */
    public enum Adjust { NONE, A1, A2 }

    /** Order in which decisive findings are taken (D80 (4)). */
    static final List<String> DECISIVE_ORDER = List.of("SC-S1", "SC-B2", "SC-B4", "SC-B5", "SC-B6");

    public record Outcome(String label, boolean answered) {}

    /**
     * @param decisiveRule  rule of the decisive finding used, or null (no decisive finding)
     * @param decisiveLabels number of different labels among decisive findings (more than 1 = disagreement, counted)
     */
    public record Decision(String status, String rulesOnly, ForcedLabel.Result llmOnly, Outcome hybridNoChecks,
                           Outcome hybrid, String hybridBranch, ForcedLabel.Result hybridForced, String decisiveRule,
                           int decisiveLabels) {}

    private Routing() {}

    /** The first decisive finding in DECISIVE_ORDER (then any other rule, by name), or null. */
    public static ScResult.Finding decisive(ScResult sc) {
        return sc.findings().stream().filter(f -> f.decisive() && f.label() != null)
                .min(Comparator.comparingInt((ScResult.Finding f) -> {
                    int i = DECISIVE_ORDER.indexOf(f.rule());
                    return i < 0 ? Integer.MAX_VALUE : i;
                }).thenComparing(ScResult.Finding::rule))
                .orElse(null);
    }

    /**
     * @param plain   plain samples in seed order: seeds 1-3, or 1-5 under A2; may be null in SC-only use (then only
     *                status and rulesOnly are set)
     * @param verdict verdict samples in seed order (same seeds as plain); used only when no decisive finding fires;
     *                may be null when a decisive finding fires
     */
    public static Decision decide(ScResult sc, String status, List<Sample> plain, List<Sample> verdict, Adjust adjust) {
        ScResult.Finding d = decisive(sc);
        int labels = (int) sc.findings().stream().filter(f -> f.decisive() && f.label() != null)
                .map(ScResult.Finding::label).distinct().count();
        String rulesOnly = d != null ? d.label() : status;
        if (plain == null) {
            return new Decision(status, rulesOnly, null, null, null, null, null, d == null ? null : d.rule(), labels);
        }
        ForcedLabel.Result llmOnly = ForcedLabel.of(plain, status);
        Outcome noChecks = new Outcome(llmOnly.label(), answers(plain, adjust));
        if (d != null) {
            // Decisive branch: forced label L; answers iff >= 2 valid plain samples equal L; otherwise abstains with L.
            // It never falls through to the verdict-sample branch.
            boolean answered = ForcedLabel.agreeing(plain, d.label()) >= 2;
            return new Decision(status, rulesOnly, llmOnly, noChecks, new Outcome(d.label(), answered), "decisive",
                    null, d.rule(), labels);
        }
        if (verdict == null) {
            throw new IllegalArgumentException("verdict samples are needed when no decisive finding fires");
        }
        ForcedLabel.Result f = ForcedLabel.of(verdict, status);
        return new Decision(status, rulesOnly, llmOnly, noChecks, new Outcome(f.label(), answers(verdict, adjust)),
                "nondecisive", f, null, labels);
    }

    static boolean answers(List<Sample> s, Adjust adjust) {
        return switch (adjust) {
            case NONE -> ForcedLabel.unanimous(s, 3);
            case A1 -> ForcedLabel.twoOfThreeShare(s);
            case A2 -> ForcedLabel.unanimous(s, 5);
        };
    }
}
