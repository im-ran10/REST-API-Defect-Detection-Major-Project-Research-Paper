# Changelog

All notable changes to project documentation, decisions, design and code. Newest first. Dates are the date of the change. Add an entry in the same change as every meaningful modification (see [CLAUDE.md](../CLAUDE.md)).

## [Unreleased]

### 2026-12-15 — Option G: scope-correct UNGROUNDED provenance wording (D81, DEV-5, E137)

**Changed**
- `ScResult.Pv`: adds `scope` (TEXT / REFERENCE / NULL_LITERAL) and `searched` (source categories searched); tag (`sources`) computed exactly as before; constructor refuses a found source that was not searched.
- `ScEngine.provenance`: records scope and searched sources (spec enum/example/default only for body anchors with a resolved field schema).
- `DiagnosisPrompt`: `PvRendering` V0 (original gloss, byte-identical) / SCOPED (only the sources searched); the rendering must be stated.
- `restdd.cli.Diagnose`: `--pv-rendering scoped|v0` required for LLM runs (refused with `--sc-only`); manifest field `pvRendering`.
- This changes the prompt the LLM receives (verdict samples with an UNGROUNDED literal); it is not a documentation-only change.

**Added**
- `followup/analysis/revised_dev_eval.py` + `test_revised_dev_eval.py` (6 tests): the one D81 development evaluation, side by side with E134, with run-identity and unchanged-component checks.
- Tests: `ScEngineTest` (5: scope for status, compare, body matched/unmatched/5xx, reference and null literals, invariant), `DiagnosisPromptTest` (3: V0 byte-identical, SCOPED wording, only UNGROUNDED lines differ), `DiagnoseTest` (`--pv-rendering` required / refused with `--sc-only`).
- `docs/DECISIONS.md` D81 (FINAL, owner); `followup/protocol/DEVIATIONS.md` DEV-5; `docs/RESEARCH_LOG.md` E137.

**Changed (docs)**
- `docs/PROJECT_STATUS.md`, `docs/ARCHITECTURE.md`, `README.md` (`--pv-rendering`, `revised_dev_eval.py`), proposal 2026-12-15 status line.

Not changed: PV tags and computation, routing, other methods, guide v2, `PROTOCOL.md`, `freeze-v1`, E134 and all earlier runs and records.

### 2026-12-15 — Verdict-block diagnostic result (E136): H-PV not confirmed

**Added**
- `docs/RESEARCH_LOG.md`: E136.
- Proposal `2026-12-15_verdict_block_evidence_rendering.md` §7 (result; section 4.2 not adopted under the pre-fixed rule; owner decision G/F).

**Changed**
- `docs/PROJECT_STATUS.md`: next task.

No code changed.

### 2026-12-15 — Verdict-block problem analysis (E135): pre-registered diagnostic and scope-qualified rendering proposal

**Added**
- `followup/analysis/verdict_block_diag.py` + `test_verdict_block_diag.py` (2 synthetic tests): development-only, aggregate diagnostic of the SC/PV verdict block; hypothesis H-PV and predictions P1–P4 in the docstring, fixed before the first run.
- `docs/proposals/2026-12-15_verdict_block_evidence_rendering.md` (PROPOSED): answers to the owner's four questions; rendering defect found by code reading (UNGROUNDED gloss names a spec search made only for body anchors); scope-qualified evidence correction with a decision rule fixed in advance; original hybrid kept as exploratory hybrid-v0.
- `docs/RESEARCH_LOG.md`: E135.

**Changed**
- `docs/PROJECT_STATUS.md`: next task.

No system code changed. DECISIONS, DEVIATIONS, `PROTOCOL.md`, guide v2 unchanged.

### 2026-12-15 — A2 candidate run, development evaluation and H2 comparator (E133, E134); DEV-4 complete; freeze-readiness note

**Added**
- `docs/RESEARCH_LOG.md`: E133 (A2 candidate run: C1 = 56/60 = C0, not adopted, default 3/3 stays, coverage check not met; push of `4b76b55` verified), E134 (development evaluation of the seven methods; H2 comparator LLM only; hybrid below LLM only on development, exploratory).
- `docs/proposals/2026-12-15_system_freeze_readiness.md` (PROPOSED): freeze conditions, what the freeze would pin, and the owner's decision before the freeze (A freeze as is / B diagnose the verdict block first).

**Changed**
- `followup/protocol/DEVIATIONS.md`: DEV-4 completed (outcome, record hash; owner to confirm the text).
- `docs/PROJECT_STATUS.md`: current stage, next task.

No code changed. DECISIONS unchanged (D80 applied as written; the H2 comparator is fixed by D80 (5) and is frozen only in the system freeze commit). ARCHITECTURE, README and EXPERIMENT_PROTOCOL (main experiment) need no update.

### 2026-12-15 — Day 4 development run checked: evidence E130–E132, operating-point candidate A2 (DEV-4 opened)

**Added**
- `docs/RESEARCH_LOG.md`: E130 (build, inputs reproduce E129, ID keys match, FDR parity PASS over 745), E131 (SC engine over the 745 development frame units: 23 decisive SC-S1, rules only = status heuristic explained), E132 (methods on the 60 development items, default rule: hybrid 56/60, hybrid without checks 59/60, D80 (7) counts; C0 = 56/60, candidate A2; `dev_eval.py` refused as designed; H2 comparator TBD).
- `followup/protocol/DEVIATIONS.md`: DEV-4 (OPEN) — operating-point candidate A2 named under D80 (6); candidate run, C1 and adoption TBD.

**Changed**
- `docs/PROJECT_STATUS.md`: current stage, next task (one A2 candidate run, then `op_point.py --candidate-run` and `dev_eval.py`; push `followup-diagnosis`, which GitHub still has at `ec72611`).

No code changed. DECISIONS (no decision made or changed; D80 applied as written), ARCHITECTURE, README and EXPERIMENT_PROTOCOL (main experiment) need no update.

### 2026-12-15 — Day 4, stage 3: operating-point check and development evaluation (D80)

**Added**
- `followup/analysis/op_point.py`: D80 (6) on predictions and manifests only (no labels): coverage over all development items, exact d(C), candidate naming (none / A1 / A2), one candidate run checked for identical inputs, model, guide and forced labels, adoption iff d(C1) = 0 or strictly smaller; the record names the adopted predictions by SHA-256.
- `followup/analysis/dev_eval.py`: refuses to run without that record or on any other predictions file; five-group and fine forced-label macro-F1 and accuracy (consensus U excluded; class set = reference classes), FDR space (hybrid vs FDR rules from the method items; descriptive), H2 selection with the D80 (5) tie order (exact arithmetic, half-up rounding), coverage and selective accuracy, abstention on U, decisive breakdown (exploratory), majority class labelled in-sample, D80 (7) counts, cost per item; writes `dev_eval.json` and a per-item CSV.
- `followup/analysis/test_day4_eval.py` (12 tests). Python `followup/analysis` 114 OK, `followup/fdr` 17 OK; Java 185 OK (unchanged).

**Changed**
- `README.md`: Day-4 command sequence.
- `restdd.cli.Diagnose` now has its own `main` (`java -cp target/restdd.jar restdd.cli.Diagnose ...`) and `restdd.cli.Main` is restored byte for byte to `ec72611`, so no existing class differs from the protocol-freeze state of the branch.

### 2026-12-15 — Day 4, stage 2: Java diagnosis methods and `diagnose` command (D80)

**Added**
- `restdd.diagnose`: `Labels`, `StatusHeuristic`, `Sample`, `Sampler` (+ `OllamaSampler`), `ForcedLabel`, `Routing`, `DiagnosisPrompt`, `Diagnoser`; `restdd.cli.Diagnose` (`diagnose --inputs --spec --target --out [--sc-only] [--adjust none|A1|A2] [--ids] [--guide]`). Defaults: Qwen3 4B Instruct-2507 (D55), D48/D52 decoding, `num_ctx` 16384, `num_predict` 512; the guide must be the frozen guide v2 (SHA-256 checked); the target file is read for fixture names/values and the auth header name only (no secret, no environment variable).
- Tests (synthetic, fake sampler): `StatusHeuristicTest`, `ForcedLabelTest` (every row of the D80 table), `RoutingTest` (no fall-through, decisive order, A1, A2), `DiagnosisPromptTest`, `SamplerTest`, `DiagnoserTest`, `cli.DiagnoseTest` (SC-only end to end; unknown input keys refused). `mvn -o test` 185 OK (152 + 33).

**Changed**
- No existing class changed (the command has its own `main`; see the stage-3 entry).
- `docs/ARCHITECTURE.md`: Day-4 components.

### 2026-12-15 — Day 4, stage 1: diagnosis-input file and FDR item adapter (D79, D80)

**Added**
- `followup/analysis/build_diag_inputs.py`: writes `diag_inputs.jsonl` (`{"id", "input": diagnosis_input(...)}` for every development frame unit; sheet IDs from the private `id_key.csv` files for the 60 items, `F####` in SHA-256(key) order for the rest; no unit key or call ID) and `dev_ids.txt`; prints counts and input-set hashes (same definition as E129). Development data only.
- `followup/fdr/fdr_rules.py`: `fdr_diagnose_item` (FDR rules fed from the method input item, base path `''`); the raw-record adapter and the vendored analyzer are unchanged.
- `followup/fdr/fdr_parity.py`: item adapter vs raw adapter on every development frame unit (category, operation, route flags, r2b flag); counts only; exit 1 on any difference.
- Tests: `test_build_diag_inputs.py` (4), `test_fdr_parity.py` (3). Python `followup/analysis` 102 OK, `followup/fdr` 17 OK.

### 2026-12-15 (morning) — D80 FINAL; loader real-data evidence (E129); Day-4 design note

**Added**
- `docs/DECISIONS.md`: D80 (follow-up method definitions, sampling and invalid-sample rules, forced label f(S), hybrid routing with no fall-through from the decisive branch, H2 tie order, development operating-point procedure; majority class labelled an in-sample development baseline), FINAL (owner, 15 Dec 2026, 09:57 IST), with its full wording and a status-history row.
- `docs/RESEARCH_LOG.md`: E129 (authored-assertion loader on real development data: 745/745 and 60/60, 0 failures; input-set hashes).
- `docs/proposals/2026-12-14_day4_methods_design.md` (approved Day-4 design: data flow, components, run sequence, tests).

**Changed**
- `followup/protocol/SEPARATION_AUDIT.md`: item 6 complete (real data, E129).
- `docs/PROJECT_STATUS.md`: current stage and next task.

### 2026-12-14 (evening) — one-off real-data check of the authored-assertion loader (before Day 4)

**Added**
- `followup/analysis/check_authored_dev.py`: runs `authored_assertions.load_calls` on the development `calls.jsonl` and `diagnosis_input` on all first episodes of the development run (745-unit frame) and on the development items given by key files (40 + 20). Prints aggregate counts and hashes only (failures by message class with numbers removed, anchor-field coverage by assertion type, guard violations, input-set SHA-256, input file SHA-256s); refuses non-Dolibarr data; exit 1 on any join failure, leak stop or guard violation. Run by the owner in WSL (separation-audit item 6, real-data part).
- `followup/analysis/test_check_authored_dev.py` (6 synthetic tests, including a no-content-printed test). Python `followup/analysis` 98 OK, `followup/fdr` 14 OK.

### 2026-12-13 (night) — §4.6 part 2: authored-assertion loader and SC rules (design rev. 3, owner-approved 22:23 IST)

**Added**
- `docs/proposals/2026-12-13_SC_rules_design.md` (revision 3; approved by the owner 13 Dec 2026, 22:23 IST).
- `followup/analysis/authored_assertions.py`: whitelist-only loader of authored assertion fields from `calls.jsonl` (reads `callId` as join key, `project` as development-only guard, `response`; emits only `type, op, path, name, value, left, right` per executed assertion), join checks, identifier redaction, stop-pattern leak check, `authored_fingerprint()` (`dc323540…98e9d`), `diagnosis_input()` = `{item: method_item, authored}` (D79).
- `followup/analysis/test_authored_assertions.py` (21 tests: canary record, exact keys, development-only guard, join checks, redaction, leak stop, pinned fingerprints; sheet whitelist fingerprint `a68e4e03…461c47` unchanged).
- `system/src/main/java/restdd/diagnose/` (new package): `ScEngine` (SC-S1–S3, SC-B1–B6, PV; P1–P4), `ScResult`, `ScInput` (Java-side input whitelist), `RouteMatcher` (§7 matching rule on the executed request; UNMATCHED/AMBIGUOUS), `SchemaPath` (path walk, L1 check).
- `system/src/main/java/restdd/dsl/ContractChecks.java`, `system/src/main/java/restdd/exec/AssertionSemantics.java`: public delegation to `StaticValidator.checkValue`/`scalarProblem` and `AssertionEvaluator.apply` (no behaviour of their own; no existing class changed).
- `system/src/test/java/restdd/diagnose/ScEngineTest.java` (69 tests: one positive and one negative fixture per rule row, edge cases, no-unique-operation pairs, routes, input whitelist, one test through `SpecNormaliser`). Java total 152.

**Changed**
- Design rev. 3 wording (owner, 14 Dec 2026, 15:36 IST, option A): SC-B6 fires only for an explicitly documented 2xx; the contradictory "range/default-documented status → EVIDENCE" phrase removed; D78 #10 reworded; D78 #13 added (reporting only: P1–P3 null when SC-S3 fires).

**Fixed (before commit)**
- SC-B4 CONTRA entailment used type subsumption instead of overlap (asserted integer vs documented number was wrongly decisive); regression test `b4ContraIntegerVsNumberFiresNotDecisive`.

**Docs (stage 3)**
- `followup/protocol/DEVIATIONS.md`: DEV-3 (SC-B2 decisive for `exists` only), text as approved.
- `docs/DECISIONS.md`: D78 (SC-rule clarifications #1–#13, B1–B3) and D79 (identical `{item, authored}` input for all seven methods), both FINAL; status-history rows.
- `followup/protocol/SEPARATION_AUDIT.md`: item 6 (diagnosis-input loader; fingerprint and canary evidence; real-data run pending).
- `docs/RESEARCH_LOG.md`: E128. `docs/ARCHITECTURE.md`: follow-up diagnosis components. `docs/PROJECT_STATUS.md`: current stage and next task.
- Unchanged: `followup/protocol/PROTOCOL.md`, guide v2, the main experiment (`freeze-v1`), `README.md` (no setup or usage change).

### 2026-12-13 (afternoon) — Podman/nocodb base URLs in the extractor (E127); Z's guide issued

**Added**
- `followup/analysis/test_base_urls.py` (3 tests over the three configured targets; synthetic records; base URLs read from the config files).

**Changed**
- `followup/analysis/evidence.py`: `BASE_URLS` now covers Podman (`http://127.0.0.1:8082/v4.0.0` and server root) and nocodb (`http://localhost:8090`), per protocol §6.4. Development builds byte-identical (E127).
- `followup/guide/Z_QUESTION_LOG.md`: guide sent to Z 13 Dec 11:55 IST (WhatsApp), opening confirmed 12:00 IST, no earlier version sent.
- RESEARCH_LOG E127; PROJECT_STATUS.

**Tests:** Python `followup/analysis` 71 (68 + 3), `followup/fdr` 14; Java `mvn test` 83; all pass. No Java code changed.

### 2026-12-13 (11:47 IST onwards) — D73 B+ applied (DEV-1); DEV-2; D77 FINAL

**Added**
- `followup/protocol/DEVIATIONS.md` (the protocol's §10 deviation log): DEV-1 held-out titles (D73 B+), DEV-2 `x-nullable` correction. `PROTOCOL.md` unchanged.
- `followup/analysis/test_d73_heldout.py` (19 tests: masking, parity regression, guard, leak report, CLI).

**Changed**
- `followup/analysis/evidence.py`: `mask_title_heldout`, `item_title`, `method_item` (the only builder of method inputs; always masked), `leak_counts`, `heldout_stop`, `STOP_PATTERNS`, `HELDOUT_TITLE_NOTE`. Development builds byte-identical.
- `followup/analysis/build_sheets.py`: `--heldout` mode; development mode refuses non-Dolibarr units.
- DECISIONS D73 (FINAL for held-out, B+), D77 (FINAL, synthetic-only limitation); RESEARCH_LOG E125 (three separate FDR claims), E126; PROJECT_STATUS.

### 2026-12-13 (later) — FDR verification (E125); §4.6 part 1 (E126); test counts (E124)

**Added**
- `followup/fdr/`: `vendor/error_analyzer.py` (unchanged, hash-pinned), `vendor/LICENSE` (MIT), `vendor/SOURCE.md`, `fdr_rules.py`, `rule_table.py`, `verify_fdr.py`, `test_fdr.py` (14 tests), `out/fdr_verification_dev.json`.
- `system/src/test/java/restdd/dsl/ContractCoverageTest.java` (14 tests; test only, no main code change).

**Changed**
- Documentation: RESEARCH_LOG E124–E126; DECISIONS D77 (PROPOSED); PROJECT_STATUS.

**Not changed**
- Protocol, guide v2, FDR_FIDELITY.md, main-experiment code.

### 2026-12-13 — D73 held-out title options (E123); Z's guide package prepared

**Added**
- `docs/proposals/2026-12-13_D73_heldout_titles.md`: options A, B, B+ (recommended), C; leak risks; effect on protocol and paper.
- `followup/analysis/title_arm_check.py` (aggregate per-arm title counts; development data only, refuses non-Dolibarr keys) and `test_title_arm_check.py` (3 tests; suite 49 OK); output `followup/analysis/out/d73_title_arm_dev.json`.
- `followup/guide/Z_QUESTION_LOG.md`: issue record and question log for the third annotator (D71); issue fields TBD.

**Changed**
- Documentation: RESEARCH_LOG E123; DECISIONS D73 (options prepared; status unchanged, owner to decide) and a §5 history row; PROJECT_STATUS.

**Not changed**
- Protocol, guide v2 (frozen), `evidence.py`, `build_sheets.py`, system code. No held-out record was read.

### 2026-12-12 — Stream-3 labels and agreement; consensus on all 60 development items (E121, E122, D75)

**Added**
- `followup/labels/dev-stream3-v2/`: `labels_annotator1.xlsx`, `labels_annotator1.csv` (derived), `labels_annotator2.csv`, `SHA256SUMS` (byte-identical to the files frozen by hash).
- `followup/analysis/xlsx_to_csv.py` (deterministic .xlsx → CSV for annotator label files) and `followup/analysis/consensus_xlsx_to_csv.py` (same rules, 12 consensus columns; calls `xlsx_to_csv.py` unchanged).
- `followup/analysis/out/dev_agreement_v2_stream3.json` (agreement on the 20 stream-3 items; gate passed).
- `followup/labels/dev-consensus-v2/`: `consensus_dev60.xlsx`, `consensus_dev60.csv` (derived), `consensus_dev60_readings.md`; three lines added to `SHA256SUMS`.

**Changed**
- Documentation: RESEARCH_LOG E121 (label freeze, conversion, agreement, consensus pack) and E122 (60-item consensus check, one key-evidence mismatch in S2854 reported and kept as recorded); DECISIONS D75 PROVISIONAL → FINAL; PROJECT_STATUS.

**Not changed**
- Guide v2, protocol, `agreement.py`, system code; the pre-discussion labels (`dev-v1.1/`); `consensus_dev6.csv`.

### 2026-12-11 — Guide v2 frozen and tagged; stream-3 sheets issued (E120, D75)

**Changed**
- `followup/guide/ANNOTATION_GUIDE_v2.md`: status line only (DRAFT → FROZEN); SHA-256 `d42170d9…` → `6d5b0637…`. Tag `followup-guide-v2`.
- Documentation: DECISIONS D75 (freeze, issue, owner's conditions); RESEARCH_LOG E120 (sequencing, freeze record, scans, test counts by suite, issue package); PROJECT_STATUS.

**Not changed**
- Guide text other than the status line; guide v1.1; protocol; code; labels; consensus file.

### 2026-12-11 — Stream-3 draw; 20 fresh development sheets built, not issued (E119, D76)

**Added**
- Nothing in the repository: the stream-3 key files stay git-ignored (D69); the sheet package is in `restdd-repo\followup\day3-stream3-sheets\` (not committed; it contains sheet content and is not yet issued).

**Changed**
- Documentation: RESEARCH_LOG E119 (input hash, stream-2 control, stream-3 fingerprints, sheet-set fingerprint, leak scan); DECISIONS D76 PROPOSED → PROVISIONAL (owner chose A: minimum 2 per stratum, n = 20); PROJECT_STATUS.

**Not changed**
- Code (`656da2a`), guide v2 (not frozen, issued or tagged), protocol, labels, consensus file.

### 2026-12-10 — Consensus on the 6 discussed development items (E118)

**Added**
- `followup/labels/dev-consensus-v2/consensus_dev6.csv` (agreed labels and key evidence for S3215, S5365, S8720, S6089, S9234 and S3370; byte-identical to the owner's file, SHA-256 `8714ed45…5c32`) with `SHA256SUMS`.

**Changed**
- Documentation: RESEARCH_LOG E118; PROJECT_STATUS.

**Not changed**
- Pre-discussion labels, guide v2 (still not frozen, issued or tagged), protocol, D75/D76 status.

### 2026-12-09 (Day 3, continued) — Guide v2 approval recorded (D75); stream-3 tooling (D76); consensus pack

**Changed**
- `followup/analysis/evidence.py`: `allocate()` takes the per-stratum minimum as an argument. It raises an error if the minimums exceed n or the total differs from n. Before, the D72 rule silently gave 27 items for n = 20 over 7 strata.
- `followup/analysis/dev_sampler.py`: new option `--min-per-stratum` (default 3, so stream 2 is unchanged).
- `followup/analysis/build_sheets.py`: new option `--exclude-ids`, so a second sheet batch never reuses issued sheet IDs. Without it, a 20-item batch would get the first 20 IDs of the 40 issued sheets.
- `followup/analysis/test_evidence.py`: 3 new tests; 46 pass with `unittest`.
- Documentation: DECISIONS D75 PROPOSED → PROVISIONAL (second reviewer: approve as drafted; no b2 revision; v2 not frozen, issued or tagged); D76 PROPOSED; RESEARCH_LOG E117; PROJECT_STATUS.

**Fixed**
- CHANGELOG (entry below) and RESEARCH_LOG E116: test count "44" corrected to "43 (unittest)".

**Not changed**
- Guide v2 file (byte-identical to the approved text `d42170d9…`), guide v1.1, protocol, frozen labels, frozen experiment. No stream-3 draw was made. The consensus pack for the 6 items is delivered to `restdd-repo` and not committed.

### 2026-12-09 (later) — Guide v2 DRAFT revised after the friend's review (E116)

**Added**
- `followup/analysis/section4_leak_scan.py` (leak scan whose terms come only from the extracted protocol §4) and `test_section4_leak_scan.py` (3 tests; 43 in total pass with `unittest`. *Corrected 9 Dec 2026: this entry first said 44; pytest reports 44 because it also collects the helper `test()` in `test_evidence.py`, which is not a test.*)

**Changed**
- `ANNOTATION_GUIDE_v2.md` (still DRAFT, not issued): synthetic `GET /orders/{id}` path parameter typed; a5 rationale; setup-error wording in the expected-rejection rule (A2 only for "nothing found"; non-JSON body unprescribed); status line.
- Documentation: RESEARCH_LOG E116; DECISIONS D75 amended (still PROPOSED).
- Not changed: guide v1.1, protocol, examples b2 and b3, frozen experiment.

### 2026-12-09 — Day-3 development agreement (E115); guide v2 proposed (D75)

**Added**
- `followup/analysis/agreement.py` (two-annotator raw agreement, Cohen's κ, Gwet's AC1, per-category specific agreement, prevalence and bias indices, bootstrap CIs; fine and coarse scales; `--aggregate-only` for held-out use) and `test_agreement.py` (7 tests).
- `followup/labels/dev-v1.1/`: the two frozen pre-discussion development label files with `SHA256SUMS`; `followup/analysis/out/dev_agreement_v1.1.json`.
- `followup/guide/ANNOTATION_GUIDE_v2.md`: **DRAFT, not issued** (D75 PROPOSED); leak scan 0 hits.

**Changed**
- Documentation: RESEARCH_LOG E115; DECISIONS D75 (PROPOSED); PROJECT_STATUS (stage, Day-3 row, next task).
- Not changed: protocol, guide v1.1, frozen experiment, sheets.

### 2026-12-08 (evening) — Day-2 development sheets issued (E114)

**Added**
- 40 development annotation sheets, combined file, per-annotator label CSVs and annotator README delivered to `restdd-repo\followup\day2-dev-sheets\` (not committed to git: they are run outputs; the code that builds them is).

**Changed**
- Documentation: RESEARCH_LOG E114; PROJECT_STATUS (Day 2 row, next task). `de6bcd6` confirmed on GitHub.
- Not changed: protocol, guide, frozen experiment, code.

### 2026-12-08 — WSL verification complete (E112, E113)

**Fixed**
- `exclusion_check.py`: wrong key-format assumption in the two named-test checks (found by the owner's WSL run); added a format control and a negative test; closed unclosed files. 33 tests.

**Changed**
- Sheet starting-state line now ends with the same-suite sentence (owner-approved, D72 (6)); D72 promoted to PROVISIONAL. Trial sheet-set fingerprint of the 40 development sheets with original titles: `92e865be8d77863350a90842f0edcbbccb9bd2e0a74050d1ba31f947b7568c71`.
- Documentation: RESEARCH_LOG E112, E113; DECISIONS D72 part (5); PROJECT_STATUS next task; annotator roles recorded (owner = annotator 1, friend = annotator 2).
- Not changed: protocol, guide, frozen experiment. Nothing committed.

### 2026-12-07 (evening) — Owner decisions, documentation audit fixes, title masking, exclusion checker

**Added**
- `mask_title` / `catalogue_terms` in `followup/analysis/evidence.py` and `--mask-titles` in `build_sheets.py` (default OFF; every change logged); `followup/analysis/exclusion_check.py` and tests (32 tests in total).
- DECISIONS D73 (titles), D74 (working copy); D72 amended. RESEARCH_LOG E111.

**Changed (documentation only; no protocol, guide, frozen-experiment or result change)**
- PROJECT_STATUS: new block "Where things stand (7 Dec 2026)"; the three 22–23 Nov blocks relabelled as historical (text kept); next task updated.
- README (current status, `followup/` row, test command), CLAUDE.md (file map: `followup/`), PROJECT_OVERVIEW (follow-up paragraph, file row).
- `followup/protocol/DAY1_RECORD.md`: dated annotation appended (the Day-5 run is not on GitHub); nothing above it changed.
- DECISIONS §5 status log: D72, D73, D74 rows.
- Not changed: PROTOCOL, guide, SEPARATION_AUDIT, EXPERIMENT_PROTOCOL, ARCHITECTURE. Nothing committed.

### 2026-12-07 — Follow-up Day 2: development sampler, whitelist extractor/renderer, leak scan

**Added**
- `followup/analysis/evidence.py` (σ, anchor, whitelist extractor, renderer, leak scan), `dev_sampler.py`, `build_sheets.py`, `test_evidence.py` (23 tests, all pass).
- Development sample of 40 Dolibarr items drawn once (stream 2); fingerprints in RESEARCH_LOG E110. Key and sheet files stay out of git (`followup/analysis/out/`).

**Changed**
- DECISIONS D72 (PROPOSED), RESEARCH_LOG E110, PROJECT_STATUS updated. SEPARATION_AUDIT items 2 and 5: tooling exists, not ticked (they apply to the issued sheets).
- Not changed: protocol, guide, EXPERIMENT_PROTOCOL, ARCHITECTURE, README.

### 2026-12-07 — Third annotator confirmed

**Changed**
- `followup/protocol/SEPARATION_AUDIT.md`: item 4 DONE (third annotator Z; written confirmation received and kept by the owner, not committed).
- DECISIONS: D71 added. PROJECT_STATUS updated. Not changed: protocol, guide, RESEARCH_LOG (no new evidence), EXPERIMENT_PROTOCOL, ARCHITECTURE, README.

### 2026-12-07 — Annotation guide v1.1; separation-audit item 1 closed

**Changed**
- `followup/guide/ANNOTATION_GUIDE_v1.md` → v1.1: example b2 reworded to the meaning of A3 (no literal-search cue); label unchanged; leak scan 0 hits.
- `followup/protocol/SEPARATION_AUDIT.md`: item 1 DONE (owner's decision after two independent AI leak checks).
- DECISIONS: D70 added. RESEARCH_LOG: E109 (both checks, resolution, five clarity points for the Day-3 review). PROJECT_STATUS updated (third annotator agreed; confirmation pending).
- Not changed: protocol (§2.5 keeps the v1 example wording for history), EXPERIMENT_PROTOCOL, ARCHITECTURE, README.

### 2026-12-07 — Follow-up protocol freeze (owner-delegated review)

**Changed**
- `followup/protocol/PROTOCOL.md`: Revision 9.1 FROZEN; changes marked [Freeze review]: freeze-review status line; the file governs from the freeze; S2 wording in §2.4 aligned with example g2; third-annotator fallback (§2.6, §6.1); development frame = Dolibarr Day-5 run (§3); sampling seed 20261207 with streams and draw procedure (§6.2, §6.3 (7), §6.4); ledger bullet for the 7 Dec count (§9); go/no-go A met and limitation wording (§10).
- `followup/guide/ANNOTATION_GUIDE_v1.md`: frozen; step 3 S2 wording aligned with the S2 definition and example g2 (leak scan rerun: 0 hits).
- `followup/protocol/DAY1_RECORD.md`: approved; audit-file row corrected (8 keys, not 9; union 250 unchanged); §6 items resolved.
- `followup/protocol/FDR_FIDELITY.md`, `SEPARATION_AUDIT.md`: approved / frozen status; new guide hash; third-annotator deadline and fallback.
- DECISIONS: D68 PROPOSED → PROVISIONAL; D69 (owner-delegated freeze decisions) added. RESEARCH_LOG: E108 (freeze review); ledger row (7 Dec aggregate count). PROJECT_STATUS updated.
- Not changed: EXPERIMENT_PROTOCOL (frozen experiment), ARCHITECTURE, README.
- Committed by Claude in a clean clone (owner's request, 7 Dec 2026, 01:22 IST); tag `followup-protocol-v1`. Claude's push was refused by the session proxy (HTTP 403, not retried); the owner pushes from WSL via a git bundle. Key files (`frame_units.txt`, `exclusions.txt`, `exclusion_sources.txt`) not committed (git-ignored; fingerprints only).

### 2026-12-06 — Follow-up study Day 1 (uncommitted; awaiting owner review)

**Added (branch `followup-diagnosis`, new folder `followup/`)**
- `followup/analysis/frame_verify.py`: frame verification and exclusion audit over the held-out archive (aggregates only). Outputs in `followup/analysis/out/`: `frame_summary.json` (aggregates); `frame_units.txt` and `exclusions.txt` (keys; to stay out of git).
- `followup/analysis/guide_leak_scan.py`: separation-audit scan of the annotation guide.
- `followup/analysis/power/` (`simlib.py` unchanged; `sim4.py`; `null_check.py`; `sim4_results.txt`, `null_check_results.txt`): power rerun with the verified N_h and 10,000 permutations, and the declared type-I check.
- `followup/protocol/PROTOCOL.md` (Revision 9.1 = Revision 9 + Day-1 results), `DAY1_RECORD.md`, `FDR_FIDELITY.md`, `SEPARATION_AUDIT.md`; `followup/guide/ANNOTATION_GUIDE_v1.md`.
- RESEARCH_LOG: E107; two contamination-ledger rows (follow-up design exposure; Day-1 scripts). DECISIONS: D68 (PROPOSED). PROJECT_STATUS updated. EXPERIMENT_PROTOCOL: not changed (the frozen experiment's protocol; the follow-up has its own protocol in `followup/protocol/`).

### 2026-12-06 — Paper draft 4 committed; follow-up study approved (D67)

**Changed**
- Paper draft 4 (`paper/main.tex`, `paper/OUTLINE.md`) and the documentation edits of 4–5 Dec 2026 (E104–E106, draft 3/4 notes, future-directions note) committed on `t11-analysis` at the owner's request, separately from the follow-up work.
- `docs/paper/ANALYSIS_PLAN_failure_profile.md` committed with status SUPERSEDED by D67 (never run).

**Added**
- DECISIONS: D67 (follow-up study; protocol Revision 9 approved for freezing subject to the Day-1 checks). The protocol text is held in the claude.ai Project until the Day-1 freeze commit; follow-up work continues on branch `followup-diagnosis`.

### 2026-12-05 — Paper draft 4 (approved revision plan; committed 6 Dec 2026)

**Changed (`paper/main.tex`)**
- "pre-registered" (5×) → "pre-specified" / "pre-specified, frozen protocol" (no public registry was used; the protocol was frozen as git tag `freeze-v1`).
- Planned versus exploratory analyses listed explicitly in Experimental Design; explanations in Discussion and Conclusion worded as possible explanations.
- Abstract, Introduction and Conclusion framed around the investigation of detection, oracle validity and adherence; RQ1/RQ2 kept first.
- Threats: per-defect exposure under D64 (E105); shared model family between the drafting/validation assistant and the AI reviewers/coders; no conventional (non-LLM) baseline; nocodb accounting consolidated in the Reproducibility subsection.
- New "Data Availability" section; "Use of AI Tools" replaced by an IEEE-style Acknowledgment disclosing AI use (owner-approved).
- To stay within 6 pages: Table VII (adherence, non-trivial assertions) and Table II (defect accounting) folded into text with the same numbers; "What would be needed" merged into the Conclusion; Related Work, Approach, Scale and Reliability shortened; Fig. 2 at 85% width.
- RESEARCH_LOG: E105.

### 2026-12-04 — Paper draft 3 after the co-author review (committed 6 Dec 2026 together with draft 4)

**Changed**
- `paper/main.tex`: abstract states that only Podman yielded validated defects, that both primary detections are one test and that #20375 was judged Unrelated; "negative" replaced by "insufficient to establish or rule out an effect"; four contributions rewritten; primary vs secondary outcome explained; per-defect table (Table V) and screening-outcome figure (Fig. 3) added; new subsection "Benchmark Reproducibility Findings"; fixed-version failure profile and strategy adherence discussed separately; Threats to Validity rewritten (sample and power, second project, unequal selection under D64, failed gates G2 and D45, same-family AI reviewers and coders, two-group κ, infrastructure errors as non-detections, attribution error); cautious conclusion. 7 pages including references.
- RESEARCH_LOG: E104 (SHA-256 of the raw evidence archive).
- Draft 3.3 (5 Dec 2026), after reviewing a published departmental paper for format: author block set up in the Vel Tech format with four placeholder slots (names and e-mails to be added by the authors; layout already accounts for them); frozen configuration moved from prose into Table I (values from FREEZE_MANIFEST and pom.xml); "Contributions" made a subsection; to stay within 6 pages, the catalogue examples, the subject/validation description (now pointing to the reproducibility subsection), the nocodb reasons in Results (same), the Benchmarks paragraph, the contribution items, one Discussion paragraph and the abstract's first sentence were shortened. No result, number, limitation or disclosure removed.
- Draft 3.2 (5 Dec 2026), 6-page limit set by the owner: candidate-funnel figure removed and its exploratory stages added to Table III; pipeline figure made compact; case-study paragraph merged into "What the two detections are"; repeated passages in Discussion (reproducibility), Threats (gate figures) and Reviewer verdicts shortened. No content, number or disclosure removed. Now 6 pages including references.
- Final corrections after the second co-author review: Table I header "Structurally valid tests"; Reliability states the recomputation was the project's own audit script, not an external researcher; nocodb sensitivity analysis labelled exploratory throughout (text and Table II); Table III caption and Table IV note state that C's two candidates are one test; Execution scope states that selected-suite counts differ between arms; OUTLINE page count (7) corrected.

### 2026-12-04 — Prior-art recheck and verified references (E103)

**Changed**
- `paper/refs.bib`: all entries completed and verified from primary pages (no `todo` left); added ARMeta and Yang et al. (ASE 2024).
- `paper/main.tex`: Fig. 1 candidate funnel added (now 6 pages); positioning sentence reworded to cite the focused search; ARMeta in Related Work; Yang et al. in Discussion.
- RESEARCH_LOG: E103; §5 update (the focused check is done and rechecked; database-level search still not done).
- Held-out report (Docs artifact): "five fix commits" corrected to "12 commits for five defects" (E102).

### 2026-12-04 — Paper draft 1 (IEEEtran)

**Added**
- `paper/main.tex` (full first draft, all sections, 5 pages), `paper/refs.bib` (only references recorded in RESEARCH_LOG; incomplete entries carry a `todo` field), `paper/OUTLINE.md` (outline, evidence map, open items). Every number has a source comment (RESULTS_AUDIT section, E-entry or decision). Build: `cd paper && latexmk -pdf main.tex` (needs `texlive-publishers`); build outputs are git-ignored.

- `docs/paper/figures/`: figures A–D (candidate funnel, screening outcomes, adherence with Wilson intervals, R-T4) as PNG/PDF with CSV data and `make_figures.py`.

**Changed**
- RESULTS_AUDIT: prompt-length difference corrected to 23–27%.

### 2026-12-04 — Independent audit of the held-out results (E102); paper title (D66)

**Added**
- `analysis/audit/heldout_audit.py`: independent recomputation of all held-out results from the owner's raw records (no project analysis code imported); output `docs/paper/audit/heldout_audit.json` (aggregates only).
- `docs/paper/RESULTS_AUDIT.md`: consolidated, traceable results; audit verdict (0 numerical mismatches); record inconsistencies; honest assessment; evidence package for the paper.
- RESEARCH_LOG E102; DECISIONS D66 (paper title).

**Changed**
- PROJECT_OVERVIEW title (D66). RESEARCH_LOG E94 (commit count) and E100 (C − A) annotated, not rewritten.

### 2026-12-03 — Held-out A4 adherence (E101)

**Added**
- RESEARCH_LOG E101: held-out adherence (both coders agree): Podman B 48.3%, C 33.3%; nocodb B 36.7%, C 25.0%; κ 0.79 / 0.78. Descriptive.

### 2026-12-03 — Held-out confirmatory analysis (E100)

**Added**
- RESEARCH_LOG E100: pooled analysis — no Holm-significant RQ1/RQ2 result on either outcome (primary RQ2 C−B mean D 0.02, p 0.50; secondary 0.01, p 1.0); nocodb sensitivity unchanged. Deviation noted: INFRA_ERROR suites counted 0 (no redeploys). Owner report (decisions before the paper) linked.

**Changed**
- E99 and §14: the nocodb sensitivity set has four defects (2776 failed X6; 1756 is not primary), not five.

### 2026-12-03 — nocodb execution and X6 (E99)

**Added**
- RESEARCH_LOG E99 (nocodb: 2.33 h; no screening candidate in any defect; X6 not established / fail; primary analysis on 20 Podman defects, nocodb sensitivity); ledger entry; §14 row.
- `validator_record.py analysis-csv --accept-x6 pass,not-established` for the sensitivity analysis.

### 2026-12-03 — nocodb mirror: pin the benchmark's commits

**Added**
- `check_shas.py --project nocodb [--fetch] [--pin]`: checks the benchmark's buggy and patched nocodb commits in the local mirror, fetches missing ones by SHA, and pins each as `refs/heads/restdd-pin/<sha>`, because a clone copies branches and tags only — a commit reachable only from a pull-request ref was missing from the benchmark's clone ("git checkout d6b01988…" failed, 3 Dec 2026). `nocodb_mirror.sh setup` no longer prunes when it refreshes an existing mirror (`--prune` deleted the pins).

### 2026-12-03 — nocodb X6: step timeouts retried; local mirror of the nocodb repository

**Fixed**
- `run_heldout.py`: a step that exceeds its time limit is logged (exit -9, "timed out") and raised like any failed step, so the checkout retries apply; before, the timeout ended the X6 pass (nocodb#1981 patched, 1,800 s, 3 Dec 2026). Test added (10 pass).

**Added**
- `scripts/heldout/nocodb_mirror.sh setup|remove`: one local mirror clone of the nocodb repository (retries) and a git `insteadOf` redirect, so the benchmark's per-version clone reads it locally; removed after X6. Benchmark code and versions unchanged.

### 2026-12-03 — nocodb readiness check for 0.204

**Fixed**
- `nocodb_start.sh` and `nocodb_reset.sh` wait for `/api/v1/db/meta/nocodb/version` **or** `/api/v1/version`: nocodb 0.204.0 (nocodb#7535) no longer serves the old path (404), so the start step timed out although nocodb was up. Probed on the running 0.204.0 container: the fixture's v1 endpoints still exist (signup 400, me 200, projects 401). The nocodb execution stopped there after the first four defects; it resumes with `--from nocodb#7535`.

### 2026-12-01 — nocodb X6: retry the benchmark checkout

**Fixed**
- `run_heldout.py --x6-only`: the benchmark's nocodb checkout (a full clone of the nocodb repository) is retried up to three attempts; the first X6 pass stopped at nocodb#1866 patched after a network timeout mid-clone ("RPC failed; curl 56", 1,085 s). Resume with `--from`. Execution deployments pull the version's image first, up to three attempts (`pull` step).

### 2026-12-01 — nocodb generation checked (E98)

**Added**
- RESEARCH_LOG E98 (nocodb generation 1,890/1,890, CHECK OK; D64 selection 5.9%; one defect with no selected suite); EXPERIMENT_PROTOCOL §8 measured nocodb selection.

### 2026-11-30 — Pipeline readiness for nocodb and the pooled analysis

**Added**
- `validator_record.py analysis-csv --project P --work W [--project … --work …] --out defects.csv`: the primary-analysis defects (eligible, X6 pass, primary) for `build_y.py`, with the excluded ones and their reasons printed.

**Changed**
- `run_heldout.py`: the nocodb `token` step's output is never written to `execution-log.jsonl` ("(token hidden)").
- RESEARCH_LOG E97: deviation noted — the AI reviewers' web-search toggle and effort setting were not checked for Podman (incognito, prompt forbids web search); set explicitly for nocodb.

### 2026-11-30 — Podman AI review and unblinding (E97)

**Added**
- RESEARCH_LOG E97: two AI reviewers (κ 1.0); unblinded Podman result — primary A 0 / B 0 / C 2, secondary A 0 / B 0 / C 1 (of 20 defects); verdict-file checksums.

### 2026-11-30 — Podman attribution (E96)

**Added**
- RESEARCH_LOG E96: Podman export (20 defects), 2 surviving candidates (2 defects), both Attributed; 2 evidence groups; mapping closed until the AI review.

### 2026-11-30 — Podman X6 final (E95)

**Fixed**
- `validator_record.py set` accepts options before the `key=value` fields (`parse_intermixed_args`); the documented call order failed with "unrecognized arguments".

**Added**
- RESEARCH_LOG E95: Podman X6 final — 20 pass, 2 fail (17204, 19159), 1 X7.

### 2026-11-30 — Podman execution finished; X6 review (E94)

**Added**
- `scripts/heldout/x6_rerun.py` (validator): adapted X6 re-probes from private probe files on freshly deployed buggy and patched versions; outputs private.
- RESEARCH_LOG E94 (execution 7.65 h measured; X6 rule; interim verdicts 10 pass, 1 fail, 11 adapted) and ledger entry; EXPERIMENT_PROTOCOL §8 measured time and §14 row (X6 adaptation rule).

### 2026-11-30 — X6 review bundle

**Added**
- `scripts/heldout/x6_bundle.py` (validator, post-freeze): one private file (mode 600, `~/restdd-validator`) with each defect's README triggering-behaviour section and its buggy/patched X6 probe outputs, for the validator's X6 verdicts. Prints counts only.

### 2026-11-30 — Held-out driver: resume and missing-commit check

**Added**
- `scripts/heldout/check_shas.py` (validator): checks, with the benchmark's own lookup, that each eligible Podman defect's buggy and patched commits exist in the clone inside `Ubuntu-24.04`; `--fetch` fetches a missing commit by SHA from origin. Prints present/missing only. Reason: podman#17763's patched commit was not fetched by the benchmark's `git fetch --all --tags` ("reference is not a tree"), which stopped the execution after 10 of 22 defects.
- `run_heldout.py --from DEFECT` (resume in sorted order; `run-suites` already skips suites recorded under a label).

### 2026-11-30 — Held-out driver: readable stdin for subprocesses

**Fixed**
- `run_heldout.py` and `x6_probe.py` pass `stdin=DEVNULL` to every subprocess. Under `nohup`, stdin was an unreadable file and `wsl.exe` failed at the preflight ("read failed 9: Bad file descriptor"); the first Podman execution start stopped there, before any defect step (the failed preflight stays in `execution-log.jsonl`). 8 driver tests pass.
- `run_heldout.py` defaults for the benchmark copy inside `Ubuntu-24.04`: `/home/imran123/Defects4REST` and `/home/imran123/d4r-env/bin/defects4rest` (found on the owner's machine; the X5 setup of E37). README updated.
- `pkill -f '^(/usr/(local/)?bin/)?podman system service'` (anchored to the start of the process command line; the first fix `[p]odman…` still matched the service step's own shell, which also contains the start command — third start, after the buggy build succeeded): the plain pattern also matched the `bash -lc` running it, so the shell killed itself and the first deploy step exited with no output (second start, 30 Nov 2026, before any suite ran). Test added (9 pass).
- `podman_inner.sh snapshot` keeps an existing fixture snapshot (`/root/restdd-snapshot`, from E46) instead of re-saving it: Podman 4.0-dev refused ("docker-archive doesn't support modifying existing images"; fourth start, after the buggy build and service start succeeded), and keeping it gives every version the same fixture. EXPERIMENT_PROTOCOL §14 row for these start-up fixes (no frozen item).

### 2026-11-30 — Podman generation checked (E93)

**Added**
- RESEARCH_LOG E93 (Podman generation complete: 2,475/2,475 calls; schema-valid A 99.6%, B 99.4%, C 98.3%; D64 selection 2.79%) and a ledger entry (validator endpoint file, per-defect selection counts).
- `check_generation.py --dirty-note` (an inspected and explained dirty tree is recorded, not ignored); test added (4 pass).

**Changed**
- `.gitignore`: `g1-*/` (untracked G1 output folders caused gitDirty in the Podman manifest).
- EXPERIMENT_PROTOCOL §8: measured Podman selection counts.

### 2026-11-29 — Held-out generation check

**Added**
- `analysis/stats/check_generation.py` and `test_check_generation.py` (3 tests): verifies a held-out generation run against freeze-v1 (commit, clean tree, model, decoding, s, arms, seeds, system prompt, operation list, exploration record) and that each expected call is present exactly once; reports schema failures and other per-arm counts. README usage line.

### 2026-11-29 — Held-out execution tooling (D65)

**Added**
- `scripts/heldout/run_heldout.py`, `x6_probe.py`, `validator_record.py`, `test_run_heldout.py` (8 tests).
- DECISIONS D65; EXPERIMENT_PROTOCOL §14 first row; RESEARCH_LOG E92 and a ledger entry.

**Changed**
- `analysis/stats/build_y.py`: `--outcome primary|secondary` (D62); test added (11 in `test_stats.py`).

### 2026-11-29 — `freeze-v1` pushed; Podman generation started

**Added**
- RESEARCH_LOG E91 (tag `freeze-v1` → `9ca246e1…`; friend's freeze review; Podman generation start); PROJECT_STATUS.

### 2026-11-29 — Methodology freeze `freeze-v1`

**Added**
- `docs/frozen/FREEZE_SHA256SUMS.txt`; RESEARCH_LOG E90. (A file-byte checksum list for the exploration records was removed before the tag: those records are identified by their internal `recordSha256`.)

**Changed**
- `FREEZE_MANIFEST.md` final (approval conditions, full hashes); reviewer prompt frozen as `analysis/review/reviewer_prompt.txt` (draft line removed; paths updated in DECISIONS); EXPERIMENT_PROTOCOL §13 complete and §14 opened; DECISIONS history row; PROJECT_STATUS.

### 2026-11-29 — Freeze review package

**Added**
- `docs/frozen/FREEZE_MANIFEST.md` (draft); `analysis/stats/power.py`; RESEARCH_LOG E89.

**Changed**
- EXPERIMENT_PROTOCOL §13 checklist ticked with evidence (tag pending); PROJECT_STATUS.

### 2026-11-29 — D64 approved; suite selector

**Added**
- `review.py select` (D64 execution scope: per-defect plans, selection log with reasons); 6 new tests (28 in `test_review.py`).

**Changed**
- DECISIONS D64 → PROVISIONAL with the friend's conditions and wording; EXPERIMENT_PROTOCOL §8 execution-scope amendment; PROJECT_STATUS.

### 2026-11-29 — 40-hour projection; execution infeasibility; D64 proposed

**Added**
- RESEARCH_LOG E88 and a ledger entry; DECISIONS D64 (PROPOSED); PROJECT_STATUS.

### 2026-11-29 — RESTCountries end-to-end check; 40-hour projection tooling

**Added**
- `generate --prompt-stats` (prompt sizes only, no model call); `analysis/stats/projection.py` and `test_projection.py` (2 tests).
- RESEARCH_LOG E87; README quirk (stopped `restcountries-tomcat` container).

**Changed**
- EXPERIMENT_PROTOCOL §4 (projection method); PROJECT_STATUS.

### 2026-11-29 — D63: nocodb fixture identifiers

**Changed**
- `scripts/nocodb/nocodb_setup.py`: read-only lookups add `rowId`, `viewId`, `gridId`, `viewName`, `columnName` to the nocodb fixture.

**Added**
- DECISIONS D63.

### 2026-11-29 — nocodb inventory re-check; D62 committed

**Added**
- RESEARCH_LOG E86 (nocodb inventory unchanged: 6, `278cb623…`) and a ledger entry; note in `docs/frozen/HOLDOUT_INVENTORY.md`.

### 2026-11-29 — D62 corrections (held for review)

**Changed**
- `review.py`: non-diagnostic fields → Inconclusive; normalisation + exact matching (no suffix match; equal API versions); headers in the grouping identity; missing attribution and unknown defects are errors; `inventory` command and `--expect-count/--expect-sha256` checks. `test_review.py`: 22 tests. Reviewer prompt: 40-word rationale; "a difference alone does not confirm the defect".

**Added**
- `docs/frozen/HOLDOUT_INVENTORY.md`; RESEARCH_LOG E84 (Podman exploration), E85; ledger entry.

### 2026-11-29 — D62 approved with safeguards; review tooling (held for review)

**Added**
- `analysis/review/review.py` (endpoint extraction, attribution, evidence grouping, verdict expansion) and `test_review.py` (16 tests).
- RESEARCH_LOG E82 (nocodb exploration, counts only), E83 (tooling and development check).

**Changed**
- DECISIONS D62 → PROVISIONAL with the final wording; EXPERIMENT_PROTOCOL §9 amendment (endpoint-attributed differential detection; AI-reviewed detection as secondary) and §13 note; reviewer prompt draft for evidence groups with five verdicts.

### 2026-11-29 — D61 not approved; D62 proposed (held for review)

**Added**
- DECISIONS D62 (PROPOSED), D61 → SUPERSEDED; RESEARCH_LOG E81 and a ledger entry (aggregate README-structure check); PROJECT_STATUS.

### 2026-11-28 — D60 approved; D61 proposed (held for the freeze review)

**Added**
- `analysis/review/reviewer_prompt_DRAFT.txt` (D61 draft reviewer prompt).
- DECISIONS D60 → PROVISIONAL (with the held-out A4 procedure), D61 (PROPOSED); EXPERIMENT_PROTOCOL notes; PROJECT_STATUS.

### 2026-11-28 — E80: D45 second measurement fails; escalation (D60 proposed)

**Added**
- `analysis/stats/coder_prompt_D45.txt` (the fixed coder prompt, verbatim).
- RESEARCH_LOG E80; DECISIONS D60 (PROPOSED); EXPERIMENT_PROTOCOL note; PROJECT_STATUS (STOP).

### 2026-11-28 — E79: second-round execution, G3 PASS for B and C

**Added**
- RESEARCH_LOG E79; PROJECT_STATUS.

### 2026-11-28 — E78: D59 second-round generation

**Added**
- RESEARCH_LOG E78; PROJECT_STATUS.

### 2026-11-28 — E77: second-round generation on the wrong spec (not used)

**Added**
- RESEARCH_LOG E77; DECISIONS D59, EXPERIMENT_PROTOCOL and PROJECT_STATUS point the second measurement to `dev3-dolibarr` with the R14 spec; CATALOGUES.md note on the version label.

### 2026-11-28 — D59: D45 revision round 1

**Changed**
- `Selector.task`: each slot also shows the entry's adherence rule (`Required requests:`, `Required assertion: … A status code alone does not satisfy this.`), identical for B and C.
- Catalogues B8 and C7: auth written as the step field (`"auth": "none"`, `"auth": "secondary"`) in probe and example; catalogues T8-2 (B `6de856de…`, C `b473cc39…`).
- `SelectorTest`: checks the adherence lines; parity and leakage checks cover all prompt-visible entry text (C/B 1.080).

**Added**
- DECISIONS D59; RESEARCH_LOG E75 (diagnosis, spot check) and E76; EXPERIMENT_PROTOCOL note; `docs/frozen/CATALOGUES.md` (T8-2, slot presentation, parity); ARCHITECTURE component 4; PROJECT_STATUS.

### 2026-11-28 — E74: D45 adherence gate fails

**Added**
- RESEARCH_LOG E74; PROJECT_STATUS.

### 2026-11-28 — D57 adopted

**Changed**
- DECISIONS D57 → PROVISIONAL (unchanged bars); PROJECT_STATUS.

### 2026-11-28 — E73: G3 passes; A5 per arm

**Added**
- RESEARCH_LOG E73; PROJECT_STATUS.

### 2026-11-28 — D58: two AI coders for adherence

**Added**
- `adherence.py score --two-coders` (both-agree rule, κ over all tests) with a test; DECISIONS D58; PROJECT_STATUS.

### 2026-11-27 — E72: Day-5 generation; per-arm G3 report

**Added**
- `analysis/stats/g3.py` (per-arm T1–T3 and timing) with a test; RESEARCH_LOG E72; PROJECT_STATUS.

### 2026-11-27 — D57 proposed (G3 bars) before the Day-5 runs

**Added**
- DECISIONS D57 (PROPOSED); PROJECT_STATUS (T12 approval and conditions).

### 2026-11-27 — T11: analysis scripts

**Added**
- `analysis/stats/` (`build_y.py`, `detection.py`, `assertion_quality.py`, `adherence.py`, `test_stats.py`); RESEARCH_LOG E71; EXPERIMENT_PROTOCOL §10 implementation note; README.

### 2026-11-27 — T10: verdict engine

**Added**
- `restdd.verdict` (`Verdict`, `VerdictEngine`); `verdicts` CLI; `run-suites --only` (whole-suite and isolated single-test re-runs, resumable); `VerdictEngineTest` (3), `VerdictsFlowTest` (2); RESEARCH_LOG E70; EXPERIMENT_PROTOCOL §9 implementation note; ARCHITECTURE component 8; README.

### 2026-11-27 — D56 approved with TILE

**Changed**
- `generate` default start rule TILE; DECISIONS D56 → PROVISIONAL (pre-freeze amendment, MOD figures kept); EXPERIMENT_PROTOCOL §3 amendment; RESEARCH_LOG E69 note; CATALOGUES.md allocation section; PROJECT_STATUS.

### 2026-11-27 — E69: development divergence (Div_C 34.8%)

**Added**
- RESEARCH_LOG E69; PROJECT_STATUS.

### 2026-11-27 — E68: first development selector report; C10 fix; both start rules reported

**Fixed**
- C10 multipart reading (body offered also as JSON is not multipart).

**Added**
- `Selector.Start` (MOD, TILE); `select-report` prints both with never-assigned counts; `generate --start`; tests; RESEARCH_LOG E68; DECISIONS D56(5)–(6).

### 2026-11-27 — T8: strategy catalogues, predicates and the shared selector

**Added**
- `restdd.select` (features, predicates, catalogue loader, selector, slot template); catalogues B (15), C (10), overlap table; `select-report`; `generate --arms A,B,C` with `selection.jsonl` and `--ignore-predicates` (development only); `SelectorTest` (3); `docs/frozen/CATALOGUES.md`; DECISIONS D56 (PROPOSED); RESEARCH_LOG E67.

**Changed**
- `GenerationRun.TaskProvider` receives the seed and returns the slot strategies (logged per call); ARCHITECTURE component 4; EXPERIMENT_PROTOCOL §2 note; README; PROJECT_STATUS.

### 2026-11-27 — D55: model selection closed (Qwen3 4B, E65 configuration)

**Added**
- DECISIONS D55 (deviation documented; owner-approved with three wording corrections); RESEARCH_LOG E65 manual check, E66 (Gemma formal G2), R37; EXPERIMENT_PROTOCOL §4 note, §10 A5 (per-arm R-T4 share), §12 threats.

**Changed**
- D53 → SUPERSEDED (code stays opt-in); PROJECT_STATUS current stage.

### 2026-11-26 — D54: second Qwen G2 (code and docs committed 27 Nov after the owner's review)

**Added**
- Grounding rule in `prompts/system.txt`; `model-test-report` breakdown (class counts, by method, success vs 4xx) and grounding count; DECISIONS D54; RESEARCH_LOG E64.

**Changed**
- D53 schema opt-in (`-Drestdd.d53=true`), default = the E60 schema; EXPERIMENT_PROTOCOL §6 note; PROJECT_STATUS.

### 2026-11-26 — E63: Gemma fails T2; model choice escalated

**Added**
- RESEARCH_LOG E63; PROJECT_STATUS.

### 2026-11-26 — E62: D53 first test; body-path pattern added

**Changed**
- `SuiteSchema.BODY_PATH_PATTERN` on body paths; `StaticValidatorTest.bodyPathPatternMatchesExactlyTheParsedSubset`; DECISIONS D53 amended; RESEARCH_LOG E62; PROJECT_STATUS.

### 2026-11-26 — E61: Gemma G1 and diagnostic; D53 proposed

**Added**
- `SuiteSchema.assertionSchema()` (D53: one `anyOf` alternative per assertion type); `StaticValidatorTest.answerSchemaRequiresPerTypeFields`; RESEARCH_LOG E61; DECISIONS D53 (PROPOSED).

**Changed**
- EXPERIMENT_PROTOCOL §4 output-format row; PROJECT_STATUS.

### 2026-11-26 — G2 classifier check; Gemma path

**Added**
- `restdd.llm.ModelDefaults` (decoding per model family); `generate` prints the decoding settings, accepts `--presence-penalty none`; `g1` uses the family's settings; 1 new test.

**Changed**
- RESEARCH_LOG E60 (classifier check 20/20); DECISIONS §5 D27 outcome; EXPERIMENT_PROTOCOL §6 note; PROJECT_STATUS.

### 2026-11-26 — E60: final G2 for Qwen (T4 54.9%, fail pending classifier check)

**Added**
- RESEARCH_LOG E60; PROJECT_STATUS.

### 2026-11-25 — E59: final G2 part 1 (RESTCountries); reset script works from any folder

**Fixed**
- `dolibarr_reset.sh` changes to the Dolibarr folder itself; database wait uses `mysql`. RESEARCH_LOG E59; PROJECT_STATUS.

### 2026-11-25 — E58: both development projects explored; fixture repair mode

**Changed**
- `dolibarr_fixtures.py`: product looked up by ref before creation; `--fill-missing`. RESEARCH_LOG E58; PROJECT_STATUS.

### 2026-11-25 — E57: Dolibarr re-exploration; two shape/identifier fixes

**Changed**
- `Shapes.isMapLike`: a single data-like key is a map; `Explorer.fromAnyList`: own-section lists first; fixture script tolerates PHP notices; 1 new test; RESEARCH_LOG E57; EXPERIMENT_PROTOCOL §6; PROJECT_STATUS.

### 2026-11-25 — T7 fixes after the first exploration (E56); generic Dolibarr fixture

**Added**
- `scripts/dolibarr/dolibarr_fixtures.py` (generic fixture; updates the target file's fixtures and secondary role); `Explorer.fromAnyList`/`matchingField`; 2 new tests in `ExploreTest`; RESEARCH_LOG E56.

**Changed**
- `Shapes`: map rule limited to data-like keys; non-null fields rendered first. Identifier key order (code/ref before name). `dolibarr_reset.sh` waits for the database. EXPERIMENT_PROTOCOL §6 and §9; README; PROJECT_STATUS.

### 2026-11-25 — T7 exploration; D52 adopted (E55)

**Added**
- `restdd.explore` (`Shapes`, `Explorer`, `FeatureRecord`), CLI `explore`, `ExploreTest` (5 tests); RESEARCH_LOG E55.

**Changed**
- `generate --shapes` takes a feature record and renders per-operation shapes; manifest records `featureRecordSha256`; presence penalty 1.5 by default (D52).
- DECISIONS D52 → PROVISIONAL (verified E55); EXPERIMENT_PROTOCOL §4 table and §6 implementation; ARCHITECTURE; README; PROJECT_STATUS.

### 2026-11-25 — E54; D52 proposed; optional presence penalty

**Added**
- `GenerationOptions.presencePenalty` (sent only when set; `generate --presence-penalty`); `OllamaClientTest.presencePenaltyIsSentOnlyWhenSet`; RESEARCH_LOG E54; DECISIONS D52 (PROPOSED).

### 2026-11-25 — E53 (real D49 diagnostic)

**Added**
- RESEARCH_LOG E53.

### 2026-11-24 — E52; D51 length caps in the answer schema

**Added**
- RESEARCH_LOG E52; DECISIONS D51; `StaticValidatorTest.schemaCapsTextValues`.

**Changed**
- `SuiteSchema`: `maxLength` on text values (D51); EXPERIMENT_PROTOCOL §4 configuration table; PROJECT_STATUS.

### 2026-11-24 — E51; D50 proposed; report re-scores with the current rubric

**Added**
- `StaticValidator.classify` (R-T4 class from a test's assertions); RESEARCH_LOG E51; DECISIONS D50 (PROVISIONAL: owner delegated, adopted as proposed); EXPERIMENT_PROTOCOL §4 T4 measurement.

**Changed**
- `model-test-report` re-scores every executable test with the current rubric and reports how many archived classes differ; the T4 sample shows both classes.

### 2026-11-24 — E50 (unintended old-configuration re-run); test fixed

**Fixed**
- `GenerationTest`: the fake suite uses a named-part assertion (`$[0].text`), non-trivial under R-T4; the outdated expectation had failed the owner's build.

**Added**
- RESEARCH_LOG E50.

### 2026-11-24 — D49: G2 remediation (rubric, shared-prompt rule, aligned classifier)

**Added**
- DECISIONS D49; EXPERIMENT_PROTOCOL rubric R-T4 and G2 sequence; `StaticValidatorTest.t4RubricMatchesTheManualRule`.

**Changed**
- `StaticValidator.isTrivial` = rubric R-T4 (whole-body presence/type checks and header presence are trivial).
- Shared system prompt: one rule requiring a specific body or header check per test (identical for all arms).
- RESEARCH_LOG E49 (approval note; rubric re-applied, still 10/20), PROJECT_STATUS, ARCHITECTURE.

### 2026-11-24 — G2 part 2 (E48) and T4 manual check (E49)

**Added**
- RESEARCH_LOG E48 (execution, T3, automatic T4, GPU peak) and E49 (manual T4 = 50%, G2 fails as configured; fix proposed).

### 2026-11-24 — G2 part 1 (E47); operation lists frozen

**Added**
- `docs/frozen/OPERATION_LISTS.md`, `dolibarr_cap20.txt`, `dolibarr_cap60.txt` (D47 lists and SHA-256, re-verified).
- RESEARCH_LOG E47 (generation part of the model test).

### 2026-11-24 — T6 generation and model-test tooling (branch `t6-gen`); D47 approved, D48 proposed

**Added**
- `restdd.gen`: `OperationSelector`, `GenerationRun`, `GpuMonitor`; CLI `generate`, `run-suites`, `model-test-report`; `OllamaClient.isCached`; `GenerationTest` (4 tests).
- DECISIONS D47 (PROVISIONAL, owner) and D48 (PROVISIONAL, owner: thinking mode fixed and recorded per call).
- Thinking-mode record and check per call (`ChatResult.thinkingDetected`, manifest `thinkingMode`); final generation configuration table in EXPERIMENT_PROTOCOL §4.

**Changed**
- EXPERIMENT_PROTOCOL §4 (D47, D48, model-test procedure and metric definitions), ARCHITECTURE (T6), README (generation commands), PROJECT_STATUS.

### 2026-11-24 — Podman reset verified (E46); `t5-podman` merged

**Added**
- RESEARCH_LOG E46.

**Fixed**
- Podman reset creates missing default `policy.json`/`registries.conf` at snapshot time; `wsl.exe --cd /`; versioned base URL in the Podman target.

### 2026-11-24 — Podman reset scripts (branch `t5-podman`)

**Added**
- `scripts/reset/podman_reset.sh` + `podman_inner.sh`; `scripts/targets/podman.example.json`; `scripts/targets/smoke_podman.json`.

**Changed**
- ARCHITECTURE (Podman reset), README (Podman service and reset), PROJECT_STATUS.

### 2026-11-24 — nocodb deployed and verified (E45); `t5-nocodb` merged

**Added**
- RESEARCH_LOG E45.

**Fixed**
- nocodb scripts: prefixed variables (WSL sets `NAME`); `CommandReset` health check uses HTTP/1.1; snapshot file owned by the user; restore verifies the database file before start.

### 2026-11-24 — nocodb reference deployment scripts (branch `t5-nocodb`)

**Added**
- `scripts/nocodb/nocodb_start.sh`, `nocodb_setup.py`, `nocodb_env.sh`; `scripts/reset/nocodb_reset.sh`; `scripts/targets/smoke_nocodb.json` (validated against the official spec).

**Changed**
- README (nocodb deployment, official-spec download with checksum), ARCHITECTURE (nocodb reset), PROJECT_STATUS.

### 2026-11-24 — D46 approved (review roles without outside human reviewers)

**Changed**
- DECISIONS D46: PROPOSED → PROVISIONAL (owner, 24 Nov 2026); a classmate for the 30% check remains an open option.

**Added**
- DECISIONS D46 (PROPOSED): fresh blind Claude session as reviewer 1, the owner as blind reviewer 2 (all candidates if ≤ 60, else ≥ 30%), the assistant as post-freeze validator; mapping stays on the owner's machine; reporting wording fixed.

### 2026-11-23 (night, 5) — T5 smoke tests passed; `t5-exec` merged

**Added**
- RESEARCH_LOG E44 (T5 smoke tests: Dolibarr 2/2 PASS with the reset verified identical; RESTCountries as expected; no key in saved records).

**Changed**
- `dolibarr_reset.sh`: snapshot files private to the user (umask 077, folders 700); `.gitignore` ignores snapshot folders.
- PROJECT_STATUS: T5 core done; branch `t5-exec` merged into `main`.

### 2026-11-23 (night, 4) — D45 approved; snapshot rule restated

**Changed**
- DECISIONS D45: PROPOSED → PROVISIONAL with the owner's four clarifications; EXPERIMENT_PROTOCOL: experimental snapshots only from fresh deployments; PROJECT_STATUS: Dolibarr smoke 2/2 PASS.
- `dolibarr_reset.sh`: empties the documents volume instead of removing it; a failed reset reports the script's last output.

### 2026-11-23 (night, 3) — T5 test runner (branch `t5-exec`)

**Added**
- `restdd.exec`: `TestExecutor`, `AssertionEvaluator`, `Refs`, `Redactor`, `SuiteRunner`, `ResetAdapter` (+ `NoReset`), `CommandReset`, `TargetConfig`, `ExecConfig`, `AuthConfig`, `Outcome`; CLI `exec`.
- `scripts/reset/dolibarr_reset.sh` (snapshot / restore / check); `scripts/targets/` (example targets, RESTCountries and Dolibarr smoke suites).
- `ExecutorTest` (14 tests against a fake API).

**Changed**
- `StaticValidator`: rejects invalid regular expressions in `matches` assertions; `resolveOperation`, `bodySchema` and a new `schemaIssues` are public for the runner.
- ARCHITECTURE (T5 components and assertion semantics), EXPERIMENT_PROTOCOL §9 implementation note, README (`exec` usage), PROJECT_STATUS.

### 2026-11-23 (night, 2) — D44 approved, D45 proposed, archiving of rejected responses

**Added**
- DECISIONS D45 (PROPOSED): strategy-adherence measurement (unit, rubric, sample, score, coders) and the procedure when schema validity passes but adherence fails.
- `OllamaClientTest`: a rejected (over-long) response is archived and a resumed run reaches the same verdict without a new request.

**Changed**
- DECISIONS D44: PROPOSED → PROVISIONAL (owner, 23 Nov 2026) with archiving, monitoring, resumability and no-early-claims conditions; scope limited to Qwen3 4B (G1 repeated if the fallback model is selected).
- `OllamaClient.chat`: archives every response before the context guard and re-applies the guard to cached entries.
- EXPERIMENT_PROTOCOL, PROJECT_STATUS updated accordingly.

### 2026-11-23 (night) — G1 result, model run configuration, merge of `t4-g1`

**Added**
- RESEARCH_LOG E43 (G1: VRAM fit, largest held-out prompt 8,973 tokens, speeds, 17.8 h projection, non-reproducible outputs, laptop reset); risks R35 (machine stability) and R36 (generation not bit-reproducible).
- DECISIONS D44 (PROPOSED): `num_ctx` 16384, flash attention + q8_0 KV cache, balanced power mode, PCIe link-state power management off.
- README: Ollama KV-cache drop-in, machine settings and GPU temperature log for long runs.

**Changed**
- `OllamaClient.preflight`: the NOT_ON_GPU message now separates a CPU fallback (restart Ollama) from a model that does not fit at the chosen `num_ctx` (lower it or use the q8_0 KV cache).
- EXPERIMENT_PROTOCOL: amendment note with the G1 configuration and the reproducibility statement; ARCHITECTURE: server-side KV-cache setting is part of the recorded configuration, not of the cache key.
- Branch `t4-g1` merged into `main`.

### 2026-11-23 (late) — T4 G1 command and prompt skeleton (branch `t4-g1`)

**Added**
- `restdd.prompt.PromptBuilder`, `resources/prompts/system.txt` (shared system prompt with format, rules and a fictional-API example); `restdd.cli.G1` (`g1` command); `PromptBuilderTest`.
- `SpecNormaliser.Compaction`: `dropSchemaDescriptions`, `responseSchemaDepth`; CLI `--compact` parts `drop-schema-descriptions`, `resp-depth=N`.
- RESEARCH_LOG E42 (build result, spec sizes, compaction trials).

**Changed**
- Branch `t1-t3` merged into `main` after 26/26 tests passed on the owner's machine.

### 2026-11-23 (evening) — T0 local LLM, T1–T3 code (branch `t1-t3`)

**Added**
- `system/`: `restdd.spec` (SpecNormaliser, SpecSanitiser), `restdd.dsl` (SuiteSchema, StaticValidator, JsonPathLite), `restdd.llm` (OllamaClient, GenerationOptions, ChatResult, LlmException), `restdd.cli.Main` (`normalise`, `sanitise`, `llm-check`, `probe`); tests for each, plus a recursive Swagger 2.0 fixture with `defaultValue`.
- README: Ollama setup (incl. the WSL GPU-discovery restart), CLI usage.
- RESEARCH_LOG E40 (Ollama install, GPU discovery, first speeds), E41 (project-level specs; Podman via D5.1 preference 2; workload 4,365 calls); contamination-ledger row.
- `.gitignore`: `llm-check/`, `runs/`.

**Changed**
- Jar renamed `target/probe.jar` → `target/restdd.jar`; the probe is now the `probe` subcommand.
- ARCHITECTURE: implemented components; open questions 8 (`defaultValue`) and 9 (`$ref`) answered by the normaliser's choices.

### 2026-11-23 — Ten-day design, literature integration and final quality control (docs only)

**Added**
- `docs/proposals/2026-11-23_ten_day_design_and_qc.md`: ten-day design, owner's four QC checks, implementation tasks T0–T17.
- DECISIONS D23–D43: PROVISIONAL except D30 (PROPOSED, owner names the people); D32 approved as option (b); D41 approved; D42 Podman-dominance reporting; D43 mandatory model-feasibility checks (supersedes D39).
- RESEARCH_LOG: E38 (focused novelty check, seven full-text reviews), E39 (predicate counts, executability, prompt sizes, deployment mechanisms); risks R30–R34; novelty status update; two contamination-ledger rows (holdout deployment keywords and spec aggregates only).
- EXPERIMENT_PROTOCOL: amendment notes in the header, §2, §4, §7–§13.
- ARCHITECTURE: ten-day amendment (Ollama client, catalogue file schema, C∅ flag, reset adapters, DSL additions).
- PROJECT_OVERVIEW: contribution wording after the literature integration.
- PROJECT_STATUS: ten-day schedule, owner decisions, next task.

**Changed**
- D15 FINAL → SUPERSEDED by D23; D7.1, D11, D12, D3.1 amended or clarified (no status change).
- RESEARCH_LOG §6b: RESTestBench first author corrected to Kogler; DOIs, venues and full/partial-text labels added; FDRRestTest and RESTestBench verified.

**Removed**
- Nothing; earlier text kept and annotated.

### 2026-11-22 — X5 Podman passed; Phase 1 complete

Added
- `RESEARCH_LOG.md`: E37 (X5 run, checks, isolation note), R12 and R21 updates, findings-log row, contamination-ledger rows (holdout deployment metadata only).

Changed
- `EXPERIMENT_PROTOCOL.md`: §7 holdout list fixed (6 projects, 49 defects; 47 primary); §11 Podman environment; §13 X5/X8 and D16.1 items ticked. `ARCHITECTURE.md`: Podman deployment rule (own WSL distribution, Docker Desktop stopped). `PROJECT_STATUS.md`: Phase 1 complete; next = owner checkpoint, then Phase 2 (Arm A).

### 2026-11-22 — R14 Dolibarr module configuration (D22)

Added
- `scripts/dolibarr/list_api_modules.php` (Dolibarr's own API-discovery rule), `modules_r14.txt` (the 28 modules at `9d4007e`, frozen), `activate_modules.php` (`activateModule()` with Dolibarr fully loaded, failures recorded).
- `DECISIONS.md`: D22 (owner approved R14 option A; status history row). `RESEARCH_LOG.md`: E36 (rule, installer crash on `modBom` and the fix, real-container results, coverage against the 24 benchmark specs), R14 resolved, findings-log and contamination-ledger rows (development project only).

Changed
- `scripts/dolibarr/dolibarr_setup.sh`: default module set is now the R14 list; installer enables `modApi` only, then one activation process per module; records failures, the enabled-module list and its fingerprint; optional `SPEC_OUT`.
- `PROJECT_STATUS.md`: R14 done; stale "Current stage" text fixed; next task Podman X5 then a Phase 1 checkpoint; the owner's four Phase 2 completion criteria recorded. `EXPERIMENT_PROTOCOL.md` §5 and §11, `ARCHITECTURE.md` question 4, `README.md`: aligned with D22.

### 2026-11-22 — Probe run against RESTCountries; path-template matching fixed

Fixed
- `system/`: the probe's "in spec" check compared concrete paths with path templates as plain strings (`/v2/capital/tallinn` was reported as not in the spec). `OperationLister.matchesTemplate` now matches segment by segment; the probe prints the matching template. Unit test added (8 tests).

Changed
- `RESEARCH_LOG.md`: E35 extended with the restcountries#235 buggy run (10 operations, 0 parser messages, `/v2/capital/tallinn` 200, unknown capital 404; all 16 RESTCountries specs byte-identical); findings-log row. `PROJECT_STATUS.md`: checklist, milestone note, next task (Dolibarr all-modules spec, R14). `ARCHITECTURE.md`: `OperationLister` row.

### 2026-11-22 — Minimal Java 21 probe (Phase 1 milestone)

Added
- `system/`: Maven project (plain Java 21, swagger-parser 2.1.48, package `restdd.probe`): `SpecLoader`, `OperationLister`, `HttpProbe`, `ProbeMain`; runnable `target/probe.jar`. Loads a spec, lists operations, sends one GET, prints status and body; API key from an environment variable, sent as a header, never printed.
- Unit tests with three hand-written fixtures (Swagger 2.0, OpenAPI 3.0.3, OpenAPI 3.1.0) giving identical operation lists, plus 3.1 feature checks (7 tests).
- `.gitignore` (build output, IDE files, credentials). Credentials rule narrowed from `*credentials*` to `.dolibarr_credentials` and `.env` after review.
- `RESEARCH_LOG.md`: E35 (Dolibarr run, OpenAPI 3.1 result, `defaultValue` loss, credentials `export` issue), R29, findings-log row.

Changed
- `scripts/dolibarr/dolibarr_setup.sh`: writes `export DOLIBARR_API_KEY=…` / `export DOLIBARR_ADMIN_PASSWORD=…` so child processes see the key after `source` (E35).
- `ARCHITECTURE.md`: status note, "Implemented so far" section, component 1, open questions 1 and 7 (partly answered), new questions 8 (`defaultValue`) and 9 (`$ref` resolution in the normaliser is open; `resolveFully` is probe-only). `EXPERIMENT_PROTOCOL.md` §11: Java library and plugin versions. `PROJECT_STATUS.md`: checklist, done/not done, next task (run the probe against RESTCountries). `README.md`: probe build and usage; credentials note.

### 2026-11-22 — Dolibarr setup script validated on the real containers (D17 met)

Changed
- `scripts/dolibarr/dolibarr_setup.sh`: hides only the harmless `version is obsolete` warning from `docker compose`.
- `RESEARCH_LOG.md`: E34 owner-machine results (43 s / 46 s; #23179 reproduced both ways); R13 resolved. `DECISIONS.md` §5: D17 condition met (no status change). `PROJECT_STATUS.md`: checklist, blockers and next task (minimal Java program). `EXPERIMENT_PROTOCOL.md` §11: local Dolibarr image IDs. `ARCHITECTURE.md`: open question 3 solved.

### 2026-11-22 — Dolibarr unattended setup script (Phase 1, D17)

Added
- `scripts/dolibarr/dolibarr_setup.sh`: unattended Dolibarr first-time setup through Dolibarr's forced-install file, installer pages and login API; never prints secrets (credentials written to `~/.dolibarr_credentials`, mode 600).
- `RESEARCH_LOG.md`: E34 (design, local test on three versions, bugs fixed, pending real-container run); R13 update; findings-log row.
- `README.md`: usage of the script. `CLAUDE.md`: `scripts/` added to the file list.

Changed
- `PROJECT_STATUS.md`: next task = validate the script on the owner's machine. `ARCHITECTURE.md`: open question 3 updated.

### 2026-11-21 — Delegated decisions D13.1, D18–D21; branches merged

Added
- `DECISIONS.md`: D13.1 (reference-version check: "no patch contained in the reference" replaces "every patch is a descendant"; disclosed as amended after seeing holdout metadata), D18 (EOL base images: minimal generic repository fix), D19 (prepared clones with equivalence checks), D20 (kafka-rest excluded: X8 and missing reference image), D21 (out-of-spec defects kept; sensitivity S1). All PROVISIONAL, decided by the drafting assistant under the owner's explicit delegation.

Changed
- `DECISIONS.md`: D13 → SUPERSEDED by D13.1; summary, supersession table and status history updated.
- `EXPERIMENT_PROTOCOL.md`: §6 check wording and holdout result; §7 holdout list (26 + Podman 23) and estimate update; §10 S1 scope; §11 deviations now cite D18/D19.
- `RESEARCH_LOG.md`: E32 (kafka-rest reference image confirmed missing), R12, R26, R27, R28 updated.
- `PROJECT_STATUS.md`, `ARCHITECTURE.md`, `README.md`: aligned; no decisions awaiting the owner.

Notes
- `docs/phase1-restcountries-2026-11-20` and `docs/phase1-dolibarr-2026-11-21` merged into `main` at the owner's delegation.

### 2026-11-21 — Phase 1: holdout reference-version and X8 checks; versions recorded

Added
- `analysis/benchmark_audit/holdout_refver.py`: metadata-only reference-version check (validated against E22 on RESTCountries and Dolibarr); listed in the audit README as safe for holdout projects.
- `RESEARCH_LOG.md`: E32 (holdout reference versions, ancestry, hooks), E33 (X8 official specs), R28 (reference-version representativeness), R12 update, findings-log row, contamination-ledger row (holdout metadata only). E29: Dolibarr image digests.
- `EXPERIMENT_PROTOCOL.md`: §6 holdout check results; §7 X8 result; §11 Dolibarr and PostgreSQL digests.
- `ARCHITECTURE.md`: open question 7 (OpenAPI 3.1 parsing).

Changed
- `PROJECT_STATUS.md`: PostgreSQL, X8 and reference-version checklist items done; three new owner decisions listed (reference-version rule for mastodon/netbox/nocodb, kafka-rest X8 exclusion, defects whose API is outside the project spec).

Notes
- No status changed in `DECISIONS.md` for these checks; every resulting exclusion or rule change awaits the owner.

### 2026-11-21 — Phase 1: dolibarr#23179 reproduced; Dolibarr conditional go (D17)

Added
- `DECISIONS.md`: D17 (PROVISIONAL, owner 21 Nov 2026): Dolibarr conditional go; setup scripting time-boxed to two working days (first agreed as one, changed by the owner the same day), else D16.1; note on the changed fallback from the earlier plan. Status history row.
- `RESEARCH_LOG.md`: E29 (dolibarr#23179 buggy/patched reproduction, setup timings and settings, 75-path module-dependent spec); E30 (Debian 11 EOL breaks the Dolibarr image build, with the workaround; 1.7 GB re-clone per deploy; error-handler `TypeError`); E31 (WSL DNS fix); updates to R13 and R14; new R26 (recipe decay) and R27 (deploy cost); findings-log row; contamination-ledger row (development projects only).
- `EXPERIMENT_PROTOCOL.md` §11: Dolibarr images (digests TBD) and recorded deviations from the benchmark recipe.
- `README.md`: Dolibarr and WSL DNS known quirks; manual install settings.

Changed
- `PROJECT_STATUS.md`: Dolibarr reproduction and D17 recorded; checklist updated; decisions awaiting the owner listed; next task = script the Dolibarr setup within the time box.
- `ARCHITECTURE.md`: open design questions 3–4 updated; new item 6 (deployment handling for the replayer).

Fixed
- `PROJECT_STATUS.md`: stale blocker "WSL2/Docker integration not yet verified" marked resolved; Phase 1 roadmap status "Next" → "In progress".
- `README.md`: stale "not yet reproduced locally" and "Phase 1 is next" removed.

Notes
- No application code; no experimental results. Stacked on the unmerged branch `docs/phase1-restcountries-2026-11-20`.

### 2026-11-20 — Phase 1: environment ready, first defect reproduced, D1 final

Added
- `RESEARCH_LOG.md`: E27 (restcountries#235 reproduced: buggy "Kiev", patched "Kyiv"; image digests); E28 (CLI quirks: `--stop`/`--clean` need a version flag; root-owned build files break redeploys); R25; E8 limitation marked resolved (§1a); findings-log row.
- `EXPERIMENT_PROTOCOL.md` §11: environment baseline.
- `README.md`: verified environment, benchmark install steps and known quirks.

Changed
- `DECISIONS.md`: D1 and D1.1 PROVISIONAL → FINAL (trigger met: one defect reproduced locally; owner approval 20 Nov 2026). Status history updated.
- `PROJECT_STATUS.md`: environment and reproduction recorded; checklist ticked; next task = Dolibarr go/no-go.

Notes
- No application code; no experimental results.

### 2026-11-16 — Owner decisions D10 and D16.1

Changed
- `DECISIONS.md`: D10 PROPOSED → FINAL (owner approval). D16 → SUPERSEDED by D16.1 (owner's fallback order: RESTCountries + Dolibarr → add SeaweedFS → RESTCountries alone; no holdout project moved without documented justification). Status history updated.
- `PROJECT_STATUS.md`, `EXPERIMENT_PROTOCOL.md`, `RESEARCH_LOG.md` (R24), `CLAUDE.md`: aligned with D10 and D16.1.

Notes
- Committed on a documentation branch; not merged into `main` pending owner approval.

### 2026-11-16 — Methodology checkpoint: documentation update

Added
- `docs/proposals/`: `2026-11-16_D2-D7_review.md`, `2026-11-16_final_methodology.md`, `2026-11-16_methodology_revision_2.md` (dated, immutable records of the reasoning).
- `analysis/benchmark_audit/`: researcher-side audit scripts (`inventory.py`, `labels.py`, `specs.py`, `trigcov.py`, `rcdiff.py`, `holdout_meta.py`, `spec_provenance.py`) with a README.
- `DECISIONS.md`: D1.1, D2.1–D7.1, D11–D14 (PROVISIONAL, owner's provisional approval); D15 (FINAL, owner directive); D16 (PROPOSED at the time; superseded by D16.1); SUPERSEDED status; supersession table; status history.
- `RESEARCH_LOG.md`: corrections to E3, E4, E8, E10 (original rows kept); evidence E11–E26; risks R12–R24; verified literature (§6b); targeted-search update to the novelty status; researcher contamination ledger (§9).
- `CLAUDE.md`: benchmark ground-truth firewall; freeze rule; proposals and analysis conventions; extended status vocabulary.

Changed
- `EXPERIMENT_PROTOCOL.md`: rewritten to the approved methodology. Adds the three arms with the two-arm fallback, budgets (TBD where undecided), spec-source and leakage rules, exploration, the development/holdout split, the detection/attribution protocol, operation coverage as a metric (Handover §8.3), the statistical plan, sensitivity analyses, a freeze checklist and a post-freeze change log.
- `ARCHITECTURE.md`: pipeline extended (input loader/manifest, spec normaliser, explorer, planner with arm switch, static validator, replayer, verdict engine); system vs researcher side; no feedback loop in v1.
- `PROJECT_STATUS.md`: stage updated; Phase 1 checklist revised with feasibility checks (Dolibarr automation, X5 Podman, X8 official specs); roadmap mapped to the methodology; stale push/branch notes corrected.
- `README.md`, `PROJECT_OVERVIEW.md`: approach and contribution wording aligned with the three-arm design and sub-questions.

Superseded
- D2–D7 (original wording kept) → D2.1–D7.1. D7's NetBox/NocoDB fallbacks withdrawn (now holdout candidates; see D16).
- The project-level spec **union** proposed in the final methodology §6.5 → withdrawn in revision 2 (E17).

Notes
- No application code; no experimental results. Methodology not frozen.

### 2026-11-16 — Self-review, WSL2 update and first push to `main`

Changed
- Fixed an awkward cross-reference in `EXPERIMENT_PROTOCOL.md`.
- `PROJECT_STATUS.md`: WSL2 now shows Ubuntu installed (both distributions WSL version 2, stopped); remaining Docker/WSL-integration check listed; status wording updated now that the docs are pushed.
- Review note: the decision log said E8 "confirms" the differential oracle is feasible; `RESEARCH_LOG.md` E8 says "suggests", because only a static data check has been done. All other carried-over content is unchanged in substance.

Notes
- Documentation set pushed to `main`. The owner's manual review is still pending; D10 and D2–D7 remain PROPOSED.
- Test branch `claude/push-access-test` intentionally left on GitHub at the owner's request.

### 2026-11-16 — Owner environment and push access recorded

Changed
- `PROJECT_STATUS.md`: recorded Windows + IntelliJ IDEA and the WSL2 status (default distribution `docker-desktop`); added a WSL2 verification item; updated the push-access blocker.

Notes
- Push from the Claude workspace was verified with a throwaway branch (`claude/push-access-test`). Deleting it was refused (HTTP 403), so the owner must remove it on GitHub. No commit was made to `main`.

### 2026-11-16 — Documentation system established

Added
- `README.md` (replaced one-line placeholder), `CLAUDE.md`, and `docs/` with `PROJECT_OVERVIEW.md`, `PROJECT_STATUS.md`, `DECISIONS.md`, `RESEARCH_LOG.md`, `ARCHITECTURE.md`, `EXPERIMENT_PROTOCOL.md`, `CHANGELOG.md`.
- Decision D10: GitHub repository is the single source of truth for documentation (PROPOSED).

Carried over (no content dropped)
- Handover §3 decisions → `DECISIONS.md` D0.1–D0.8.
- Decision log D1–D9 → `DECISIONS.md`, statuses unchanged.
- Evidence table E1–E10, taxonomy mapping, risks and Phase 1 checklist → `RESEARCH_LOG.md` / `PROJECT_STATUS.md`.
- Literature notes, benchmark plan, architecture, stack, roadmap, historical context → `RESEARCH_LOG.md`, `EXPERIMENT_PROTOCOL.md`, `ARCHITECTURE.md`, `PROJECT_STATUS.md`, `PROJECT_OVERVIEW.md`.

Notes
- No implementation code and no experimental results exist.
- Handover literature items other than Defects4REST are marked "verification pending".

### 2026-11-16 — Phase 1 research verification (recorded retroactively)

- Verified Defects4REST counts, taxonomy, CLI and prerequisites from primary sources (E1–E5); recorded tool baseline and failure causes (E6, E7); static check of restcountries#235 (E8); identified leakage hazards and spec-format findings (E9, E10); proposed decisions D1–D9. Source: claude.ai Project document `Decision_Log_and_Evidence_Table.md`.

### 2026-11-10 — Handover document prepared (recorded retroactively)

- `REST_API_Project_Handover_v2_Complete.docx` prepared: direction, title, research question, candidate taxonomy, architecture, stack, literature notes, evaluation plan, roadmap, risks.

### 2026-11-16 — Repository

- GitHub repository contained only an initial commit with a one-line `README.md` before this change.
