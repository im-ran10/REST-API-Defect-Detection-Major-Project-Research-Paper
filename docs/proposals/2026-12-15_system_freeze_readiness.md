# Follow-up system freeze: readiness and the decision before it (15 Dec 2026)

**Status: PROPOSED (for the owner's decision; nothing frozen).** Prepared by Claude (Opus 5.5) from E130–E134 and DEV-4. Development data only; no held-out record, sheet or count read.

## 1. Freeze conditions (protocol §10: "all methods end to end on development data; unit tests pass")

| Item | State | Evidence |
|---|---|---|
| All seven methods end to end on the 60 development items | Met | E132, E134 |
| Unit tests | Met at `d20d83e`: Java 185, Python 114 + 17 (Claude's clone; owner's WSL build: BUILD SUCCESS, Python OK) | E130, HANDOFF_day4d |
| §4.6 contract-check unit tests | Met | E126, E128 |
| FDR rules: §5 verification and D80 parity | PASS (745/745 and 60/60; parity 745, 0 differences) | E125, E130 |
| H2 comparator (selected on development, D80 (5)) | **LLM only** (0.43 vs rules only 0.35, status 0.35) | E134 |
| Operating point (D80 (6)) | Default 3/3 kept; A2 not adopted; **coverage check not met** (56/60 = 0.933 > 0.90) | DEV-4, E133 |
| Majority-class constant | **R1** (in-sample development baseline) | E134 |
| Separation audit items 2, 3 (run log), 5 | Pending by design (sheet build and held-out run come after the freeze) | `SEPARATION_AUDIT.md` |
| DEV-4 text | Recorded; owner to confirm | `DEVIATIONS.md` |

## 2. What the freeze commit would pin (once the owner decides)

Code commit and tag (proposed name `followup-system-v1`); `restdd.jar` SHA-256 (owner computes in WSL); model name and digest, Ollama version and server environment (from the run manifests); guide v2 `6d5b0637…`; system prompt and schema hashes (manifests); spec `39269dcc…0f2f`; `op_point.json` `c76fc332…40231`; H2 comparator LLM only; majority constant R1; adopted rule NONE (3/3). A short `followup/protocol/SYSTEM_FREEZE.md` lists these with full hashes. It is written only after the decision in §3.

## 3. Decision needed before the freeze (critical: it shapes what H1/H2 test)

**Finding (E134, exploratory, development only).** On the 60 development items no decisive SC finding fires, so the hybrid's input differs from LLM only **only** by the SC/PV verdict block. With the block, the model is worse: five-group macro-F1 0.3351 vs 0.4292, accuracy 0.4833 vs 0.6167. The whole difference is a move into the Assertion group (Request → Assertion 16 vs 9; API → Assertion 5 vs 4). This matches the observation flagged **before** any development label was read (HANDOFF_day4d and PROJECT_STATUS at `d20d83e`): PV tags expected status codes as UNGROUNDED (37/60 items), because documented response codes are not a PV source under protocol §4 / D78, so the block may tell the model that the test's expected status has no support. The mechanism is **not yet verified item by item**.

**Facts that bound the options.**
- H2 comparator selection is not affected by any change to the verdict block: status, rules only and LLM only never read PV (PV is evidence only; LLM only uses plain samples). LLM only stays the comparator.
- The operating-point adjustment is used up (D80 (6): no further adjustment). A revised system's coverage would be reported as measured, without another adjustment.
- The protocol fixes the PV categories (§4.5 PV row); treating documented status codes as a grounded source would be a deviation (new DEV), decided on development data before the freeze. The held-out set is untouched either way, so the confirmatory tests stay clean; the cost is disclosure and that the revised hybrid's development numbers are no longer an unbiased estimate.

**Options.**
- **A. Freeze as is.** No further change. The held-out H2 test then compares a hybrid that was weaker than LLM only on development; a negative or null H2 is likely and is reported as measured. Cleanest procedure.
- **B. Diagnose first, then decide.** A development-only, aggregate diagnostic (no system change): for the 53 items with a verdict block, how often the verdict label differs from the plain label, in which direction, and how that splits by block content (UNGROUNDED status literal, SC-S2 evidence, other findings), and how often each change matches the consensus. About one short script and one command; output is counts only. Then: **B1** if the status-literal tag explains most of the harmful changes, one targeted revision (status literals documented for the operation count as spec-grounded, or status literals are not tagged), recorded as a decision plus a DEV with the disclosure above, one new development run, coverage reported as measured; **B2** otherwise, freeze as is (A).

**Claude's recommendation: B (diagnostic first).** It costs little, reads only development data, and the candidate change was identified before labels were read, which makes a single targeted fix defensible if the diagnostic supports it. Because this decides what the confirmatory hypotheses test, consider showing it to the friend.
