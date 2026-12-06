# Analysis plan: why generated tests fail on the reference version (exploratory)

**Status:** SUPERSEDED (6 Dec 2026) by the follow-up study protocol (D67); never run, kept for history. *Originally:* PROPOSED (5 Dec 2026). Nothing below is run until the owner approves this plan. No raw data are modified,
no experiment is run, nothing is committed, and the paper is not revised before approval.

**Purpose.** Explain, with evidence, the dominant descriptive finding of the frozen study: most generated tests fail
on the fixed (reference) version. The analysis is **exploratory**. It does not change RQ1/RQ2, the primary or secondary
outcomes, or any conclusion of the frozen study (EXPERIMENT_PROTOCOL §10, §13–§14), and it is labelled exploratory
wherever it is reported.

**Disclosure of prior exposure.** Before this plan was written, a preliminary aggregate look at the held-out Podman
records (RESEARCH_LOG E106) showed that about a third of fixed-version FAIL executions had a 404 response as the first
failing check and that pass rates differed by strategy. The categories below were defined after that aggregate look but
before any item-level classification. This exposure is reported in the paper's exploratory subsection.

---

## 1. Data sets, analysed separately (never pooled into one headline)

| Data set | Records | Version the failure is measured on | Where the records are |
| --- | --- | --- | --- |
| **H — held-out, Podman main set** (20 analysed defects) | screening runs `exec-podman_*-fix-s1.jsonl` | each defect's fixed version | assistant workspace (from `heldout-evidence.tgz`, SHA-256 `562d63e0…`, E104) |
| **N — held-out, nocodb** (4 sensitivity defects; none validated) | `exec-nocodb_*-fix-s1.jsonl` | fixed version, generic fixture | assistant workspace |
| **D — development, Dolibarr** (Day-5 and dev3 runs, E73/E79) | execution records of work folders `day5`, `dev3` | the development reference deployment (a single version, not a defect's fixed version) | owner's machine; to be archived and staged after approval |

D measures failures on a reference deployment, not on fixed versions of defects; it is used only to see whether the
same failure profile appears outside the held-out data. N is reported at symptom level only (no manual sample),
because none of its defects was validated. **The headline is H only.**

## 2. Units of counting

- **Execution:** one run of one generated test against one version for one defect in the **screening stage (s1)**.
  The full and isolated re-runs (f2, f3, i1–i3) are excluded: they exist only for the six version-differing tests.
- **Unique test:** one generated test, identified by `(callId, test index)`. The same unique test can be executed for
  several defects (its suite was selected for each), so executions are **not** independent tests.
  - Content duplicates across calls are counted separately: SHA-256 of the canonical JSON of the test
    (`json.dumps(test, sort_keys=True, separators=(",", ":"))`); the number of content-identical unique tests is
    reported.
- **Population of failures:** executions whose verdict on the reference version is **FAIL** (an assertion failed).
  Executions ending in **INVALID**, **SETUP_ERROR** or **INFRA_ERROR** are reported as separate counts and are not
  classified further (they are already classified by the frozen verdict engine).
- **Unique-test outcome:**
  - *evaluated* = at least one execution with PASS or FAIL;
  - *fails* = FAIL in at least one execution;
  - *fails consistently* = FAIL in every evaluated execution;
  - a unique test's **symptom** is its most frequent symptom across its FAIL executions; ties and differing symptoms
    are flagged **mixed** and counted.

Every count is reported at **both** levels, per arm (A, B, C) and per data set.

## 3. Layer 1 — symptoms (mechanical, whole population)

Symptoms describe *what* failed, not *why*. They are computed by a deterministic script from the **first failing
assertion** (lowest step, then lowest assertion index) and its response. A symptom is never presented as a cause.

| Code | Symptom | Rule |
| --- | --- | --- |
| S1 | Status 404 | status assertion failed and response status = 404 |
| S2 | Status 5xx | status assertion failed and response status ≥ 500 |
| S3 | Status 401/403 | status assertion failed and response status ∈ {401, 403} |
| S4 | Other 4xx | status assertion failed and response status is any other 4xx |
| S5 | Unexpected 2xx/3xx | status assertion failed and response status is 2xx or 3xx |
| S6 | Body field missing | body assertion failed with detail "… not found" (path absent) |
| S7 | Body value mismatch | body assertion failed and the path exists |
| S8 | Header | header assertion failed |
| S9 | Schema | response-schema assertion failed |
| S10 | Other | anything else, including a failure without a response |

## 4. Layer 2 — causes (manual, random sample, two reviewers)

### 4.1 Categories (defined before any item is examined)

| Code | Cause | Assign only if this evidence is present |
| --- | --- | --- |
| **C1** | Authentication / configuration | 401/403, or an error message about credentials, permissions, registry access, network configuration or a disabled feature; or the test used an authentication mode the deployment does not support |
| **C2** | Server / environment error | 5xx, timeout or connection error **with** an environment cause visible in the response (missing component, no network, storage or runtime error). A 5xx without such evidence is **not** C2 |
| **C3** | Incorrect endpoint or request | the method/path does not exist in the specification, the route itself is unknown, or the request is malformed (wrong parameter name, type, format, body) and the server says so (typically 400/405/415/422, or a route-level 404) |
| **C4** | Missing resource / state | **all three:** (a) the request names a specific object (ID, name, tag); (b) the response says that this object does not exist; (c) the object was neither created successfully in an earlier step of the same test nor present in the fixture sheet (§4.3). A 404 alone is **not** C4 |
| **C5** | Incorrect expected response | the request was valid and reached the intended operation, and the response is plausible for it (consistent with the specification or with the API's evident behaviour), but the assertion expects something else: wrong status code, wrong field name/case/nesting, wrong value or type |
| **C6** | Other / uncertain | the evidence does not meet any rule above, or two or more causes are equally plausible, or the reviewer cannot decide. **Ambiguous cases go here; they are never forced into C1–C5** |

**Order of checking.** C1 → C2 → C3 → C4 → C5; the first category whose evidence rule is fully met is assigned;
otherwise C6.

**Flag (independent of the category):** *possible real defect in the reference version*: the reference version's
response looks wrong by the specification. Flagged items are counted and reported; they are not investigated further.

### 4.2 What each reviewer sees per item

- the test's steps: method, path, query, body, authentication mode, and every assertion;
- for every step up to the failing one: response status, headers, and body (truncated at 2,000 characters);
- the first failing assertion with its expected and actual value;
- the specification excerpt for the operation (parameters, documented responses);
- the fixture sheet (§4.3).

Hidden: arm, seed, strategy, defect ID, the Layer-1 symptom label, and the other reviewer's answers.

### 4.3 Fixture sheet (what exists before every suite)

- **Podman (H):** after each reset, exactly one image, the fixture image (`alpine:3.19`, loaded from the frozen
  snapshot); no containers, pods, volumes or secrets; only the default network (`scripts/reset/podman_inner.sh restore`).
- **Dolibarr (D):** the development snapshot's contents as recorded in its manifest (to be listed from the snapshot
  record before reviewers start).

## 5. Sampling procedure (reproducible)

1. **Frame:** unique tests that **fail** (≥ 1 FAIL execution) in data set H, and separately in D.
2. **Order:** sort the frame by `(arm, callId, test index)`.
3. **Seed:** `random.Random(int(hashlib.sha256(b"restdd-failure-sample-v1").hexdigest()[:16], 16))`.
4. **Stratified by arm, equal allocation:** H — 20 unique tests per arm (60); D — 10 per arm (30). **Total 90.**
   Sampling within an arm is simple random sampling without replacement (`rng.sample`), arms in the order A, B, C.
5. **Execution shown:** for each sampled unique test, its first FAIL execution in ascending defect-ID order.
6. **Order of presentation:** shuffled with the same generator after sampling, so arm order is not recognisable.
7. **Fixed before review:** the SHA-256 of the frame list and of the sample list are recorded in RESEARCH_LOG before
   either reviewer receives the items.

## 6. Review procedure and agreement

- **Reviewers:** the two authors (owner and co-author), independently, using this guide only. No AI tool is used for
  classification. This is a **non-blind, author-level check, not independent external validation**: both reviewers
  know the study's results.
- **Calibration:** none on the sampled items. Reviewers may read the guide's examples (§8) only.
- **Recording:** per item — category (C1–C6), the flag, a reason of at most 30 words, date and time. Each reviewer sends
  the completed sheet before seeing the other's.
- **Agreement (pre-discussion labels):** percent agreement; Cohen's κ over the six categories with a 95% bootstrap
  interval (2,000 resamples of items, seed 7); confusion matrix. Reported separately for H and D.
- **Disagreements:** all are listed. The reviewers then discuss each and record a consensus label; an item without
  consensus becomes C6. Both the pre-discussion agreement and the consensus distribution are reported.
- **Estimates:** consensus-label proportions per arm with Wilson 95% intervals; an overall H estimate weighted by each
  arm's share of failing unique tests (the sample used equal allocation).
- **Symptom versus cause:** for H, the cause distribution within each Layer-1 symptom in the sample (e.g., the share
  of sampled 404s that are confirmed C4).

## 7. Proposed tables

**Table 1 — Reference-version outcomes (per data set; execution / unique-test level).**

| Arm | Executions evaluated | FAIL executions | INVALID / SETUP / INFRA executions | Unique tests evaluated | Unique tests failing (consistently) | Mixed-symptom tests |
| --- | --- | --- | --- | --- | --- | --- |
| A | | | | | | |
| B | | | | | | |
| C | | | | | | |

**Table 2 — Layer-1 symptoms of FAIL (per data set; columns S1–S10; each cell "executions / unique tests").**

**Table 3 — Layer-2 causes in the manual sample (per data set).** Rows C1–C6; columns: A, B, C (consensus counts),
weighted overall share with 95% CI; footer: percent agreement, κ with CI, number of flagged items.

**Table 4 — Symptom × cause in the H sample** (supporting material; not in the paper).

**In the paper (6-page limit):** one compact table for **H only** (unique-test level: share failing; the three most
frequent symptoms; consensus cause shares with CIs; κ), plus 3–4 sentences, one of which reports D in a single
clause. It **replaces** the current Fig. 2 (screening-outcome bars) and part of the "Fixed-version failure profile"
paragraph, so the page count does not grow. Tables 1–4 in full, and N, go to `docs/paper/RESULTS_AUDIT.md` (new
section) and RESEARCH_LOG.

## 8. Classification examples (illustrative, not from the sample)

- `DELETE /images/foo:1` → 404 "no such image foo:1"; no earlier step created `foo:1`; not in the fixture → **C4**.
- `GET /containers/json` with an assertion `$.Names` exists, response is an array of objects → wrong nesting → **C5**.
- `POST /images/create?fromImage=x` → 403 "requested access to the resource is denied" from the registry → **C1**.
- `GET /volumes/abc` → 500 "internal error" with no further detail → **C6** (not C2: no environment evidence).
- `POST /containers/create` → 400 "invalid character 'x' in JSON body" → **C3**.

## 9. Interpretation rules

- Proportions describe this sample of generated tests on these deployments; they are not causal claims about LLMs.
- Nothing from this analysis changes RQ1, RQ2, the outcomes, the defect counts or the conclusions.
- Explanations in the paper remain worded as possible explanations; C4 and C5 shares are reported with their
  intervals and the sample size.
- If the reviewers' agreement is low (κ < 0.4), the cause distribution is reported only in RESULTS_AUDIT, and the paper
  reports the symptoms (Layer 1) only.

## 10. Effort

| Step | Who | Time |
| --- | --- | --- |
| Symptom script and counts (H, N); stage and count D | assistant; owner provides D records | ≈ 1 day |
| Sample, item sheets, fixture sheets, frame/sample hashes | assistant | ≈ 0.5 day |
| Independent classification of 90 items | owner and co-author | ≈ 2–3 hours each |
| Agreement, estimates, tables, paper text (within 6 pages) | assistant | ≈ 1 day |
