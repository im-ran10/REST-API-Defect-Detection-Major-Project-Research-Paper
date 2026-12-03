# Held-out results: consolidated audit and evidence package

**Status:** authoritative results record for the paper (4 Dec 2026). Every number below was recomputed from the
raw run records by an independent script, `analysis/audit/heldout_audit.py` (it does not import the pipeline's
`analysis/stats` or `analysis/review` code), over an unpacked copy of the owner's records (`heldout-evidence.tgz`,
3 Dec 2026, 181 MB unpacked: generation calls, every execution file, verdict/candidate/attribution files, reviewer
CSVs, analysis outputs, validator records, A4 coding). Its full output is `docs/paper/audit/heldout_audit.json`
(aggregates only). Where a number comes from a record that the script does not read, the record is named.

**Source keys** used below: `AUD.<path>` = a field of `heldout_audit.json`; `E<n>` = RESEARCH_LOG entry;
`D<n>` = DECISIONS; `§n` = EXPERIMENT_PROTOCOL section; `FM` = `docs/frozen/FREEZE_MANIFEST.md`.

Labels: **[P]** primary (pre-registered, §10, D62); **[S]** secondary (pre-registered, D62); **[Sens]** sensitivity
(declared in E99 after nocodb's lack of candidates was known); **[D]** descriptive (pre-registered as descriptive:
A4/D60, A5/D55); **[X]** exploratory (not pre-registered; added in this audit; must be labelled as such in the paper).

---

## 1. Audit verdict (read this first)

1. **The pipeline's numbers reproduce exactly.** The independent recomputation matches the pipeline on every checked
   item: the analysis sets (20 and 24 defects), all 300 + 360 Y cells of both outcomes, the exported candidates
   against a re-derivation of the D4.1 stages from the execution records, the sign-flip p-values, the Holm
   adjustment, the project-balanced means, the McNemar counts and both reviewer-agreement and adherence figures.
   Bootstrap intervals agree within resampling noise (different random generators). The audit found **0 numerical
   mismatches** (`AUD.issues` = []).
2. **Inconsistencies found in the written records (not in the computations), reported here and annotated in the
   records, not silently corrected:**
   - E94 says "five benchmark commits fetched by SHA" for Podman. The `check_shas.py` output shows **12 commits
     for 5 defects** were fetched (13831: 1, 14208: 1, 17763: 1, 17869: 1, 24886: 8); for nocodb, 2 commits for
     1 defect (2776). The owner report of 3 Dec repeats "five Podman" and is wrong in the same way.
   - E99 first said the nocodb sensitivity set had five defects; it has four (corrected on 3 Dec, recorded in the
     CHANGELOG).
   - E100 states that C − A "was not tested (not a pre-registered comparison)". §1 and §10 list C vs A as a
     secondary, descriptive comparison; `detection.py` does not compute it outside the D12 fallback. The audit
     computes it (§7).
   - The protocol (§10) treats a cell as missing (NA) after an infrastructure error and two redeploys; the held-out
     driver never redeploys, so tests with INFRA_ERROR count as non-detections (noted in E100). In the main set
     this concerns 11 screened tests (A 1, B 6, C 4; `AUD.exploratory.main.byArm.*.errorInfra`).
3. **Scientific verdict:** the experiment is **procedurally sound but scientifically inconclusive** for both
   research questions. It neither supports nor refutes an effect of strategy guidance. The decisive measured
   reason is not only low power: **the generated tests almost never behaved differently on a buggy and a fixed
   version (7 of 3,543 screened tests in the main set)**, because most tests fail even on the fixed version
   (68–82% per arm, [X]). Section 9 develops this.

---

## 2. What was run

| Item | Podman | nocodb | Source |
| --- | --- | --- | --- |
| Frozen configuration | `qwen3:4b-instruct-2507-q4_K_M`, temp 0.7, top-p 0.8, top-k 20, presence 1.5, s = 3, seeds 1–5, catalogues B `6de856de…` C `b473cc39…`, commit `9ca246e1` | same (run from a `freeze-v1` worktree) | FM, E93, E98 |
| Operations (spec) | 165 | 126 | E93, E98 |
| Generation calls per arm | 825 | 630 | `AUD.projects.*.generation` |
| Defects in inventory | 23 | 6 | FM, E93, E98 |
| Generation wall time | 10.11 h | 9.44 h | E93, E98 (`generation-check.json`) |
| Execution step time (measured) | 7.65 h | 2.33 h | E94, E99 (`execution-summary.json`) |
| Suite runs / test runs executed | 3,104 / 9,288 | 1,318 / 3,954 | `AUD.projects.*.suiteRuns`, `executedTestRunsTotal` |

### 2.1 Generated and executed tests per arm [D]

| Project | Arm | Calls | Schema-valid calls | Tests generated (in schema-valid calls) | Structurally valid tests | Calls cut at token cap | Suites selected (D64) | Test runs executed (all stages, both versions) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Podman | A | 825 | 822 | 2,466 | 2,296 | 3 | 448 | 2,628 |
| Podman | B | 825 | 820 | 2,460 | 2,340 | 5 | 422 | 2,472 |
| Podman | C | 825 | 811 | 2,433 | 2,290 | 14 | 703 | 4,188 |
| nocodb | A | 630 | 616 | 1,848 | 1,587 | 14 | 229 | 1,374 |
| nocodb | B | 630 | 622 | 1,866 | 1,657 | 8 | 151 | 906 |
| nocodb | C | 630 | 612 | 1,836 | 1,565 | 18 | 279 | 1,674 |
| **Total** | | **4,365** | **4,303** | **12,909** | **11,735** | **62** | **2,232** | **13,242** |

Source: `AUD.projects.{podman,nocodb}.generation`, `.selectedSuitesByArm`, `.executedTestRunsByArm`. Executed runs
include the two Podman defects later excluded by X6 (they ran before the X6 verdict, by design, D65). Selected
suites = executed screening suites for every defect (checked, no mismatch).

**Token use per arm [D]** (sum over calls; mean per call): Podman prompt A 1.48 M (1,800), B 1.86 M (2,260),
C 1.88 M (2,277); output A 0.43 M (517), B 0.45 M (542), C 0.59 M (711); model time A 2.62 h, B 2.79 h, C 3.66 h.
nocodb prompt A 1.29 M (2,049), B 1.58 M (2,512), C 1.59 M (2,518); output A 0.44 M (698), B 0.39 M (624),
C 0.47 M (746). The budget held equal across arms is the number of calls, slots per call and token caps (§4), not
tokens: B and C prompts are ≈ 23–26% longer than A’s (the strategy text) and within 1% of each other (catalogue
parity, D36); C writes ≈ 7–37% more output tokens than A. Source: `AUD.projects.*.generation.{promptTokens,outputTokens,modelMs}`.

**D64 selection imbalance [D]:** arm C had 1.6× (Podman) and 1.2× (nocodb) as many suite–defect selections as A,
because C's suites call more endpoints. The selection rule is arm-blind; the imbalance means C had more
opportunities to detect, which favours C in RQ2 if anything.

**Default-strategy slots [D]:** C slots that fell back to the default strategy because no catalogue predicate
fired: Podman 375 of 2,475 (15.2%), nocodb 420 of 1,890 (22.2%); B: 0 and 15 of 1,890 (0.8%).
Source: `AUD.projects.*.defaultSlots`.

---

## 3. Defect accounting

| Project | Inventory | In main analysis [P][S] | Excluded: X6 fail | Not evaluable: X7 | Not primary (D65) | X6 not established (sensitivity only) |
| --- | --- | --- | --- | --- | --- | --- |
| Podman | 23 | **20** | 2 (17204: buggy and fixed identical after a corrected probe; 19159: `catatonit` missing from the benchmark environment) | 1 (25881: rootless Podman) | 0 | 0 |
| nocodb | 6 | **0** | 1 (2776: README API absent from deployed versions; also 0 selected suites) | 0 | 1 (1756: needs the benchmark's per-defect hook) | 4 (1866, 1981, 2242, 7535) |
| **Total** | 29 | **20** | 3 | 1 | 1 | 4 → sensitivity set 24 |

Source: validator records `x6x7-{podman,nocodb}.json` via `AUD.projects.*.defects.*.{status,x6,primary}`;
`AUD.analysisSet`; E95, E99. X6 rule: E94 (fixed before any corrected output was seen); 10 Podman defects passed
as written, 10 after one minimally corrected probe.

**Podman dominates:** the main analysis is a single project (20/20 defects); the sensitivity set is 20 Podman + 4
nocodb. Generalisation beyond Podman's API is not supported.

---

## 4. Candidate pipeline (D4.1) [P]

Main set (20 defects), re-derived from the execution records (`AUD.projects.podman.defects.*.stages`):

| Stage | A | B | C | Total |
| --- | --- | --- | --- | --- |
| Tests screened (buggy and fixed screening run) | 1,038 | 990 | 1,515 | 3,543 |
| Screening candidates (FAIL on buggy, PASS on fixed) | 0 | 0 | 2 | 2 |
| After full re-runs (r = 3 per version) | 0 | 0 | 2 | 2 |
| After isolated re-runs (3 per version) | 0 | 0 | 2 | 2 |
| Endpoint-attributed (D62) | 0 | 0 | 2 | 2 |
| Not attributed / Inconclusive | 0 | 0 | 0 | 0 |

The two candidates are **one generated test** (`podman|C|4|POST /images/create`, test index 1, strategy C1,
assertion class MEANINGFUL; identical test hash `c784fbd5…`) that differentiates two defects whose fix ranges
overlap (podman#20013 and podman#20375). Outside the main set: 0 screening candidates in the X6-failed Podman
defects and in all nocodb defects.

---

## 5. Reviewer verdicts [S]

Two AI reviewers (R1 Claude Sonnet 5.5, R2 Claude Opus 5.5; separate incognito chats; frozen prompt `0b936bac…`;
blinded: no arm, seed, strategy or test title), 2 evidence groups (E97; `AUD.projects.podman.review`).

| Verdict | R1 | R2 | Both |
| --- | --- | --- | --- |
| Confirmed | 1 | 1 | 1 (podman#20013) |
| Related | 0 | 0 | 0 |
| Unrelated | 1 | 1 | 1 (podman#20375) |
| Spurious | 0 | 0 | 0 |
| Inconclusive | 0 | 0 | 0 |

Cohen's κ = 1.0 over 2 groups (uninformative at n = 2). The conservative rule (Confirmed only if both say
Confirmed) was checked on every expanded row (no mismatch). **This is AI review, not human validation.**

---

## 6. Defect-level outcomes

Main set, per defect and arm: number of seeds (of 5) with a detection.

| Defect | A | B | C (primary) | C (secondary) |
| --- | --- | --- | --- | --- |
| podman#20013 | 0/5 | 0/5 | **1/5** (seed 4) | **1/5** (seed 4) |
| podman#20375 | 0/5 | 0/5 | **1/5** (seed 4) | 0/5 |
| the other 18 defects (13831, 13986, 14208, 14647, 15720, 15828, 17524, 17542, 17585, 17763, 17778, 17869, 18092, 18424, 19368, 22071, 23981, 24886) | 0/5 | 0/5 | 0/5 | 0/5 |

Source: `AUD.analysis.*.detectedAnySeed`, Y files `y-{primary,secondary}-main.csv` (reproduced cell by cell).

### 6.1 Detection rates (mean over defects of the per-seed rate)

| Set | Outcome | A | B | C | Source |
| --- | --- | --- | --- | --- | --- |
| Main (Podman, 20) | [P] | 0.000 | 0.000 | 0.020 | `AUD.analysis.primary-main.rateByArm` |
| Main (Podman, 20) | [S] | 0.000 | 0.000 | 0.010 | `AUD.analysis.secondary-main` |
| Sensitivity, Podman 20 | [P] | 0.000 | 0.000 | 0.020 | `…primary-sens.rateByArmProject` |
| Sensitivity, nocodb 4 | [P] | 0.000 | 0.000 | 0.000 | same |
| Sensitivity, overall 24 | [P] | 0.000 | 0.000 | 0.017 | `…primary-sens.rateByArm` |
| Sensitivity, overall 24 | [S] | 0.000 | 0.000 | 0.008 | `…secondary-sens.rateByArm` |

Defects detected by at least one seed: main [P] A 0/20, B 0/20, C 2/20; [S] C 1/20.

---

## 7. RQ1 and RQ2 (frozen analysis, §10)

Effect size = mean paired difference D in per-defect detection rate (pre-registered); 95% CI = percentile
bootstrap over defects; p = exact two-sided sign-flip; Holm over {RQ1, RQ2}. *d_z* (mean D / SD of D) is given as
an exploratory standardised effect [X]; with ≤ 2 non-zero differences it is not interpretable.

| Question | Set | Outcome | n | Mean D | Non-zero pairs | 95% CI (pipeline / audit) | p raw | p Holm | McNemar (only-x / only-y, p) | d_z [X] |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RQ1 B − A | Main | [P] | 20 | 0.000 | 0 | [0, 0] / [0, 0] | 1.000 | 1.000 | 0 / 0, 1.000 | — |
| RQ2 C − B | Main | [P] | 20 | 0.020 | 2 (both C > B) | [0, 0.05] / [0, 0.05] | 0.500 | 1.000 | C 2 / B 0, 0.500 | 0.33 |
| RQ1 B − A | Main | [S] | 20 | 0.000 | 0 | [0, 0] / [0, 0] | 1.000 | 1.000 | 0 / 0, 1.000 | — |
| RQ2 C − B | Main | [S] | 20 | 0.010 | 1 | [0, 0.03] / [0, 0.03] | 1.000 | 1.000 | C 1 / B 0, 1.000 | 0.22 |
| RQ1 B − A | Sens (24) | [P] | 24 | 0.000 | 0 | [0, 0] / [0, 0] | 1.000 | 1.000 | 0 / 0, 1.000 | — |
| RQ2 C − B | Sens (24) | [P] | 24 | 0.017 | 2 | [0, 0.042] / [0, 0.042] | 0.500 | 1.000 | C 2 / B 0, 0.500 | 0.30 |
| RQ1 B − A | Sens (24) | [S] | 24 | 0.000 | 0 | [0, 0] / [0, 0] | 1.000 | 1.000 | 0 / 0, 1.000 | — |
| RQ2 C − B | Sens (24) | [S] | 24 | 0.008 | 1 | [0, 0.025] / [0, 0.025] | 1.000 | 1.000 | C 1 / B 0, 1.000 | 0.20 |

| C − A (descriptive, §10) | Main | [P] | 20 | 0.020 | 2 | — / [0, 0.05] | 0.500 | n/a (not in Holm family) | C 2 / A 0, 0.500 | 0.33 |
| C − A (descriptive, §10) | Main | [S] | 20 | 0.010 | 1 | — / [0, 0.03] | 1.000 | n/a | C 1 / A 0, 1.000 | 0.22 |

Per-project mean D (RQ2 [P], sensitivity): Podman 0.020, nocodb 0.000; project-balanced 0.010. *"Related counted
as detected"* (§10 sensitivity) equals the secondary outcome: no group was judged Related.
Source: `result-*.json` (pipeline) and `AUD.analysis.*.comparisons` (audit); identical except bootstrap RNG.

**Independent checks performed** (all passed): (1) the exact sign-flip enumerates 2^k sign patterns over the k
non-zero differences; with k = 2 equal positive differences the two-sided p is 2/4 = 0.50, the smallest attainable
with k = 2; with k = 1 it is 1.0. (2) Holm: raw {1.0, 0.5} → adjusted {1.0, 1.0}. (3) Bootstrap: 20,000
resamples (audit) vs 10,000 (pipeline), identical intervals to two decimals. (4) Denominators: 20 and 24 defects
× 3 arms × 5 seeds = 300 and 360 Y cells, no NA. (5) **C − A is a pre-registered descriptive comparison (§1, §10) that the
pipeline's `detection.py` does not compute** (it computes C − A only under the D12 fallback); E100 wrongly called it
"not pre-registered". The audit computes it (rows above); because A and B detect nothing, C − A equals C − B.
(6) §10 pre-stated that "Holm's first step needs ≥ 7 consistent non-zero differences" and that a descriptive
outcome was likely; and that inference is allowed only with ≥ 20 evaluable defects — the main set has exactly 20.

**Reading:** no comparison is significant; the CIs exclude large effects on this sample only in the sense that the
observed rates are near zero for every arm; a non-significant result is **not** evidence of no effect (E89).

---

## 8. Quality, adherence and execution measures

### 8.1 Assertion quality, R-T4 non-trivial share [D] (A5, D55)

| Project | Base | A | B | C |
| --- | --- | --- | --- | --- |
| Podman | Structurally valid generated tests | 1,614/2,296 = 70.3% | 1,782/2,340 = 76.2% | 1,939/2,290 = 84.7% |
| nocodb | Structurally valid generated tests | 1,274/1,587 = 80.3% | 1,362/1,657 = 82.2% | 1,370/1,565 = 87.5% |
| Podman | Executable screened tests (buggy run) | 865/1,228 = 70.4% | 848/1,106 = 76.7% | 1,536/1,897 = 81.0% |
| nocodb | Executable screened tests (buggy run) | 501/620 = 80.8% | 377/414 = 91.1% | 654/786 = 83.2% |

Source: `AUD.projects.*.generation.rt4_*`, `.rt4ExecutedBuggyS1`. R-T4 class = the automatic classifier
(`assertionClass` MEANINGFUL = non-trivial). **Not comparable to the failed G2 gate** (T4 54.9% / 52.9% on the
development sample, E60/E65, D55): different operations, a different denominator (G2: all executable tests of the
G2 run) and the held-out run uses B/C strategy prompts. The held-out figure does not retroactively pass G2.

### 8.2 Strategy adherence, A4 [D] (D60; both AI coders must agree)

| Project | B | C | κ (120 tests) | Disagreements |
| --- | --- | --- | --- | --- |
| Podman | 29/60 = 48.3% (Wilson 36.2–60.7%) | 20/60 = 33.3% (22.7–45.9%) | 0.79 | 16 |
| nocodb | 22/60 = 36.7% (25.6–49.3%) | 15/60 = 25.0% (15.8–37.2%) | 0.78 | 17 |
| Development, 1st (E74) | 21/60 = 35.0% | 20/60 = 33.3% | 0.93 | 5 |
| Development, 2nd (E80) | 17/60 = 28.3% | 13/60 = 21.7% | 0.92 | 6 |

Source: `AUD.a4` (recomputed from the raw coder files and `sample_key.json`), E74, E80. **The D45 adherence gate
(≥ 50% per arm) failed in both development measurements; D60 then made adherence descriptive.** The held-out
shares are below 50% for both arms in both projects as well. No held-out gate applies, so none "passed".

### 8.3 Validity of the generated tests on the screening runs [D]/[X]

§10 pre-registers patched-version failures, the invalid-test rate and the flaky rate as descriptive per-run
metrics [D]; the planned triage of patched-version failures into wrong oracle / other real defect / environment was
**not performed** (no reviewer time), so the false-positive rate of §10 cannot be reported. The aggregation below
and the "outcome differs across versions" count are exploratory [X].

Main set (20 defects), per screened test (both versions' screening runs; `AUD.exploratory.main.byArm`):

| Measure | A | B | C |
| --- | --- | --- | --- |
| Screened tests | 1,038 | 990 | 1,515 |
| ERROR-TEST (invalid or setup on both versions) | 76 (7.3%) | 100 (10.1%) | 354 (23.4%) |
| ERROR-INFRA | 1 | 6 | 4 |
| **FAIL on the fixed version** (of tests evaluable on it) | 786/961 (81.8%) | 602/884 (68.1%) | 904/1,157 (78.1%) |
| PASS on both versions | 175 | 282 | 251 |
| FAIL on both versions | 786 | 601 | 900 |
| Outcome differs between buggy and fixed | 0 | 1 | 6 |

The 7 version-differing tests: 2 FAIL→PASS (the one C test, counted for 20013 and 20375) and 5 PASS→FAIL
(17542: two C tests; 20375: one B and two C tests). A PASS→FAIL test passes on the buggy version and fails on
the fix: it reaches the changed behaviour but asserts the buggy behaviour as correct (an inverted oracle).

**Flakiness:** measured only where the protocol re-runs (suites with a screening candidate): 6 tests × 3 runs per
version, 0 flaky. Flakiness of the other tests is unknown (not re-run by design).

**Patched-version failures** (untriaged; the false-alarm proxy): 68–82% of evaluable tests fail on the fixed version, i.e.
on the specification-conformant reference. Most generated assertions are therefore wrong about the API's actual
behaviour, independently of any defect.

### 8.4 Execution failures, infrastructure errors and deviations

| Item | Effect | Source |
| --- | --- | --- |
| No frozen item changed after the freeze (catalogues, predicates, extractor, DSL, prompts, budgets) | No arm re-run needed | §14, FM |
| Podman start-up bugs (4) fixed before any suite ran | None | §14, E94 |
| Podman mid-run stop: fix commits missing in the benchmark clone; 12 commits (5 defects) fetched by SHA; resumed without re-running finished suites | None (same commits the benchmark specifies) | E94 (count corrected here) |
| nocodb 0.204 readiness endpoint; network timeouts; local mirror; commits pinned | None on results | §14, E99 |
| X6 adaptation rule for unrunnable README steps (E94), fixed before outputs seen | Decides the analysis set (10 defects passed only after correction) | E94, E95 |
| nocodb X6 judged after nocodb's lack of candidates was known | None on tests (all-zero defects); reported as sensitivity | E99 |
| INFRA_ERROR tests counted as non-detections (no redeploys; §10 asks NA after two redeploys) | Can only lower detection counts; 11 screened tests in the main set | E100, §8.3 |
| Podman AI review: web-search toggle and effort not checked | Minor; prompt forbids search | E97 |
| Generation started with untracked folders (gitDirty) | None (no tracked file differed) | E93 |

---

## 9. Honest assessment

**Procedural compliance (what was done as planned):** frozen configuration and catalogues; equal per-call budgets
and identical model settings across arms; arm-blind D64 selection; differential D4.1 oracle with full and isolated
re-runs; blinded export with sealed mapping; endpoint attribution and AI review fixed before unblinding;
pre-registered tests with Holm correction; every exposure and deviation logged.

**Failed or not-met gates (must be stated as such):**
- **G2 model gate failed** for every candidate (Qwen T4 54.9% / 52.9% < 60%; Gemma T2 5.0%). Qwen was selected
  under the D43 escalation clause (D55): the study runs on a model that did not meet its own quality bar.
- **D45 adherence gate failed twice** (B 35.0% / 28.3%, C 33.3% / 21.7% < 50%). D60 kept all arms and made
  adherence descriptive. Held-out adherence is also below 50%.
- **No human validation:** reviewers and coders are two models of one family (D58, D62); errors may correlate,
  κ may overstate reliability.

**Scientific validity of the conclusions:**
1. *Power.* The planning simulation (E89) gave power ≤ 0.19 with 30% of defects reachable. Observed detection was
   far lower (2 defect detections in 300 primary cells). With k ≤ 2 non-zero pairs the minimum attainable p is
   0.50: **the study could not have produced a significant result at the scale observed.**
2. *Construct.* Detection was limited by oracle validity, not by which strategy was asked for: 68–82% of tests fail
   on the fixed version, and only 7 of 3,543 screened tests behave differently across versions [X]. Any effect of
   strategy guidance is masked by a floor effect of the 4B model's assertions against real APIs.
3. *Manipulation strength.* The B and C manipulations were weakly delivered (adherence 25–48%). C did change the
   tests: more non-trivial assertions (R-T4 81–88% vs A 70–81%), more multi-step setups (ERROR-TEST 23% vs 7–10%),
   more endpoints per suite. These differences are descriptive and do not translate into detections.
4. *Single-project evidence.* All detections and the whole main set are Podman; nocodb contributes only a
   sensitivity check with unvalidated defects. External validity is weak.
5. *D64 scope.* Only suites with a request that may reach a triggering endpoint ran. This cannot create false
   detections (attribution still requires the triggering endpoint), but it can miss detections through
   unexpected paths, equally for all arms. C had 1.2–1.6× more selected suites, which favours C.
6. *Attribution validity.* One of the two primary detections (20375) was judged Unrelated by both reviewers: the
   endpoint rule counted a setup-step endpoint. The primary outcome over-counts at least in this case.
7. *The one confirmed detection* is a single test from a single seed (C1, seed 4); it is a case study, not a trend.

**Does the evidence support the research questions?** It answers neither RQ1 nor RQ2. It supports three narrower,
well-measured statements: (a) at this model scale and budget, all three arms detect almost none of 20 validated
real defects (0, 0 and 2 of 20); (b) the binding constraint is test-oracle validity, visible as high failure on
fixed versions [X]; (c) strategy prompts are followed less than half the time [D].

---

## 10. Evidence package for the paper

### 10.1 Tables to use
- **Table RQ** = §7 main rows ([P] and [S]); sensitivity rows in the text or an appendix line.
- **Table per project** = §6.1 (Podman vs nocodb rows) + §3 accounting.
- **Table defect outcomes** = §6 (2 detected defects + one row for the 18 others).
- **Table reviewer verdicts** = §5.
- **Table quality** = §8.1 (generated-test base) + §8.2 (held-out rows; development rows in the text).
- **Table validity** [X] = §8.3, clearly labelled exploratory.

### 10.2 Case studies (only these exist; no others may be added)
1. **podman#20013 — confirmed detection (C1, seed 4).** Test: failed image pull via `POST /images/create`; failing
   assertion on a root-level `message` field; buggy body has only `error`/`errorDetail`, fixed body adds
   `message`. Both reviewers: Confirmed ("exactly the described schema non-conformance"). Evidence:
   `candidates-podman_20013.jsonl`, `review/coder*_podman.csv`, E97.
2. **podman#20375 — attributed but unrelated.** The same test differentiates 20375's buggy and fixed versions
   because 20375's fix range contains 20013's change; the endpoint rule matched the image-pull setup step listed in
   20375's README. Both reviewers: Unrelated. Use: illustrates the limit of endpoint attribution.
3. *(Optional, exploratory)* **podman#17542 — inverted oracle.** Two C tests pass on the buggy version and fail on
   the fixed one at the defect's endpoint (`POST /containers/{name}/stop`): the tests assert the buggy behaviour.
   Not a detection under D4.1; label [X].

### 10.3 Recommended figures (with data)
- **Fig. A — candidate funnel per arm** (main set): screened 1,038 / 990 / 1,515 → evaluable on fixed 961 / 884 /
  1,157 → pass on fixed 175 / 282 / 253 → differs across versions 0 / 1 / 6 → candidates 0 / 0 / 2 → confirmed
  0 / 0 / 1. (Pass on fixed = PASS/PASS + FAIL/PASS; C: 251 + 2 = 253.) Shows where tests are lost.
- **Fig. B — screening outcome composition per arm** (stacked bars): PASS/PASS, FAIL/FAIL, ERROR-TEST, other —
  §8.3.
- **Fig. C — adherence with Wilson intervals** per arm and project, development rows for comparison — §8.2.
- Optional **Fig. D — R-T4 non-trivial share** per arm and project — §8.1.

### 10.4 Threats to validity (complete list for the paper)
*Internal:* model failed G2 (D55); adherence gate failed, D60; INFRA_ERROR counted as 0; X6 corrections by the
validator (rule fixed in advance; 10 of 20 analysed defects needed one); nocodb X6 judged after results known;
reviewers see README text; single validator. *Construct:* primary outcome is endpoint attribution, which
over-counted once; secondary is AI review by one model family, not human; D64 scope; R-T4 automatic classifier;
adherence coded by AI. *Conclusion:* power ≤ 0.19 (planned) and k ≤ 2 non-zero pairs (observed); minimum p 0.50;
one confirmed detection from one seed. *External:* one effective project (Podman); 4B quantised local model; one
spec per project; generic nocodb fixture without hooks; Defects4REST reproduction steps often not runnable.
*Reliability/reproducibility:* every record, script, checksum and deviation is in the repository; benchmark
commits pinned; frozen tag.
