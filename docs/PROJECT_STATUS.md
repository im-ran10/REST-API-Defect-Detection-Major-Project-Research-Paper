# Project Status

**Last updated:** 15 Dec 2026, midday (Day-4 development run checked: E130–E132; operating-point candidate A2 named, DEV-4 open; H2 comparator not yet computed).

## Current stage

**15 Dec 2026, midday:** the owner ran the Day-4 development sequence in WSL with the day4e bundle (`d20d83e`) applied; Claude checked the outputs. Build OK; inputs reproduce E129 (60-item set `f40942ca…7eba`, frame `a19f0e53…ba4a`); ID keys match the consensus; FDR parity PASS over 745 (E130). SC engine over the 745 frame units: 23 decisive findings, all SC-S1 (label A1), none among the 60 development items (E131). Methods on the 60 (default rule): 339 model calls, 0 invalid samples, 0 fallbacks, 0 three-way splits; no decisive finding, so every item is in the non-decisive branch; hybrid answered 56/60, hybrid without checks 59/60 (E132). **Operating point:** C0 = 56/60 = 0.933 > 0.90, d(C0) = 1/30, candidate **A2** named; the single candidate run is still to be done (DEV-4 OPEN in `followup/protocol/DEVIATIONS.md`). `dev_eval.py` refused as designed (no adopted predictions yet), so **the H2 comparator and the development evaluation are TBD**. Rules only and the status-code heuristic give identical forced labels on all 745 units (SC-S1's label equals the heuristic's), so H2 on development reduces to rules only vs LLM only. **GitHub `followup-diagnosis` is still at `ec72611`** (checked 15 Dec ≈ 11:35 IST): `d20d83e` was not pushed. No freeze, held-out draw, sheet or held-out method run; `PROTOCOL.md`, guide v2 and the main experiment unchanged.

*[Historical entry. Superseded by the 15 Dec midday entry: the development run is done (E130–E132).]* **15 Dec 2026, morning:** the authored-assertion loader ran on real development data in WSL (E129, at `ca88c19`): 745/745 frame units and 60/60 development items built, 0 join failures, 0 leak stops, 0 guard violations; separation-audit item 6 is complete. The owner approved the Day-4 design and **D80 FINAL** (09:57 IST): definitions of the seven methods, invalid-sample and forced-label rules, hybrid routing (the decisive branch never falls through), H2 tie order, and a one-time, label-free operating-point procedure; the majority-class baseline is in-sample on development. Design note `docs/proposals/2026-12-14_day4_methods_design.md`. Day-4 implementation in progress (stage 1 done: input file builder and FDR item adapter with parity check; stage 2 done: Java methods and `diagnose` command, 185 Java tests; stage 3 done: `op_point.py`, `dev_eval.py`). Implementation complete; no development run of the methods yet (owner runs it in WSL). No freeze, held-out draw, sheet or method run; `PROTOCOL.md`, guide v2 and the main experiment unchanged.

*[Historical entry. Superseded on the two "not done" items: the loader ran on real development data (E129); wiring the engine into the hybrid is Day-4 work under D80.]* **14 Dec 2026:** §4.6 part 2 is done (E128). Design rev. 3 approved by the owner (13 Dec, 22:23 IST; SC-B6 wording corrected 14 Dec, 15:36 IST, option A). Python: whitelist-only authored-assertion loader and `diagnosis_input` (identical for all seven methods, D79), 21 tests incl. a canary record; suite 92 OK, FDR 14 OK. Java: `restdd.diagnose` (SC-S1–S3, SC-B1–B6, PV, P1–P4) with 69 synthetic tests; `mvn -o test` 152 OK. DEV-3 recorded (SC-B2 decisive for `exists` only); D78 (clarifications) and D79 FINAL; separation-audit item 6 done on synthetic evidence. Not done: the loader has not run on real development data; the engine is not wired to any method. No freeze, held-out draw, sheet or method run; `PROTOCOL.md`, guide v2 and the main experiment unchanged.

*[Historical entry. Superseded by the 14 Dec entry above on §4.6 part 2.]* **13 Dec 2026, afternoon:** Z received the frozen guide v2 only (sent 11:55 IST by WhatsApp, opened 12:00 IST; no earlier version). The extractor now maps the Podman and nocodb base URLs to `http://api.local` (E127); development builds unchanged. No freeze, held-out draw, sheet or method run.

*[Historical entry. Superseded on the base-URL item only: the Podman/nocodb base-URL normalisation is done (E127).]* **13 Dec 2026, 11:47 IST:** owner approved **D73 B+** (FINAL for held-out), DEV-1, DEV-2 and D77. The owner found a parity gap in the first D73 patch (development method inputs unmasked); fixed with `evidence.method_item` plus regression and guard tests, then applied. **13 Dec 2026 (earlier):** D73 B+ patch and DEV-1 prepared. **FDR §5 verification PASS** on development (E125; r2b untested on real data). **§4.6 part 1** done (14 Java tests; suite 83 OK); it found protocol §4.2 wrong about `x-nullable` (DEV-2, approved; E126). Test counts reconciled (E124). **Open for Day-5 readiness:** §4.6 part 2 (SC rules + fixtures, input join), Podman/nocodb base-URL redaction in the extractor (it knows only Dolibarr URLs). Schedule unchanged; progress review on 15 Dec.

*[Historical entry. Superseded on Z's package: Z received guide v2 on 13 Dec, 11:55 IST.]* **13 Dec 2026:** D73 held-out title options prepared from development evidence only (E123; `docs/proposals/2026-12-13_D73_heldout_titles.md`). On development, unmasked catalogue names give the arm exactly for 77% of B/C tests; arm-A titles never contain one; the title was never key evidence in the 60 consensus items. Recommendation **B+**: mask catalogue names, same title for every method that reads one, mechanical leak-hit rule without reading held-out sheets, one neutral README sentence; guide unchanged. (Owner chose B+ at 11:47 IST; see above.) Z's package (frozen guide v2 only, `6d5b0637…`) is prepared in `restdd-repo\followup\z-guide-v2\` and **not yet sent**; question log `followup/guide/Z_QUESTION_LOG.md`. Day-3 system work (§4.6, §5) not started. Follow-up analysis suite (Python): 49 tests OK; Java system suite not re-run (E124).

*[Historical entry. Superseded on Z's guide issue: Z received guide v2 on 13 Dec, 11:55 IST.]* **12 Dec 2026:** the 20 stream-3 label files are frozen by hash and committed; agreement on frozen v2 passes the gate (coarse κ .697 [.370, .927], AC1 .770 [.547, .943]; 4 Request/Assertion disagreements; guide unchanged; E121). Annotators 1 and 2 held the consensus meeting on all 60 development items; the filled file and the readings file match the owner's hashes and pass every E118 check (0 problems; E122). One mismatch is reported and kept as recorded by the owner's decision: S2854 keeps a contract-silence pointer that reading (7) removed from S8494 (key evidence only; no label affected). D75 is FINAL. Still open: Z's guide issue (before Day 5), the held-out title policy (D73, by Day 4), the Day-3 system work (§4.6, §5).

*[Historical entry. Superseded on the issue to Z: Z received guide v2 on 13 Dec, 11:55 IST.]* **11 Dec 2026 (later):** guide v2 **frozen** (`6d5b0637…`, only the status line changed) and tagged `followup-guide-v2`; the 20 stream-3 sheets and the frozen guide issued to annotators 1 and 2 (E120, D75). Both label separately, blind to each other and to the key and strata, until both files are frozen by hash. The 20-item check is the post-revision gate; it is not used to change the guide; if it fails, the protocol fallback (five groups + U) applies. Z is not yet issued v2.

**11 Dec 2026:** the owner chose D76 option A (minimum 2 per stratum, n = 20). Stream 3 was drawn once (frame 705, sample keys `ca7d9ba7…0618`, allocation 3/4/3/3/2/2/3) and the 20 fresh development sheets were built (sheet set `f8984a08…ddb`; no reused ID; leak scan 15 title-only catalogue-name hits, as expected) and delivered **but not issued** to `restdd-repo\followup\day3-stream3-sheets\` (E119). D76 PROVISIONAL. Still open: the v2 freeze and the issue of v2 and of these sheets (each needs the owner's explicit approval), key evidence for the other 34 agreed items, the Day-3 system work and the held-out title policy (D73, by Day 4).

**10 Dec 2026:** consensus on the 6 discussed development items is done and committed (E118): S3215 A2, S5365 A2, S8720 A2, S6089 R3b (ambiguous-with A2), S9234 R3a, S3370 R3a, all with key evidence. Still open: the D76 allocation choice (then the stream-3 draw), the v2 freeze, the issue of v2 and of the stream-3 sheets (each needs the owner's explicit approval), key evidence for the other 34 agreed items, and the Day-3 system work.

**9 Dec 2026, Day 3 (continued):** the second reviewer **approved guide v2 as drafted** (`d42170d9…`; no b2 revision). D75 is PROVISIONAL; v2 is **not frozen, issued or tagged**, and each of those steps needs the owner's explicit approval. The consensus pack for the 6 discussed items (S3215, S5365, S8720, S6089, S9234, S3370) is delivered to `restdd-repo\followup\day3-consensus\`; the meeting has not been held. Preparation for stream 3 (20 fresh items) found two tooling defects before any draw (allocation over-draw; sheet-ID reuse). Both are fixed and tested (46 tests, `unittest`), and the stream-2 fingerprints are reproduced. **No stream-3 draw yet**: the owner chooses the allocation (D76; recommended: minimum 2 per stratum, n = 20).

**9 Dec 2026, Day 3 (follow-up):** both development label files received and frozen by hash; **go/no-go B met on guide v1.1** (coarse κ .775, AC1 .859; fine κ .846, AC1 .866; 35/40 agree, E115). The 5 disagreements form two systematic patterns (expected rejection; placeholder text in the path). Guide v2 drafted with two clarifications (D75 PROPOSED, not issued); owner and friend decide between v2 + 20 fresh items and keeping v1.1. Consensus on the development items not yet held.

**7 Dec 2026, Day 2 (follow-up):** development sample (40 Dolibarr items) drawn; extractor/renderer, sampler and leak scan built, 23 unit tests pass (E110, D72 PROPOSED). Development sheets are built but **not issued**: the leak scan flags 20 of 40 titles that contain a catalogue entry name (the disclosed title risk); owner decision needed. Development labelling not started. Key/sheet files are on Claude's workspace only, not in the repo.

**7 Dec 2026: follow-up protocol FROZEN** (freeze commit on `followup-diagnosis`, tag `followup-protocol-v1`; committed by Claude in a clean clone; Claude's push was refused by the session proxy (HTTP 403), so the owner pushes it from WSL via a git bundle).
- Freeze review done in full by Claude under the owner's delegation (D69, E108). No problem affecting the RQs, H1/H2, the confirmatory analysis or the paper's claims. Minor fixes: exclusion-table audit row (8 keys, not 9; union 250 unchanged); S2 step wording aligned with example g2 in guide and protocol; the protocol file governs from the freeze.
- Owner-delegated choices: development frame = Dolibarr Day-5 run only (745 unique failing tests); key files committed as fingerprints only; **sampling seed 20261207**; third (rule-naive) annotator attempted, with a fixed fallback (protocol §2.6); go/no-go A met.
- No sample drawn, no sheet issued, no held-out labels; no annotation has started.

- **Guide v1.1** (7 Dec): example b2 reworded after two independent AI leak checks; b3 kept; separation-audit item 1 closed (D70, E109). Five clarity points go to the Day-3 agreement review.

**Open (not blocking Day 2):**
- none for the owner before Day 2.
- *Closed 7 Dec:* separation-audit item 1 (D70); item 4: third annotator **Z** confirmed in writing (D71). Z gets only the final guide file before Day 5 (never the repository); questions answered only from guide text and logged.

*Earlier stage note (6 Dec 2026, evening), kept for history:*

**6 Dec 2026, evening: follow-up Day 1 checks done; nothing committed.** Work is in the uncommitted folder `followup/` on branch `followup-diagnosis` (repository copy on the owner's laptop, `C:\Users\imran\restdd-repo`).
- FDRRestTest fidelity **Tier P**.
- Frame verified: **Podman 1,310 / nocodb 820**; 150/90 feasible; Podman share 0.615.
- Exclusion list **250 keys** (46 frame units). It includes the held-out A4 adherence samples and the tests named in the E102 audit files, so the ledger and paper wording change.
- 10,000-permutation power rerun done: H2 / H1 power .70 / .62 at Δacc .10 and .94 / .90 at .15. The null check confirms calibration. Conclusions unchanged.
- Freeze materials drafted: `followup/protocol/PROTOCOL.md` (Rev. 9.1), `DAY1_RECORD.md`, `FDR_FIDELITY.md`, `SEPARATION_AUDIT.md`, `followup/guide/ANNOTATION_GUIDE_v1.md`.

**Open before the freeze commit:**
- the Dolibarr Day-5 and dev3 development records (owner; go/no-go A);
- the owner's review of the freeze materials and D68;
- the sampling seed;
- the commit policy for the key files.

No held-out labels exist; no annotation has started.

*Earlier stage note (6 Dec 2026, before Day 1), kept for history:*

**6 Dec 2026.** Frozen experiment complete and unchanged (tag `freeze-v1`); paper draft 4 (6 pages, author names and e-mails still to be added) committed on `t11-analysis`. **Follow-up study approved (D67):** evidence-guided diagnosis of failures of LLM-generated REST API tests; protocol Revision 9 approved for freezing subject to the Day-1 checks. **Next (Day 1, branch `followup-diagnosis`, new subfolder):** owner sends the Dolibarr (and, if available, RESTCountries) records and the FDRRestTest archive; record the fidelity tier; frame verification; 10,000-permutation simulation rerun; exclusion audit; contamination-ledger entry; then the freeze materials go to the owner for review. **Nothing is frozen or committed for the follow-up until the owner approves the freeze materials.** No held-out labels exist; no annotation has started.

*Earlier stage note (27 Nov 2026), kept for history:*

**27 Nov 2026 — Day 5 of the ten-day plan.** System side built through T7 (runner, generation with full archiving, exploration; 46 automated tests pass). **Model selection closed (D55):** neither candidate passed G2 (Qwen T4 54.9% / 52.9%; Gemma T2 5.0%); the owner approved Qwen3 4B Instruct-2507 with the E65 configuration as a documented deviation. No held-out result exists yet. **T8 built (E67):** catalogues B (15) and C (10) with D45 adherence rules, predicates, shared selector, overlap table, `select-report`; token parity C/B 1.095; D56 PROPOSED (incl. an open start-index issue). **First development selector report (E68):** Div_C 39.2% (three arms hold), C10 bug fixed, start-index issue confirmed. **Rerun (E69):** Div_C 34.8% under both start rules → three arms hold; MOD leaves 35 fired B strategies unused on Dolibarr, TILE 0. **D56 approved with TILE** (pre-freeze amendment; three arms). **T10 verdict engine built (E70; 54 tests pass, also on the owner's machine). T11 analysis scripts built (E71; 9 tests pass).** **T12 approved by the owner (27 Nov 18:38) with conditions:** two-seed development runs are for feasibility, adherence and pipeline validation only; D45 and G3 must both pass before the freeze; no rushed freeze (checklist and reviewer/validator arrangements first); stop and report on any gate failure. G3 bars proposed before any output (D57). **T12 step 1 done (E72):** 360 calls; T1 per arm A 99.2%, B 98.3%, C 96.7%. **Next:** step 2 (execution on the development deployment, overnight) and step 3 (D45 adherence sample and coding) in parallel (adherence coded by two independent AI coders, both-agree rule, D58). **G3 PASS for all arms (E73)**; A5: A 58.9%, B 80.8%, C 81.0%; rough generation projection ≈ 25 h (< 40 h). D57 adopted (owner delegated). **D45 FAILED (E74): B 35.0%, C 33.3% (bar 50%; κ 0.93) → STOP; no freeze.** Diagnosis E75. **Friend's T12 instruction (28 Nov 00:47): follow the documented D45 revision/escalation procedure → D59 (revision round 1) implemented (E76):** slot text shows each entry's adherence rule; B8/C7 auth notation fixed; catalogues T8-2. **Next: owner rebuilds and runs the full test suite, then the second measurement (B and C, seeds 3–4, `runs/dev2-dolibarr`) → execution and G3 recheck → sample seed 4546 → two AI coders → gate. If it fails: escalate (D45 step 5). Also queued (friend's T12 list): RESTCountries end-to-end verdict-pipeline check; Podman and nocodb exploration (counts only); C∅ ablation deferred (first to drop).** Freeze only after the §13 checklist, including the reviewer/validator arrangements (D46 reviewer 2 is the owner, who cannot code: resolve or activate the fallback) → (Dolibarr 60 ops, three arms) and D45 adherence coding → T13 freeze; then T9 (divergence), T10 (verdict engine), T11 (analysis), T12 Day 5 development runs and adherence coding, T13 freeze (Sat 28 Nov). The schedule is now about one day behind the original plan; held-out runs and the reviewer process (D46) follow the freeze.

*Earlier stage note (23 Nov 2026), kept for history:*

**23 Nov 2026 — Day 1 of the ten-day plan (D23).** Phase 1 is complete. The owner fixed a 10-day deadline for a complete first draft with measured results (Day 10 = Wed 2 Dec 2026) and a zero LLM budget. The design keeps the research question, all three arms, D4.1 and the firewall; the scale is reduced to RESTCountries development validation and two held-out projects (Podman + nocodb, 28 primary defects), with a local 4B model (D24–D27). Literature integration (E38) and a final quality-control pass (E39) are done. Reasoning: [`proposals/2026-11-23_ten_day_design_and_qc.md`](proposals/2026-11-23_ten_day_design_and_qc.md). **Nothing beyond the Phase 1 probe is implemented; no experiment has been run; there are no measured results.**

*Earlier status (22 Nov 2026), kept for history:*

**Phase 1 complete (22 Nov 2026); Phase 2 (Arm A end to end) not started, pending the owner's checkpoint approval.** The environment is ready; one defect of each development project is reproduced (restcountries#235, dolibarr#23179); Dolibarr's setup is scripted (D17 met) with the approved module configuration (D22, R14); the Phase 1 Java probe runs against both development APIs. Podman passed its feasibility check (X5), so the holdout is fixed at 6 projects and 49 defects. Methodology provisionally approved 16 Nov 2026.
- The only code is the Phase 1 probe in `system/` (load spec, list operations, one GET). The pipeline is not implemented.
- No experiment has been run.
- There are **no measured results**.

## Where things stand (7 Dec 2026)

| Part | State | Evidence |
|---|---|---|
| Main experiment (arms A, B, C; Podman and nocodb held-out) | **Complete and frozen** (tag `freeze-v1`); no Holm-significant RQ1/RQ2 result; Podman primary A 0, B 0, C 2 of 20 defects; nocodb none | E93–E101, D60–D66 |
| Independent audit and paper | Audit: 0 numerical mismatches; paper draft 4 committed; title D66; author names and e-mails still to add | E102–E104, `5d8519e` |
| Follow-up diagnosis study | Protocol Rev. 9.1 **frozen** (`5c3f80f`, tag `followup-protocol-v1`); guide v1.1; third annotator Z confirmed; Day 2: sheets issued, labelling pending | D67–D74, E107–E114 |
| Follow-up Day 3 | **12 Dec:** stream-3 labels frozen, gate passed (E121); consensus on all 60 checked (E122); D75 FINAL. Earlier: development labels frozen (hashes E115); agreement on v1.1: coarse κ .775, AC1 .859 → go/no-go B met; guide v2 **approved as drafted** by the second reviewer (D75 PROVISIONAL; not frozen, issued or tagged); consensus on the 6 discussed items done (E118); stream-3 tooling fixed, no draw yet (D76 PROPOSED); contract-check unit tests and FDR verification not started | D75, D76, E115–E118 |
| Follow-up Day 2 | Development sample drawn (40 Dolibarr items); tools verified in WSL (E112, E113); commit `de6bcd6` on GitHub; 40 development sheets **built and delivered to `restdd-repo` (8 Dec 2026, E114)**; labelling by annotators 1 and 2 not yet started (start time TBD) | D72, D73, E110–E114 |
| Working copy | WSL repo plus GitHub authoritative; `restdd-repo` and `REST API-major` are backups | D74 |

The three tables below this block describe 22–23 Nov 2026 and are kept for history.

## What has actually been done (historical table, as of 23 Nov 2026; current state: see "Where things stand" above)

| Item | Evidence |
|---|---|
| Research direction, title and research question selected | [DECISIONS.md D0](DECISIONS.md) |
| Handover document prepared (10 Nov 2026) | `REST_API_Project_Handover_v2_Complete.docx` (claude.ai Project) |
| Benchmark counts, taxonomy, CLI and prerequisites verified from primary sources | [RESEARCH_LOG.md E1–E5](RESEARCH_LOG.md) |
| Published four-tool baseline numbers and failure causes recorded | E6, E7 |
| Static check of restcountries#235 buggy vs patched data | E8 (static only) |
| Documentation system created and pushed to `main` (commit `fafe00d`) | CHANGELOG |
| Owner environment: **Windows**, **IntelliJ IDEA**; WSL2 with `docker-desktop` and `Ubuntu` (both stopped when checked) | Owner, 16 Nov 2026 |
| Push access from the Claude workspace verified (throwaway branch `claude/push-access-test`, kept at the owner's request) | CHANGELOG |
| D2–D7 review: label inconsistencies, ground-truth issues, leakage channels, development set defined | `docs/proposals/2026-11-16_D2-D7_review.md`; E11–E21 |
| Final methodology and revision 2: three arms, exploration, spec rules, holdout, detection protocol, statistics | `docs/proposals/2026-11-16_final_methodology.md`, `…_methodology_revision_2.md`; E22–E26 |
| **Owner provisionally approved the methodology** | DECISIONS D1.1, D2.1–D7.1, D11–D14 (PROVISIONAL) |
| Owner approved D10 (repository = source of truth) and the D16.1 development fallback order | DECISIONS D10, D16.1 |
| Researcher-side audit scripts | `analysis/benchmark_audit/` |
| **Environment ready (19–20 Nov 2026):** Ubuntu 24.04 (WSL2); Docker Desktop with WSL integration, user in `docker` group, Compose v2.38.2 (`docker compose` and `docker-compose`); OpenJDK 21.0.13; Maven 3.8.7; Python 3.12.3; Go 1.22.2; Git 2.43.0; GitHub CLI logged in (HTTPS); project repo cloned at `~/projects/rest-api-defect-detection` | Owner's terminal output |
| Defects4REST installed at `265db11` in `~/tools/Defects4REST` (venv `~/tools/defects4rest-env`) | Owner's terminal output |
| **restcountries#235 reproduced locally:** buggy → "Kiev", patched → "Kyiv"; image digests recorded | RESEARCH_LOG E27 |
| D1, D1.1 → FINAL (owner, 20 Nov 2026) | DECISIONS §5 |
| **dolibarr#23179 reproduced locally (20–21 Nov 2026):** buggy → notes `null` after PUT; patched (`61ee3a9`) → notes saved. Manual setup ~15 min first time, ~7 min second time. Buggy spec with API + Products: Swagger 2.0, 75 paths | RESEARCH_LOG E29 |
| Dolibarr deploy issues recorded: Debian 11 EOL breaks the image build (workaround applied, a recipe deviation); 1.7 GB re-clone per deploy; error-handler bug; host DNS fix | E30, E31 |
| **Dolibarr go/no-go → conditional go** (owner, 21 Nov 2026) | DECISIONS D17 (PROVISIONAL) |
| Dolibarr image digests recorded; PostgreSQL 16.16 runs in Docker (throwaway test container) | E29; EXPERIMENT_PROTOCOL §11 |
| **Holdout reference-version checks** (metadata only): no reference version contains a fix; mastodon, netbox, nocodb fail the strict descendant check; reference defects of kafka-rest, netbox, nocodb have setup hooks | E32 (`holdout_refver.py`) |
| **X8 official specs:** found for nocodb (OpenAPI 3.1) and flowable-engine (OpenAPI 3.0); none for kafka-rest (X8 condition met) | E33 |
| **Dolibarr unattended setup script** (22 Nov 2026): `scripts/dolibarr/dolibarr_setup.sh`. Owner's machine: ~45 s per fresh deployment, #23179 reproduces on buggy and patched. **D17 condition met** (~1.5 h of the 2-day box); D16.1 not triggered | RESEARCH_LOG E34; DECISIONS §5 |
| **Minimal Java 21 probe** (22 Nov 2026): `system/` (Maven, swagger-parser 2.1.48). Dolibarr `9d4007e`: 75 paths / 94 operations; `GET /status` 200 with key, 401 without; key never printed. 7/7 unit tests (2.0, 3.0, 3.1 fixtures). Findings: OpenAPI 3.1 parses cleanly except a silently dropped path-item `$ref` under `resolve=true` (fixed with `resolveFully`); Dolibarr's 100 `defaultValue` attributes are dropped (R29); credentials file lacked `export` (setup script fixed). **RESTCountries #235 buggy:** 10 paths / 10 operations, 0 parser messages; `GET /v2/capital/tallinn` 200 (Estonia), unknown capital 404; all 16 RESTCountries specs byte-identical; probe path-template matching bug fixed (8/8 tests) | RESEARCH_LOG E35 |
| **Delegated decisions** (21 Nov 2026): reference-version check amended (D13.1); EOL base-image policy (D18); prepared-clone reuse (D19); kafka-rest excluded (D20); out-of-spec defects kept (D21). Holdout now 26 defects + Podman 23 | DECISIONS |
| **R14 Dolibarr module configuration** (22 Nov 2026, owner approved option A → D22): 28 API-capable modules by Dolibarr's own rule, frozen in `scripts/dolibarr/modules_r14.txt`. Real containers: 28/28 enabled, 0 failures, identical fingerprint on buggy and patched; #23179 reproduces both ways; spec at `9d4007e` = 256 paths / 392 operations, containing all 387 operations of the benchmark's same-version spec | RESEARCH_LOG E36; DECISIONS D22 |
| **X5 Podman passed** (22 Nov 2026): reference `f65f3320e112` built and served its API (`_ping` OK, 4.0.0-dev) in an isolated WSL distribution in about 1.5 min. **Holdout fixed:** awx, flowable-engine, mastodon, netbox, nocodb, podman = 49 defects (47 in the primary analysis) | RESEARCH_LOG E37; EXPERIMENT_PROTOCOL §7, §13 |

| **Ten-day design** (22–23 Nov 2026): local-LLM feasibility, scale reduction, model choice, statistics, review protocol, literature improvements L1–L7 approved by the owner | DECISIONS D23–D29, D31–D38, D40–D43 (PROVISIONAL; D39 superseded by D43); D30 PROPOSED (people pending) |
| **Stage 0 GPU check** (22 Nov 2026): RTX 3050 6 GB Laptop GPU visible inside WSL2 Ubuntu, driver 610.60, CUDA 13.3, 0 MiB used | Owner's `nvidia-smi` output; EXPERIMENT_PROTOCOL §11 |
| **Focused novelty check + seven full-text reviews** (23 Nov 2026) | RESEARCH_LOG §5, E38 |
| **T0: local LLM** (23 Nov 2026): Ollama 0.40.17 in the main WSL Ubuntu, Qwen3 4B Instruct-2507 and Gemma 3 4B pulled; runs 100% on the GPU after a service restart (~53 tokens/s on short prompts) | RESEARCH_LOG E40; README |
| **T1–T3 code** (23 Nov 2026, branch `t1-t3`): spec normaliser + D5.1 keyword scan, test format + static validator, Ollama client with GPU/truncation guards and resume cache, CLI. Compiled and partly tested in the assistant's workspace with stand-ins (Maven Central blocked there); `mvn package` on the owner's machine: 26/26 tests; compaction rule measured | ARCHITECTURE (implemented 23 Nov); E41, E42 |
| **T4 + G1 test** (23 Nov 2026): shared system prompt, prompt builder, `g1` command. G1 on the owner's machine: fp16 KV cache did not fit at 12,288 or 16,384; with flash attention + q8_0 KV cache both fit fully (3.56 / 3.90 GB); largest held-out prompt 8,973 tokens, no truncation; median call ~12.7 s; projection 17.8 h for 4,365 calls (within the 40-hour rule, five seeds kept); outputs not bit-reproducible (R36). One hard reset in performance mode (R35); completed in balanced mode | RESEARCH_LOG E43; DECISIONS D44 (PROPOSED) |
| **T5 test runner** (23 Nov 2026, branch `t5-exec`): HTTP step runner with reference substitution, assertions, extraction, run-level outcomes, secret redaction and full exchange records; suite runner (D26, reset before each run, isolated re-runs); reset adapters (none; command + health check) with the Dolibarr database/documents reset script; target files; `exec` command. Built and smoke-tested on the owner's machine (E44): Dolibarr 2/2 PASS with the reset verified identical, RESTCountries PASS/PASS/deliberate FAIL; merged to `main`. Podman and nocodb reset scripts not yet written | ARCHITECTURE (T5); RESEARCH_LOG E44 |
| **Final quality control** (23 Nov 2026): predicate counts per project, executability per C strategy, prompt sizes, statistical sensitivity | RESEARCH_LOG E39; proposal §3 |

## What has NOT been done (historical list, as of 23 Nov 2026; superseded by "Where things stand")

- Two defects reproduced (restcountries#235, dolibarr#23179), one run each; the rest of the development set is not yet validated.
- The Dolibarr spec is not yet sanitised (D5.1 keyword scan and owner review happen in Phase 2, in the input loader).
- The probe is not the D5.1 input loader: no allow-list, no manifest, no spec normalisation.
- No pipeline code, DSL, catalogues, prompts or generated tests.
- Systematic novelty check: focused check done (E38); saved-string database recheck still due before submission.
- No executor, reset adapters, feature extractor, catalogue text, selector or verdict engine yet (T5–T10). The model-quality test (T6, D43 checks 2–4) has not been run; G1 covers check (1) and a first speed estimate only.
- Protocol **not frozen**; budgets (*s*, tokens, caps), LLM model and reviewers TBD.

## Decisions awaiting the owner (historical list, as of 23 Nov 2026; current open decisions are under "Next task")

1. **D30 (owner action, before the freeze on Day 6):** name the validator and the two arm-blind reviewers and confirm availability (validator Days 7–8, reviewers Days 8–9). Roles and independence rules: DECISIONS D30.
2. **D43 threshold:** strategy adherence ≥ 50% per arm is a default set by the drafting assistant; change it before Day 5 if wanted.
3. *Resolved 23 Nov 2026:* D45 approved with clarifications (rubric final first; Partial = failure; independent second coder; 50% kept). D30: the owner is arranging the reviewers; names follow once confirmed.

*Resolved 23 Nov 2026 (night):* D44 approved with conditions (archiving of every raw response, prompt, configuration, seed, model details and validation result; GPU monitoring; resumable runs).

*Resolved 23 Nov 2026:* D32 (option b, 5 seeds kept), D41 (QC corrections), D42 (Podman reporting), D43 (mandatory feasibility checks); documentation commit approved.

*Resolved 23 Nov 2026:* Phase 2 start (ten-day plan, D23); LLM provider/model (D27: local, no cost); primary statistical procedure (D29).

## Phase 1 checklist (revised 16 Nov 2026)

Environment
- [x] Verify benchmark counts, taxonomy, CLI and prerequisites from primary sources
- [x] Choose pilot subjects → now the development set (D7.1)
- [x] Confirm dev OS/IDE — Windows + IntelliJ IDEA (D9: Windows + WSL2 + Docker Desktop)
- [x] Verify WSL2: Ubuntu starts; Docker Desktop running with WSL integration for Ubuntu (`docker run hello-world` inside Ubuntu); files in the WSL filesystem
- [x] Install toolchain in Ubuntu: Java 21, Maven, Python 3.9+ venv, Go 1.16+, Git, GitHub CLI
- [x] PostgreSQL via Docker: `postgres:16` (16.16) runs; digest recorded (21 Nov 2026). Project database set up in Phase 2/3
- [x] Install Defects4REST at commit `265db11` (D1.1); run `defects4rest --help`

Development-set feasibility
- [x] Deploy restcountries#235 buggy → reproduce "Kiev"; deploy patched → "Kyiv" (20 Nov 2026, E27)
- [x] **Dolibarr go/no-go (R13):** deploy dolibarr#23179 buggy and patched; reproduce with curl (E29). Outcome: conditional go (D17, 21 Nov 2026)
- [x] **Script the Dolibarr setup** (install wizard, API + Products modules, admin API key) within two working days (D17): done 22 Nov 2026, validated on both #23179 versions (E34)
- [x] Dolibarr product-generated spec at the reference version with all API-capable modules enabled (R14 → D22, 22 Nov 2026): 392 operations (E36)
- [x] Minimal Java 21 program: load spec, list operations, send one request, capture status + body — done 22 Nov 2026 against Dolibarr (E35)
- [x] Run the probe against RESTCountries — done 22 Nov 2026 on #235 buggy (E35)

Holdout feasibility (**metadata only — do not open holdout ground truth**; see CLAUDE.md)
- [x] **X5 Podman:** reference version deployed in an isolated WSL distribution in about 1.5 min (22 Nov 2026, E37); Podman stays in the holdout
- [x] **X8 official specs:** nocodb and flowable-engine found; kafka-rest none (E33) → excluded (D20)
- [x] Reference-version date/ancestry checks and hook check (function names only) for each eligible holdout project (E32); all remaining projects pass under D13.1
- [ ] Record exact versions (benchmark commit, Docker images, JDK) — done for the environment and RESTCountries (E27, EXPERIMENT_PROTOCOL §11); Dolibarr and PostgreSQL digests recorded (21 Nov 2026); repeat per subject

First concrete milestone (Handover §11, unchanged): a locally running benchmark REST API, a readable OpenAPI spec, and a minimal program that sends a request and captures the response. **Not** a dashboard. Reached for Dolibarr and RESTCountries on 22 Nov 2026 (E35).

## Roadmap (Handover §10, mapped to the approved methodology)

| Phase | Scope | Status |
|---|---|---|
| 1 | Environment, benchmark setup, feasibility checks (above) | **Complete (22 Nov 2026)** |
| 2 | Arm A end to end on RESTCountries: input loader + manifest, spec normaliser, explorer, LLM generator, DSL, static validator | Not started |
| 3 | Replayer and verdict engine: snapshots, repetitions, isolated re-runs, outcome classes; results store | Not started |
| 4 | Feature extractor, selector, catalogues B and C (development set only) | Not started |
| 5 | Development runs; calibration of *s*, *k*, tokens; catalogue divergence test; freeze (EXPERIMENT_PROTOCOL §13) | Not started |
| 6 | Holdout evaluation, blinded confirmation, statistics | Not started |
| 7 | Integrated application (DB-backed experiment management; optional React) | Not started |
| 8 | Research paper | Not started |

Handover §9 pre-implementation work:

| Item | Status |
|---|---|
| A — freeze a feasible taxonomy | Replaced by the catalogue design; frozen in Phase 5 |
| B — validate benchmark environment | Phase 1 |
| C — freeze experiment protocol | Methodology approved; freeze in Phase 5 |
| D — focused novelty check | Open |
| E — pilot | Phase 5 development runs |

## Possible future research directions (recorded, NOT started)

- **State-aware REST API test generation** (recorded 5 Dec 2026 at the owner's request). Motivation: in the frozen study, tests that need existing resources rarely held on the reference version (preliminary, RESEARCH_LOG E106). Idea to examine later: ground generated tests in real resource state (identifiers from the exploration record, or explicit creation of prerequisites before the operation under test). Closest work to compare against first: producer–consumer dependency inference (RESTler), operation-dependency graphs (KAT, SAINT), response-driven refinement (arXiv 2501.18145). Not to be implemented without a new, separately approved study design; would need untouched held-out projects.
- **Oracle-catalogue extension of SATORI evaluated on real buggy/fixed defects** (investigated 5 Dec 2026; recommendation recorded in chat only). Gate before any work: a counts-only scope check of how many Defects4REST defects manifest in response content.

## Open questions / blockers

1. ~~WSL2/Docker integration not yet verified.~~ Resolved 19–20 Nov 2026 (environment row above).
2. ~~If the Dolibarr setup cannot be scripted within the D17 time box, apply D16.1.~~ Resolved 22 Nov 2026: scripted (E34).
3. Podman feasibility (X5) determines the final holdout size (R12).
4. Budgets and LLM model choice: TBD in Phase 5 calibration, pinned before the holdout (D15).

## Ten-day schedule (D23; gates G1–G4)

| Day | Work | Gate |
|---|---|---|
| 1 Mon 23 Nov | Owner: install Ollama + 2 models; name D30 people before Day 6. Build: T1 project-level specs + normaliser | — |
| 2 Tue | T2 DSL + validator, T3 LLM client, T4 speed/VRAM/truncation test with the largest held-out prompt; nocodb reference deploy (4 h box) | G1 |
| 3 Wed | T5 executor + reset adapters, T6 Arm A + model test (60 + 10 calls) | G2 |
| 4 Thu | T7 feature extractor, T8 catalogues B/C (structured, examples, parity), overlap table, selector; T9 divergence; T10 verdict engine | D12 rule |
| 5 Fri | T11 analysis scripts; T12 development validation (RESTCountries 15 defects × 3 arms × 2 seeds; Dolibarr breadth; C∅); timing → binding 40-hour rule | G3 |
| 6 Sat | T13 freeze + tag; evening: held-out generation (Podman) | G4 |
| 7 Sun | nocodb generation; Podman builds + execution; X6/X7 by the validator | — |
| 8 Mon | nocodb execution; re-runs, isolation, attribution, arm-blind confirmation | time rule (D32) |
| 9 Tue | Analysis (D29, A1–A4); results writing | D11 rule |
| 10 Wed | Complete first draft | — |

Paper sections (introduction, related work, approach, design, threats) are drafted in parallel on Days 1–8.

## Next task

**15 Dec 2026, midday — next.** **Owner (WSL), in this order:** (1) the single A2 candidate run (D80 (6)): copy `run-default/cache` into a new `run-a2` directory, `Diagnose --adjust A2` on the 60 items with the same inputs, spec, target and model, then `op_point.py --candidate-run`, then `dev_eval.py` on the run the record adopts; paste the aggregate outputs and the `op_point.json` hash (laptop in balanced mode, plugged in; ≈ 226 new model calls). (2) Fetch the day4f bundle (range `ec72611..` this docs commit) and push `followup-diagnosis` (GitHub is still at `ec72611`). (3) Decide the open observation before the freeze (provenance tags expected status codes as UNGROUNDED: 37/60 development items, 570/745 frame units; Claude recommends keeping it as designed and disclosing it). **Claude:** complete DEV-4 (C1, adoption, record hash), record the H2 comparator and the development evaluation (E133+), then prepare the system-freeze materials for the owner's decision. Not allowed yet: system freeze, held-out draw, held-out sheets, held-out method runs; `PROTOCOL.md`, guide v2 and `freeze-v1` unchanged. Model: Opus 5.5, high.

*[Historical entry. Superseded: the development sequence ran (E130–E132); the push of `d20d83e` did not reach GitHub.]* **15 Dec 2026 — next.** **Owner (WSL):** push the bundle; build and test (`mvn -o test` 185, Python 114 + 17); run the development sequence (design note §5): inputs (60-item hash must equal E129 `f40942ca…7eba`), FDR parity over 745, `diagnose --sc-only` over 745, `diagnose` on the 60 (Ollama, D55 model; laptop in balanced mode, plugged in), `op_point.py` (one candidate run only if it names one), `dev_eval.py`; paste the aggregate outputs. **Claude:** check the outputs, record evidence, operating-point outcome in `DEVIATIONS.md` if a candidate was run, H2 comparator result; then prepare the system freeze for the owner's decision. Open observation: provenance tags expected status codes as UNGROUNDED (documented response codes are not a PV source under the D78 design); count to be reported from the run; any change needs a decision before the freeze. Model: Opus 5.5, high. Not allowed yet: system freeze, held-out draw, held-out sheets, held-out method runs.

*[Historical entry. Superseded: bundle pushed (GitHub at `ec72611`), loader run done (E129); Day 4 under way.]* **14 Dec 2026 — next.** **Owner:** (1) push the bundle of commits `58247fb`, `99d47cb` and the stage-3 docs commit from WSL; (2) optional but recommended before Day 4: in WSL, run the loader once over the development `calls.jsonl` and the 745 development units (join checks on real data; it refuses non-Dolibarr records) and run `mvn test`. **Claude:** Day 4: LLM component, operating point, H2 comparator, development run of all 7 methods, every input via `authored_assertions.diagnosis_input` (D79); wire `restdd.diagnose.ScEngine` into the hybrid. Model: Opus 5.5, high. Progress review on 15 Dec; schedule unchanged.

*[Historical entry. Superseded: §4.6 part 2 is done (E128).]* **13 Dec 2026, afternoon — next.** **Claude:** §4.6 part 2: SC rules (§4.5) with one positive and one negative synthetic fixture each, and a whitelist-only loader (no arm, strategy or prompt in any method input); design first (Opus 5.5, high). Then Day 4 (LLM component, operating point, H2 comparator, development run). Progress review on 15 Dec; schedule unchanged.

*[Historical entry. Superseded: the push is done (`f722457`), Z received guide v2 on 13 Dec, 11:55 IST, and item (1), the Podman/nocodb base-URL normalisation, is done (E127).]* **13 Dec 2026 — next.** **Owner:** push the 13-Dec bundle from WSL; send Z `restdd-repo\followup\z-guide-v2\ANNOTATION_GUIDE_v2.md` (that file only, SHA-256 `6d5b0637…f065`) and give the date, time and channel. **Claude (before any held-out sheet):** (1) Podman/nocodb base-URL normalisation in the extractor, with tests; (2) §4.6 part 2: SC rules + positive/negative fixtures, whitelist-only loader (no arm, strategy or prompt in any method input); then Day 4 (LLM component, operating point, H2 comparator, development run). Progress review on 15 Dec; schedule unchanged.

*[Historical entry. Superseded on the Z issue: Z received guide v2 on 13 Dec, 11:55 IST.]* **12 Dec 2026 — after the 60-item consensus check (E121, E122).** **Owner:** push `followup-diagnosis` if Claude cannot. **Next work:** held-out title policy (D73, due Day 4); Z's guide v2 issue before Day 5; Day-3 system work (contract checks + unit tests, protocol §4.6; FDR verification, §5). Model: Opus 5.5, high, for D73 and the Z issue; Sonnet 5.5, medium, for contract-check code.

*[Historical entry. Superseded on Z's guide issue: Z received guide v2 on 13 Dec, 11:55 IST.]* **11 Dec 2026 (later) — after the v2 freeze (E120).** **Owner:** push the freeze bundle (commit + tag); send each annotator their own zip; collect both label files and compute their SHA-256 before any comparison. **Claude:** freeze both files by hash, run `agreement.py` on the 20 items (gate: coarse κ or AC1 ≥ 0.5, with CIs), then consensus on all 60 (key evidence for the 34 agreed items not yet discussed). Still open: Z's guide issue (before Day 5), held-out title policy (D73, by Day 4), Day-3 system work (§4.6, §5). Model: Opus 5.5, high.

**11 Dec 2026 — after the stream-3 draw (E119).** **Owner:** (1) push `restdd-repo\day3d.bundle` from WSL and rerun the tests (expected 46, `unittest`); optionally reproduce the stream-3 fingerprints in WSL (commands in the handoff). (2) Approve, explicitly and separately: the v2 freeze (with tag), the issue of v2, and the issue of the 20 stream-3 sheets. **Claude, after (2):** freeze v2 (hash, tag), add the frozen guide and the Swagger file to the package, issue. **Then:** both annotators label the 20 items on frozen v2 → post-revision agreement check → consensus on all 60 (key evidence for the other 34 agreed items too). Day-3 system work (§4.6, §5) and the held-out title policy (D73, by Day 4) remain open. Model: Opus 5.5, high, for the freeze, agreement and consensus; Sonnet 5.5, medium, for contract-check code.

**10 Dec 2026 — after the consensus (E118).** **Owner:** push `restdd-repo\day3c.bundle` from WSL; choose the D76 allocation (A recommended). **Claude, after the choice:** draw stream 3, record fingerprints, build and deliver (not issue) the 20 sheets. Owner approvals still needed for the v2 freeze and for issuing v2 and the sheets. Model: Opus 5.5, high.

**9 Dec 2026, 01:45 IST — Day 3 continued (E117, D75 PROVISIONAL, D76 PROPOSED).** **Owner:** (1) Push the bundle `restdd-repo\day3b.bundle` from WSL and rerun the tests (expected: 46, `unittest`). (2) Choose the stream-3 allocation (D76: A min 2, n = 20, recommended; B min 3, n = 21; C no minimum). (3) Hold the consensus meeting with the friend using `restdd-repo\followup\day3-consensus\CONSENSUS_MEETING_dev6.md`; fill `consensus_dev6.csv`, compute its SHA-256 and send both. (4) Approve, explicitly and separately, the v2 freeze and the issue of v2 and of the stream-3 sheets. **Claude, after (2):** draw stream 3 once, record the fingerprints, build the 20 sheets with `--exclude-ids`, run the leak scan, deliver (not issue) them. **Then:** both annotators label the 20 items on frozen v2 → post-revision agreement check → consensus on all 60 under v2 (key evidence for the remaining 34 agreed items as well). Day-3 system work (contract checks + unit tests, protocol §4.6; FDR verification, §5) is still open; held-out title policy is due by Day 4 (D73). Model: Opus 5.5, high, for the draw, consensus records and agreement; Sonnet 5.5, medium, for contract-check code.

**9 Dec 2026 — Day 3 (E115, D75).** Agreement on the 40 development items with guide v1.1 meets go/no-go B. **Owner and friend decide D75:** adopt guide v2 (two clarifications; 20 fresh development items labelled by both on v2) or keep v1.1 and settle the two patterns at consensus. **Then:** consensus meeting on the 5 disagreements (and S8720 if v2), from the sheets only, key evidence recorded; Day-3 system work (contract checks + unit tests, protocol §4.6; FDR rules + verification, §5). **Risk to plan for:** at 6.2 min per item, 240 held-out items take ≈ 25 h per annotator (Days 5–8); any change to the held-out size is a protocol deviation and needs a recorded decision. Held-out title policy due by Day 4 (D73). Model: Opus 5.5, high, for consensus and guide; Sonnet 5.5, medium, for the contract-check code.

**8 Dec 2026 (later) — Day 2 sheets issued (E114).** `de6bcd6` is on GitHub (owner pushed from WSL). The 40 development sheets (original titles, same-suite sentence; sheet-set fingerprint `92e865be…7c71`) were rebuilt from the committed code and delivered with `labels_annotator1.csv`, `labels_annotator2.csv`, a combined file and `README_ANNOTATORS.md` to `restdd-repo\followup\day2-dev-sheets\`. The leak scan reports 20 catalogue-name hits, all in titles (expected under D73 option C; the script exits 1 by design). **Open before labelling starts:** (1) owner to confirm that annotators have the exact Swagger file the Day-5 run used (the sheets link into it); (2) start time for annotators 1 and 2; (3) the id key (`private/id_key.csv`, shows strata) is **not** delivered; it stays with the data controller and is regenerable. **Next:** both annotators label with guide v1.1 and do not compare until both files are frozen; then Day 3 agreement review (five E109 points; κ or AC1 ≥ 0.5 after at most one revision). Model: Opus 5.5, high, for the agreement review.

**8 Dec 2026 update (E112):** WSL verification round 1 passed for the input hash, 32 tests, both sampler fingerprints, and the Day-1 rerun (frame, exclusions, summary byte-identical; 46 removed frame units = 29 + 17). The corrected `exclusion_check.py` then passed on the real key files (E113): WSL verification is complete. Owner on 8 Dec: commit and bundle approved, D72 promoted to PROVISIONAL, same-suite sentence added to the starting-state line (33 tests). Next: push the commit from WSL, then rebuild the 40 development sheets and issue them to the two annotators. Annotators: owner = annotator 1, friend = annotator 2; Z has no development role.

**7 Dec 2026, evening (Day 2, remaining) — owner decisions received.** Titles: option C (D73). Working copy: WSL plus GitHub (D74). Starting-state wording kept cautious. D72 stays PROPOSED. **Nothing is committed and no sheet is issued** until: (1) WSL verification: 32 unit tests, both sampler fingerprints (sample keys `1655804c…cf16`, frame `b6d3991d…a935`), input-file SHA-256 (E111), `exclusion_check.py` all PASS, and the Day-1 `frame_verify.py` rerun reproducing the 46 removed frame units (29 Podman, 17 nocodb); (2) the documentation review is accepted; (3) the WSL repo state has been inspected and preserved before the two bundles are applied. Then: owner and friend label the 40 development items separately with guide v1.1; Z has no development role (Z receives only the final guide before Day 5 and labels 60 held-out items). Held-out title policy decided by Day 4 (D73). Day 3 agreement review follows.

**7 Dec 2026 — Follow-up Day 2 (protocol §10).** (1) Draw the 40 Dolibarr development items from the Day-5 run (stream 2 of seed 20261207; sampler design fixed before it is run). (2) Build the evidence extractor and renderer (anonymised sheets, protocol §6.4) with unit tests. (3) Owner and friend label the 40 development items with the frozen guide v1.1. Model: Sonnet 5.5, medium, for the extractor/renderer and tests; the owner runs builds and tests and pastes summary lines only.

**4 Dec 2026 (later) — Paper draft 3 prepared after the co-author review; NOT committed until the owner reviews it. Raw archive fingerprinted (E104).**

**4 Dec 2026 — Independent audit DONE (E102, `docs/paper/RESULTS_AUDIT.md`): 0 numerical mismatches; record inconsistencies annotated. Title D66 adopted. Paper draft 1 written: `paper/main.tex` (5 pages, compiles), outline and evidence map in `paper/OUTLINE.md`.** *Open before submission (owner):* venue and page limit; authors and affiliations; AI-use wording; supervisor and friend review. *Done:* references verified and prior-art recheck recorded (E103); figures A–D with data; paper now 6 pages with the funnel figure.

*Before:* **3 Dec 2026 20:10 IST — EXPERIMENT COMPLETE.** All held-out data collected and analysed (E93–E101). Heads-up given as a report with six owner decisions (title, venue and page limit, draft format, framing, further experiments, authors and AI disclosure): https://claude.ai/artifact/6cT9YvGjz7ahxLkhWKgp97 . Next: the owner decides; then prior-art refresh and the paper draft from the recorded results only.

*Before:* **3 Dec 2026 20:00 IST — Confirmatory analysis DONE (E100): no Holm-significant RQ1/RQ2 result.** Remaining before the paper: A4 adherence on the held-out runs (descriptive; seed 4547; two AI coders), then the paper heads-up to the owner.

*Before:* **3 Dec 2026 19:50 IST — Held-out execution COMPLETE for both projects.** Podman: primary A 0 / B 0 / C 2, secondary C 1 (20 defects, E97). nocodb: no candidate in any defect; X6 not established (E99). Next: record nocodb X6 verdicts; A4 adherence (both projects, seed 4547, coders Sonnet 5.5 / Opus 5.5); pooled statistics (primary, secondary, nocodb sensitivity); then the paper heads-up.

*Before:* **1 Dec 2026 06:30 IST — nocodb generation COMPLETE and checked (E98); selection done (659 pairs); X6-only pass RUNNING.** Next: X6 bundle → validator verdicts → nocodb execution → export, attribution, AI review (web search off, effort High), unblinding → A4 adherence (both projects) → pooled statistics.

*Before:* **30 Nov 2026 18:45 IST — Podman COMPLETE (E97): primary A 0 / B 0 / C 2, secondary A 0 / B 0 / C 1 of 20 defects.** Next: nocodb (generation running → check, endpoints, select, X6-only pass, execution, X6 verdicts, export, attribution, AI review, unblinding), then held-out A4 adherence and the pooled statistics (`build_y.py`, `detection.py`).

*Before:* **30 Nov 2026 18:35 IST — Podman exported and attributed (E96): 2 candidates on 2 of 20 defects, both Attributed; 2 evidence groups.** Next: AI review of `runs/heldout-podman/review/review_sheet.csv` by two reviewers (Sonnet 5.5, Opus 5.5; frozen prompt), `review.py expand`, then open the mapping; nocodb generation running.

*Before:* **30 Nov 2026 18:25 IST — Podman X6 FINAL (E95): 20 pass, 2 fail, 1 X7.** Next: record verdicts in the private validator record → `run_heldout.py --export-only` (Podman) → `review.py attribute` / `group`; nocodb generation running.

*Before:* **30 Nov 2026 17:40 IST — Podman execution FINISHED (7.65 h, E94). nocodb generation RUNNING** (started ≈ 17:10 IST from the `freeze-v1` worktree `~/restdd-freeze-v1`, same jar; 23/23 frozen files OK). **X6:** 10 pass, 1 fail (19159), 11 adapted re-probes pending (`x6_rerun.py`, private probes), 25881 X7. Next: adapted re-probes → final X6 verdicts recorded → `run_heldout.py --export-only` → attribution; after nocodb generation: check, endpoints, select, X6-only pass, execution.

*Before:* **30 Nov 2026 07:00 IST — Podman held-out execution RUNNING** (started ≈ 06:43 IST after four start-up fixes, §14 row; no suite had run before). Checked on the first two defects: each deploy really rebuilds and installs the target version (incremental Go builds, 6–22 s; installed binary's Git Commit = the deployed version; buggy and patched HEADs differ); X6 probes ran one command block per version, outputs kept privately; s1 ≈ 6.8 s per suite, so the run should take well under the 15–17 h estimate (to be measured). Next when it finishes: summary, X6 verdicts by the validator, `--export-only`, then nocodb generation.

*Before:* **30 Nov 2026 06:20 IST — Podman generation COMPLETE and checked (E93): 2,475/2,475 calls, frozen configuration, gitDirty explained (untracked g1 folders only). Defect record, endpoint file, D64 selection (1,573 pairs, 2.79%) and dry run done.** Next: Podman execution (`run_heldout.py`, Docker Desktop quit; ≈ 15–17 h estimated, measured); then validator X6 verdicts and `--export-only`; nocodb generation after Podman execution (not concurrently); then nocodb X6 pass and execution; attribution, review, analysis.

*Before:* **29 Nov 2026 19:45 IST — `analysis/stats/check_generation.py` added** (freeze-v1 configuration, missing/duplicate calls, schema failures per arm and seed). First step after each held-out generation finishes: run it and record the result in RESEARCH_LOG. Then as below.

*Before:* **29 Nov 2026 20:30 IST — execution tooling ready (E92, D65)** while Podman generation runs. After generation: `validator_record.py init` (both projects), D64 selection, Podman execution with X6 probes (`run_heldout.py`), nocodb generation, nocodb X6 pass and execution, X6 verdicts, export, attribution, review, analysis.

*Before:* **29 Nov 2026 19:00 IST — Podman held-out generation RUNNING** (started 18:58 at `freeze-v1` = `9ca246e1…`; 2,475 calls expected, ≈ 12–13 h; E91). Then nocodb generation (1,890 calls); verify call counts, missing calls and schema failures per project; validator endpoint extraction; D64 selection and execution (times and selection counts per project); preserve every raw result. Friend's paper wording: primary = endpoint-attributed differential detection *within a predefined, defect-relevant execution scope*; never combine primary and secondary counts; disclose the nocodb hook exclusion (5 primary nocodb defects).

*Before:* **29 Nov 2026 20:00 — METHODOLOGY FROZEN: tag `freeze-v1`** (friend's approval with six conditions, `docs/frozen/FREEZE_MANIFEST.md`; verification E90). Next: verify the frozen files on the owner's machine (`sha256sum -c`), then Podman held-out generation (A, B, C × seeds 1–5, ≈ 12 h), then nocodb (≈ 10 h); after generation the validator extracts the endpoint files (script only) and commits them with X6/X7; then D64 selection and execution (time and selection counts recorded per project). **Paper obligations from the approval:** primary vs secondary outcomes kept distinct; AI agreement never called human validation; adherence descriptive only, never evidence that strategies are ineffective; discuss low power (E89), the failed G2 gate (D55), adherence (E74, E80) and same-family AI reviewers.

*Before:* **29 Nov 2026 19:45 — freeze review ready: `docs/frozen/FREEZE_MANIFEST.md`; §13 checklist complete except the tag (E89: selector checked on development data, execution ≈ 11–12 h with D64, planning power low). Waiting for the friend's approval of the freeze.** After approval: tag `freeze-v1`, then held-out generation (Podman, nocodb; ≈ 24 h wall), validator endpoint extraction, execution, review, analysis, draft.

*Before:* **29 Nov 2026 19:20 — D64 approved (pre-freeze amendment) and implemented (`review.py select`, 28 review tests pass); development check of the selector pending on the owner's machine.** Then the §13 freeze checklist.

*Before:* **29 Nov 2026 19:00 — 40-hour projection: 22.2 h with margin → 5 seeds kept (E88). Execution projection: full held-out execution ≈ 550 h → infeasible; D64 (endpoint-targeted execution) PROPOSED and escalated to the friend. Freeze blocked until D64 is decided.** nocodb fixture completed and re-explored (31/50 JSON).

*Before:* **29 Nov 2026 18:40 — RESTCountries end-to-end check passed (E87: 0 candidates from generated tests; the pipeline control reproduced, exported, attributed and grouped exactly as expected).** Added `generate --prompt-stats` and `analysis/stats/projection.py` for the binding 40-hour projection. Next: nocodb fixture completion and re-exploration (D63), prompt sizes for Podman and nocodb, projection, §13 checklist, freeze.

*Before:* **29 Nov 2026 15:25 — D62 approved and committed; nocodb inventory verified (E86: 6 defects, unchanged).** Running: RESTCountries end-to-end check. Next: nocodb fixture completion and re-exploration (D63); 40-hour projection; §13 checklist; freeze. Owner: minor decisions are delegated to the assistant; only critical ones go to the friend.

*Before:* **29 Nov 2026 15:45 — D62 corrections applied (E85); Podman explored (E84); both held-out projects explored. Awaiting the friend's review of the final diff, tests (22 + 10 pass) and example review sheet before any commit.** Next: RESTCountries end-to-end check, 40-hour projection, §13 checklist.

*Before:* **29 Nov 2026 16:00 — D62 PROVISIONAL (friend's safeguards applied); D62 tools built and tested (E83); awaiting the friend's review of the wording and grouping code before any commit.** Owner's decision: the university circular is not considered; S1–S6 dropped. Remaining before the freeze: Podman exploration, RESTCountries end-to-end check (now also exercising `review.py`), binding 40-hour projection, §13 checklist, optional nocodb fixture completion (E82).

*Before:* **29 Nov 2026 15:00 — D61 not approved; D62 proposed; supervisor approval needed (S1–S6) before the freeze.** No human reviewer is available. The friend flagged that the university's major-project circular restricts AI tools to proofreading and paraphrasing. D62: primary detection = D4.1 differential + mechanical attribution to the benchmark's triggering endpoints (feasible, E81); blinded review (5 verdicts incl. Inconclusive) only as a secondary analysis by supervisor-approved reviewers; candidate consolidation into evidence packages. Pre-freeze tasks continue meanwhile (nocodb exploration in progress). **Freeze blocked until S1–S6 are answered.**

*Before:* **28 Nov 2026 20:30 — D60 approved; pre-freeze tasks resumed.** Friend's decisions (relayed by the owner): Option 1 and held-out A4 (descriptive) approved; continue with the RESTCountries end-to-end verdict check, Podman and nocodb exploration (counts only), the binding 40-hour projection and the §13 checklist; resolve D46 (D61 proposed); no held-out runs before the freeze; escalate any unexpected failure; **no further redesign or optimisation**; no commit or push of methodological changes until the documentation and freeze checklist are ready for review.

*Before:* **28 Nov 2026 16:45 — STOPPED (E80).** The second D45 measurement failed (B 28.3%, C 21.7%). Per D45 step 5 and the friend's conditions: no further changes; waiting for the owner's and friend's decision on the escalation report (proposal D60). Nothing frozen.

*Before (D59 plan):* (1) owner pulls, rebuilds, runs all tests; (2) second D45 measurement: `generate` arms B,C, seeds 3,4, cap 60, **R14 spec** `dolibarr_r14_9d4007e_swagger.json`, `runs/dev3-dolibarr` (the `dev2-dolibarr` attempt used the wrong spec, E77) (GPU: balanced mode, plugged in, laptop raised, temperature log); (3) `run-suites` on the Dolibarr development deployment, `g3.py` for B and C; (4) `adherence.py sample runs/dev2-dolibarr --seed 4546`; the two AI coders; `score --two-coders`; (5) gate: pass → continue to the RESTCountries verdict-pipeline check, Podman/nocodb exploration (counts only), 40-hour projection, reviewer/validator arrangements, §13 checklist, freeze; fail → stop and escalate (D45 step 5).

*Earlier:* **23 Nov 2026 night:** D44 and D45 approved; the owner is arranging the D30 reviewers. **24 Nov 2026 (Day 2):** **nocodb reference deployed and verified in ~15 min (E45)**: official 0.90.3 image, no hook, generic fixture, SQLite-volume reset, smoke 4/4 PASS twice; nocodb confirmed as the second held-out project (D25); merged to `main`. **Podman reset verified (E46)**: cleanup reset with fixture-image reload, versioned base URL, default Podman config created; smoke 4/4 PASS twice; merged. **All four projects now have a verified runner and reset.** D47 (operation cap) approved. **T6 code written** (branch `t6-gen`: selector, generation run with archiving and GPU monitoring, `run-suites`, `model-test-report`; 4 new tests pass in the assistant workspace); D48 decoding settings approved (non-thinking mode recorded per call); **G2 part 1 done (E47):** T1 96.7%, T2 98.3%, Gate 0 passed, no thinking output; operation lists frozen (`docs/frozen/`). **G2 part 2 (E48):** T3 99.4% PASS; T4 automatic 54.1% (< 60%) — **manual check: 10/20 = 50% → T4 fails, G2 fails for Qwen as configured (E49)**; **D49 approved:** rubric R-T4 documented, shared-prompt rule added, classifier aligned; the first re-run used the old jar by mistake (build failed on an outdated test; E50: original configuration again, T1 91.7%, manual T4 30%); test fixed; the `mt3-*` re-run also used the old jar (E51; third sample of the original configuration: T1 91.7%, manual T4 75%); 20-test T4 samples proved too noisy (50/30/75%) → D50 approved (T4 on all executable tests, threshold unchanged). Re-scored on all tests (E52): the original configuration gives T4 47.6% / 50.9% / 50.6% (fails consistently); T1 failures are repetition loops → D51 length caps (adopted under the owner's delegation). **Real diagnostic done (E53):** T4 61.3% (from ~50.7% on the same seeds), T1 93.3% (still < 95%; 4 outputs cut at the cap). Capped outputs inspected (E54): caps work, but loops move to map sizes and key lengths, which the schema cannot cap → D52 PROPOSED (`presence_penalty` 1.5, same-seed test first). **D52 adopted (E55):** T1 96.7%, T4 57.7% (within noise of 61.3%), no language mixing. **T7 written** (`explore`, feature record, per-operation shapes in prompts; 5 new tests). **First exploration (E56):** RESTCountries 2/10 observed, Dolibarr 79 observed / 102 skipped (no data), wide objects hidden as maps, reset raced the database → fixed (map rule, identifier fallback, DB wait) and **generic Dolibarr fixture script** added; 42 tests pass. **Fixture loaded; Dolibarr re-explored (E57): 159 observed / 20 skipped**; two small exploration fixes (single-ID-key maps, own-section identifiers); 43 tests pass. **Both development projects explored (E58):** Dolibarr 161/181 observed, RESTCountries 9/10 (the two share port 8080: run one at a time). **Final G2 part 1 (E59): RESTCountries 20/20 schema-valid, 60/60 executed**; Dolibarr part delayed by a reset-script defect (fixed). **Final G2 for Qwen (E60): Gate 0, T1 96.7%, T2 99.4%, T3 100% pass; T4 54.9% < 60% → fail** (classifier confirmed 20/20). **Gemma G1 passed (E61: 2.83 GB in VRAM, 12.7 h projection)**; diagnostic shows Gemma omits body-assertion paths (2/60 tests valid) → **D53 PROPOSED** (per-type rules in the schema). D53 tests (E62–E63): Gemma 39/60 then 33/60 valid (pattern not enforced by Ollama) → **Gemma fails T2; both D27 candidates failed G2 → owner decision on the model (escalated 26 Nov 13:55)**; **owner chose a second Qwen G2 (D54): grounding rule in the shared prompt, seeds 7–8, Gemma deferred; prepared, uncommitted until the owner reviews the results**; owner builds, explores RESTCountries and Dolibarr, then the **final G2** (seeds 5–6, full configuration with shapes); Podman/nocodb exploration before the freeze. Follow-up: generic Dolibarr fixtures (most Dolibarr tests fail for lack of data). GPU peak 84 °C. Schedule is flexible: when a day's work finishes early, the next day's starts; fixed points are the freeze, the reviewer dates and the 2 Dec draft. **T5 core done and merged (E44).** Remaining T5 parts: Podman fixture image + cleanup reset script, nocodb deployment (4 h box) + container/SQLite reset script, second-role fixtures (2 h box). Then T6 (Arm A prompt + model test, D43 checks 2–4). Before every long model run: balanced power mode, plugged in, GPU temperature log running (R35).

*Earlier the same night:* **23 Nov 2026 late:** owner runs `g1` on branch `t4-g1` (performance mode, plugged in) with Podman's spec, context windows 12,288 and 16,384, compaction rule from E42; result decides `num_ctx` (or KV-cache quantisation) before T5. *Earlier:* owner builds branch `t1-t3` (`mvn package`), runs `normalise` on the four specs and `llm-check`; on success the branch is merged to `main`. Then T4 (G1 speed/VRAM/truncation test with the largest held-out prompt) and T5 (executor). *Earlier the same day:* doc update committed; Day 1 tasks T0 (Ollama install) and T1 (project-level specs for Podman and nocodb, spec normaliser). Implementation order: proposal §7 (T0–T17).

*Earlier (22 Nov 2026):* **Phase 1 checkpoint with the owner** (22 Nov 2026), then Phase 2: Arm A end to end on RESTCountries, starting with the allow-listed input loader, run manifest and spec normaliser (D5.1). Two owner inputs are needed before the LLM generator is built: the LLM provider/model, and approval of the primary statistical procedure (criterion 1 below).

**Phase 2 (owner instruction, 22 Nov 2026): Arm A end to end first; B and C are not implemented in Phase 2.** Phase 2 is complete only when these are also done and recorded:
1. **Statistics:** reconcile the progress report with EXPERIMENT_PROTOCOL §10 and confirm one primary statistical procedure, with justification (owner approval).
2. **Arms B and C:** check that they stay substantively distinct and experimentally fair (D3.1, D12; divergence rule, overlap table, R15).
3. **Spec normalisation:** decide how `$ref`s are resolved (ARCHITECTURE question 9; prompt size under D12) and how Dolibarr's non-standard `defaultValue` is handled (question 8, R29).
4. **Novelty:** the systematic prior-art check (R19) stays an explicit gate. No publication-level novelty claim anywhere until it is done and recorded in RESEARCH_LOG.

*Status of these criteria on 23 Nov 2026:* (1) settled by D29; (2) addressed by D31, D34, D35 and the QC pass (E39, D41 proposed); (3) still open, part of task T1; (4) focused check done (E38), pre-submission recheck still due. The "Arm A first; B and C not in Phase 2" sequencing is superseded by the ten-day schedule (D23): Arm A works end to end on Day 3, B and C are built on Day 4.
