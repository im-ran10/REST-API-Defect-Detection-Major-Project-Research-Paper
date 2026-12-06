# Follow-up study protocol — Revision 9.1 (Revision 9 + Day-1 results + freeze-review fixes; FROZEN 7 Dec 2026)

**Study:** Evidence-guided diagnosis of failures of LLM-generated REST API tests (working title "Beyond Test Failures").
**Decision:** D67 (PROVISIONAL, owner, 6 Dec 2026). Separate from the frozen experiment (tag `freeze-v1`, commit 9ca246e), whose protocol, records, results and history are not changed.
**Status:** Owner approved Revision 9 for freezing (6 Dec 2026, 14:24 IST) **subject to** the Day-1 frame verification, the 10,000-permutation simulation rerun, the exclusion audit, recording the FDRRestTest fidelity tier, and the owner's review and explicit approval of the freeze materials before any freeze commit.
**Revision 9.1 (6 Dec 2026, drafting assistant): no design change.** Revision 9 text, with the Day-1 results filled in where Revision 9 left them open. Every change is marked **[Day 1]**. Evidence: `DAY1_RECORD.md`, `FDR_FIDELITY.md`.
**Freeze review (7 Dec 2026): FROZEN.** The owner delegated the review and approval of the freeze materials (claude.ai Project note `claude/followup/OWNER_DECISIONS_7dec.md`). Claude (Opus 5.5) reviewed this protocol, `DAY1_RECORD.md`, `FDR_FIDELITY.md`, `SEPARATION_AUDIT.md`, the annotation guide and D68 in full and found **no problem that changes the research question, the hypotheses, the confirmatory analysis or the paper's claims**. Approved on the owner's behalf (D69). Minor fixes and the owner-delegated choices (development frame, key-file policy, sampling seed, third-annotator fallback) are marked **[Freeze review]**; evidence E108.
**Source:** consolidated from Revisions 3–9 developed in the claude.ai chat of 5–6 Dec 2026 (handoff copy `claude/followup/FOLLOWUP_PROTOCOL_rev9.md` in the claude.ai Project). **[Freeze review]** From the freeze commit, this file is the sole governing text; the chat and the handoff copy are historical. Any later change is a dated, logged deviation (DECISIONS and §10 deviation log), never a silent edit.
**Labels:** [V] verified in code, specifications or records; [A] assumption; otherwise a protocol rule.

---

## 1. Research questions and contributions

- **RQ1 (cause profile).** What causes failures of LLM-generated REST API tests on reference versions, and how does this differ between Podman and nocodb? Answered from human consensus labels.
- **RQ2 (diagnosis accuracy).** **H1 (confirmatory):** hybrid vs FDRRestTest's diagnosis rules, in FDRRestTest's seven-category space (projection, §5). **H2 (confirmatory):** hybrid vs the comparator selected on Dolibarr development data, over the five groups.
- **RQ3 (abstention and cost).** Coverage and selective precision at a fixed operating point; tokens and seconds per item on a 6 GB GPU.

Contributions: (1) a multi-annotator characterisation of request-side and assertion-side causes on two held-out APIs; (2) a hybrid diagnosis with contract-and-provenance checks and abstention (modest technical contribution); (3) a pre-specified evaluation including the FDRRestTest projection; (4) optionally the labelled dataset.

## 2. Taxonomy and annotation

### 2.1 Taxonomy (fixed; groupings never changed after held-out labels are seen)

| Group | Fine labels |
|---|---|
| Request | R1 missing prerequisite · R2 incompatible state · R3a malformed input · R3b constraint violation · R4 auth/permission · R5 wrong operation |
| Assertion | A1 status expectation · A2 structure expectation · A3 value expectation |
| API | S1 API–specification mismatch (whichever side is wrong; never a defect claim) |
| Server | S2 unexplained server error |
| Environment | E1 environment/harness |
| — | U insufficient evidence (reason code) · U-disagree (consensus stage only) |

A1–A3 mean **expectations not supported by the available evidence**; they do not assert that every such assertion is wrong.

### 2.2 Annotator materials and blinding

- **Receive:** the execution record (all executed steps, requests, responses, runner failure reason, starting-state description); the **original, unnormalised specification** for the operation (pointer into the full file); the taxonomy and guide.
- **Never see:** any method's predictions, rule firings (CONTRA/DEVIATES/UNSUPPORTED/SILENT), decisive flags, provenance tags, self-consistency counts, abstention flags; the contract level; the sampling stratum; arm; defect identity; other annotators' labels.
- Methods receive normalised spec slices and the same execution evidence, identically across all seven methods.

### 2.3 Guide = evidence standards, not rule triggers

The guide defines categories by meaning and the evidence that can support them. It must **not** contain the hybrid's mechanical conditions (no SC identifiers, preconditions P1–P4, level-1 gate, isType restriction, entailment procedure, or evidence-only lists). Annotators judge on the merits (e.g. whether a spec really excludes null; whether a schema is trustworthy; what a description guarantees). Evidence standards are not weakened: every label needs positive support; no guessing; insufficient → U.

**Evidence types:** EX execution (primary); CT contract — what the spec explicitly documents (descriptions count as weaker contract evidence); CX context (title, step names) — never overrides EX or CT; used only to choose among labels EX/CT leave equally consistent, and its use forces an ambiguous-with entry.

**Specification rules:** silence (undocumented status/field/constraint) is never evidence of deviation nor, alone, of request validity; specs are taken as written — a documented API/spec disagreement is S1 even if the spec is probably wrong (tick "spec likely inaccurate"); without a contract, step 3 can be met only by EX inconsistency or an explicit description, never by "APIs usually do X".

### 2.4 Decision sequence (each decision resolved in turn; U only for the decision actually open)

| Step | Decision | Evidence | Outcome |
|---|---|---|---|
| 1 Environment | Did environment/fixtures/reset/runner cause it? | positive runner/EX indication | E1 if supported; otherwise continue (absence never yields U) |
| 2 Request/setup | Positive evidence the request or setup was defective? | (a) request contradicts documented parameters/body; (b) an error message that **identifies a request element/condition as invalid, missing or causally responsible** — a message that merely mentions a field is not enough; (c) earlier steps or the starting state show a prerequisite never established or changed | R1–R5 as soon as any holds; later steps not evaluated; a bad API reaction is a flag ("5xx for client error"), not S1. If none holds and the request is not recorded → U (missing step detail); else continue |
| 3 API/server | Given no request-defect evidence: does the response deviate, or is there an unexplained 5xx? | (a) contradicts explicit contract on the asserted property; (b) inconsistent with the test's own request or an earlier response beyond evident normalisation (trimming, case, defaults, server-assigned fields); (c) contradicts an explicit description that guarantees the property; or a 5xx (no message, or a message that does not identify a request element as invalid, e.g. a stack trace; see g2) **[Freeze review: wording aligned with the S2 definition and g2]** | S1 / S2. Needed response detail missing (relevant part truncated, body unrecorded) → U. Spec-valid request rejected with 4xx and no message → S1, flag "possible undocumented constraint", ambiguous-with R3b; if the request contract is undocumented → U |
| 4 Assertion | Otherwise | — | A1–A3 |

**U vs ambiguous-with:** U = the open decision cannot be made from EX + CT. Ambiguous-with = decidable but more than one label remains consistent; primary by evidence strength: explicit contract > error message > execution inconsistency > context; equal → earlier step; alternative always recorded. An annotator's impression that a value "looks valid/invalid" is not an evidence type (may justify ambiguous-with only).

**Per-item fields:** primary label; confidence 1–3; ambiguous-with (optional); U reason; secondary causes (other failed assertions in the same step with a different cause; descriptive only, never scored); flags ("5xx for client error", "spec likely inaccurate", "possible undocumented constraint"); one-line rationale; minutes. **At consensus:** key evidence (EX / CT + JSON pointer(s) into the original spec / CX).

### 2.5 Guide v1 worked examples (synthetic; no held-out items)

Synthetic Orders API: `Order` = {id integer required; status string enum open/paid/shipped required; note string optional, not nullable}. `GET /orders/{id}` 200 Order, 404. `POST /orders` 201 Order, 400; body {item string required; qty integer minimum 1}. `DELETE /orders/{id}` 204 only. `GET /orders` optional `status` query ("filter by status"), 200 array of Order. `POST /records` free-form (`schema: {}`), request contract undocumented.

| # | Evidence | Primary | Why |
|---|---|---|---|
| a1 | `POST /orders {"qty":2}` → 400 "item is required"; anchor status equals 201 | R3b | step 2(a)+(b); not A1 (right for a valid request) |
| a2 | `POST /orders {"item":"pen","qty":2}` → 201 `{"id":7,"status":"open"}`; anchor `$.orderId exists` | A2 | no request-defect evidence; response conforms; `orderId` undocumented; not R, not S1 |
| a3 | `GET /orders/999`, never created, not in starting state → 404; anchor status equals 200 | R1 | step 2(c) |
| b1 | order 7 created; `GET /orders/7` → `{"id":7}`; anchor `$.status exists` | S1 | required field absent; no defect claim (omit-when-empty possible) |
| b2 | order 7 → `{"id":7,"status":"open"}`; anchor `$.status equals "paid"`, "paid" nowhere in test | A3 | conforming, consistent; expectation ungrounded |
| b3 | `GET /orders/7` → `"note": null`; anchor `$.note isType string` | S1 + "spec likely inaccurate" | not nullable as written (system: evidence only) |
| c1 | `POST /orders {"item":"pen","qty":"abc"}` → 500 "ParseFloat: parsing \"abc\"" | R3a + 5xx flag | step 2(a)+(b) |
| c2 | `GET /orders` fully recorded, no params → 500 empty | S2 | no request-defect evidence; not U (request judgeable) |
| c3 | `POST /orders {"item":"pen","qty":0}` → 500 "index out of range" | R3b + flag | step 2(a) |
| d1 | `GET /orders` → 200, body truncated before the failing element (`$[*].status equals "open"`) | U (truncated) at step 3 | — |
| d2 | as c2 but request not recorded | U (missing step detail) at step 2 | — |
| d3 | create 7 → DELETE 7 → 204 → GET 7 → 404; anchor status equals 200; title "create, delete and fetch an order" | R2, ambiguous-with A1 | step 2(c); title cannot override, only supports the alternative |
| f1 | `POST /orders {"qty":2}` → 400, body truncated before any message; anchor status equals 201 | R3b | step 2(a) by contract alone; truncation affects only step 3, never reached; not U |
| e1 | `POST /records {"title":"a"}` → 200 `{"Id":3}`; anchor `$.title equals "a"`; description "Creates a record" | A2 | no contract, no inconsistency; not U |
| e2 | same; description "Returns the created record, including every field submitted in the request" | S1 | step 3(c) explicit guarantee |
| e2′ | same; description "Returns the created record" | A2, ambiguous-with S1 | wording does not guarantee every submitted field |
| e3 | free-form; body truncated | U (truncated) | — |
| e4 | `POST /records {"title":"Acme "}` → `{"Id":3,"title":"Acme"}`; anchor equals "Acme " | A3, ambiguous-with S1 | evident normalisation |
| e5 | step 1 POST → `{"id":7,"status":"open"}`; step 2 GET → `{"id":7,"status":"paid"}`; anchor equals "open" | S1 | inconsistent with the API's own earlier response |
| e6 | `GET /orders?status=paid` → includes an "open" order; anchor all `$[*].status` equal "paid" | S1 | documented filter not applied; request valid |
| g1 | `POST /records {"title":"a","due":"2026-13-01"}` → 400 "due: invalid date '2026-13-01'" | R3a | message identifies the field and its invalidity |
| g2 | `POST /records {"title":"a","due":"2026-12-01"}` → 500 "NullPointerException at RecordService.setDue(due)" | S2 | none of step 2(a)–(c) holds (no documented request contract; message mentions but does not identify `due` as invalid; no prerequisite issue); not "because the date looks valid" |

### 2.6 Adjudication and third annotator

Pre-discussion labels frozen and hashed (commit L1) → consensus (with key evidence) frozen and hashed (commit L2), entirely before any held-out method output exists (§8). Disagreements resolved from the same materials. Third annotator: **rule-naive** (has not read this protocol, the contract rules or the hybrid design; trained only on the guide; written confirmation); reliability only. **[Freeze review] Fallback, fixed now:** if no third annotator has given written confirmation before the held-out sheets are issued (Day 5), the third annotator is dropped; the drop is recorded as a decision; separation-audit item 4 is replaced by that record; reliability is reported for the two primary annotators only (no Fleiss' κ); and the limitation "authors are annotators and know the rules" is stated without the rule-naive check. Guide v2 revisions come from the owner's and friend's development disagreements; contract rules are frozen separately.

**Pre-freeze separation audit (in the freeze commit):** (1) guide contains no SC identifiers, preconditions or mechanical conditions; (2) annotator package contains no system-derived fields (verdicts, provenance, contract level, stratum, decisive flags); (3) sealing procedure of §8 in place; (4) third annotator's written confirmation; (5) leak-scan report (§6.3). **[Day 1]** Checklist and current status: `SEPARATION_AUDIT.md`.

## 3. Unit, episode and anchor

- **Unit:** unique generated test (project, LLM call, test index).
- **Frames:** Podman 20 main-set defects; nocodb 5 defects; Dolibarr development runs (de-duplicated). Exclusion list removed before counting. **[Freeze review]** Development frame = the Dolibarr Day-5 run only (`system/runs/dev-dolibarr/exec-day5.jsonl`; 745 unique failing tests: FAIL 732, SETUP_ERROR 13, all with full step detail); the second-round run `dev3-dolibarr` is not used. Disclosed: the development frame is one Dolibarr run. **[Day 1]** Main set = the 20 Podman defects of the frozen experiment's primary analysis set (`heldout-analysis/defects-main.csv`); screening records `exec-<project>_<defect>-fix-s1.jsonl`.
- **Episode:** first FAIL or SETUP_ERROR on a fixed-version screening run, ascending defect ID. Covariate: number of fixed versions on which the test fails.
- **Anchor (diagnosis only):** within the failing step, by type precedence status > responseSchema > header > body > compare, then authored order; SETUP_ERROR → the failed extraction. [V] the runner stops at the first failing step and evaluates every assertion in it.
- **SETUP_ERROR [V]:** `system/src/main/java/restdd/exec/TestExecutor.java`, identical at `freeze-v1` (9ca246e) and 4ee7406: request sent at line 118; assertions evaluated lines 133–152 (any failure → FAIL); extraction at line 155; SETUP_ERROR set at line 157 only if extraction fails; pre-send failures (undefined `${…}` reference, request build errors) are INVALID (lines 107, 111) and excluded. Hence every SETUP_ERROR episode has a captured request.
- **Secondary causes:** descriptive only.

## 4. Contract-and-provenance checks (the hybrid's deterministic layer)

### 4.1 Scope
The deterministic validator checks **only the subset of OpenAPI semantics the runner implements**. Passing is never described as OpenAPI conformance. DEVIATES means a mismatch with the specification as written, never a software defect.

### 4.2 Implemented [V: `StaticValidator.checkValue`, `SpecNormaliser`]
`type` (incl. 3.1 type arrays; `integer` accepts only integral JSON numbers, so 5.0 is flagged); `nullable` (3.0) honoured; `enum` lenient (value or its text form); `required`; `properties` and array `items` recursively to depth 12; `allOf` all branches; `anyOf`/`oneOf` ≥1 branch (oneOf exclusivity not enforced); local `$ref` inlined, recursion cut. Swagger 2.0 converted by swagger-parser; **vendor `x-*` dropped (x-nullable lost; Podman spec has 2)**; **schemas kept only for 2xx** (error codes keep descriptions).

### 4.3 Not implemented / unreliable
SILENT: format, pattern, numeric min/max, length/item limits, uniqueItems, const, not, if/then/else, patternProperties, discriminator, readOnly/writeOnly, response headers, error-response schemas, depth > 12, recursive/unresolved schemas; `additionalProperties` (neither false nor map-value schemas; 129 uses in Podman) → SILENT for map paths. **Evidence only:** null on a field not marked nullable; 5.0 vs integer; any issue under allOf/anyOf/oneOf; enum CONTRA decisive only if the expected value's text matches no enum text.

### 4.4 Preconditions for a decisive verdict
P1 actual status explicitly documented (not `default`/range); P2 body rules: level-1 operation (normalised slice, actual status), path free of composition/recursion/map values; P3 no request-defect evidence of type (a); P4 complete JSON body. **Entailment:** CONTRA decisive only if the response conforms on the asserted property and the assertion requires something the spec excludes; DEVIATES decisive only if a compliant response would necessarily have passed the anchor.

### 4.5 Rules

| Rule | Condition | Verdict | Decisive |
|---|---|---|---|
| SC-S1 | status equals/in, expected set E; no code in E documented (explicitly, by range or default); actual explicitly documented 2xx; P3 | CONTRA | → A1 |
| SC-S2 | actual status undocumented | evidence only | never DEVIATES |
| SC-S3 | any 5xx | spec not consulted | — |
| SC-B1 | asserted field undocumented and absent | UNSUPPORTED | no |
| SC-B2 | documented required field absent | DEVIATES | only for exists/isNotEmpty on a composition-free path |
| SC-B3 | documented optional field absent | UNSUPPORTED | no |
| SC-B4 (isType only) | asserted ≠ documented type, response matches documented | CONTRA | → A2 |
| SC-B4 (isType only) | asserted = documented type, response violates | DEVIATES | → S1, except null / integer-float (evidence only) |
| SC-B5 | expected values all outside enum (text), actual inside | CONTRA | → A3 |
| SC-B5 | actual outside enum | DEVIATES | evidence only |
| SC-B6 | responseSchema fails only because status undocumented | as SC-S2 | evidence only |
| SC-B6 | explicitly documented 2xx, level-1, type mismatch or missing required on a composition-free path | DEVIATES | → S1, except null / integer-float / composition (evidence only) |
| PV | provenance of each expected literal: own request / earlier response or extraction / spec enum-example-default / fixture config / none (UNGROUNDED) | — | evidence only |

Deterministic rules never use descriptions. Routing: decisive verdict + LLM majority agree → answer; conflict → abstain with the rule's label forced; no decisive verdict → LLM with all verdicts as evidence.

### 4.6 Unit tests (Day 3; must pass before the system freeze)
nullable true/absent with null; x-nullable fixture through conversion; additionalProperties absent/true/false/schema-valued; oneOf one/two/none; anyOf same; allOf split required; required present/absent/null-present; invalid formats (date-time, email, uuid) → no issue; nested object→array→object mismatch path; depth 13 skipped; 5.0 vs integer; enum "1" vs 1; recursive $ref; error-code schema absent from slice; each SC rule with one positive and one negative synthetic fixture.

## 5. FDRRestTest comparison

**[Day 1] Recorded tier: P (partial port)** — archive DOI 10.5281/zenodo.21964240, v1, `artefact.zip` SHA-256 `e3906c21…e95c` (MD5 equal to the Zenodo record), code licence MIT, record licence CC-BY-4.0. All diagnosis rules of `error_analyzer.py` are ported verbatim (tag C) except the producer-edge clause of category 1 (r2b, tag O: its graph interface is implemented nowhere in the archive). Per-rule table, operationalisation candidate for r2b (fixed on Day 3) and disclosures (the package's integration code does not run as shipped; its repair ledger is not reproducible from the shipped analyzer): `FDR_FIDELITY.md`. A one-way downgrade to O remains possible only through the Day-3 verification below.

**Fidelity tiers (decided and recorded before the freeze commit):**

| Tier | Qualifies when | Ported / approximated / ours |
|---|---|---|
| F faithful port | archive contains the diagnosis code; licence permits research reimplementation; every diagnosis rule (order, status conditions, keyword lists/patterns verbatim, thresholds) carried over unchanged; static dependency graph built by their code or a verbatim port | ours: input adapters only; approximated: campaign-time feedback ("recently exercised", repair memory) → "earlier step in the same test" (disclosed) |
| P partial port | code available but ≥1 rule component not portable unchanged | portable rules verbatim; others operationalised; per-rule tags C/O |
| O operationalisation | archive unobtainable, no diagnosis code, unreadable, or licence forbids | all ours, from the paper + Dolibarr development data: 5xx/429→7; 401/403→5; 405 or unmatched route→6; 404 → 1 or 4 by static producer map; 409→4; 400/422 → 2 or 3 by parse vs constraint keywords; 2xx anchor→7 |

**Verification (Day 3, before system freeze):** runnable code → identical category output on synthetic fixtures + Dolibarr development items (Tier F requires 100%); otherwise a rule-by-rule correspondence table reviewed by owner and friend. Failure → one-way downgrade (F→P, or O), recorded before the system freeze and before any held-out sheet. Recorded with archive DOI (10.5281/zenodo.21964240), version, file hash and licence in the freeze commit and DECISIONS.

**Naming and claims:** F "a port of FDRRestTest's published diagnosis rules [DOI, version]; campaign-time feedback approximated"; P "FDRRestTest-derived rules (partial port; per-rule table)"; O "FDR-style rules: our operationalisation of the categories described in [FDRRestTest]" — H1 then compares only against our operationalisation; nothing is said about FDRRestTest's own performance; a weaker operationalisation could inflate H1 (stated); ambiguous paper text → rule closest to its wording, alternatives recorded; its development macro-F1 in FDR space reported. H1 remains confirmatory in every tier; H2 unaffected (FDR rules are not an H2 candidate).

**Mapping:** 1→R1, 2→R3a, 3→R3b, 4→R2 (approximate), 5→R4, 6→R5; 7 = S2 plus the **projection** of A1–A3, S1, E1 onto FDRRestTest's narrower request-failure task (not a claim that FDRRestTest was designed to diagnose them). Full-taxonomy evaluation of our system reported separately; sensitivity: categories 2 and 3 merged.

## 6. Sampling and annotation

### 6.1 Sizes
Held-out: **240 items** (Podman 150, nocodb 90); both primary annotators label all 240 (480 annotations); rule-naive third annotator labels 60 of them (30/30); 540 held-out annotations (480 if the §2.6 fallback applies). Development: Dolibarr 40 items (+20 fresh if the guide is revised); RESTCountries supplementary only if its records hold ≥ 30 unique failing tests with full step detail (guide examples and sanity checks only; never comparator selection, operating-point checks or any frozen choice).

### 6.2 Strata and design
One stratum function σ is used for frame counting, sample selection, inclusion probabilities, weighting and the bootstrap/permutation strata, defined on the episode's **authored-order first failed assertion** (the runner's recorded failure reason): status assertion → actual-status bucket (404, 401/403, other 4xx, 5xx, 2xx/3xx); body presence or type → "field missing"; body value or compare → "value"; header → "header"; responseSchema → "schema"; SETUP_ERROR episode → "SETUP_ERROR". Strata with < 15 frame items merged into "rare" by frame count. The precedence anchor is used for diagnosis only, never substituted into σ.
Within each stratum: simple random sampling without replacement, fixed n_h (≥ 3 or all, remainder proportional, largest-remainder), fixed seed (**[Freeze review]** below); π_i = n_h/N_h (π = 1 if n_h = N_h). Excluded units have π = 0; the target population is the frame minus the exclusion list (disclosed). U/U-disagree form a domain (zero contribution, no reweighting). Missing annotations (operational) reported; primary treats them as U, sensitivity reweights within stratum. Third-annotator subset does not enter estimators.
**[Day 1]** "Body presence or type" = body assertions with op `exists`, `notExists`, `isEmpty`, `isNotEmpty` or `isType`; every other body op is "value". Implemented in `followup/analysis/frame_verify.py`.
**[Freeze review] Sampling seed 20261207** (fixed 7 Dec 2026, before any draw; its only property is that it was chosen before sampling). Independent streams from NumPy `default_rng([20261207, k])`: k = 1 held-out sample; 2 Dolibarr development items; 3 fresh development items if the guide is revised; 4 anonymised sheet IDs and item order (§6.4). Held-out draw: from the frozen frame (`frame_units.txt`, 2,130 units, already net of the exclusion list; fingerprint below); strata in sorted order of (project, stratum); within a stratum, units sorted by key (byte order); take the units at positions `rng.permutation(N_h)[:n_h]`. The draw is run once; the sample-key fingerprint is recorded before any sheet is built. The development draw design is fixed in the Day-2 sampler before it is run and uses stream 2.

### 6.3 Day-1 frame verification (no sheets before all steps pass and are frozen)
1. Key uniqueness; count content-identical duplicates. 2. Recompute first-episode selection and FAIL/SETUP_ERROR counts per project and σ stratum (Podman main set; SETUP_ERROR counted, not assumed). 3. Rebuild the exclusion list from every file that showed individual held-out tests (validator outputs, AI-review inputs, review packet); fingerprint. 4. Compute N_h, n_h, π_h; check weights sum to N_h. 5. Feasibility: 150/90 achievable with n_h ≤ N_h; Podman share of combined frame within ±5 points of 62.5%; else propose a justified allocation (total 240) for the owner's decision — never forced. 6. Rerun the power simulation with verified N_h and 10,000 permutations; record before sampling. 7. Freeze frames, exclusion list, allocation and seed by fingerprint.

**[Day 1] Results (details: `DAY1_RECORD.md`).**
- (1) Keys unique. Content-identical duplicates among frame units: Podman 35 extra copies in 27 groups, nocodb 39 in 31; kept as separate units and disclosed.
- (2) First episodes: Podman 1,339 (FAIL 1,184; **SETUP_ERROR 155**), nocodb 837 (836; 1).
- (3) Exclusion list: 250 keys, which remove 29 Podman and 17 nocodb frame units. Sources:
  - the two named tests (one named as a whole call, so 3 keys);
  - the review candidate;
  - the E102 audit files that name 7 held-out calls;
  - the held-out A4 adherence samples given to the AI coders (240).

  The validator part of the archive was not opened (its test-level material is the candidate).
- (4) **Podman N = 1,310; nocodb N = 820.** Weights sum to N_h.
- (5) Feasible: every n_h ≤ N_h; the Podman share is 0.615, within tolerance. No reallocation.
- (6) See §7.1.
- (7) Fingerprints: frame `99917578c3a7b263…5d64`, exclusion list `ae34db27ce6733b8…77f4`, allocation in `frame_summary.json` `03e5206f39061c03…612d`. **[Freeze review] Frozen in the freeze commit with seed 20261207 (§6.2).** The key files (`frame_units.txt`, `exclusions.txt`) stay out of git; only their SHA-256 fingerprints (full values in `DAY1_RECORD.md` §1) and aggregates are committed; the owner keeps the files with the held-out evidence and a backup.

### 6.4 Anonymised sheets
Script-built from the frozen sample. Opaque random IDs (seeded, stream 4 of §6.2; key held by the data controller); randomised order within project. Removed: LLM call ID, test index, arm, seed, strategy IDs/names, catalogue tags, defect ID, version/commit identifiers, run/file paths, model/prompt metadata, absolute timestamps (elapsed time if needed). HTTP exchange verbatim except base URL → `http://api.local` (consistently, incl. Location-type headers) and removed identifiers found as substrings → `<id>`. Server-returned API version kept. Spec shown as "<Project> API specification", neutral filename. Title and step names kept (residual arm-hint risk disclosed). Automated leak scan (identifier formats, `#\d+`, "arm", "seed", strategy names, SHA-like strings, paths); hits resolved before issue; report in the separation audit.

## 7. Metrics and statistics

- **U handling:** consensus U and U-disagree excluded from all classification metrics (macro-F1, per-class P/R, accuracy, confusion matrices, H1, H2, ablations, lenient scoring, all estimands); analysed separately (agreement category, RQ1 share, abstention). Methods never output U (hybrid forced label; FDR category 7 is a class). Per-annotator sensitivity excludes that annotator's own U.
- **Macro-F1 class set:** classes with ≥ 1 evaluable reference item in that analysis; per-class results only with ≥ 10 items.
- **Estimands:** (1) project-specific, weights w = N_h/n_h, from the weighted (Horvitz–Thompson) confusion matrix; (2) **pooled population-weighted (H1/H2 tested here)**; (3) unweighted sample. A pooled result is "consistent across projects" only if both project-specific differences share its sign; else "driven by <project>"; project results equally prominent; no nocodb claim from pooled results.
- **Tests:** paired permutation (swap predictions per item, weights fixed, 10,000), stratified paired bootstrap (within project × σ, 10,000); **Holm over {H1, H2}** — the only confirmatory family; McNemar supplementary (unweighted). Everything else exploratory with intervals; overlapping CIs never a test.
- **H2 comparator:** selected exclusively on Dolibarr development items (40, or 60 if revised; consensus U excluded), unweighted five-group forced-label macro-F1; candidates status code, rules only, LLM only; tie at two decimals → LLM only; frozen in the system freeze commit. Selection on 40 items may be unstable and does not show the chosen method is strongest in general; H2 worded "vs the comparator selected on development data"; all baselines reported.
- **Seven methods:** majority class; status-code heuristic; FDR rules (§5); rules only; LLM only; hybrid; hybrid without contract/provenance checks.
- **Reliability:** raw agreement, pairwise κ, Fleiss' κ (three-person subset), Gwet's AC1, prevalence/bias indices, per-category agreement, bootstrap CIs; good = κ and AC1 ≥ 0.6; divergence reported, not resolved by choosing one. Development gate is quality control only. Third-annotator agreement is reliability under a shared guide, **not** proof that criterion contamination is absent.
- **Abstention (fixed):** answer if a decisive rule fired and the LLM majority agrees; with no decisive rule, answer if 3/3 LLM samples agree; else abstain. The 3 samples are a **self-consistency check, not independent votes or calibrated confidence**. Dolibarr check only that coverage ∈ [30%, 90%] (one logged adjustment allowed before freeze); never changed after held-out results. Report risk–coverage curve and AURC, coverage, selective precision, abstention per project, abstention on consensus-U vs evaluable items. 85% precision at ≥ 50% coverage is exploratory only.
- **Decisive-rule breakdown (exploratory):** H1/H2 metrics and human–human agreement for decisive-rule vs non-decisive items. If the advantage comes mainly from decisive items, say so and describe it as agreement between deterministic checks and independently judged labels; claims of diagnostic value beyond spec checking rest on the non-decisive subset.
- **MUE (method-unavailable evidence):** an item is MUE if any consensus key-evidence pointer is absent from the operation's normalised slice (mechanical, after L2, without outputs). Primary analysis includes MUE items (performance under the methods' actual input limitations). Sensitivity: pooled H1/H2 excluding MUE items (performance on items whose cited decisive evidence was available to the methods), same estimand and procedures, **separate Holm family of two**, never part of the confirmatory family; project-specific MUE-excluded results descriptive only (estimates + bootstrap CIs, no p-values); per-method performance on MUE items descriptive (counts), per project; MUE counts per project. If primary and sensitivity differ in significance or direction, report both and describe the difference as **potentially reflecting input information asymmetry alongside the change in analysed population** (not attributed exclusively to the asymmetry).
- **RQ1 by contract level:** weighted cause distributions per project × contract level with bootstrap CIs (and pooled); A1–A3 shares worded as expectations not supported by the available evidence (on L3/L4 the Assertion group partly reflects absent contract evidence).
- **Contract level (reporting variable; original spec; hidden from annotators):** operation of the failing step (SETUP_ERROR: the step whose extraction failed) matched from the **executed request** (method + path): normalise (drop query/fragment, strip run-config base path, drop trailing slash, segment); candidates = same method (exact), same segment count, literals equal, `{param}` matches one non-empty segment; rank by most literal segments, then left-to-right literal-over-parameter; unique → that operation; none → **L0**; ambiguous (identical up to parameter names) → least detailed tied level + ambiguous-route flag (counted per project). No usable captured request → **NA** (distinct from L0; count per project; separate row; excluded only from contract-level tables). Counted responses: explicit 2xx codes (a `2XX` range counts as one; `default` ignored). Response level, first match: **L4** no schema (description only, 204/no content, empty content, Swagger 2.0 without schema); **L2** scalar (incl. format binary), Swagger 2.0 `type: file`, or schema only under non-JSON media types; **L1** after resolving local $ref and merging allOf, an object with ≥ 1 typed property (type/$ref/properties/items/composition), or an array whose items resolve to such an object; **L3** anything else ({}; object without properties; array with missing/untyped items; external/unresolvable $ref; recursion without a typed property). JSON media: application/json, */*+json, */*; Swagger 2.0 without produces = JSON. **oneOf/anyOf → least detailed branch** (e.g. typed object + `{}` → L3), regardless of discriminator; **allOf → merge**. Operation level = **most detailed** counted 2xx response (status selects exactly one definition); no counted 2xx → L4. One script with unit tests (literal beats template, tie-break, true ambiguity, base path, trailing slash, unmatched route, all composition cases); level table and route outcomes fingerprinted at freeze. Distinct from the hybrid's level-1 gate (P2, normalised slice, actual status).
- **Cost:** tokens and seconds per item.

### 7.1 Power — sensitivity analysis, conditional on synthetic assumptions **[Day 1: rerun with verified N_h]**

**[Day 1]** Rerun on 6 Dec 2026 with the verified frame (§6.3) and **10,000 permutations per test**, before any sample is drawn.
- Scripts: `followup/analysis/power/simlib.py` (unchanged, SHA-256 `2d0e6f93…`) and `sim4.py`.
  - `sim4.py` sets FRAMES from `frame_summary.json` and asserts the frame script's allocation.
  - It uses an algebraically identical vectorised permutation test, checked to give identical results to `simlib.perm_test` on the same draws.
  - It drops the obsolete SETUP placeholder variant.
- Seed 20261205; one generator per job (`default_rng([seed, job])`); R = 5,000 studies per scenario.
- Assumptions [A] unchanged: per-stratum cause distributions in `simlib.py`; consensus-U 15% independent of class; baseline accuracy 0.60; P(hybrid correct | baseline correct) = 0.90; uniform errors; error-free reference labels.

Verified design (N_h / n_h / w_h):
- **Podman:** field missing 323/33/9.79; 404 295/31/9.52; 5xx 200/22/9.09; SETUP_ERROR 152/17/8.94; value 146/17/8.59; 2xx3xx 108/13/8.31; other4xx 39/7/5.57; schema 38/6/6.33; rare (header) 9/4/2.25; total 1,310/150.
- **nocodb:** field missing 253/24/10.54; value 225/22/10.23; other4xx 176/18/9.78; 2xx3xx 92/11/8.36; 404 35/6/5.83; schema 33/6/5.50; rare (401/403 5 + SETUP_ERROR 1) 6/3/2.00; total 820/90.
- Pooled Σw 2,130; Podman share 0.615 weighted vs 0.625 sample.

**[Day 1] Results.**
- (A) Monte Carlo (α = .025; Wilson 95% MC CI max ±0.014): Δacc 0 → H2 .030 / H1 .025. Declared null check with R = 20,000: H2 .0232 [.0213, .0254], H1 .0249 [.0228, .0272], so the test is calibrated.
- Power by Δacc for H2 / H1: .05 → .236 / .203; .10 → .698 / .618; .15 → .937 / .902; .20 → .991 / .983.
- (B) Assumption ranges (not CIs): H2 Δacc .10 → .47–.77, .15 → .79–.97; H1 .10 → .35–.74, .15 → .65–.96; the weakest case is the concentrated advantage.
- Per-project tests are underpowered (Δacc .10, α = .05: Podman .60 / .52, nocodb .36 / .31).
- ≥ 0.8 power only for large pooled effects (≈ 0.15 macro-F1, more under adverse structure). Non-significant results are reported as inconclusive.
- Details: `DAY1_RECORD.md` §5.

*Revision 9 provisional results (kept for history; provisional N_h, Podman SETUP_ERROR placeholder 197):* (A) Monte Carlo (α = .025, 95% Wilson MC CI, max ±0.014): Δacc 0 → H2 .023, H1 .026 (calibrated); .05 → .23 / .20; .10 → .69 / .62; .15 → .93 / .90; .20 → .99 / .98. 999 vs 9,999 permutations agree within MC error (H2 Δ.10 .686 vs .693; H1 .622 vs .631; nulls .023/.024, .026/.022); p = (1+b)/(B+1) is valid for any B (Phipson & Smyth 2010 — citation to verify before use). (B) Assumption ranges (not CIs): H2 Δacc .10 → .48–.75, .15 → .78–.97; H1 .10 → .35–.74, .15 → .64–.96; weakest = concentrated advantage. Per-project tests underpowered. ≥ 0.8 power only for large pooled effects (≈ 0.15 macro-F1, more under adverse structure). Non-significant results are reported as inconclusive.

## 8. Leakage safeguards and sealing

Order: Day-1 frame verification and simulation rerun → frame freeze → protocol commit (after owner review) → development labelling → **system and H2 comparator frozen and tagged (Day 5)** → sheets issued → labelling → L1 → consensus → L2 → **held-out methods run once, from the frozen tag, only after L2** (run log: tag, input hashes, L2 hash, start/end) → outputs hashed and committed (O). The pre-freeze held-out run is the extractor/renderer only (counts of extraction failures; no predictions produced or saved). **Limit:** the owner controls timestamps; the sequence is documented, not independently enforced — the paper says outputs were generated after consensus labels were frozen, not custodian-enforced blinding. No held-out labels, individual items or results influence any design choice; no new individual held-out inspection.

## 9. Contamination ledger entry **[Day 1: updated after the exclusion audit]**

"Follow-up study — held-out exposure before the protocol freeze.
- **Aggregate script runs.** The drafting assistant (Claude) ran scripts over Podman and nocodb fixed-version screening records that printed aggregate counts only:
  - symptom counts per project;
  - E106 (404 as first failing check; per-strategy pass rates);
  - on 5 Dec 2026: anchor-check types, failing-step status class, specification level of failing operations, counts of steps with several failed assertions, how often the precedence rule changes the anchor, and first-episode FAIL vs SETUP_ERROR counts;
  - on 6 Dec 2026 (Day 1): the frame verification and exclusion audit (`frame_verify.py`). It printed per-project and per-stratum counts, duplicate counts, the exclusion count per source, and the names of repository files that cite held-out call IDs with their counts. It printed no test content, call ID or defect ID.
  - **[Freeze review]** on 7 Dec 2026: counts of exclusion keys per source combination and per distinct call, from `exclusion_sources.txt` (to correct the exclusion table). No key, test content or defect ID was printed.
- **Use of aggregates in the power simulation.** Already-disclosed aggregate frame counts were used as provisional stratum sizes in synthetic power simulations (5–6 Dec 2026); the Podman SETUP_ERROR size was a placeholder from all 22 files. The Day-1 rerun used the verified frame counts. No labels or individual items were used.
- **Individual exposure before the follow-up was designed:**
  - two Podman tests discussed in chat (`podman|A|1|DELETE /images/{name}`, named as a whole call, so its 3 tests; `podman|C|4|POST /images/create#1`, the frozen experiment's review candidate);
  - the held-out tests named in the E102 audit files (7 calls);
  - the 240 held-out tests sampled for the A4 adherence coding (E101). These were shown to two AI coders, and the owner relayed the files.

  All are on the exclusion list (250 keys; 29 Podman and 17 nocodb frame units removed). The validator's private material was not opened for the follow-up.
- **Effect on the design.** These aggregates shaped the narrowing to contract-and-provenance checks, the anchor precedence rule, recording secondary causes, SETUP_ERROR as a Podman-only stratum and the expected-applicability statements.
- **What did not happen.** No held-out labels existed. No other individual held-out item was inspected."

Paper wording: "The evaluation design was finalised after aggregate inspection of held-out failure records (counts by symptom, anchor-check type and specification level). Held-out tests that had been shown individually in earlier project materials (a review candidate, tests named in an audit, and the samples given to AI coders for an adherence check; 46 frame units) were excluded from sampling. No other individual held-out test was inspected before labelling, and no held-out labels existed at design time." Never "blind" or "untouched".

## 10. Schedule, go/no-go, limitations

| Day | Work |
|---|---|
| 1 | Owner sends Dolibarr (+ RESTCountries) records and the FDRRestTest archive; record fidelity tier; §6.3 steps 1–7; exclusion audit; ledger entry; freeze materials to the owner for review; commit only after explicit approval. Go/no-go A |
| 2 | Development labelling (40); evidence extractor and renderer |
| 3 | Development agreement; guide v2 (+20 fresh if needed); rules, contract checks + unit tests, FDR rules + verification. Go/no-go B |
| 4 | LLM component; operating-point check; H2 comparator selected; full development run |
| 5 | Freeze and tag; extractor/renderer-only held-out run; sheets issued |
| 5–8 | Held-out labelling (240 each; third 60); L1; consensus; L2 |
| 8 | Held-out methods run after L2; O |
| 9 | Analyses exactly as planned |
| 10 | Internal report and deviation log |

**[Freeze review]** Go/no-go A **met** (7 Dec 2026, approved under the owner's delegation): Dolibarr Day-5 run usable (745 unique failing tests), frame verification passed without reallocation, simulation rerun recorded.

Go/no-go: **A** Dolibarr usable (else RESTCountries only if it qualifies; held-out never moved; missing archive → Tier O, not a blocker); frame verification passes or owner approves a reallocation; simulation rerun recorded. **B** coarse κ or AC1 ≥ 0.5 after ≤ 1 revision, else labelling falls back to five groups + U. **Freeze:** all methods end to end on development data; unit tests pass. **Stop:** held-out coarse κ and AC1 both < 0.4 → no accuracy claims.

Limitations (to state in the paper):
- authors are annotators and know the rules (reduced, not removed);
- output blinding documented, not independently enforced;
- one design origin for guide and rules;
- residual arm hints in titles;
- shared taxonomy and evidence (decisive-rule results = consistency, not diagnostic insight);
- power only for large pooled effects;
- FDR baseline is a partial port (**[Day 1]** Tier P; its producer-edge rule is ours; the package's integration code does not run as shipped);
- strata verified on Day 1 (**[Day 1]**, previously provisional);
- one development project, and one development run of it (Dolibarr Day-5) **[Freeze review]**;
- A-group residual on weak-contract operations;
- contract checks cover a minority of failures (≈ 18% Podman, ≈ 10% nocodb field-level; provenance-checkable value anchors 11% / 28%, aggregate counts);
- **[Day 1]** excluded units (46) are not a random subset: they over-represent tests chosen for review or adherence coding; the target population is the frame minus the exclusion list.
