# Annotation guide v2: why did this generated API test fail?

**Status: v2 FROZEN (11 Dec 2026); approved as drafted on 9 Dec 2026 (D75), from the development disagreements (E115).** Changes from v1.1: step 1 (placeholder-like request values), step 2 (expected rejection, including setup errors), worked examples a4 and a5, and the path parameter of `GET /orders/{id}` in the synthetic API (needed by a5). No label, group or flag changed.

*v1.1 history:* **v1.1, FROZEN (7 Dec 2026).** v1 was frozen with the follow-up protocol (one wording fix at the freeze review, in step 3, to match the S2 definition and example g2). v1.1 changes only the wording of example b2, before any labelling (D70); no label changes. Guide v2 may follow only from disagreements on development (Dolibarr) items.

## 1. Your task

Each item is one automatically generated REST API test that **failed** when run against a working (reference) version of an API. Your job is to decide the **main reason it failed**, using only the evidence on the sheet and the API specification.

- **The marked assertion.** The sheet marks the assertion to explain (the "marked assertion"). If the step has several failed assertions, the marked one is chosen by type: status first, then response schema, header, body field, comparison. Other failed assertions in the same step can be listed as secondary causes; they are never scored.
- **Failures without a failed assertion.** Some items failed because a value could not be saved from a response for later steps (shown as a **setup error**). For these, explain why the value could not be extracted.

You are judging **what the available evidence supports**, not what is "probably" true about the API. If the evidence does not decide the question, say so (label **U**).

## 2. What you receive, and what you never see

**On the sheet:**
- every executed step: the request sent and the response received (status, headers, body as recorded);
- the runner's failure reason;
- a short description of the starting state of the system;
- the test title and step names;
- a link (JSON pointer) to the operation in the API's **original specification file**, shown as "<Project> API specification".

**Never shown, and do not try to find out:** which tool, method or prompt produced the test; any automated diagnosis; the sampling group of the item; which bug or version the test was run for; other annotators' labels. Do not look up the item in project files, run logs or the internet. Do not discuss items with anyone until your labels are submitted and frozen.

## 3. Labels

| Group | Label | Meaning |
|---|---|---|
| **Request** (the test asked for something wrong) | **R1** missing prerequisite | The request needed something that was never created or established (a resource, an ID, prior state). |
| | **R2** incompatible state | The prerequisite existed but was changed or removed by the time of the request (e.g. deleted earlier in the same test). |
| | **R3a** malformed input | A value is syntactically wrong for what is documented (wrong type, unparsable, wrong format). |
| | **R3b** constraint violation | Values are well formed but break a documented rule (a missing required field, an out-of-range number, a value not allowed). |
| | **R4** auth/permission | Credentials or permissions were missing or wrong for the request. |
| | **R5** wrong operation | The method/path combination does not exist or is not the operation the step needed. |
| **Assertion** (the request was fine; the expectation was not supported) | **A1** status expectation | The expected status code is not supported by the evidence. |
| | **A2** structure expectation | The expected presence, absence or type of a field is not supported. |
| | **A3** value expectation | The expected value is not supported. |
| **API** | **S1** API–specification mismatch | The response contradicts what the specification documents, or contradicts the API's own earlier behaviour in the test. **Never a claim that the software has a defect**: the API or its specification may be the side that is wrong. |
| **Server** | **S2** unexplained server error | A 5xx response for which the evidence shows nothing wrong with the request. |
| **Environment** | **E1** environment/harness | The test environment, fixtures, reset or the test runner caused the failure. |
| — | **U** insufficient evidence | The open question cannot be decided from the execution record and the specification. Give the reason (e.g. "missing step detail", "body truncated", "request contract undocumented"). |

A1–A3 mean the expectation is **not supported by the available evidence**. They do not say that every such assertion is wrong.

## 4. Evidence

| Type | What it is | Weight |
|---|---|---|
| **EX** execution | Requests, responses and runner messages on the sheet. | Primary. |
| **CT** contract | What the specification **explicitly** documents: parameters, request bodies, status codes, response fields, types, allowed values. Operation and field **descriptions** count, but as weaker contract evidence. | Strong (explicit schema) or weaker (description). |
| **CX** context | Test title and step names. | Never overrides EX or CT. Use it only to choose between labels that EX and CT leave equally consistent. If you use it, you must record an **ambiguous-with** alternative. |

**Specification rules:**
1. **Silence is not evidence.** If the specification does not document a status code, field or constraint, that is not evidence that the API departs from it. On its own, it is also not evidence that the request was valid.
2. **Take the specification as written.** If the API clearly disagrees with what the specification documents, the label is S1, even if you think the specification is the side that is wrong. Tick **"spec likely inaccurate"** in that case.
3. **No contract, no assumptions.** Where the specification documents nothing relevant, an API problem (S1) can only be shown by an inconsistency in the execution itself (step 3b below) or by an explicit description. "APIs usually do X" is never evidence.
4. **Impressions are not evidence.** That a value "looks valid" or "looks wrong" is not evidence. At most it can justify an ambiguous-with entry.

## 5. Decision sequence

Work through the steps in order. Stop at the first step that gives a label. Use **U** only for the step that is actually open; never jump to U because a later step would be hard.

**Step 1: Environment.** Is there positive evidence that the environment, fixtures, reset or the runner caused the failure (e.g. a connection error, a runner error message, a missing fixture the starting state promised)?
- Yes → **E1**.
- No → continue. Absence of environment evidence never gives U.
- A request value that looks like an unfilled placeholder (for example, text in braces where an ID belongs) points to the environment only if the sheet shows that the runner or the starting state was to supply that value (a runner message about it, or a starting state that names it). Otherwise it is a value the test sent: judge it at step 2.

**Step 2: Request or setup.** Is there positive evidence that the request or its setup was defective? Any one of:
- (a) the request contradicts the documented parameters or request body;
- (b) an error message **identifies** a request element or condition as invalid, missing or responsible. A message that merely **mentions** a field is not enough;
- (c) earlier steps or the starting state show that a prerequisite was never established, or was changed.

**Expected rejection.** Step 2 looks for a request defect that explains why the marked assertion failed. If the test expected the error response it received, shown by a status assertion in the same step that **passed** for that error status, the defect is what the test intended and did not cause the marked failure. Do not label that defect here; judge the marked assertion at steps 3 and 4 against the response received (the S2 outcome does not apply, because the error status was expected). This includes a setup error, where the marked point is the failed extraction of a value from that expected error response: judge the failed extraction the same way. If the runner reports that nothing was found at the given place, then at step 4 it is an expectation that a field is present (A2). Without such a passing status assertion, step 2 applies as written; the title or step names alone never show that a rejection was expected.

If any of these holds:
- Choose **R1–R5** and stop.
- If the API reacted badly to the defective request (e.g. a 5xx instead of a 4xx), add the flag **"5xx for client error"**. This is a flag, not S1.

If none holds:
- If the request is not recorded → **U** ("missing step detail").
- Otherwise continue.

**Step 3: API or server.** Given no evidence of a request defect, does any of the following hold?
- (a) the response contradicts the explicit contract on the property the marked assertion checks;
- (b) the response is inconsistent with the test's own request or with an earlier response, beyond evident normalisation (trimmed spaces, letter case, default values, server-assigned fields such as IDs and timestamps);
- (c) the response contradicts an explicit description that **guarantees** the property.

Outcomes:
- (a), (b) or (c) holds → **S1**.
- A 5xx for which step 2 found no request defect → **S2**. This holds whether the response has no message or a message that does not identify a request element as invalid (e.g. a stack trace; see example g2).
- The response detail you need is missing (truncated in the relevant part, body not recorded) → **U**.
- A request that is valid by the specification is rejected with a 4xx and no message → **S1**, with the flag **"possible undocumented constraint"** and **ambiguous-with R3b**.
- If the request contract is undocumented in that last case → **U**.

**Step 4: Assertion.** Otherwise the expectation itself is the problem → **A1**, **A2** or **A3**, by what the marked assertion checks.

## 6. U versus ambiguous-with

- **U**: the open decision cannot be made from EX and CT.
- **Ambiguous-with**: the decision can be made, but more than one label remains consistent.
  - Choose the primary label by evidence strength: explicit contract > error message > execution inconsistency > context. If the strength is equal, take the label from the earlier step of the sequence.
  - Always record the alternative.

## 7. Fields for each item

| Field | Content |
|---|---|
| Primary label | one of the labels in §3 |
| Confidence | 1 (low) – 3 (high) |
| Ambiguous-with | optional second label |
| U reason | if the label is U |
| Secondary causes | other failed assertions in the same step that have a different cause (descriptive) |
| Flags | "5xx for client error", "spec likely inaccurate", "possible undocumented constraint" |
| Rationale | one line: the evidence that settles the label |
| Minutes | time spent on the item |

At consensus (after both annotators' labels are frozen) you also record the **key evidence**: EX, CT with the JSON pointer(s) into the original specification, or CX.

## 8. Worked examples (synthetic API; not taken from any real item)

**Synthetic Orders API:**
- `Order` = {`id` integer, required; `status` string, one of open/paid/shipped, required; `note` string, optional, not nullable}.
- `GET /orders/{id}`: path parameter `id`, integer, required → 200 Order, 404.
- `POST /orders` → 201 Order, 400. Body {`item` string, required; `qty` integer, minimum 1}.
- `DELETE /orders/{id}` → 204 only.
- `GET /orders` has an optional `status` query parameter ("filter by status") → 200, array of Order.
- `POST /records`: free-form body (`schema: {}`); request contract undocumented.

| # | Evidence | Label | Why |
|---|---|---|---|
| a1 | `POST /orders {"qty":2}` → 400 "item is required"; marked: status equals 201 | **R3b** | Step 2(a)+(b): required field missing, and the message identifies it. Not A1: the expectation would be right for a valid request. |
| a2 | `POST /orders {"item":"pen","qty":2}` → 201 `{"id":7,"status":"open"}`; marked: `$.orderId exists` | **A2** | No request defect; the response conforms; `orderId` is not documented. Not R, not S1. |
| a3 | `GET /orders/999` (never created, not in the starting state) → 404; marked: status equals 200 | **R1** | Step 2(c). |
| a4 | `POST /orders {"qty":2}` → 400 `{"error":{"message":"item is required"}}`; assertion 1 status equals 400 passed; marked: `$.message exists` | **A2** | Expected rejection (step 2): the passing status assertion shows the 400 was expected. Steps 3–4: the error body is not documented and the message is at another path. Not R3b. |
| a5 | `GET /orders/{order}` sent with the braces as literal text → 400 "invalid value for id"; nothing on the sheet says the runner was to fill that value; marked: status equals 200 | **R3a** | Step 1 not met: no sign that the runner or starting state was to supply the value. Step 2(a)+(b): the path value `{order}` is not an integer, the documented type of the required path parameter `id`, and the message identifies `id`. Not E1. |
| b1 | order 7 created; `GET /orders/7` → `{"id":7}`; marked: `$.status exists` | **S1** | A documented required field is absent. No defect claim (the API may omit empty fields). |
| b2 | order 7 created; no step changes it; `GET /orders/7` → `{"id":7,"status":"open"}`; marked: `$.status equals "paid"` | **A3** | The response conforms and is consistent; nothing in the execution record gives a reason to expect "paid" for this order. |
| b3 | `GET /orders/7` → `"note": null`; marked: `$.note isType string` | **S1** + "spec likely inaccurate" | The specification says `note` is not nullable, as written. |
| c1 | `POST /orders {"item":"pen","qty":"abc"}` → 500 `ParseFloat: parsing "abc"` | **R3a** + "5xx for client error" | Step 2(a)+(b). |
| c2 | `GET /orders` fully recorded, no parameters → 500, empty body | **S2** | No request-defect evidence; not U (the request can be judged). |
| c3 | `POST /orders {"item":"pen","qty":0}` → 500 "index out of range" | **R3b** + "5xx for client error" | Step 2(a): `qty` below the documented minimum. |
| d1 | `GET /orders` → 200, body truncated before the element that failed (`$[*].status equals "open"`) | **U** (truncated), at step 3 | — |
| d2 | as c2, but the request is not recorded | **U** (missing step detail), at step 2 | — |
| d3 | create 7 → DELETE 7 → 204 → GET 7 → 404; marked: status equals 200; title "create, delete and fetch an order" | **R2**, ambiguous-with A1 | Step 2(c). The title cannot override; it only supports the alternative. |
| f1 | `POST /orders {"qty":2}` → 400, body truncated before any message; marked: status equals 201 | **R3b** | Step 2(a) by contract alone. The truncation matters only for step 3, which is never reached; not U. |
| e1 | `POST /records {"title":"a"}` → 200 `{"Id":3}`; marked: `$.title equals "a"`; description "Creates a record" | **A2** | No contract and no inconsistency; not U. |
| e2 | same; description "Returns the created record, including every field submitted in the request" | **S1** | Step 3(c): an explicit guarantee. |
| e2′ | same; description "Returns the created record" | **A2**, ambiguous-with S1 | The wording does not guarantee every submitted field. |
| e3 | free-form; body truncated | **U** (truncated) | — |
| e4 | `POST /records {"title":"Acme "}` → `{"Id":3,"title":"Acme"}`; marked: equals "Acme " | **A3**, ambiguous-with S1 | Evident normalisation (trailing space trimmed). |
| e5 | step 1 POST → `{"id":7,"status":"open"}`; step 2 GET → `{"id":7,"status":"paid"}`; marked: equals "open" | **S1** | Inconsistent with the API's own earlier response. |
| e6 | `GET /orders?status=paid` → includes an "open" order; marked: every `$[*].status` equals "paid" | **S1** | The documented filter was not applied; the request is valid. |
| g1 | `POST /records {"title":"a","due":"2026-13-01"}` → 400 `due: invalid date '2026-13-01'` | **R3a** | The message identifies the field and its invalidity. |
| g2 | `POST /records {"title":"a","due":"2026-12-01"}` → 500 `NullPointerException at RecordService.setDue(due)` | **S2** | None of step 2(a)–(c) holds: there is no documented request contract, and the message mentions `due` but does not identify it as invalid. **Not** because "the date looks valid". |

## 9. Working rules

- Label every item independently. Do not compare with the other annotator before both sets of labels are frozen.
- No guessing. Every label except U needs positive support you can name in the rationale.
- Record the minutes per item honestly, including time spent reading the specification.
- If the sheet itself seems broken (e.g. a step is missing from the record), label U with that reason and report it to the data controller. Do not reconstruct it from elsewhere.
