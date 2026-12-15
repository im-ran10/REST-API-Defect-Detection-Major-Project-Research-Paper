package restdd.diagnose;

import java.util.List;
import java.util.Set;

/**
 * Output of the SC rules and provenance for one item (design rev. 3, section 4). {@code operation} is null and
 * {@code p1}-{@code p3} are null (not evaluable) when there is no unique operation (D78 #12) or the spec is not
 * consulted (SC-S3; D78 #13, reporting only). {@code route} is metadata, never evidence.
 */
public record ScResult(String operation, RouteMatcher.Route route, Boolean p1, Boolean p2, Boolean p3, boolean p4,
                       List<Finding> findings, List<Pv> provenance) {

    public enum Verdict { CONTRA, DEVIATES, UNSUPPORTED, EVIDENCE, NOT_CONSULTED }

    public enum Source { OWN_REQUEST, EARLIER_RESPONSE_OR_EXTRACTION, SPEC_ENUM_EXAMPLE_DEFAULT, FIXTURE_CONFIG }

    /** label is set only for a decisive verdict (A1, A2, A3 or S1). */
    public record Finding(String rule, Verdict verdict, boolean decisive, String label, String reason) {}

    /**
     * How a literal was searched (rendering only; D81). TEXT: its text was compared with the sources in
     * {@code searched}; REFERENCE: it holds a ${name} reference, and only the names were looked up (fixture names and
     * earlier extractions), its text was not compared; NULL_LITERAL: null, nothing was searched.
     */
    public enum Scope { TEXT, REFERENCE, NULL_LITERAL }

    /**
     * Provenance of one expected literal; empty sources = UNGROUNDED. Always evidence only. {@code scope} and
     * {@code searched} record which source categories were actually searched for this literal (D81); they do not
     * change the tag ({@code sources}), which is computed exactly as before (protocol 4.5, D78 #11).
     */
    public record Pv(String operand, String literal, Set<Source> sources, Scope scope, Set<Source> searched) {
        public Pv {
            if (!searched.containsAll(sources)) {
                throw new IllegalArgumentException("a source was found that was not searched: " + sources + " / " + searched);
            }
        }

        public boolean ungrounded() {
            return sources.isEmpty();
        }
    }

    public List<Finding> rule(String id) {
        return findings.stream().filter(f -> f.rule().equals(id)).toList();
    }

    public boolean anyDecisive() {
        return findings.stream().anyMatch(Finding::decisive);
    }
}
