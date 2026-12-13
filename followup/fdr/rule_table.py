"""Independent implementation of the per-rule table in followup/protocol/FDR_FIDELITY.md (r0-r9, first match), written
from the table, not from the analyzer's control flow. Used only by the section-5 verification: on every input, this
function and the UNCHANGED vendored analyzer must give the same category. A disagreement means the per-rule table
(which the paper cites) or our input adapters are wrong. The keyword lists are data and are taken from the vendored
module (the table names them but does not list _STALE, _MALFORMED and _CONSTRAINT in full)."""
import re
import fdr_rules  # noqa: F401  (puts vendor/ on sys.path)
from error_analyzer import _MISSING_DEP, _STALE, _CONSTRAINT, _MALFORMED


def table_text(response):
    """'Ours (input adapters)' row: a str body as is; a dict body = its top-level scalar values joined by spaces;
    anything else (a JSON array, number, null) falls back to raw_body."""
    body = response.get('body')
    if isinstance(body, str):
        return body
    if isinstance(body, dict):
        return ' '.join(str(v) for v in body.values() if isinstance(v, (str, int, float)))
    return str(response.get('raw_body') or '')


def table_category(response, request, graph=None):
    s = int(response.get('status_code', 0) or 0)
    text = table_text(response).lower()
    has_params = bool(request.get('path_params'))
    kw = lambda words: any(w in text for w in words)
    r2b = False
    if graph is not None:
        for name in request.get('path_params') or {}:
            prods = graph.producers_of(name)
            if prods and not any(graph.was_exercised(p) for p in prods):
                r2b = True
    if s >= 500: return 7                                                     # r0
    if s in (401, 403): return 5                                              # r1
    if kw(_MISSING_DEP): return 1                                             # r2a
    if r2b: return 1                                                          # r2b
    if s in (409, 410) or kw(_STALE): return 4                                # r3
    if kw(_MALFORMED): return 2                                               # r4
    if s == 422 or kw(_CONSTRAINT) or re.search(r'\b(minLength|maxLength|pattern|enum|maximum|minimum)\b', text, re.I):
        return 3                                                              # r5
    if s in (404, 405) and not has_params: return 6                           # r6
    if s == 400: return 2 if text.strip() else 7                              # r7
    if s == 404: return 1                                                     # r8 (path params present)
    return 7                                                                  # r9
