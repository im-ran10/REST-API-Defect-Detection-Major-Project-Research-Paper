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

