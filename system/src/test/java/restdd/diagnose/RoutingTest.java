package restdd.diagnose;

import org.junit.jupiter.api.Test;
import restdd.diagnose.ScResult.Finding;
import restdd.diagnose.ScResult.Verdict;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static restdd.diagnose.ForcedLabelTest.s;

/** D80 (4), (6): routing of the four sample-based methods, decisive order, no fall-through, A1/A2. */
class RoutingTest {

    static ScResult sc(Finding... f) {
        return new ScResult("GET /x", RouteMatcher.Route.MATCHED, true, true, true, true, List.of(f), List.of());
    }

    static final Finding S1 = new Finding("SC-S1", Verdict.CONTRA, true, "A1", "r");
    static final Finding B5 = new Finding("SC-B5", Verdict.CONTRA, true, "A3", "r");
    static final Finding B1 = new Finding("SC-B1", Verdict.UNSUPPORTED, false, null, "r");

    @Test
    void decisiveBranchAnswersWithTwoAgreeingPlainSamples() {
        Routing.Decision d = Routing.decide(sc(S1), "R3b", s("A1", "X", "A1"), null, Routing.Adjust.NONE);
        assertEquals(new Routing.Outcome("A1", true), d.hybrid());
        assertEquals("decisive", d.hybridBranch());
        assertEquals("A1", d.rulesOnly());
        assertEquals("SC-S1", d.decisiveRule());
    }

    @Test
    void decisiveBranchAbstainsWithRuleLabelAndNeverFallsThrough() {
        // only one plain sample agrees; unanimous verdict samples for another label must not be used
        Routing.Decision d = Routing.decide(sc(S1), "R3b", s("A1", "R1", "R1"), s("S1", "S1", "S1"), Routing.Adjust.NONE);
        assertEquals(new Routing.Outcome("A1", false), d.hybrid());
        assertNull(d.hybridForced());
        // LLM only and hybrid without checks are unaffected by the rule
        assertEquals("R1", d.llmOnly().label());
        assertEquals(new Routing.Outcome("R1", false), d.hybridNoChecks());
        // the adjustment never changes the decisive branch
        Routing.Decision a1 = Routing.decide(sc(S1), "R3b", s("A1", "R1", "R1"), null, Routing.Adjust.A1);
        assertEquals(new Routing.Outcome("A1", false), a1.hybrid());
        assertTrue(a1.hybridNoChecks().answered());
    }

    @Test
    void decisiveOrderAndDisagreementCount() {
        Routing.Decision d = Routing.decide(sc(B5, S1), "R3b", s("A1", "A1", "A3"), null, Routing.Adjust.NONE);
        assertEquals("SC-S1", d.decisiveRule());
        assertEquals("A1", d.hybrid().label());
        assertEquals(2, d.decisiveLabels());
        assertEquals("A1", d.rulesOnly());
    }

    @Test
    void nonDecisiveBranchNeedsThreeOfThreeVerdictSamples() {
        Routing.Decision yes = Routing.decide(sc(B1), "R1", s("A2", "A2", "R1"), s("A3", "A3", "A3"), Routing.Adjust.NONE);
        assertEquals(new Routing.Outcome("A3", true), yes.hybrid());
        assertEquals("nondecisive", yes.hybridBranch());
        assertEquals("R1", yes.rulesOnly());                       // no decisive finding: status-code heuristic
        assertEquals(new Routing.Outcome("A2", false), yes.hybridNoChecks());
        assertEquals("A2", yes.llmOnly().label());
        Routing.Decision no = Routing.decide(sc(B1), "R1", s("A2", "A2", "A2"), s("A3", "A3", "X"), Routing.Adjust.NONE);
        assertEquals(new Routing.Outcome("A3", false), no.hybrid());
        assertEquals(new Routing.Outcome("A2", true), no.hybridNoChecks());
        Routing.Decision none = Routing.decide(sc(), "S2", s("X", "X", "X"), s("X", "X", "X"), Routing.Adjust.NONE);
        assertEquals(new Routing.Outcome("S2", false), none.hybrid());
        assertEquals("c", none.llmOnly().rule());
        assertEquals("c", none.hybridForced().rule());
    }

    @Test
    void adjustmentA1TwoOfThreeWhateverTheThird() {
        for (List<Sample> v : List.of(s("A3", "A3", "R1"), s("A3", "R1", "A3"), s("X", "A3", "A3"), s("A3", "A3", "X"))) {
            Routing.Decision d = Routing.decide(sc(), "R1", v, v, Routing.Adjust.A1);
            assertEquals(new Routing.Outcome("A3", true), d.hybrid());
            assertEquals(new Routing.Outcome("A3", true), d.hybridNoChecks());
        }
        Routing.Decision d = Routing.decide(sc(), "R1", s("A3", "R1", "X"), s("A3", "R1", "S1"), Routing.Adjust.A1);
        assertFalse(d.hybrid().answered());
        assertFalse(d.hybridNoChecks().answered());
    }

    @Test
    void adjustmentA2NeedsFiveOfFiveButForcedLabelUsesSeedsOneToThree() {
        Routing.Decision yes = Routing.decide(sc(), "R1", s("A3", "A3", "A3", "A3", "A3"), s("A2", "A2", "A2", "A2", "A2"), Routing.Adjust.A2);
        assertTrue(yes.hybrid().answered());
        assertTrue(yes.hybridNoChecks().answered());
        Routing.Decision no = Routing.decide(sc(), "R1", s("A3", "A3", "A3", "R1", "R1"), s("A2", "A2", "A2", "X", "A2"), Routing.Adjust.A2);
        assertEquals(new Routing.Outcome("A2", false), no.hybrid());
        assertEquals(new Routing.Outcome("A3", false), no.hybridNoChecks());
        assertEquals("A3", no.llmOnly().label());
        assertThrows(IllegalArgumentException.class,
                () -> Routing.decide(sc(), "R1", s("A3", "A3", "A3"), s("A3", "A3", "A3"), Routing.Adjust.A2));
    }

    @Test
    void verdictSamplesRequiredWithoutDecisiveFindingAndScOnlyMode() {
        assertThrows(IllegalArgumentException.class, () -> Routing.decide(sc(B1), "R1", s("A1", "A1", "A1"), null, Routing.Adjust.NONE));
        Routing.Decision d = Routing.decide(sc(B1), "R4", null, null, Routing.Adjust.NONE);
        assertEquals("R4", d.rulesOnly());
        assertNull(d.hybrid());
    }
}
