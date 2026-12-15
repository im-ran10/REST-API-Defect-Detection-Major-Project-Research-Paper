# The hybrid's verdict block: problem analysis and a scope-qualified evidence correction (15 Dec 2026)

**Status: section 4.2 NOT adopted by the pre-fixed rule (E136: H-PV not confirmed). Owner chose Option G (15 Dec 2026, 18:42 IST): only the false wording is corrected (D81, DEV-5, E137); no documented-status-code line.** Prepared by Claude (Opus 5.5) from code reading (`ScEngine`, `DiagnosisPrompt`), protocol §4.5, D78, guide v2 and the development aggregates of E132–E134. Development data only; no held-out record, sheet or count read. Answers the owner's four questions of 15 Dec 2026 and refines option B of `2026-12-15_system_freeze_readiness.md` §3. **The original hybrid, its E134 results and the negative finding are kept unchanged and reported** (section 6).

## 1. The observation (E134, exploratory)

On the 60 development items no SC finding is decisive, so the hybrid's input differs from LLM only **only** by the verdict block (53 items; 7 have an empty block). With the block the model is worse (five-group macro-F1 0.3351 vs 0.4292; accuracy 0.4833 vs 0.6167), and the whole difference is a move into the Assertion group (Request → Assertion 16 vs 9; API → Assertion 5 vs 4).

## 2. Question 1 — is the evidence semantically correct?

**Against the frozen protocol: the tags are computed as specified.** PV's sources are fixed by §4.5 (own request / earlier response or extraction / spec enum-example-default / fixture config / none = UNGROUNDED), and D78 #11 extends PV to status codes. `ScEngine.provenance` implements exactly this. No protocol rule is violated by the tag values.

**Against the API specification: for status literals the absence claim is empty, and the rendered text contains a factual error.**

- *Vacuous absence (status literals).* A status code is not a data value. It cannot come from the request, an earlier response body, an extraction or a fixture except by coincidence. Its only legitimate source is the set of responses the specification documents for the operation, which is not a PV source. So an UNGROUNDED tag on a status literal is the expected outcome, whether or not the expectation is well supported. It carries almost no information about the expectation. Consequence: 31 of the 60 development anchors are status anchors (E129), and 37 items carry an UNGROUNDED literal (E132).
- *Factual error in the gloss (all non-body literals).* `DiagnosisPrompt` renders every UNGROUNDED tag with the same text: "not found in the test's own requests, earlier responses or extractions, **the specification's enum/example/default values**, or the fixture configuration". But `ScEngine` searches spec enum/example/default values **only for body anchors** (`if (type.equals("body"))`), and never on an unmatched route (D78 #12). For status, header and compare literals, the prompt therefore states that a specification search was made which was never made. This is a defect in the system's evidence rendering, independent of any performance effect.
- *Coincidental grounding (minor).* Matching by text means that a status literal such as 200 can be tagged "grounded" if the number 200 appears anywhere in an earlier response body. The diagnostic counts how often status literals are *not* UNGROUNDED.

## 3. Question 2 — does the way provenance is communicated mislead the model?

Probably yes. The mechanism is specific and testable:

1. **Two concepts are conflated.** PV measures *data-flow provenance* (could the test's author have obtained this value from the execution?). Guide v2 labels A1–A3 are about *evidential support* ("the expected status code is **not supported by the evidence**", §3), where documented status codes are contract evidence (§4, CT). The prompt states the first concept in the vocabulary of the second: a bare categorical "UNGROUNDED", plus a gloss saying the specification was searched.
2. **It skips the guide's decision order.** Guide §5 checks request defects (step 2) before blaming the expectation (step 4). Worked example a3 (`GET /orders/999` never created → 404; marked: status equals 200 → **R1**) is exactly the pattern in which the block would say "expected literal 200: UNGROUNDED". An assertion-side cue placed after the specification invites step 4 first. The observed shift (Request → Assertion) is the shift this predicts.
3. **The header does not offset it.** "Evidence only; none of them is decisive" tells the model how much weight to give a line, not what the line means or what it did not search.

This is a hypothesis until the diagnostic (section 5) confirms it.

## 4. Questions 3 and 4 — a principled correction within the frozen design

### 4.1 The principle: scope-qualified evidence

A deterministic check that reports an **absence** ("not found") to a language model must report it **over the sources actually searched**. It must not imply a search it did not make. Where the literal's natural source lies outside the check's source categories, the absence must come with the deterministic **positive** fact from that source when the system already computes it. This is a general rule for hybrid symbolic + LLM diagnosis, not a tweak for this dataset: it would be stated, and applied, the same way on any API.

### 4.2 The concrete correction (rendering only; computation unchanged)

| Part | Now | Corrected |
|---|---|---|
| PV tag computation (§4.5, D78 #11) | as is | **unchanged** (same tags, same sources, still logged) |
| "All verdicts as evidence" (§4.5 routing, D78 #1) | every tag shown | **unchanged** — no tag is suppressed |
| UNGROUNDED gloss | fixed text claiming a spec search for every literal | lists **only the source categories searched for that literal** (spec enum/example/default only for body anchors on a matched operation) |
| Status-literal line | "UNGROUNDED (…)" | the same tag, plus one line: whether each expected code is documented for the matched operation (explicit / by range or default / not documented), from the **same lookup SC-S1 and SC-S2 already use** (D78 #3), and a note that documented response codes are not a provenance source |
| Guide, labels, taxonomy, RQs, H1/H2, Holm family, estimands, sampling, annotation | — | **unchanged** |
| H2 comparator | LLM only | **unchanged** (no comparator reads PV) |
| Operating point | default 3/3, adjustment used up (D80 (6)) | **unchanged**; coverage reported as measured |

Not recommended: dropping status codes from PV (reverses D78 #11 and hides information), or adding documented responses as a fifth PV source (changes the frozen §4.5 categories, a protocol deviation). The rendering correction fixes the defect without either.

### 4.3 Why this is a contribution, not tuning

- It is justified by correctness (section 2: the prompt contains a false statement), not by the development score. It would be required even if it changed no label.
- It is one change, fixed before it is run, in a pre-stated form (this note), with no second iteration allowed whatever the result.
- It is general (section 4.1), and it is tested **out of sample**: the original rendering stays as a frozen, exploratory method, so the held-out set compares old against corrected rendering on items that played no part in finding the problem.

The paper's technical contribution becomes: (i) a negative finding — naively injecting deterministic contract/provenance verdicts degrades LLM failure diagnosis, through a characterised mechanism (unscoped absence evidence read as label evidence); (ii) the scope-qualified rendering principle; (iii) its held-out evaluation, confirmatory against LLM only (H2) and exploratory against the original rendering. If the corrected hybrid still does not beat LLM only on held-out data, that is reported as measured; findings (i) and (ii) stand either way.

## 5. First establish the cause: development diagnostic (aggregate counts only)

Script `followup/analysis/verdict_block_diag.py` (2 synthetic tests). Its docstring states the hypothesis H-PV and predictions P1–P4 **before it is run**:

- **P1** the excess moves into Assertion are concentrated in items whose block holds an UNGROUNDED status literal;
- **P2** most of those moves are wrong against the consensus;
- **P3** the verdict-prompt reasons of the moved items cite the provenance line far more often than other items do;
- **P4** most UNGROUNDED status literals are explicitly documented for the matched operation.

**Refuted** if the moves are spread evenly over block categories, or are mostly right against the consensus.

**Decision rule (fixed now):**

- **Confirmed** → owner decides on the correction (section 4.2), recorded as a decision plus a DEV, then one development run of the corrected hybrid.
- **Refuted** → no performance-motivated change. Only the false gloss is corrected (a correctness fix, disclosed); the cause of the shift is reported as not identified.
- **Either way** → no further revision before the freeze.

## 6. Methodological implications (what stays, what is disclosed)

- **Preserved:** E134 and every original development number; the original hybrid ("hybrid-v0") frozen alongside the corrected one and run on the held-out set as an exploratory method (outside the Holm family, so no confirmatory test changes); the negative finding in the paper.
- **Disclosed:** the correction was identified on the development set *after* the development evaluation. So the corrected hybrid's development numbers are not an unbiased estimate, and only held-out results count as evidence of improvement. The status-literal concern itself was flagged before any development label was read (HANDOFF_day4d).
- **Cost:** one development run of the corrected verdict prompt (53 items × 3 samples ≈ 159 calls, ≈ 20 min; plain samples reused from cache), and on held-out one extra verdict-prompt run for hybrid-v0 (≈ 240 × 3 calls).
- **Unaffected:** separation audit, guide v2, annotator material (annotators never see PV), `PROTOCOL.md`, `freeze-v1`.

## 7. Result of the diagnostic (E136) and what follows

- **P2 confirmed:** 9 of the 10 label-group changes are wrong against the consensus, and 9 of 10 go into Assertion.
- **P1 weak:** changes occur at similar rates in UNGROUNDED-status items (7/30) and in other block items (3/23).
- **P3 refuted:** no moved item's reasons cite the provenance line (1 of 159 verdict samples overall).
- **P4 partial:** about half of the UNGROUNDED status literals are fully documented.

H-PV is therefore **not confirmed**. The block harms, but the evidence does not show that the PV status line is the channel. By the rule in section 5, the performance-motivated correction (section 4.2, documented-code line) is **not adopted**, and no further revision is designed on these 60 items.

The false gloss remains a correctness defect (31 of 60 prompts) whatever its effect.

**Owner decision:**
- **(G) recommended:** fix the gloss only, so that it names the sources actually searched; one development run of the verdict prompt (≈159 calls), reported as measured; then freeze, with the original hybrid kept as exploratory hybrid-v0 on held-out.
- **(F):** freeze as is and disclose the defect.

Either way, the development shift (exploratory) is reported, with its cause not identified.
