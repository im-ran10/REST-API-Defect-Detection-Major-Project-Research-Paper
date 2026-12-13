# D73: held-out test titles — options and recommendation

**13 Dec 2026, Claude (Opus 5.5). Status: PROPOSED; the owner decides (due Day 4).** Evidence: development data only (E123). No held-out record, title or count was read for this paper.

## 1. The question

Protocol §6.4 (frozen) says two things about titles: "Title and step names kept (residual arm-hint risk disclosed)" and "Automated leak scan (… strategy names …); hits resolved before issue". Development sheets kept the original titles (D73, owner, 7 Dec). For the 240 held-out sheets (annotators 1 and 2; Z labels 60 of them) the owner must decide how the strategy-name hits are resolved. Step names are not shown on the sheets at all (the extractor's whitelist has no step-name field), so the decision is about titles only.

## 2. What the development data show (E123)

Dolibarr development frame, 745 first episodes, `title_arm_check.py` (aggregates only):

| Arm | Units | Title contains a catalogue name | Title is only a catalogue name |
|---|---|---|---|
| A (no catalogue) | 231 | 0 | 0 |
| B | 253 | 230 (91%) | 149 (59%) |
| C | 261 | 166 (64%) | 24 (9%) |

- No arm-A title contains a catalogue name, and no title names an entry of the other arm's catalogue. An unmasked name therefore identifies the arm **exactly** (B vs C) for 396 of the 514 B/C units (77%).
- After masking, the placeholder still shows "B or C" for those same 396 units. A title that is *only* the placeholder is arm B in 149 of 173 cases (86%).
- After masking, no title hits any other leak pattern.
- In the 60 development consensus items, the title (CX) was **never** key evidence (key-evidence types: CT+EX 29, EX 28, EX+CT 3); one rationale (S7327) mentions the title, as "context only". Dev sheets with a catalogue name in the title: 35 of 60.
- Held-out rates are **not known** and must not be measured before the decision. They are reported as aggregate counts when the sheets are built (Day 5).

## 3. What leaks, and why it matters

1. **Strategy identity (the main risk).** Catalogue names state the intended behaviour, for example "Invalid input is rejected", "Deleted resource is gone", "Access control is enforced". That is a ready-made reading of the expected outcome. It can prime annotators towards A1 or R3 judgements. The guide already limits titles to tie-breaking (CX) and says the title alone never shows that a rejection was expected (v2, step 2), but a canonical label is a stronger prompt than a free title.
2. **Arm identity.** §2.2 says annotators never see the arm. Arm is not an analysis variable in the follow-up study (RQ1–RQ3 are by project, contract level and method), so arm knowledge cannot bias any estimate directly; it is a precaution, and its residual is already a disclosed limitation ("residual arm hints in titles").
3. **Method-input asymmetry.** If annotators see masked titles while the LLM-based methods see original ones (or the reverse), the methods get evidence the reference labels were not based on. Neither H1 nor H2 tolerates that silently.
4. **Unplanned inspection.** Resolving leak-scan hits by reading held-out sheets would be a new individual held-out inspection (§8). The resolution rule must be mechanical and fixed now.

## 4. Options

| | A. Keep titles | B. Mask catalogue names (owner's preference) | **B+. Mask, with parity and a mechanical hit rule (recommended)** | C. Withhold titles for every item |
|---|---|---|---|---|
| What annotators see | original title | catalogue names → `[term removed]`, rest kept | as B | "Test title: (not shown)" |
| Strategy identity | exposed | removed (paraphrases not detected) | removed (paraphrases not detected) | removed |
| Arm identity | exact for ≈77% of B/C (dev) | "B or C" for the same units; bare placeholder leans B | as B | removed (from titles) |
| Context evidence (CX) | full | kept except the name; 173/514 dev B/C titles become bare | as B | none, for all arms |
| Methods' input | not fixed | not fixed | same masked title for every method that reads a title, on development **and** held-out | no title for any method |
| Other leak hits | resolved by hand? | resolved by hand? | fixed rule (below); counts only | fixed rule |
| Deviation from frozen §6.4 | none in wording; but "hits resolved" left unmet | partial (title transformed) | partial, fully specified | larger ("title kept" reversed) |
| Closeness to the development conditions (gate passed with titles) | identical | close | close | further |

**B+ adds four rules to B:**
1. **Parity.** Every method that reads a title (LLM only, hybrid, hybrid without checks) receives exactly the title shown to annotators, produced by the same `mask_title` call, on development and held-out items alike. This is frozen with the system (Day 5). Majority class, status code and the FDR rules do not read titles (to be confirmed in the §5 verification).
2. **Other title hits.** Any other leak-pattern match inside a title (e.g. `#12`, "seed", "strategy") is replaced by the same placeholder, mechanically, and logged in `private/title_mask_log.tsv`.
3. **Hits outside titles.** HTTP exchanges stay verbatim (§6.4); our own identifiers are already redacted by construction. Remaining matches there are server data (e.g. 64-hex container IDs in Podman, which the SHA-like pattern will match). They are **kept and reported as counts per pattern only**. The build stops only on patterns that can come from our harness and nowhere else: call-ID format, call-ID arm segment, run-uid format, catalogue entry name. A stop is reported to the owner as counts; nobody reads the sheet to resolve it.
4. **One neutral sentence** in the held-out sheet README, identical for all three annotators: "Where a title shows [term removed], words were removed automatically; do not draw any conclusion from this." The frozen guide v2 is not changed.

## 5. Effect on the protocol and paper

- **Deviation log (§10 and DECISIONS), dated before any held-out sheet:** §6.4 "Title … kept" becomes "Title kept except catalogue strategy names and leak-pattern matches, replaced by a visible placeholder; the same title is given to every method that reads one". It is decided on development evidence only.
- **Separation audit item 5:** the leak-scan report is aggregate counts per pattern and location; the masking count per project is added.
- **§2.2 blinding:** unchanged in wording. The residual arm hint is quantified in the limitation (dev numbers above; held-out counts at build).
- **H1, H2, MUE, estimands:** no change. With parity, all methods and the reference labels rest on the same title evidence. The FDR projection is unaffected.
- **Reliability:** the development gate was passed with unmasked titles. Because CX was never key evidence on development, the effect on held-out agreement is expected to be small (not measured). It is stated, not tested.
- **Paper wording:** "Titles were shown to annotators and methods with test-strategy names removed by an automatic rule fixed before held-out sheets were built; the remaining title text could still indicate that a test came from a strategy-guided generator (development: 77% of such tests)."

## 6. Recommendation

**B+.** It does what the frozen protocol already requires ("hits resolved before issue") with the smallest change to "titles kept". It removes the strongest priming signal, the strategy name. It keeps the free-text context that annotators used under the guide on development. It fixes the method-parity and hit-resolution questions in advance, so nothing about held-out items is inspected or decided later.

C is the alternative if the owner (and, if he wishes, the friend) values full arm blinding above title context. It costs CX for every item, including arm A, and departs further from both the frozen wording and the development conditions. Arm is not an analysis variable here, so I do not think that cost is worth paying.

A is not recommended. It leaves strategy names visible and leaves the frozen "hits resolved before issue" unmet.

**If B+ is chosen, the implementation is small** (Sonnet 5.5, medium): rules 2–3 in `build_sheets.py` (an aggregate-only report mode for held-out builds) with unit tests; the README sentence; and the parity requirement written into the Day-4 method-input code. All of this happens before the system freeze.
