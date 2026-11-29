# Methodology freeze manifest — `freeze-v1`

Prepared 29 Nov 2026; approved by the friend (relayed by the owner, 29 Nov 2026, 18:45 IST) with the conditions below;
the commit containing this file is tagged `freeze-v1`. After the tag, any change goes into EXPERIMENT_PROTOCOL §14
and forces all arms to be rerun.

## Approval conditions (29 Nov 2026)

1. The three-arm design, the Qwen configuration, five seeds, the operation inventories, the TILE selector, D62 attribution and D64 execution stay unchanged.
2. Primary = endpoint-attributed differential detection; secondary = AI-reviewed detection; AI reviewer agreement is never described as independent human validation.
3. Actual execution time and selection counts are recorded separately for Podman and nocodb; the 1.7% development selection rate is a projection, not a guaranteed held-out rate.
4. Strategy adherence stays descriptive; low adherence is not used to claim that the underlying strategies are ineffective.
5. The paper discusses low statistical power, the failed G2 gate (D55), adherence limitations (E74, E80) and same-family AI reviewers.
6. Before the tag: every checksum verified against the files, all implementation and analysis scripts committed, the reviewer prompt frozen and hashed (all done, E90).

No further methodology redesign or experimental tuning.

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
| Secondary outcome | AI-reviewed detection: Claude Sonnet 5.5 and Claude Opus 5.5, both must say Confirmed; five verdicts; reviewer prompt `analysis/review/reviewer_prompt.txt` (hash below) |
| Evidence groups | identity per D62 (requests incl. non-volatile headers, failing assertions, observed values); review-sheet order seed 20261129 |
| Strategy adherence (A4, descriptive) | per held-out project `adherence.py sample --n 60 --seed 4547`; coder prompt `coder_prompt_D45.txt` `ebd660cb25cc0b71…`; two AI coders; no threshold (D60) |
| Statistics | T11 (`analysis/stats/`): sign-flip with Holm, bootstrap intervals, McNemar, Wilcoxon, Jaccard; planning power estimate E89 |

## Environment

Defects4REST `265db1165e54b01a0698af0fd28d345169a5449f`; nocodb image `nocodb/nocodb:0.90.3` (digest `sha256:63158174ce8a…`);
Podman reference `f65f3320e1` built from source in the isolated distribution `Ubuntu-24.04` (Go 1.22.2); Java 21
(`maven.compiler.release`; the exact JDK is written into each run's manifest); git commit of the system written into
each run's manifest.

## Frozen files (full SHA-256 at the tagged commit)

| File | SHA-256 |
|---|---|
| `system/src/main/resources/prompts/system.txt` | `5b759f15501b8a2748320562ab434b78f7e6dfc4313902a8456a3ba3e01212ec` |
| `system/src/main/resources/catalogues/B.json` | `6de856de9927abe771a2f1d29dae3d80bd11b3838085321ac76aabeb5235416a` |
| `system/src/main/resources/catalogues/C.json` | `b473cc39305337719f7b6fcc725312361bd1f7b10b9f6cd418c98039a3aa8504` |
| `system/src/main/resources/catalogues/overlap.json` | `f1eee44f5dcd83414a904a7899a4964717f75cbdfea4c8ec7d9786e26b1c0826` |
| `analysis/review/reviewer_prompt.txt` | `0b936bac9e765af266851128b9b246ef71ffbe745b673ee19bd0a5e5373f5f79` |
| `analysis/stats/coder_prompt_D45.txt` | `ebd660cb25cc0b71e1c22a7036c390e3b6c5ab2cb6ebaebd9dbcd3c902f57984` |
| `analysis/review/review.py` | `3961ec5025698ee2eb416327a2d23047e14759fcf5a59b4f58e715d753645cb7` |
| `analysis/stats/adherence.py` | `aa5c1f7e26f047e9d65fedd7599a66fcc17d59314018762308a48fe3e3f33ce2` |
| `analysis/stats/detection.py` | `21d0bcc58a049ad2ce687a4680ffa4979662fc361978fed9a732018cd55b5a02` |
| `analysis/stats/build_y.py` | `19bbe443a2722a28c9bf20727d84fd276a8a39bc60df8de6e22876793ace6ce8` |
| `analysis/stats/assertion_quality.py` | `751ad67b6463b1a0ac0b57ae3d41c88fec07544bedfd89679b8a4ed1b2f96afb` |
| `analysis/stats/g3.py` | `74fc658a6524ede424f0d1ecd32e9841f59ebab8897989a09f90c21fd9bc8e4a` |
| `analysis/stats/projection.py` | `6bac70a5387d6c37ad8e2f9a18216dbb18f75078b7ffa2f3af2c934748f50b03` |
| `analysis/stats/power.py` | `54c21d0f0b36378aaf10f01f2eae85b756e038afa134392ac32abb7d4c155326` |
| `docs/frozen/HOLDOUT_INVENTORY.md` | `90fff670f3d35f00b93606a20194327b762cb24516c4445f88f01d43d6fca401` |
| `docs/frozen/OPERATION_LISTS.md` | `2523859ed8beda9eeca41f5c7ff91e0afe923d9125894d5393d369ec88d1d1e5` |
| `docs/frozen/CATALOGUES.md` | `0dbc289d1c80a5ead2461ac960278885b593d8ab2c80efdc568835a48fb42096` |
| `system/src/main/java/restdd/select/Selector.java` | `e14a41b0ce367db386f6d66990926937c777331fce2907458eb57a300acbd349` |
| `system/src/main/java/restdd/select/Predicates.java` | `f69d21ff2256d500343741e3d76d2d40d9c3d11c41686d5d62bad25e5be8958d` |
| `system/src/main/java/restdd/select/FeatureExtractor.java` | `cbd3bf1dd5021ee6c41b1e0248f8a06480396712d4a4a7de10db218691af005b` |
| `system/src/main/java/restdd/dsl/SuiteSchema.java` | `bf697273d720bf604be88cc8e70f2d7fc45b6573d9cc852ebf4464bafda785ad` |
| `system/src/main/java/restdd/prompt/PromptBuilder.java` | `ec8142c7ed4837ddad50e9425396fe1c4c2f6a4dac1810f6c38f728425c0d432` |
| `system/src/main/java/restdd/llm/ModelDefaults.java` | `8ca363523788f4c74fa4cd516ed105c063d70e1aff0d82b8dc5efa5bc7415788` |

Check files: `sha256sum -c docs/frozen/FREEZE_SHA256SUMS.txt` (repository root). The exploration records on the owner's machine are identified, as everywhere in this project and in every generation manifest, by their internal `recordSha256` field (SHA-256 of the record's operations content, printed by `explore`), not by the file bytes: Podman `eb00fb4e08a9439e021eb06bac18d1cf4c7630d994cfedb1c5065455d5562eca`, nocodb `7766a96847909e94c71973d9dc976b53f0e5ec9abbd805a2c6b02c7f8432e38e`. Check: `python3 -c "import json,os;[print(p, json.load(open(os.path.expanduser('~/restdd-features/'+p+'.json')))['recordSha256']) for p in ('podman','nocodb')]"`.

The rest of the system (DSL validator, runner, verdict engine, explorer) is frozen by the tag itself; `git diff freeze-v1` must be empty for every file used by a held-out run, and each run manifest records the commit.
