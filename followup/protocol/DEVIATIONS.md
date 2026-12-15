# Follow-up protocol: deviation log

Protocol Rev. 9.1 (frozen 7 Dec 2026, tag `followup-protocol-v1`) says: "Any later change is a dated, logged deviation (DECISIONS and §10 deviation log), never a silent edit." This file is that §10 log. `PROTOCOL.md` itself is never edited after the freeze; each entry here states the frozen text, the change, why, when it was decided, and what it was decided on. Earlier follow-up decisions are recorded in DECISIONS (D69–D76); this file does not re-classify them.

## DEV-1 — Held-out test titles: mask strategy names (D73, option B+)

| Field | Record |
|---|---|
| Protocol text affected | §6.4: "Title and step names kept (residual arm-hint risk disclosed). Automated leak scan (identifier formats, `#\d+`, "arm", "seed", strategy names, SHA-like strings, paths); hits resolved before issue; report in the separation audit." |
| Decided | 13 Dec 2026, 02:23 IST, by the owner (option B+ of `docs/proposals/2026-12-13_D73_heldout_titles.md`) |
| Decided on | Development data only (E123): 745 Dolibarr development units and the 60 development consensus items. No held-out record, title or count was read before the decision. |
| Timing | Before the system freeze, the held-out draw and any held-out sheet |
| Applies to | The 240 held-out sheets (annotators 1 and 2; Z's 60 of them) and every method that reads a title, on development and held-out items |
| Does not change | The development sheets and labels (titles kept, D73); RQs, H1/H2, estimands, sample sizes, sequence (§8); the guide v2 text; the whitelist |

**Change.**
1. **Titles.** "Title kept" becomes: title kept except (a) catalogue B/C entry names and (b) any other match of a §6.4 leak-scan pattern, each replaced by the visible placeholder `[term removed]` (`evidence.mask_title_heldout`). Every change is logged in the data controller's private file `private/title_mask_log.tsv`; only the number of changed titles is printed. Step names are not shown on sheets (whitelist), so nothing changes there.
2. **Parity.** Every method input is built by one function, `evidence.method_item`, which has no development/held-out switch and always applies the rule-1 title transform. Methods therefore get the masked title on development items too, so the H2 comparator and the operating point are chosen on the same title input they are evaluated on. For a held-out item the method input equals the held-out annotator sheet item exactly. Development annotator sheets keep their original titles (D73); that difference is between the development reference labels and the method inputs, and is disclosed. A guard test fails if any code under `followup/` other than `evidence.py` and `build_sheets.py` calls `build_item` or `item_title` directly. Majority class and the status-code heuristic do not read titles; the FDR rules do not either (`followup/fdr/fdr_rules.py` gives the analyzer the failing step's response and the request's path parameters, method and matched operation, never the title; E125).
3. **Resolving leak-scan hits.** "Hits resolved before issue" is implemented mechanically, without anyone reading held-out sheets. Title hits are removed by rule 1. Hits elsewhere on the sheet (requests, responses, runner text) stay verbatim as §6.4 requires and are reported as counts per pattern and place only. The build stops (exit 1) on any title hit or on a pattern that can come only from our harness (call-ID format, call-ID arm segment, run-uid format, catalogue entry name); a stop is reported to the owner as counts.
4. **Annotator note.** One sentence, identical for all three annotators, goes with the held-out sheets (not into the frozen guide): "Where a title shows [term removed], words were removed automatically; do not draw any conclusion from this."

**Reason.** Catalogue names state the test's intended behaviour (e.g. "Invalid input is rejected") and name the arm exactly: on development, 0 of 231 arm-A titles contain one, against 230 of 253 (B) and 166 of 261 (C), and names never cross catalogues. The title was never key evidence in the 60 development consensus items. The frozen text required hits to be resolved but gave no rule; this entry supplies one fixed before any held-out item exists.

**Residual risk (to disclose).** The placeholder still shows that a test came from a strategy-guided arm (on development, 396 of 514 B/C units; a bare-placeholder title was arm B in 149 of 173). Paraphrases of a strategy are not detected. Held-out masking counts are reported, as aggregates, when the sheets are built.

**Implementation.** `followup/analysis/evidence.py` (`mask_title_heldout`, `item_title`, `method_item`, `leak_counts`, `heldout_stop`, `STOP_PATTERNS`, `HELDOUT_TITLE_NOTE`) and `build_sheets.py --heldout`; tests `test_d73_heldout.py` (19, including the parity regression tests and the guard). Without `--heldout`, a sample with any non-Dolibarr unit is refused. Development builds are byte-identical to before (stream-2 sheet set `92e865be…7c71` reproduced; masked development build `2d0e9e16…ef6f` identical before and after).

**Paper wording.** "Test titles were shown to annotators and to the methods with test-strategy names removed by an automatic rule fixed before held-out sheets were built; the remaining title text could still indicate that a test came from a strategy-guided generator."

**Status.** Approved by the owner, 13 Dec 2026, 11:47 IST, subject to method parity on development items. The owner found that the first patch masked titles only in held-out mode; corrected the same day with `method_item` and its regression tests before any commit.

## DEV-2 — Correction of a verified claim: `x-nullable` is not lost (protocol §4.2)

| Field | Record |
|---|---|
| Protocol text affected | §4.2: "Swagger 2.0 converted by swagger-parser; **vendor `x-*` dropped (x-nullable lost; Podman spec has 2)**" (marked [V]) |
| Found | 13 Dec 2026, by the §4.6 unit test "x-nullable fixture through conversion" (`system/src/test/java/restdd/dsl/ContractCoverageTest.java`), on synthetic data only |
| Observed | swagger-parser 2.1.48 (the pinned version) converts `x-nullable: true` into `nullable: true` during the Swagger 2.0 → OpenAPI 3 conversion, before `SpecNormaliser` drops `x-*` keys. `StaticValidator.checkValue` then accepts `null` for such a field. Other `x-*` keys are dropped as stated. |
| Change | None to code or rules. The [V] statement is corrected to: "vendor `x-*` dropped; `x-nullable: true` survives as `nullable: true` through swagger-parser's conversion (Podman spec has 2)". |
| Effect | For the two Podman fields marked `x-nullable`, a `null` value raises no issue (consistent with the specification's intent), instead of the "null on a field not marked nullable" evidence-only case of §4.3. No hypothesis, estimand or rule changes. |
| Status | Approved by the owner, 13 Dec 2026, 11:47 IST. `PROTOCOL.md` is unchanged; this entry is the correction. |

## DEV-3 — SC-B2 decisive for `exists` only (protocol §4.5)

| Field | Record |
|---|---|
| Protocol text affected | §4.5, SC-B2: "documented required field absent → DEVIATES; decisive only for exists/isNotEmpty on a composition-free path" |
| Change | Decisive only for `exists` (with P1–P4 and a composition-free path). `isNotEmpty` on a documented required absent field gives DEVIATES, not decisive (passed to the LLM as evidence) |
| Reason | §4.4 entailment: a compliant response can carry the required field as `""`, `[]`, `{}` (or null if nullable) and still fail `isNotEmpty`, so a compliant response does not necessarily pass the anchor. The owner chose the conservative reading over a type-conditional one |
| Decided | 13 Dec 2026, 22:00 IST, by the owner |
| Decided on | The frozen protocol text and synthetic reasoning only; no development output of the SC engine exists, no held-out data read |
| Timing | Before any SC implementation, the system freeze, the held-out draw and any held-out sheet |
| Effect | Fewer decisive verdicts (more items go to the LLM); no change to RQs, H1/H2, estimands, sample sizes, taxonomy, guide v2 or the whitelist |

**Implementation.** `system/src/main/java/restdd/diagnose/ScEngine.java` (`bodyRules`: decisive only when the op is `exists`); tests `b2PositiveExistsDecisive`, `b2IsNotEmptyNeverDecisiveDev3` in `system/src/test/java/restdd/diagnose/ScEngineTest.java`. Design: `docs/proposals/2026-12-13_SC_rules_design.md` (revision 3, section 6).

**Status.** Approved by the owner exactly as written, 13 Dec 2026, 22:23 IST (design revision 3). `PROTOCOL.md` is unchanged; this entry is the deviation.

## DEV-4 — Operating-point adjustment under D80 (6): candidate A2 evaluated, not adopted

| Field | Record |
|---|---|
| Protocol text affected | §7, abstention: "with no decisive rule, answer if 3/3 LLM samples agree; else abstain … Dolibarr check only that coverage ∈ [30%, 90%] (one logged adjustment allowed before freeze); never changed after held-out results." |
| Procedure | D80 (6) (FINAL, owner, 15 Dec 2026, 09:57 IST), fixed before the development run: one label-free candidate, evaluated once, adopted only if d(C1) = 0 or d(C1) < d(C0) strictly; the outcome is recorded here before the system freeze whether or not the candidate is adopted. |
| Default run (C0) | Hybrid answered 56 of 60 development items: C0 = 56/60 = 0.9333, d(C0) = 1/30 (the upper bound is 54 items). Split by branch: decisive 0 items, non-decisive 56 answered of 60. Hybrid without checks 59/60. Predictions SHA-256 `5ba8ecb4c29134abffc3f4db418b0634e55be83b146677ea1f234fa24bd74f92`, manifest `e487f5ea71ee7fbfac6b9625dd8d1801e9c739ed337bda0fab7a7b9fc5147bdf` (E132). Computed by `op_point.py`, which reads no labels. |
| Candidate | **A2** (because C0 > 0.90): in the non-decisive branch the hybrid answers only if seeds 1–5 are all valid and identical (seeds 4 and 5 added); the same rule for hybrid without checks on its plain samples. Forced labels stay f(S) on seeds 1–3; the decisive branch does not change. |
| Candidate run (C1) | **C1 = 56/60** (decisive 0 items; non-decisive 56 answered of 60; hybrid without checks 59/60), d(C1) = 1/30 = d(C0). Run 15 Dec 2026 at `d20d83e` (not dirty), 226 new calls (seeds 4 and 5), predictions `32c01f85…f00696`, manifest `35fa2de9…335f44` (E133). It was one run of `restdd.cli.Diagnose --adjust A2` into a new directory, with the default run's sample cache copied in, so that seeds 1–3 are the same cached samples (design note §5: "cached samples reused; A2 adds seeds 4 and 5"); `op_point.py --candidate-run` accepted it (identical inputs, spec, model and digest, guide, system prompt and schema hashes; every forced label equal to the default run's). |
| Adoption arithmetic | Adopted iff 17 ≤ answered ≤ 55 (d(C1) < 1/30); the range is met iff 18 ≤ answered ≤ 54. If the candidate is not adopted, the default (3/3) stays and the check is reported as not met, with C0, C1 and the split by branch. No further adjustment is allowed. |
| Outcome | **A2 not adopted** (d(C1) is not 0 and not smaller than d(C0)). The default rule (3/3 non-decisive, D80 (4)) stays. **The coverage check is not met:** C0 = C1 = 56/60 = 0.933 > 0.90, split decisive 0/0, non-decisive 56/60. No further adjustment is allowed (D80 (6)). Record `op_point.json` SHA-256 `c76fc332211d070098698175c7f0036077b33020a6538bf06c06c81411a40231`, adopted predictions `5ba8ecb4c29134abffc3f4db418b0634e55be83b146677ea1f234fa24bd74f92`. Paper: report "coverage 93% on development, above the pre-set 30–90% range; the one allowed adjustment (five-of-five agreement) did not change it". |
| Decided on | Predictions and manifests of the development runs only; no development label read for the hybrid; no held-out record, sheet or count. |
| Timing | Before the system freeze, the held-out draw and any held-out sheet |
| Does not change | RQs, H1/H2, estimands, sample sizes, the decisive branch, any forced label, the H2 comparator rule, guide v2, the whitelist, `PROTOCOL.md` |

**Status.** Outcome recorded 15 Dec 2026 (candidate named and evaluated before any development label was read for the hybrid; `dev_eval.py` ran only after this record existed). Text to be confirmed by the owner before the system freeze.

## DEV-5 — Provenance wording corrected after the development evaluation (D81, Option G)

| Field | Record |
|---|---|
| Protocol text affected | None. §4.5 (PV sources and the UNGROUNDED category) and D78 #11 are unchanged; the change is to how the hybrid's verdict prompt words an UNGROUNDED tag (D80 (1), prompts). Recorded here because it changes the LLM's input after the development evaluation. |
| Defect | The fixed gloss "UNGROUNDED (not found in the test's own requests, earlier responses or extractions, the specification's enum/example/default values, or the fixture configuration)" names a specification search that is made only for body anchors with a resolved field schema. For status, header and compare literals, and on an unmatched route or a 5xx response, the prompt stated a search that was not made (31 of 60 development prompts, E136). |
| Change | Each UNGROUNDED line names only the source categories searched for that literal (E137 has the exact wording). Tags, their computation, the findings lines, grounded lines, system prompt and plain prompt are unchanged. The original wording is kept as `--pv-rendering v0` (hybrid-v0). |
| Not adopted | The documented-status-code line of proposal §4.2 (H-PV not confirmed, E136, rule fixed in E135); any other change. |
| Decided | 15 Dec 2026, 18:42 IST, by the owner (Option G). |
| Decided on | Code reading (E135) and development aggregates (E132, E134, E136); no held-out record, sheet or count. |
| Timing | After the development evaluation (E134); before the system freeze, the held-out draw and any held-out sheet. |
| Consequences | The revised hybrid's development numbers are not an unbiased estimate (the defect was found on the same 60 items after their evaluation); only held-out results count. Hybrid-v0 runs on held-out as an exploratory method outside the Holm family; H2 (revised hybrid vs LLM only) is unchanged in form. One development run of the revised verdict prompt; no further revision on these items whatever it shows. |
| Does not change | RQs, H1/H2, estimands, sample sizes, taxonomy, guide v2, the H2 comparator (LLM only), the operating point (default 3/3), any other method, `PROTOCOL.md`, `freeze-v1`. |

**Status.** Code and tests committed (E137); the development run and its record are pending. Text to be confirmed by the owner before the system freeze.
