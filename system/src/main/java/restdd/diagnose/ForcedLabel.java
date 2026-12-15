package restdd.diagnose;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Forced label f(S) and the answer rules on samples ordered by seed (D80 (3), (4), (6)).
 * f(S): (a) a label shared by two or more samples; else (b) the label of the first valid sample in seed order; else
 * (c) the fallback (the status-code heuristic's label). f always uses the first three samples (seeds 1-3).
 */
public final class ForcedLabel {

    /** rule is "a", "b" or "c"; threeWaySplit = three valid samples with three different labels. */
    public record Result(String label, String rule, boolean threeWaySplit) {}

    private ForcedLabel() {}

    public static Result of(List<Sample> samples, String fallback) {
        List<Sample> s = first(samples, 3);
        Map<String, Integer> counts = new LinkedHashMap<>();
        for (Sample x : s) {
            if (x.valid()) {
                counts.merge(x.label(), 1, Integer::sum);
            }
        }
        int valid = counts.values().stream().mapToInt(Integer::intValue).sum();
        boolean split = valid == 3 && counts.size() == 3;
        for (Map.Entry<String, Integer> e : counts.entrySet()) {
            if (e.getValue() >= 2) {
                return new Result(e.getKey(), "a", false);
            }
        }
        for (Sample x : s) {
            if (x.valid()) {
                return new Result(x.label(), "b", split);
            }
        }
        if (!Labels.valid(fallback)) {
            throw new IllegalArgumentException("fallback must be a fine label");
        }
        return new Result(fallback, "c", false);
    }

    /** All of the first n samples are valid and have the same label (needs at least n samples). */
    public static boolean unanimous(List<Sample> samples, int n) {
        if (samples.size() < n) {
            throw new IllegalArgumentException("need " + n + " samples, have " + samples.size());
        }
        List<Sample> s = first(samples, n);
        return s.stream().allMatch(Sample::valid) && s.stream().map(Sample::label).distinct().count() == 1;
    }

    /** At least two of the first three samples are valid and share a label (A1); the third may be anything. */
    public static boolean twoOfThreeShare(List<Sample> samples) {
        Map<String, Integer> counts = new LinkedHashMap<>();
        for (Sample x : first(samples, 3)) {
            if (x.valid()) {
                counts.merge(x.label(), 1, Integer::sum);
            }
        }
        return counts.values().stream().anyMatch(c -> c >= 2);
    }

    /** Number of the first three samples that are valid and equal label. */
    public static int agreeing(List<Sample> samples, String label) {
        return (int) first(samples, 3).stream().filter(x -> x.valid() && x.label().equals(label)).count();
    }

    private static List<Sample> first(List<Sample> samples, int n) {
        if (samples.size() < 3 && n == 3) {
            throw new IllegalArgumentException("need three samples (seeds 1-3), have " + samples.size());
        }
        return samples.subList(0, Math.min(n, samples.size()));
    }
}
