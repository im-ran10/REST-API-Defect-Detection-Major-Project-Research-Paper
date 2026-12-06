# FDRRestTest fidelity tier: Day-1 record (protocol §5)

**Assessed:** 6 Dec 2026, by Claude (drafting assistant), from the archive the owner downloaded. **Status: APPROVED (7 Dec 2026)** by Claude under the owner's delegation after a full review; recorded in DECISIONS (D69) with the archive DOI, version, hash and licence. Tier P stands; a one-way downgrade to O is possible only through the Day-3 verification (protocol §5). Review note: the per-rule table was not re-checked against the archive at the review; it is checked by construction on Day 3, when `error_analyzer.py` is vendored unchanged and verified against our wrapper.

## Archive identity
- Record: "FDRRestTest: replication package (ESEM 2026)", Yutong Huo and Dongcheng Li, **v1**, published 16 Aug 2026, DOI **10.5281/zenodo.21964240**, record licence **CC-BY-4.0** (Zenodo record page, checked 6 Dec 2026).
- File `artefact.zip`, 4,733,761 bytes, 3,639 entries.
  - MD5 `3ca0ea24862e17e5accd4b464f4d2432`, which **matches the Zenodo record's checksum**.
  - SHA-256 `e3906c2174580eebe0e84694ece50a8009067dc2cd1ea43b7c130963f52be95c`.
- Code licence inside the archive: **MIT** (`LICENSE.txt` and `code/fdrresttest/LICENSE`; built on AutoRestTest, MIT, © 2024 selab-gatech). Package `pyproject.toml` version 0.1.0.
- Diagnosis code: `code/fdrresttest/src/fdrresttest/fdrresttest/feedback_repair/error_analyzer.py` (128 lines), SHA-256 `9dfb68de06f3f4d3533b3238483e89917286987c81069340090232d741f41aca`.
- Other files hashed:
  - `repair_loop.py` `1e6a29cee65f836e65b45c623e479a9e289d0b5f43310896b0c109e2f5ddebc5`
  - `dynamic_heg/dependency_discovery.py` `a66a6e87e714e048cb35520d805cd1549df1772865a81700c1026c1abaa990fb`
  - `marl/marl.py` `5250bf3e5040cfad2870621615690d79a041ca631f2ecf3a0dc59e291dc9c799`

## Tier: **P (partial port)**

**Not Tier O:** the diagnosis code is present, readable, and MIT-licensed, which permits research reimplementation (attribution notice kept).

**Not Tier F:** Tier F needs every rule component carried over unchanged **and** the dependency graph built by their code or a verbatim port. Category (1) has a third evidence source, `_unsatisfied_producer(request, graph)`, which calls `graph.producers_of(name)` and `graph.was_exercised(p)`. **No class in the archive implements either method.**
- The only graph class, `DynamicHEGBuilder`, has a different interface. It is built at run time from response-field name/type similarity.
- The integration never passes a graph to the analyzer.
- So this clause cannot be ported unchanged and must be operationalised by us.

## Per-rule table (first match, in code order)

| # | Code condition (verbatim) | → category | Tag |
|---|---|---|---|
| r0 | status ≥ 500 | 7 server_side | C |
| r1 | status ∈ {401, 403} | 5 auth_issue | C |
| r2a | body text contains a `_MISSING_DEP` keyword ("not found", "does not exist", "unknown id", "no such", "referenced entity", "foreign key") | 1 missing_dependency | C |
| r2b | a path parameter has a producer that has not been exercised (`_unsatisfied_producer`) | 1 missing_dependency | **O** |
| r3 | status ∈ {409, 410} or a `_STALE` keyword | 4 stale_state | C |
| r4 | a `_MALFORMED` keyword | 2 malformed_parameter | C |
| r5 | status 422, a `_CONSTRAINT` keyword, or the regex `\b(minLength\|maxLength\|pattern\|enum\|maximum\|minimum)\b` (case-insensitive) | 3 unsatisfied_constraint | C |
| r6 | status ∈ {404, 405} and no path params | 6 unsupported_method_route | C |
| r7 | status 400: non-empty text → 2; empty → 7 | 2 / 7 | C |
| r8 | status 404 (path params present) → 1 | 1 | C |
| r9 | anything else (2xx/3xx anchors, 429, other 4xx) | 7 | C |

**Ours (input adapters):**
- `response` = {status_code, body}. `body` is the parsed JSON object, or else the raw text. `_text` joins only the top-level scalar values of a dict, and a JSON array falls back to `raw_body`; this is kept as is.
- `request.path_params` comes from the executed operation's path template.

**r2b operationalisation (to be fixed on Day 3, before the system freeze):**
- **Candidate:** a static producer map from the spec, i.e. operations whose 2xx response schema has a field matching the parameter name. Matching uses their `_name_similarity` (word-set Jaccard > 0.7), ported verbatim.
- "Not exercised" = no producer executed in an earlier step of the same test. This is the disclosed approximation of campaign-time feedback.
- **Alternative recorded:** their `match_dependency` also adds a type-only match (confidence 0.6). This is excluded from the candidate because it would make almost every parameter "produced".

**Implementation recommendation (Day 3):**
- Vendor `error_analyzer.py` unchanged (hash-pinned, MIT notice kept), so the C rules are identical by construction.
- Supply a graph adapter object implementing `producers_of` and `was_exercised`; this adapter is the only O component.
- Verification: our wrapper against the unmodified file on synthetic fixtures and the Dolibarr development items. 100% identical output is required on everything not touched by r2b; r2b is reviewed via a correspondence table.

## Findings about the archive (to disclose; not a judgement of the paper)

1. **`marl.py` cannot run as shipped:**
   - It imports `fdrresttest.dynamic_heg`, `fdrresttest.feedback_repair` and `fdrresttest.multi_oracle`; these modules don't exist (they live under `fdrresttest.fdrresttest.*`).
   - It constructs `RepairLoop(config=…)` without the required `repairer` and `executor` arguments.
   - It calls `RepairLoop.execute(…)`; the class defines only `handle`.
2. **The published repair ledger is inconsistent with the shipped analyzer.**
   - Under `error_analyzer.py`, `auth_issue` fires if and only if the status is 401/403 (after the ≥ 500 check). So `trig_5` cannot exceed the count of 401+403 responses.
   - Recomputed from the archive over the same 120 FDRRestTest main runs (`repair_by_run.csv` vs `operation_status_codes.json`): 401+403 = **4,847**, but `trig_5` = **5,631**. These match the README's own figures.
   - The README attributes the excess to body keywords, but the shipped code has no keyword path to category 5.
   - Consequence: we cannot claim our port reproduces the code that generated FDRRestTest's published numbers.

## Naming and claims (Tier P)

- Name: "FDRRestTest-derived rules (partial port of `error_analyzer.py` from the replication package v1, DOI 10.5281/zenodo.21964240; per-rule table)".
- State that r2b is our operationalisation and that campaign-time feedback is approximated by earlier steps of the same test.
- State that the package's integration code does not run as shipped, and that its repair ledger is not reproducible from the shipped analyzer. **Nothing is said about FDRRestTest's own performance.**
- H1 stays confirmatory. H2 is unaffected.
