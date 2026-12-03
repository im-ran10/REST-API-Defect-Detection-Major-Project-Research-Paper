# Paper outline and evidence map

**Title (D66):** Evaluating Taxonomy-Guided Testing Strategies for LLM-Based REST API Defect Detection: A Controlled
Empirical Study

**Status:** first full draft in `paper/main.tex` (IEEEtran, conference). Every number carries a `% [source]` comment
pointing to `docs/paper/RESULTS_AUDIT.md` (§n), a RESEARCH_LOG entry (E<n>) or a decision (D<n>). References are
limited to works recorded as verified in RESEARCH_LOG §1/§6b; entries with incomplete bibliographic data are marked
`TODO-verify` in `refs.bib` and must be completed from the publisher page before submission.

**Labels in the text:** primary = pre-registered RQ1/RQ2 on the endpoint-attributed outcome; secondary =
AI-reviewed outcome and pre-registered descriptive comparisons (C vs A, McNemar, A3–A5); exploratory = added after
the results (version-differing tests, aggregated validity profile, d_z), always named as exploratory.

| Section | Content | Main evidence |
| --- | --- | --- |
| Abstract | Problem, design (3 arms, frozen, held-out), result (no significant difference; 0/0/2 of 20), main explanatory finding (tests fail on fixed versions; low adherence), contribution | RESULTS_AUDIT §1, §6–§8 |
| I. Introduction | LLM test generation for REST APIs; real-defect evaluation is rare and lenient (Defects4REST tool baseline 3/30); question: does taxonomy guidance help under equal budgets? Contributions (system, protocol, null result with diagnosis, benchmark lessons) | E1, E6, D66 |
| II. Related Work | REST testing tools and empirical studies; LLM-based REST testing; taxonomy-guided prompting (Tigulla & Vieira); oracles beyond 5xx; benchmarks (Defects4REST, RESTestBench, RESTberus); positioning without novelty overclaim | RESEARCH_LOG §6b, E38 |
| III. Approach and Architecture | Pipeline: spec + GET-only exploration → deterministic features → predicate-based selector → strategy slots → one LLM call per operation → JSON test DSL → static validation → differential replay → verdict engine; catalogues B (15 entries, published checks + metamorphic patterns) and C (10 entries from the Defects4REST taxonomy); leakage firewall | ARCHITECTURE, CATALOGUES, §2–§5 |
| IV. Experimental Design | RQs; arms; model and settings; G2 and adherence gates and their failure (D55, D60); held-out projects and X6/X7; D64 execution scope; D4.1 oracle; outcomes (D62); analysis (§10) and pre-stated minimum for significance; freeze | §1–§10, FM, E89 |
| V. Results | Scale; defect accounting; candidate funnel; RQ1/RQ2 table; reviewer verdicts; descriptive measures (adherence, R-T4, validity profile); case studies | RESULTS_AUDIT §2–§8, §10.2 |
| VI. Discussion | Why so few detections (oracle floor, adherence, model scale); what the null result means and does not; attribution vs semantic review; benchmark reproducibility; what would be needed (power) | RESULTS_AUDIT §9 |
| VII. Threats to Validity | Internal, construct, conclusion, external, reliability | RESULTS_AUDIT §10.4 |
| VIII. Conclusion and Future Work | Summary; future: stronger models, oracle repair, adherence enforcement, larger defect samples | — |
| AI-use disclosure | LLM under study; AI reviewers/coders; AI assistance in building the system and drafting | D62 (S5), owner decision 6 |
| References | IEEE style via IEEEtran.bst | refs.bib |

**Figures/tables in the draft:** Table I (arms), Table II (scale per arm and project), Table III (defect accounting),
Table IV (candidate funnel), Table V (RQ results), Table VI (descriptive quality and adherence), Fig. 1 (pipeline,
TikZ). Optional figures with data: RESULTS_AUDIT §10.3.

**Open items before submission:** venue and page limit (owner decision 2); authors and affiliations (decision 6);
complete `TODO-verify` references; refresh the prior-art search (papers after 23 Nov 2026) and record it before
keeping any "to our knowledge" sentence; supervisor/friend review.
