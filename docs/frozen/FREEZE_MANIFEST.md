# Methodology freeze manifest (DRAFT until the friend's approval and the git tag)

Prepared 29 Nov 2026 for the §13 freeze review. At approval, this file loses "DRAFT", the reviewer prompt is renamed
to `analysis/review/reviewer_prompt.txt`, and the commit is tagged `freeze-v1`. After the tag, any change goes into
EXPERIMENT_PROTOCOL §14 and forces all arms to be rerun.

## Model and generation (D55, E65; D26 budgets)

| Item | Value |
|---|---|
| Model | `qwen3:4b-instruct-2507-q4_K_M`, digest `0edcdef34593…`, non-thinking |
| Runtime | Ollama 0.40.17, flash attention, q8_0 KV cache; RTX 3050 6 GB Laptop GPU; balanced power mode, plugged in; GPU pause ≥ 85 °C until ≤ 75 °C |
| Context and output | `num_ctx` 16384, `num_predict` 2048, D41 compaction rule |
| Decoding (all arms) | temperature 0.7, top-p 0.8, top-k 20, repeat penalty 1.0, presence penalty 1.5 |
| System prompt | `system/src/main/resources/prompts/system.txt`, SHA-256 `5b759f15501b8a27…` (D49, D54 grounding rule) |
| Answer schema | plain assertion schema (D53 off) |
| Arms | A plain; B general-principles catalogue; C taxonomy catalogue |
| Strategies per call | *s* = 3; selector start rule TILE (D56); predicates and feature extractor as in the tagged commit |
| Catalogues (T8-2, D59) | B `6de856de9927abe7…`, C `b473cc3930533771…`, overlap table `f1eee44f5dcd8341…`; token parity C/B 1.080; Div_C 34.8% → three arms (E68) |
| Seeds | **1, 2, 3, 4, 5** (*k* = 5); one call per operation × arm × seed, no retries |
| Operation lists (D47) | Podman 165 of 165 `15d58cec…`; nocodb 126 of 126 `095f71ce…` (no cap) |
| Specs | Podman `podman#13986_spec.yaml` (D5.1 preference 2); nocodb official spec at `cea2b4ad7348` |
| Exploration records (D5.1, shared by all arms) | Podman `eb00fb4e…` (E84); nocodb `7766a968…` (E88, after D63) |
| Fixtures | Podman: one image `alpine:3.19` (E46); nocodb: project, table, 3 rows + read-only row/view/column ids (E45, D63); no second role on either project → C7/B8 predicates inactive there |
| 40-hour rule (binding) | 4,365 calls, 19.3 h, **22.2 h with the 15% margin → within 40 h, 5 seeds kept** (E88) |

## Execution (D4.1, D28, D64)

| Item | Value |
|---|---|
| Versions | per defect: buggy and patched (Podman 45 distinct versions, nocodb 12; aggregate, E88) |
| Scope | D64 selection: suites with at least one request step that may reach the defect's triggering endpoints; whole suites; arm-blind; logged |
| Runs | screening; 2 more full runs from fresh snapshots for suites with a candidate; 3 isolated re-runs per version |
| Resets | Podman ≈ 14 s (E46); nocodb ≈ 4 s, verified against the snapshot (E45) |
| Order | Podman first, then nocodb; never both at once; Docker Desktop quit for Podman (R21) |
| Execution projection (D32) | Exhaustive ≈ 550 h (E88). With D64, from the development selection rate (1.7% of suite-version pairs, E89): Podman ≈ 9 h of suite runs + ≈ 1.5 h of builds; nocodb ≈ 1 h; re-runs small. Measured and logged per defect during the run |
| Hook rule | nocodb reference defect has a setup hook → excluded from the primary analysis (5 primary nocodb defects); Podman reference defect has none (E32) |

## Detection and review (D62, D64, D60)

| Item | Value |
|---|---|
| Primary outcome | endpoint-attributed differential detection (D62); rules and code `analysis/review/review.py` at the tag |
| Held-out inventory | Podman 23 `f851ff54…`, nocodb 6 `278cb623…` (`docs/frozen/HOLDOUT_INVENTORY.md`) |
| Endpoint extraction | after the freeze, by the validator, by script only; committed with X6/X7 before any export |
| Secondary outcome | AI-reviewed detection: Claude Sonnet 5.5 and Claude Opus 5.5, both must say Confirmed; five verdicts; reviewer prompt SHA-256 recorded at the tag |
| Evidence groups | identity per D62 (requests incl. non-volatile headers, failing assertions, observed values); review-sheet order seed 20261129 |
| Strategy adherence (A4, descriptive) | per held-out project `adherence.py sample --n 60 --seed 4547`; coder prompt `coder_prompt_D45.txt` `ebd660cb25cc0b71…`; two AI coders; no threshold (D60) |
| Statistics | T11 (`analysis/stats/`): sign-flip with Holm, bootstrap intervals, McNemar, Wilcoxon, Jaccard; planning power estimate E89 |

## Environment

Defects4REST `265db1165e54b01a0698af0fd28d345169a5449f`; nocodb image `nocodb/nocodb:0.90.3` (digest `sha256:63158174ce8a…`);
Podman reference `f65f3320e1` built from source in the isolated distribution `Ubuntu-24.04` (Go 1.22.2); Java 21
(`maven.compiler.release`; the exact JDK is written into each run's manifest); git commit of the system written into
each run's manifest.
