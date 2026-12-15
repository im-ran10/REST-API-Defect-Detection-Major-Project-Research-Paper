"""FDR-rules baseline (protocol section 5, tier P): input adapters and the r2b graph adapter around the UNCHANGED
vendored FDRRestTest analyzer (vendor/error_analyzer.py, MIT, DOI 10.5281/zenodo.21964240).

Ours (disclosed, FDR_FIDELITY.md):
  * request adapter  - path parameters of the executed operation, found by matching the executed request (method + URL
                       path) to the specification's path templates (route_match);
  * response adapter - {status_code, body, raw_body}: body = parsed JSON if the recorded body parses, else the raw text;
                       raw_body = the raw text (the analyzer's _text uses it for JSON arrays and other non-dict bodies);
  * r2b graph adapter (the only O component): producers_of(name) = operations whose 2xx JSON response schema has a leaf
    field path with _name_similarity(name, path) > 0.7 (their function, ported verbatim; field paths built like their
    _traverse_response: dict keys joined by '.', list items as '[0]', scalar leaves only), EXCLUDING operations whose own
    path template has a parameter of that name (an operation cannot produce a value it needs; fixed 13 Dec 2026 before
    any development output was looked at); was_exercised(op) = op was executed in an earlier step of the same test
    (campaign-time feedback approximated, disclosed). The type-only match (confidence 0.6) is excluded (FDR_FIDELITY).
Researcher-side; reads only what every method receives (execution record + specification); never sees labels.
"""
import json, os, re, sys
from urllib.parse import urlparse, unquote

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vendor'))
from error_analyzer import ErrorAnalyzer, CATEGORIES   # noqa: E402  (vendored, unchanged)

FDR_TO_LABEL = {1: 'R1', 2: 'R3a', 3: 'R3b', 4: 'R2', 5: 'R4', 6: 'R5', 7: 'FDR7'}   # protocol 5 mapping; 7 = S2 + projection
HTTP_METHODS = ('get', 'put', 'post', 'delete', 'patch', 'head', 'options')
MAX_DEPTH = 12


# ---- their name similarity, ported verbatim (dependency_discovery.py, DependencyDiscoverer._name_similarity) ----
def _name_similarity(name1, name2):
    words1 = set(re.findall(r"[a-zA-Z]+", name1.lower()))
    words2 = set(re.findall(r"[a-zA-Z]+", name2.lower()))
    if not words1 or not words2:
        return 0.0
    inter = words1 & words2
    union = words1 | words2
    return len(inter) / len(union) if union else 0.0


# ---- specification -------------------------------------------------------------------------------------
def spec_operations(spec):
    """[(METHOD, template)] in file order."""
    return [(m.upper(), p) for p, item in spec.get('paths', {}).items() for m in item if m in HTTP_METHODS]


def spec_base_path(spec):
    if 'basePath' in spec:
        return spec['basePath'].rstrip('/')
    servers = spec.get('servers') or []
    return urlparse(servers[0]['url']).path.rstrip('/') if servers else ''


def _segments(path):
    path = path.split('?')[0].split('#')[0].rstrip('/')
    return [s for s in path.split('/')][1:] if path else []


def route_match(method, url, ops, base_path=''):
    """Executed request -> (operation or None, path_params dict, ambiguous flag). Same method, same segment count,
    literals equal, '{p}' matches one non-empty segment; most literal segments wins, then literal-over-parameter left to
    right (protocol 7, contract-level rule). Identical up to parameter names = ambiguous: first in that order, flagged."""
    path = urlparse(url).path
    if base_path and path.startswith(base_path):
        path = path[len(base_path):]
    segs = _segments(path or '/')
    best = []
    for m, tpl in ops:
        if m != method.upper():
            continue
        t = _segments(tpl)
        if len(t) != len(segs):
            continue
        params, ok, shape = {}, True, []
        for ts, s in zip(t, segs):
            if ts.startswith('{') and ts.endswith('}'):
                if not s:
                    ok = False; break
                params[ts[1:-1]] = unquote(s); shape.append(0)
            elif ts == s:
                shape.append(1)
            else:
                ok = False; break
        if ok:
            best.append((sum(shape), tuple(shape), (m, tpl), params))
    if not best:
        return None, {}, False
    best.sort(key=lambda b: (-b[0], tuple(-x for x in b[1])))
    top = [b for b in best if b[:2] == best[0][:2]]
    return best[0][2], best[0][3], len(top) > 1


def _resolve(schema, root, seen):
    while isinstance(schema, dict) and '$ref' in schema:
        ref = schema['$ref']
        if not ref.startswith('#/') or ref in seen:
            return None, seen
        seen = seen | {ref}
        node = root
        for part in ref[2:].split('/'):
            node = node.get(part.replace('~1', '/').replace('~0', '~'), {}) if isinstance(node, dict) else {}
        schema = node
    return schema, seen


def schema_field_paths(schema, root, path='', depth=0, seen=frozenset()):
    """Leaf field paths of a response schema, built like their _traverse_response does on a response body."""
    schema, seen = _resolve(schema, root, seen)
    if not isinstance(schema, dict) or depth > MAX_DEPTH:
        return set()
    out = set()
    for key in ('allOf', 'anyOf', 'oneOf'):
        for branch in schema.get(key) or []:
            out |= schema_field_paths(branch, root, path, depth + 1, seen)
    t = schema.get('type')
    types = set(t) if isinstance(t, list) else {t}
    if 'array' in types or 'items' in schema:
        out |= schema_field_paths(schema.get('items') or {}, root, f'{path}[0]', depth + 1, seen)
    if 'object' in types or 'properties' in schema:
        for k, v in (schema.get('properties') or {}).items():
            child = f'{path}.{k}' if path else k
            r, _ = _resolve(v, root, seen)
            rt = (r or {}).get('type') if isinstance(r, dict) else None
            rtypes = set(rt) if isinstance(rt, list) else {rt}
            if rtypes & {'string', 'integer', 'number', 'boolean'} and not (rtypes & {'object', 'array'}):
                out.add(child)
            else:
                out |= schema_field_paths(v, root, child, depth + 1, seen)
    return out


def _json_media(mt):
    mt = mt.split(';')[0].strip().lower()
    return mt == 'application/json' or mt == '*/*' or mt.endswith('+json')


def response_fields(spec):
    """{(METHOD, template): set of leaf field paths over its 2xx JSON response schemas}."""
    out = {}
    for p, item in spec.get('paths', {}).items():
        for m, op in item.items():
            if m not in HTTP_METHODS:
                continue
            fields = set()
            for code, r in (op.get('responses') or {}).items():
                if not str(code).startswith('2'):
                    continue
                r, _ = _resolve(r, spec, frozenset())
                if not isinstance(r, dict):
                    continue
                if 'schema' in r:
                    fields |= schema_field_paths(r['schema'], spec)
                for mt, media in (r.get('content') or {}).items():
                    if _json_media(mt) and isinstance(media, dict) and 'schema' in media:
                        fields |= schema_field_paths(media['schema'], spec)
            out[(m.upper(), p)] = fields
    return out


class StaticProducerGraph:
    """r2b graph adapter: the interface the analyzer calls (producers_of, was_exercised)."""

    def __init__(self, fields_by_op, earlier_ops):
        self.fields_by_op = fields_by_op
        self.earlier = set(earlier_ops)

    def producers_of(self, name):
        return [op for op, fields in self.fields_by_op.items()
                if '{' + name + '}' not in op[1] and any(_name_similarity(name, f) > 0.7 for f in fields)]

    def was_exercised(self, op):
        return op in self.earlier


# ---- execution record -> analyzer inputs ----------------------------------------------------------------
def failing_step(test):
    """The step the runner stopped at (protocol 3: the runner stops at the first failing step)."""
    steps = (test.get('run') or {}).get('steps') or []
    return steps[-1] if steps else None


def response_input(step):
    rs = (step or {}).get('response') or {}
    raw = rs.get('body')
    raw = raw if isinstance(raw, str) else ('' if raw is None else json.dumps(raw))
    try:
        body = json.loads(raw) if raw.strip() else raw
    except ValueError:
        body = raw
    return {'status_code': rs.get('status', 0), 'body': body, 'raw_body': raw}


def analyzer_inputs(test, ops, base_path='', fields_by_op=None):
    """(response, request, graph or None, info) for the failing step of one episode."""
    steps = (test.get('run') or {}).get('steps') or []
    st = failing_step(test)
    rq = (st or {}).get('request') or {}
    op, params, amb = route_match(rq.get('method', ''), rq.get('url', ''), ops, base_path) if rq else (None, {}, False)
    graph = None
    if fields_by_op is not None:
        earlier = []
        for s in steps[:-1]:
            r = s.get('request') or {}
            o, _, _ = route_match(r.get('method', ''), r.get('url', ''), ops, base_path) if r else (None, {}, False)
            if o:
                earlier.append(o)
        graph = StaticProducerGraph(fields_by_op, earlier)
    request = {'path_params': params, 'method': rq.get('method'), 'operation': op}
    return response_input(st), request, graph, {'operation': op, 'ambiguous_route': amb, 'unmatched_route': op is None}


def fdr_diagnose(test, ops, base_path='', fields_by_op=None):
    """FDR-rules prediction for one episode: {'index', 'category', 'label', ...} from the unchanged analyzer."""
    response, request, graph, info = analyzer_inputs(test, ops, base_path, fields_by_op)
    r = ErrorAnalyzer().analyze(response, request, graph)
    return {'index': r['index'], 'category': r['category'], 'label': FDR_TO_LABEL[r['index']],
            'producer_edge_unsatisfied': r['evidence']['producer_edge_unsatisfied'], **info}


def fdr_diagnose_item(item, ops, fields_by_op=None):
    """D80 (4): the same prediction from a diagnosis-method input item (D79) instead of the raw record. The item's
    steps carry the same request/response fields; URLs already use the neutral base http://api.local, so the base path
    is ''. Parity with fdr_diagnose on all development frame units is checked by fdr_parity.py before use."""
    return fdr_diagnose({'run': {'steps': item.get('steps') or []}}, ops, '', fields_by_op)
