# Design: SC rules (protocol §4.5) and the authored-assertion loader — §4.6 part 2

Status: **APPROVED, revision 3** (owner 13 Dec 2026, 22:23 IST), with the SC-B6 wording correction of 14 Dec 2026, 15:36 IST
(option A: the contradictory "range/default → EVIDENCE" phrase removed; the trigger column and frozen §4.5 decide). Owner approval needed before any
code. Development data only.
Frozen texts not touched: `PROTOCOL.md`, guide v2, the main experiment (`freeze-v1`).

## 1. Problem

The SC rules need, for the marked (anchor) assertion, its JSON path, header name and expected value. The executed
record keeps only `index, type, op, passed, detail` (the sheet whitelist), and `detail` is a display string (for an
absent field it does not show the expected value). The structured values exist only in the LLM's raw output, the
`response` field of `calls.jsonl`. The same record also holds `callId` (contains the arm), `arm`, `seed`,
`strategies`, `selectionReasons`, `userPrompt`, cache and token data, and `validation`. None of that may reach a
diagnosis input.

The runner executes `tests[i]` of that same `response` text (`SuiteRunner`: `suite.get(tr.index())`), steps in order
(`step` = j + 1) and assertions in authored order (`index` = position). So `(callId, test index, step, assertion
index)` joins the executed assertion to its authored form exactly.

## 2. Components

| Part | Language | Where | Reads | Emits |
|---|---|---|---|---|
| Authored-assertion loader | Python | `followup/analysis/authored_assertions.py` (new) | `calls.jsonl`: `callId` (join key only, never emitted), `project` (guard only, never emitted), `response` (parsed; reduced at once to the whitelist) | per item: whitelisted authored assertions of the executed steps |
| Diagnosis input | Python | same module, `diagnosis_input(ctx, test, mask_terms, index)` | — | `{"item": evidence.method_item(...), "authored": ...}`; nothing else |
| SC engine + PV | Java | `system/src/main/java/restdd/diagnose/` (new package) | diagnosis input JSON, normalised spec, fixture-name/value config | findings, P1–P4, PV tags |
| Contract helpers | Java | `restdd/dsl/ContractChecks.java`, `restdd/exec/AssertionSemantics.java` (new files) | — | public wrappers for the package-private `StaticValidator.checkValue` / `scalarProblem` and `AssertionEvaluator.apply` (no behaviour change) |

Java because §4.2's [V] semantics are `StaticValidator.checkValue` and `SpecNormaliser`; re-implementing them in
Python would create a second, divergent validator. No existing class is modified. No CLI in this step (Day 4 wires it).

## 3. Loader (whitelist only)

- `AUTHORED_ASSERTION_FIELDS = ('type', 'op', 'path', 'name', 'value', 'left', 'right')`; per assertion also its
  `index`; per step its `step` number. Fingerprint `authored_fingerprint()`, separate from
  `evidence.whitelist_fingerprint()` (that one is recorded in the separation audit and stays unchanged).
- Not read or copied: test `title` (the item's title comes only from `method_item`, masked), step names, test or step
  descriptions, any other key in the suite JSON, the authored request (the executed request is already in the item),
  extraction declarations, and every top-level key of the record except `callId`, `project`, `response`.
- Each line is reduced to the whitelist immediately on parse; the record object is not kept.
- **Development only:** any record whose `project` is not Dolibarr raises (as `build_sheets.py` without `--heldout`).
  Enabling held-out is a later, separately approved change.
- **Join checks (fail loudly):** call ID and test index present; for every executed step the number of authored and
  executed assertions is equal and each `(type, op)` pair matches. Only executed steps are emitted.
- **Redaction and leak stop:** text fields go through `evidence._redact` with the same identifiers as the item (call ID,
  label, run uid); the serialised `authored` block goes through `evidence.leak_counts` + `heldout_stop` (call-ID format,
  arm segment, run-uid format, catalogue entry name) and raises on a stop pattern, as the sheet build does.
- Output (example): `{"steps": [{"step": 2, "assertions": [{"index": 0, "type": "body", "op": "isType", "path": "$.id", "value": "integer"}]}]}`.

## 4. SC engine

Input: the diagnosis input (top-level keys exactly `item`, `authored`; unknown keys rejected, a second whitelist on
the Java side), the normalised spec, and the fixture config of the target (names and values, from the target config
file, not from run records). Evaluated on the **anchor only** (`item.marked`); other failed assertions are not
evaluated (secondary causes are descriptive only).

**Operation:** matched from the executed request of the failing step: strip `http://api.local`, drop query, fragment
and trailing slash, split segments; same method, same segment count, literals equal, `{p}` matches one non-empty
segment; most literal segments wins, then literal-over-parameter left to right (the §7 matching rule).
**No unique operation** (no candidate, or a true tie = candidates identical up to parameter names): the result records
`operation = null` and `route = UNMATCHED` or `AMBIGUOUS` as metadata, not as a finding. Then:
- SC-S3 is still evaluated: it needs only the actual status;
- every operation-dependent rule is SILENT: SC-S1, SC-S2, SC-B1 to SC-B6; P1, P2 and P3 are reported as not
  evaluable (null); P4 is still computed;
- PV is still computed, without the spec source (fixture, extraction, own request and earlier response sources need no
  operation);
- an unmatched route is never reported as evidence that the specification does not document the status.

**Status documentation** on the normalised slice, looked up in the runner's order (`conformsToSpec`, [V]): explicit
key, then `2XX`/`2xx`, then `default`. "Explicitly documented" = exact key.

**Preconditions** (computed and reported for every item; they gate **decisiveness**, not whether a verdict fires):
- P1 actual status explicitly documented (exact key).
- P2 the explicitly documented status's JSON schema in the normalised slice is level-1 (the §7 L1 definition: after
  `$ref` inlining and `allOf` merge, an object with ≥ 1 typed property, or an array whose items are such an object),
  and the anchor path is composition-free and free of recursion and map values.
- P3 no request-defect evidence of type (a) (guide step 2(a)) on the executed request of the failing step: required
  parameter missing; documented parameter value fails its schema (`scalarProblem`); required body missing; body fails
  the body schema (`checkValue`). Undeclared parameters do not count (§2.3: silence is not evidence). Evidence-only
  issues (under composition, null, 5.0) do count: they are still evidence.
- P4 complete JSON body: not `bodyRecordedTruncated`, `bodyReadTruncated` or `bodyTimedOut`, and the body is JSON.
  Without it a field's absence or value cannot be observed, so the body rules cannot establish their condition and
  do not fire.

**Path walk** (anchor body path over the schema of the response definition the status selects; `JsonPathLite`
segments): field → `properties`; index or `*` → `items`. `allOf` merged; `oneOf`/`anyOf`: documented if any branch
documents the field, required only if every branch requires it, types = union (any composition makes the path not
composition-free, so never decisive). A field is **documented** if every segment is documented; it is **required**
only if every field segment on the path is required in its parent (array elements are never required). An object
without `properties`, and a status with no JSON schema or no definition, document no field. SILENT (no body rule fires)
only for §4.3's SILENT cases on the path: map values (`additionalProperties`), `$recursive`/`$truncated`/`$unresolved`,
depth > 12.

**References** in expected values (`${name}`, `${fixture.x}`) are resolved as the runner does: from earlier steps'
`extracted` maps in the item and from the fixture config. Unresolvable → the rule cannot be evaluated (SILENT).

**Rules.** Trigger and verdict as in §4.5; decisive only when P1–P4 (where §4.4 requires them), the rule's own
condition and the §4.4 entailment all hold.

| Rule | Fires when | Verdict | Decisive / label |
|---|---|---|---|
| SC-S3 | actual status ≥ 500 | NOT_CONSULTED; no other SC rule runs | never |
| SC-S2 | operation matched; not 5xx; status not documented explicitly, by range or by default. No unique operation → SILENT | EVIDENCE | never |
| SC-S1 | anchor `status` with `equals`/`in`; no code of E documented (explicit, range or default); actual explicitly documented 2xx; P3 | CONTRA | yes → A1 |
| SC-B1 | anchor `body`; field undocumented and absent | UNSUPPORTED | never |
| SC-B2 | field documented, required, absent | DEVIATES | **`exists` only** (DEV-3, proposed), composition-free path, P1–P4 → S1. `isNotEmpty` and all other ops: never |
| SC-B3 | field documented, optional, absent | UNSUPPORTED | never |
| SC-B4 CONTRA | `isType` T; T is not a documented type name (type arrays: not a member); response value matches the documented type | CONTRA | P1–P4 and entailment: no documented type (null too if nullable) can satisfy T (e.g. T = integer, documented number → fires, not decisive) → A2 |
| SC-B4 DEVIATES | `isType` T; T is a documented type name; a response value violates the documented type | DEVIATES | P1–P4 and entailment: every value the schema allows satisfies T (a second type or nullable → not decisive) → S1; actual null or integer-documented float → EVIDENCE only |
| SC-B5 CONTRA | op compares the field with expected value(s) (`equals`, `in`, `contains`, `matches`, `gt`… — not `isType`, length ops, presence ops); field has `enum`; every expected value's text matches no enum text; actual inside enum | CONTRA | P1–P4; §4.3 text condition; entailment: no enum value would pass the assertion (runner semantics, `AssertionEvaluator.apply`) → A3 |
| SC-B5 DEVIATES | field has `enum`; actual outside enum | DEVIATES | never |
| SC-B6 status | anchor `responseSchema` fails only because the status is undocumented | EVIDENCE (as SC-S2) | never |
| SC-B6 DEVIATES | `responseSchema` fails on an explicitly documented 2xx with a JSON schema; issues from `StaticValidator.schemaIssues`, classified per issue path | DEVIATES | level-1, P3, P4 and ≥ 1 type mismatch or missing required field on a composition-free path, not null, not integer-float → S1. Only enum, composition, null or integer-float issues → not decisive (evidence only). A status documented only by range or `default` gives no SC-B6 finding (owner, 14 Dec 2026: option A; D78 #10) |

Header and compare anchors: no SC rule (response headers are SILENT, §4.3); PV only. SETUP_ERROR: S2/S3 and P1–P4
only. Descriptions are never read (§4.5). No unique operation (unmatched or tie): only SC-S3 can fire (D78 #12).

**PV:** every expected literal of the anchor: status codes, body and header expected values, and the right (expected)
operand of `compare`; not `isType` type names (they name a type, not a value). Sources, all that hold listed, text
equality as for enums: `${fixture.x}` or equal to a fixture value → fixture config; `${name}` from an earlier step →
earlier extraction; equal to a leaf of the failing step's request (path segment, query value, header value, body leaf)
→ own request; equal to a leaf of an earlier step's response or extraction → earlier response/extraction; equal to an
`enum`/`example`/`default` of the asserted property in the slice → spec. None → UNGROUNDED. Always evidence only.

**Output:** `ScResult(operation key or null, P1..P4, List<Finding(rule, verdict, decisive, label, reason)>, List<Pv(operand, literal, sources)>)`.
Routing to answer/abstain is Day 4.

## 5. Tests

- **Java** `restdd.diagnose`: one positive and one negative synthetic fixture for each of the 13 rows above (26
  tests), plus: B2 `isNotEmpty` on a required absent field (DEVIATES, not decisive); B2 with the parent absent and
  optional (B3, not B2); B4 integer-vs-number (fires, not decisive), null and integer-float exceptions; B5 `contains`
  (decisive only when no enum value passes); allOf and oneOf on the path (verdict, not decisive); map value and
  recursion (SILENT); range-only status (no decisive verdict); P3 blocking S1; P4 truncated body; route matcher (literal
  beats template, base and trailing slash). **No unique operation** (one positive and one negative fixture each):
  unmatched route with a 404 → SC-S2 SILENT and no finding at all (negative: the same 404 on a matched operation
  without that code → SC-S2 EVIDENCE); unmatched route with a 500 → SC-S3 NOT_CONSULTED (negative: unmatched with a
  4xx → no SC-S3); route tie → `route = AMBIGUOUS`, only SC-S3 can fire, P1–P3 null; PV on an unmatched route keeps
  the own-request source and has no spec source. Java input whitelist rejects an unknown key. Synthetic specs and items only.
- **Python** `test_authored_assertions.py`: canary record (`arm`, `strategies`, `userPrompt`, `selectionReasons`, extra
  suite keys, step names and a title all carry canary strings) → no canary and no call ID in the output; exact output
  keys; non-Dolibarr record refused; type/op mismatch and count mismatch raise; missing call ID or test index raises;
  redaction of identifiers; stop pattern raises; fingerprint pinned; `diagnosis_input` keys exactly `item`, `authored`
  and `item == method_item(...)`.

## 6. Owner decisions (13 Dec 2026, 22:00 IST) and classification

Approved: loader and engine architecture, whitelist, join checks, redaction, leak stop, reuse of
`StaticValidator`/`SpecNormaliser`, anchor-only evaluation, test coverage; **all seven methods receive the identical
`item` + `authored` input** (disclosed in the methodology; annotator sheets unchanged); a **separation-audit row** for
the loader with its fingerprint and canary-test evidence.

Correction: SC-B2 is decisive for `exists` only; `isNotEmpty` is not decisive. The frozen §4.5 text reads "only for
exists/isNotEmpty on a composition-free path", so this narrows the frozen rule and is recorded as **DEV-3**, not D78.

**Revisions from design 1** (where design 1 changed a trigger rather than clarifying it): B4 now fires on the
literal type-name comparison, with the type compatibility used only for decisiveness (entailment); B1 now fires for
objects without properties and for statuses without a schema; B5 now fires for every op that compares the field with
expected values instead of `equals`/`in` only; non-decisive body rules no longer require P1; `oneOf`/`anyOf` on the
path are walked instead of SILENT; PV now covers status codes and the expected operand of `compare`.

### D78 — clarifications (proposed; no change to trigger, decisiveness, label or evidence requirement)

| # | Clarification | Basis |
|---|---|---|
| 1 | Rules run on the anchor; "all verdicts as evidence" = every rule verdict and PV tag on the anchor | §3 anchor (diagnosis only); approved |
| 2 | Operation matched from the executed request by the §7 matching rule, base `http://api.local` stripped | §2.2 "same execution evidence"; §7 |
| 3 | Status lookup order explicit → range → default; P1 = exact key | runner `conformsToSpec` [V]; §4.4 P1 |
| 4 | P2 level-1 = §7's L1 definition applied to the normalised slice, actual (explicit) status | §4.4 P2; §7 last sentence |
| 5 | P3 = guide step 2(a) on the executed request with validator semantics; undeclared parameters not counted; evidence-only issues counted | §4.4 P3; §2.3 silence; §4.3 |
| 6 | Preconditions gate decisiveness only; P4 failing means absence or values cannot be observed, so body rules do not fire | §4.4 heading "for a decisive verdict" |
| 7 | Composition on the path: allOf merged, oneOf/anyOf walked by branch; verdicts fire, never decisive. SILENT only for §4.3 SILENT cases | §4.2, §4.3, P2 |
| 8 | References in expected values resolved as the runner does; unresolvable → rule not evaluated | runner `Refs` [V] |
| 9 | B4 "=" / "≠" are type-name comparisons; decisiveness by entailment (type compatibility, nullable) | §4.5 B4; §4.4 entailment |
| 10 | B6: fires only for an explicitly documented 2xx (a range- or `default`-only status gives no SC-B6 finding); decisive only on the listed issue kinds; enum issues as B5 DEVIATES (evidence only) | §4.5 B5, B6; owner 14 Dec (option A) |
| 11 | PV covers every expected literal (incl. status codes, `compare` right operand); `isType` type names are not literals | §4.5 PV |
| 12 | No unique operation (no candidate, or a tie identical up to parameter names): SC-S3 still evaluated from the actual status; SC-S2 and every other operation-dependent rule SILENT; P1–P3 not evaluable; PV without the spec source; the unmatched route is metadata, never evidence about the status | see "Check against the frozen text" below |
| 13 | Reporting only: when SC-S3 fires, P1–P3 are reported as null ("specification not consulted"), as for no unique operation; no rule, trigger or decisiveness changes | §4.5 SC-S3; owner 14 Dec |

**Check against the frozen text (D78 #12).** (a) §4.5 SC-S3 "any 5xx → spec not consulted" needs no specification,
so it is evaluable without an operation. (b) SC-S2 "actual status undocumented" and SC-B6 "status undocumented" are
statements about an operation's documented responses: §4.4 P1 ("actual status explicitly documented") and §7 ("status
selects exactly one definition") both place status documentation inside a matched operation, and the runner [V] keeps
the two conditions apart ("operation not in the spec" vs "status N is not documented for <op>",
`AssertionEvaluator.conformsToSpec`). With no operation the condition is not undocumented but undefined, so SC-S2
cannot be established. (c) §7's tie rule ("least detailed tied level + ambiguous-route flag") yields a reporting level,
not an operation, and §7 marks the contract level as distinct from the hybrid's gate; the frozen text names no
operation for a tie, and choosing one of the tied candidates would add a choice the text does not make. (d) §2.3:
silence is never evidence of deviation; reading an unmatched route as "status undocumented" would create evidence from
the absence of a match. (e) Effect: SC-S2 is never decisive, so no decisive verdict, label or decisiveness condition
changes; the only effect is that no SC-S2 evidence line appears in a case the frozen text does not define. Hence a
clarification, not a DEV. Disclosed: counts of UNMATCHED and AMBIGUOUS routes per project are reported with the SC
results.

### Trigger-defining clarifications (approved by the owner 13 Dec 2026, 22:15 IST; part of D78)

Each decides whether a rule fires in a case §4.5 does not spell out. The former B4 (route tie) is replaced by D78 #12.

| # | Case | Proposed reading | Alternative |
|---|---|---|---|
| B1 | Nested path with an absent parent (`$.data.id`, `data` missing) | "required" = required at every level; array elements never required. So B2 fires only if `data` is required too, otherwise B3 | judge `id` alone → B2 on an optional parent (a compliant response without `data` fails the anchor too) |
| B2 | SC-S2 "undocumented" | not documented explicitly, by range or by default (the meaning SC-S1 gives "documented" in the same table) | "not explicitly documented" → S2 also for range/default statuses |
| B3 | SC-B5 CONTRA ops | every op comparing the field with expected values; decisive only with the §4.3 text condition and entailment | `equals`/`in` only — narrows the trigger, would be a DEV |

### DEV-3 — proposed deviation (written into `DEVIATIONS.md` only after your approval of its text)

| Field | Proposed record |
|---|---|
| Protocol text affected | §4.5, SC-B2: "documented required field absent → DEVIATES; decisive only for exists/isNotEmpty on a composition-free path" |
| Change | Decisive only for `exists` (with P1–P4 and a composition-free path). `isNotEmpty` on a documented required absent field gives DEVIATES, not decisive (passed to the LLM as evidence) |
| Reason | §4.4 entailment: a compliant response can carry the required field as `""`, `[]`, `{}` (or null if nullable) and still fail `isNotEmpty`, so a compliant response does not necessarily pass the anchor. The owner chose the conservative reading over a type-conditional one |
| Decided | 13 Dec 2026, 22:00 IST, by the owner |
| Decided on | The frozen protocol text and synthetic reasoning only; no development output of the SC engine exists, no held-out data read |
| Timing | Before any SC implementation, the system freeze, the held-out draw and any held-out sheet |
| Effect | Fewer decisive verdicts (more items go to the LLM); no change to RQs, H1/H2, estimands, sample sizes, taxonomy, guide v2 or the whitelist |

## 7. Documentation on implementation

CHANGELOG, PROJECT_STATUS, ARCHITECTURE (new package and loader), DECISIONS (D78; D79 = parity decision: identical
`item` + `authored` input for all seven methods, owner 13 Dec), DEVIATIONS (DEV-3), RESEARCH_LOG (E128, test counts),
SEPARATION_AUDIT (new loader row: fingerprint, canary test). PROTOCOL.md and guide v2 unchanged.
