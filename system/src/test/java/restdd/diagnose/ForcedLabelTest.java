package restdd.diagnose;

import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/** D80 (3) forced label f(S): every row of the approved decision table, and the answer rules. */
class ForcedLabelTest {

    /** "X" = invalid sample; anything else = valid label. Seeds 1.. in order. */
    static List<Sample> s(String... labels) {
        List<Sample> out = new ArrayList<>();
        for (int i = 0; i < labels.length; i++) {
            boolean bad = labels[i].equals("X");
            out.add(new Sample(i + 1, bad ? null : labels[i], bad ? "schema" : null, "r", 10, 5, 0.1, false));
        }
        return out;
    }

    static void f(String expected, String rule, String... labels) {
        ForcedLabel.Result r = ForcedLabel.of(s(labels), "R3b");
        assertEquals(expected, r.label(), String.join(",", labels));
        assertEquals(rule, r.rule(), String.join(",", labels));
    }

    @Test
    void decisionTable() {
        f("A1", "a", "A1", "A1", "A1");
        f("A1", "a", "A1", "A1", "R1");
        f("A1", "a", "R1", "A1", "A1");
        f("A1", "a", "A1", "R1", "A1");
        f("A1", "a", "A1", "A1", "X");
        f("A1", "a", "X", "A1", "A1");
        f("A1", "a", "A1", "X", "A1");
        f("A1", "b", "A1", "R1", "S1");          // three valid, three labels: sample 1
        f("R1", "b", "X", "R1", "S1");           // sample 1 invalid, the other two disagree: sample 2
        f("A1", "b", "A1", "X", "S1");           // two valid, different: first valid by seed
        f("A1", "b", "A1", "S1", "X");
        f("S1", "b", "X", "X", "S1");            // only one valid
        f("R3b", "c", "X", "X", "X");            // none valid: status-code heuristic
    }

    @Test
    void threeWaySplitFlagOnlyForThreeValidDistinct() {
        assertTrue(ForcedLabel.of(s("A1", "R1", "S1"), "E1").threeWaySplit());
        assertFalse(ForcedLabel.of(s("X", "R1", "S1"), "E1").threeWaySplit());
        assertFalse(ForcedLabel.of(s("A1", "A1", "S1"), "E1").threeWaySplit());
    }

    @Test
    void forcedLabelUsesSeedsOneToThreeOnly() {
        assertEquals("A1", ForcedLabel.of(s("A1", "R1", "S1", "R1", "R1"), "E1").label());
        assertEquals("b", ForcedLabel.of(s("A1", "R1", "S1", "R1", "R1"), "E1").rule());
    }

    @Test
    void answerRules() {
        assertTrue(ForcedLabel.unanimous(s("A1", "A1", "A1"), 3));
        assertFalse(ForcedLabel.unanimous(s("A1", "A1", "X"), 3));
        assertFalse(ForcedLabel.unanimous(s("A1", "A1", "R1"), 3));
        assertTrue(ForcedLabel.twoOfThreeShare(s("A1", "A1", "R1")));
        assertTrue(ForcedLabel.twoOfThreeShare(s("X", "A1", "A1")));
        assertFalse(ForcedLabel.twoOfThreeShare(s("A1", "R1", "S1")));
        assertFalse(ForcedLabel.twoOfThreeShare(s("A1", "X", "X")));
        assertTrue(ForcedLabel.unanimous(s("A1", "A1", "A1", "A1", "A1"), 5));
        assertFalse(ForcedLabel.unanimous(s("A1", "A1", "A1", "A1", "X"), 5));
        assertThrows(IllegalArgumentException.class, () -> ForcedLabel.unanimous(s("A1", "A1", "A1"), 5));
        assertEquals(2, ForcedLabel.agreeing(s("A1", "X", "A1"), "A1"));
        assertEquals(0, ForcedLabel.agreeing(s("X", "X", "X"), "A1"));
    }

    @Test
    void invalidFallbackAndTooFewSamplesRejected() {
        assertThrows(IllegalArgumentException.class, () -> ForcedLabel.of(s("X", "X", "X"), "U"));
        assertThrows(IllegalArgumentException.class, () -> ForcedLabel.of(s("A1", "A1"), "E1"));
    }
}
