# Day 4 design: diagnosis methods, LLM component, operating point, H2 comparator (follow-up study)

**Status:** approved by the owner (design 14 Dec 2026, evening; D80 FINAL 15 Dec 2026, 09:57 IST). Immutable after approval; later proposals supersede it. `docs/DECISIONS.md` (D80, full wording) is authoritative where this note and the log differ.
**Scope:** development data only (Dolibarr). No system freeze, no held-out draw, no held-out sheets, no held-out method runs. `followup/protocol/PROTOCOL.md`, guide v2 and `freeze-v1` are not changed.

## 1. Decision

D80 (method definitions, sampling and invalid-sample rules, forced label f(S), hybrid routing, H2 tie order, operating-point procedure). The full wording is in `docs/DECISIONS.md`, block "D80 (full approved wording)".

## 2. Data flow

```
exec-day5.jsonl + calls.jsonl ──► build_diag_inputs.py (Python, development only)
                                    │  diagnosis_input(ctx, test) for every frame unit
                                    ▼
                         diag_inputs.jsonl   {"id": "S####" | "F####", "input": {item, authored}}
                                    │  (no unit key, no call ID; ids for the 60 from the private id_key.csv files)
          ┌─────────────────────────┼──────────────────────────────┐
          ▼                         ▼                              ▼
  fdr (Python, item adapter)   restdd.cli.Diagnose (Java)     majority constant (Python, from consensus)
  + parity vs raw adapter      SC engine, status heuristic,
    on all 745                 rules only, LLM samples,
                               LLM only, hybrid, hybrid w/o
                                    │
                                    ▼
                         predictions.jsonl + manifest.json
                                    │
                    op_point.py (reads no labels) ──► op_point.json (C0, candidate, C1, adopted rule)
                                    │
                    dev_eval.py (refuses without op_point.json; joins consensus_dev60.csv)
                                    ▼
                         dev_eval.json (metrics, H2 selection, coverage, cost, counts)
```

The Java side reads only the `input` object of each line (through `ScInput.parse`, which rejects any key outside the D79 whitelist), the specification used in the Day-5 run, the fixture names and values and the auth header name from the target config (never the key), and guide v2. It never reads a unit key, call ID, label or consensus file.

## 3. Components

### 3.1 Python
- `followup/analysis/build_diag_inputs.py`: refuses non-Dolibarr keys; writes one line per frame unit in a fixed order (sheet-ID order for the 60, then the others in sorted key order as `F0001…`); prints counts and the file SHA-256 only. The input-set hash of the 60 must equal E129 (`f40942ca…7eba`).
- `followup/fdr/fdr_rules.py`: add an item adapter (`fdr_diagnose_item`) that reads `item.steps` with base path `''` (URLs are already `http://api.local/...`). `followup/fdr/fdr_parity.py` compares it with the raw-record adapter over all 745 frame units (counts only); identical categories required (D80 (4)).
- `followup/analysis/op_point.py`: reads `predictions.jsonl` only; computes answered counts per branch, C0, d(C0) in exact arithmetic (counts out of 60), names the candidate (none, A1 or A2); after a candidate run, C1 and the adoption result. Writes `op_point.json`.
- `followup/analysis/dev_eval.py`: requires `op_point.json` (hash recorded in its output); joins predictions with `consensus_dev60.csv` by sheet ID; computes the majority constant (D80 (4) sort key) and FDR predictions from the inputs; metrics: five-group and fine forced-label macro-F1 and accuracy (consensus U excluded), per-class counts, confusion matrices, hybrid vs FDR in FDR space (descriptive), coverage (all 60 and non-U), selective precision, abstention on U items, cost per item; H2 selection with D80 (5) tie order; all D80 (7) counts. Majority-class results are labelled in-sample.

### 3.2 Java (`restdd.diagnose`, `restdd.cli`)
- `StatusHeuristic`: D80 (4) mapping from `item` only.
- `ForcedLabel`: f(S) with rules (a)–(c); validity per D80 (2).
- `Routing`: rules only, LLM only, hybrid without checks, hybrid (decisive branch never falls through), with the A1/A2 answer rules selectable by a flag that defaults to none.
- `PromptBuilder`: system prompt = fixed header + guide v2 §3, §4, §5 and §8 verbatim (sliced by heading; the guide file's SHA-256 must be `6d5b0637…f065`, otherwise refuse) + output instructions; user prompt = item JSON with the D80 (1) prompt-only caps and visible markers, authored assertions, spec slices of every executed operation (failing step first; per-operation and total caps), and, for verdict samples only, an SC block (each finding: rule, verdict, reason; each provenance entry: operand, literal, sources or UNGROUNDED). An empty SC block is omitted, so the prompt equals the plain one.
- `Sampler` interface with an `OllamaClient` implementation (cache, call log, truncation checks) and a fake for tests. Output schema `{"reason": string (max 600 characters), "label": one of A1 A2 A3 E1 R1 R2 R3a R3b R4 R5 S1 S2}`; reason before label.
- `restdd.cli.Diagnose`: `--inputs --spec --target --guide --out [--ids file] [--sc-only] [--adjust none|A1|A2]`. Writes `predictions.jsonl` (per item: SC summary, samples with label or invalid reason, every method's forced label and answer flag, flags, cost) and `manifest.json` (git commit, model and digest, options, seeds, prompt-template and guide hashes, input file hash, spec hash, counts). Infrastructure failures stop the run; a rerun reuses the cache.

## 4. Model and decoding

Qwen3 4B Instruct-2507 as frozen in D55; decoding D48/D52; `num_ctx` 16384; thinking off; `num_predict` 512; seeds 1, 2, 3 (4, 5 only under A2). Same Ollama server settings as the main experiment.

## 5. Run sequence (owner, WSL)

1. Build inputs; check the 60-item input-set hash against E129.
2. FDR parity over 745 (must be identical).
3. `Diagnose --sc-only` over all 745 (decisive-rule counts; no LLM).
4. `Diagnose` on the 60 (about 180–360 LLM calls; estimate 40–70 minutes on the RTX 3050, not measured; laptop in balanced mode, plugged in).
5. `op_point.py`; if a candidate is named, one rerun with `--adjust` (cached samples reused; A2 adds seeds 4 and 5), then `op_point.py` again; record the outcome in `DEVIATIONS.md`.
6. `dev_eval.py`; paste the aggregate output.

## 6. Tests

Synthetic only: status heuristic (every branch), f(S) (every row of the D80 table), routing (decisive agree, decisive with fewer than two agreeing → abstain with L and no fall-through, non-decisive 3/3, A1, A2), prompt caps and markers, empty SC block gives the identical prompt, guide slicing and hash refusal, schema validity and invalid reasons, CLI end-to-end with the fake sampler; Python: input builder (no key or call ID in output, refusal of non-Dolibarr data), FDR item adapter on synthetic records, op-point arithmetic (boundaries 18 and 54, strict improvement), majority sort key (ties on count, on group size, ASCII order), H2 tie order, dev_eval refusal without op_point.json.
