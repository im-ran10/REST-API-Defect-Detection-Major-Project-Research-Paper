# Follow-up study: Day-1 verification record (6 Dec 2026)

**Status: APPROVED and FROZEN (7 Dec 2026)** by Claude under the owner's delegation, after a full review (D69, E108). One correction made at the review (§4, audit-file row: 8 keys, not 9); the open items of §6 are resolved there.
Protocol: Revision 9 (D67), with the Day-1 results filled in as Revision 9.1 (`PROTOCOL.md`). Branch `followup-diagnosis`; base commit 5d8519e.
Prepared by the drafting assistant (Claude) on the owner's laptop: the repository was copied from WSL to `C:\Users\imran\restdd-repo` with `cp -a`. Held-out records were read only by scripts that print aggregates.

## 1. Inputs and fingerprints

| Input | Fingerprint (SHA-256 unless stated) | Note |
|---|---|---|
| Held-out evidence archive `heldout-evidence.tgz` | `562d63e0e3e4051c5bd6c1a07fef2dea9339b5b15dacc5058c5c69677f60e38b` | matches E104; read in place; its `restdd-validator/` part (135 entries) was **not opened** |
| FDRRestTest archive `artefact.zip` (Zenodo 10.5281/zenodo.21964240, v1) | `e3906c2174580eebe0e84694ece50a8009067dc2cd1ea43b7c130963f52be95c`; MD5 `3ca0ea24862e17e5accd4b464f4d2432` | MD5 equals the Zenodo record's checksum |
| `followup/analysis/frame_verify.py` | `415cafcfeb04438da8327f97ef45b90e92db22b0a64d6c199c54b14e104054b2` | frame verification and exclusion audit; two independent runs give identical output fingerprints |
| `followup/analysis/out/frame_units.txt` (2,130 units: `project\|callId\|index\|episode defect\|stratum`) | `99917578c3a7b26311c9c7ff297f426ae837ed9862f859d2b7af06027d0a5d64` | **frame to freeze**; kept out of git with the held-out records (recommended) |
| `followup/analysis/out/exclusions.txt` (250 keys `project\|callId\|index`) | `ae34db27ce6733b80690c0d7bf26059fd991e6e6c7c2b6109cbcee9cfdb677f4` | **exclusion list to freeze**; kept out of git (recommended) |
| `followup/analysis/out/exclusion_sources.txt` (key + sources; informational) | `6c195c7230576efb27f906116ffa0338694e70e700d66b305302a5565b67b23c` | kept out of git |
| `followup/analysis/out/frame_summary.json` (N_h, n_h; aggregates only) | `03e5206f39061c030552f0f1e474a91c856a00c3c75f759bb52c98953e9a612d` | input to the power rerun |

Main set: the 20 Podman defects listed in `heldout-analysis/defects-main.csv` (the frozen experiment's primary analysis set). nocodb: all 5 executed defects. Screening records: `exec-<project>_<defect>-fix-s1.jsonl` (Podman 22 files, 20 used; nocodb 5).

## 2. FDRRestTest fidelity tier (protocol §5): **P (partial port)**

The full record is in `FDR_FIDELITY.md`. In summary:
- The diagnosis code (`feedback_repair/error_analyzer.py`, SHA-256 `9dfb68de…1aca`) is present and MIT-licensed, so not Tier O.
- Every rule is portable verbatim **except** the producer-edge clause of category 1 (`_unsatisfied_producer`). That clause calls `graph.producers_of` and `graph.was_exercised`, which no class in the archive implements, so not Tier F.
- That one clause (r2b) is ours (O); all other rules are tagged C.
- Disclosures:
  - The package's `marl.py` cannot run as shipped (missing modules; `RepairLoop` constructor and `execute()` mismatch).
  - The published repair ledger is not reproducible from the shipped analyzer: `trig_5` = 5,631 > 4,847 responses with status 401/403 over the same 120 runs, recomputed from the archive.

## 3. Frame verification (protocol §6.3 steps 1–5)

| Check | Podman (main set, 20 defects) | nocodb (5 defects) |
|---|---|---|
| (1) Duplicate `(callId, index)` within a file / meta mismatches / unknown calls | 0 / 0 / 0 | 0 / 0 / 0 |
| (1) Content-identical duplicates among frame units (extra copies; groups) | 35 in 27 groups (85 ignoring titles) | 39 in 31 groups (95 ignoring titles) |
| (2) Test executions on fixed versions (PASS / FAIL / SETUP_ERROR / INVALID / INFRA_ERROR) | 710 / 2,292 / 259 / 271 / 11 | 326 / 1,493 / 1 / 157 / 0 |
| (2) Unique tests with a first episode (FAIL + SETUP_ERROR) | 1,339 (1,184 + **155**) | 837 (836 + 1) |
| (2) Covariate: fixed versions failing per unit (1/2/3/4/5/6) | 828 / 226 / 80 / 26 / 147 / 32 | 407 / 280 / 73 / 77 / – / – |
| (3) Frame units removed by the exclusion list | 29 (20 of them A4-sample tests) | 17 (all A4-sample tests) |
| σ anomalies (no steps, no failed assertion, unknown type) | none | none |
| **N (frame after exclusions)** | **1,310** | **820** |

Notes:
- Podman SETUP_ERROR is now **counted** (155 first episodes, 152 after exclusions); the provisional 197 was a placeholder taken from all 22 files.
- The pre-exclusion σ counts differ from the provisional strata. For example, Podman `value` is 148 (provisional 124) and `field_missing` is 329 (provisional 352). The provisional bucketing was "believed but not re-verified"; these are the verified numbers.
- Content-identical duplicates stay separate units (the unit is the generated test); the count is disclosed.

### (4) Strata, allocation and inclusion probabilities (σ on the authored-order first failed assertion; strata < 15 merged into "rare"; ≥ 3 per stratum, remainder proportional, largest remainder)

| Project | Stratum | N_h | n_h | π_h | w_h |
|---|---|---|---|---|---|
| Podman | field_missing | 323 | 33 | 0.1022 | 9.79 |
| Podman | 404 | 295 | 31 | 0.1051 | 9.52 |
| Podman | 5xx | 200 | 22 | 0.1100 | 9.09 |
| Podman | SETUP_ERROR | 152 | 17 | 0.1118 | 8.94 |
| Podman | value | 146 | 17 | 0.1164 | 8.59 |
| Podman | 2xx3xx | 108 | 13 | 0.1204 | 8.31 |
| Podman | other4xx | 39 | 7 | 0.1795 | 5.57 |
| Podman | schema | 38 | 6 | 0.1579 | 6.33 |
| Podman | rare (header 9) | 9 | 4 | 0.4444 | 2.25 |
| **Podman** | **total** | **1,310** | **150** | | Σw = 1,310.0 |
| nocodb | field_missing | 253 | 24 | 0.0949 | 10.54 |
| nocodb | value | 225 | 22 | 0.0978 | 10.23 |
| nocodb | other4xx | 176 | 18 | 0.1023 | 9.78 |
| nocodb | 2xx3xx | 92 | 11 | 0.1196 | 8.36 |
| nocodb | 404 | 35 | 6 | 0.1714 | 5.83 |
| nocodb | schema | 33 | 6 | 0.1818 | 5.50 |
| nocodb | rare (401/403 5; SETUP_ERROR 1) | 6 | 3 | 0.5000 | 2.00 |
| **nocodb** | **total** | **820** | **90** | | Σw = 820.0 |

Weights sum to N_h in every stratum (check passed). Pooled Σw = 2,130.

### (5) Feasibility
- 150/90 is achievable with n_h ≤ N_h in every stratum.
- The Podman share of the combined frame is **0.615** (target 0.625 ± 0.05), so **within tolerance. No reallocation is needed and no owner decision is triggered.**

## 4. Exclusion audit (protocol §6.3 step 3)

**Rule applied:** every file that displayed individual held-out tests contributes its tests. A reference that names a whole LLM call without a test index excludes every test of that call (conservative).

| Source | Keys | Who saw it |
|---|---|---|
| Handoff named exclusion 1 `podman\|A\|1\|DELETE /images/{name}` (a whole call, no index) | 3 | drafting assistant (chat, 5 Dec) |
| Handoff named exclusion 2 `podman\|C\|4\|POST /images/create#1` (= the review candidate; candidates, mapping, blinded export, review groups/sheet, attribution) | 1 | AI reviewers, validator (assistant), owner (relay), drafting assistant |
| `docs/paper/RESULTS_AUDIT.md`, `docs/paper/audit/heldout_audit.json` (E102 audit: 7 held-out calls named, incl. the outcome-flip tests) | 8, in 6 of the named calls (6 from these files only; 1 is also an A4 sample; 1 is the candidate) **[corrected at the freeze review, 7 Dec 2026: was "9"; recounted by source combination, counts only]** | drafting assistant (E102) |
| Held-out A4 adherence samples (E101; `a4-podman`, `a4-nocodb` `sample_key.json`, 120 + 120 tests given to the two AI coders) | 240 | two AI coders; owner relayed the files |
| Validator material (`restdd-validator/`) | not opened (handoff rule) | validator = the assistant in a private folder (ledger rows 29 Nov–3 Dec): triggering endpoints, X6 probes, suite counts; its only test-level material is the candidate, already excluded |
| claude.ai chats | cannot be audited by script | the two named tests are the only individually discussed held-out tests recorded |
| **Union** | **250** (Podman 130, nocodb 120) = 3 + 1 + 8 + 240 − 2 overlaps | |

The protocol's §9 wording ("two individually inspected tests") is updated in Revision 9.1 accordingly.

## 5. Power simulation rerun (protocol §6.3 step 6, §7.1)

Run 6 Dec 2026 (cloud workspace; inputs are aggregate N_h only).
- Scripts: `followup/analysis/power/simlib.py` (SHA-256 `2d0e6f93…`, unchanged) and `sim4.py` (`73f43568…`), using the frame from `frame_summary.json`.
- Settings: R = 5,000 studies per scenario; **P = 10,000 permutations**; seed 20261205 with one generator per job.
- Before the run, the vectorised permutation test was checked to give results identical to `simlib.perm_test` (3 whole scenarios and 300 random problems, 0 differences). The allocation was checked to equal the frame script's.
- Jobs 0–9 ran first; the session interrupted the run, and jobs 10–33 were rerun with the same per-job seeds. That is equivalent to one run.
- Output: `followup/analysis/power/sim4_results.txt` (`faf252ad…`).

**(A) Monte Carlo** (pooled population-weighted test, α = .025; Wilson 95% MC intervals within ±0.014):

| Δacc | 0 | .05 | .10 | .15 | .20 |
|---|---|---|---|---|---|
| H2 power | .030 → see null check | .236 | .698 | .937 | .991 |
| H1 power | .025 | .203 | .618 | .902 | .983 |

- **Null check**, declared before it was run because the H2 null came out at .030 [.025, .035]: R = 20,000, fresh generators. **H2 .0232 [.0213, .0254]; H1 .0249 [.0228, .0272].** Both intervals contain .025, so the test is calibrated by the rule fixed in advance. Output: `null_check_results.txt` (`62280b6c…`; script `null_check.py` `d4304f4c…`).
- Per project at Δacc .10 (α = .05): Podman H2 .600, H1 .517; nocodb H2 .357, H1 .307. **Per-project tests are underpowered.**

**(B) Assumption ranges** (not CIs). Covered: concentrated and collapse error mechanisms; U = 25%; flattened cause distributions; baseline accuracy .50 / .70.

| | Δacc .10 | Δacc .15 |
|---|---|---|
| H2 | .47–.77 | .79–.97 |
| H1 | .35–.74 | .65–.96 |

The weakest case is the concentrated advantage.

**Reading** (unchanged from Revision 9): ≥ 0.8 power only for large pooled effects (≈ 0.15 macro-F1, more under adverse structure). Non-significant results are reported as inconclusive. The verified frame did not change the conclusions of the provisional runs; for example, H2 at Δacc .10 is .698 now against .686 provisionally.

## 6. Remaining before the freeze commit

**[Freeze review, 7 Dec 2026] Resolved under the owner's delegation (D69):** go/no-go A met; development frame = Day-5 run only (`dev3-dolibarr` not used; disclosed); key files: fingerprints only; sampling seed **20261207** (protocol §6.2); third annotator: attempted, with the fixed fallback of protocol §2.6. The items below are kept as written on Day 1.
- **Go/no-go A: met on the evidence; owner confirmation pending.** Checks on development data, which may be read:
  - The Dolibarr Day-5 run is already in the repository (`system/runs/dev-dolibarr/exec-day5.jsonl`): **745 unique failing tests** (FAIL 732, SETUP_ERROR 13), all with full step detail. That is far above the 40 (+20) development items.
  - The second-round run `dev3-dolibarr` is **not** in the repo copy. Owner: either supply it, or approve a Day-5-only development frame.
  - **RESTCountries qualifies** as supplementary (≥ 30 unique failing tests with full step detail): 106 on the end-to-end fixed version (`e2e-restcountries/exec-fix-s1.jsonl`); 231 over all its run files.
  - Frame verification passed and the simulation rerun is recorded (§5).
- Owner review of: this record, `PROTOCOL.md` (Rev. 9.1), `../guide/ANNOTATION_GUIDE_v1.md`, `SEPARATION_AUDIT.md`, the ledger entry, and the commit policy for the key files (recommendation: commit fingerprints and aggregates only; keep `frame_units.txt` and `exclusions.txt` with the held-out evidence).
- Step 7 (frame, exclusion list, allocation and seed frozen by fingerprint): the **sampling seed is not yet chosen**. Recommendation: fix it in the freeze commit before any sample is drawn.

## Annotation (7 Dec 2026; appended, nothing above changed)

Section 6 (list of what remains) says the Dolibarr Day-5 run "is already in the repository". Precisely: the path `system/runs/dev-dolibarr/exec-day5.jsonl` exists on the owner's machine, but `runs/` is git-ignored, so the file is **not on GitHub**. A copy used for the Day-2 draw has SHA-256 `3c7be2f47be84f2e5403b9c78cb50457f88597bb59f9ca7304e6c5e4c9acd9e0` (3,799,565 bytes). See RESEARCH_LOG E111.
