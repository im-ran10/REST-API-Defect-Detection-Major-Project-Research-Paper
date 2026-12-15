package restdd.diagnose;

import java.util.List;
import java.util.Map;

/** The 12 fine labels a method may output (U is never a method output, protocol §7) and their five groups. */
public final class Labels {

    /** ASCII order (D80 (4) majority-class tie-break order). */
    public static final List<String> FINE = List.of("A1", "A2", "A3", "E1", "R1", "R2", "R3a", "R3b", "R4", "R5", "S1", "S2");

    public static final Map<String, String> GROUP = Map.ofEntries(
            Map.entry("R1", "Request"), Map.entry("R2", "Request"), Map.entry("R3a", "Request"), Map.entry("R3b", "Request"),
            Map.entry("R4", "Request"), Map.entry("R5", "Request"), Map.entry("A1", "Assertion"), Map.entry("A2", "Assertion"),
            Map.entry("A3", "Assertion"), Map.entry("S1", "API"), Map.entry("S2", "Server"), Map.entry("E1", "Environment"));

    private Labels() {}

    public static boolean valid(String label) {
        return label != null && FINE.contains(label);
    }
}
