"""Follow-up study, section 4.6 part 2: whitelist-only loader of AUTHORED assertions (design 2026-12-13, revision 3).

The SC rules (protocol 4.5) need the JSON path, header name and expected value of assertions. The executed record keeps
only (index, type, op, passed, detail); the structured fields exist only in the LLM's raw output, the 'response' field
of calls.jsonl. That record also carries callId (contains the arm), arm, seed, strategies, selectionReasons, userPrompt,
cache/token data and validation. NONE of it may reach a diagnosis input.

Whitelist, by construction:
  * of each calls.jsonl record only 'callId' (join key, never emitted), 'project' (development-only guard, never
    emitted) and 'response' are read; the record is reduced at once and not kept;
  * of the parsed suite only tests[i].steps[j].assertions[k] and, of each assertion, AUTHORED_ASSERTION_FIELDS.
    Titles, step names, descriptions, the authored request and extraction declarations are never read.

Researcher-side library; never imported by system code. Development data only (Dolibarr): any other project raises.
"""
import hashlib, json

import evidence as ev

AUTHORED_ASSERTION_FIELDS = ('type', 'op', 'path', 'name', 'value', 'left', 'right')
AUTHORED_OUTPUT_KEYS = ('steps',)
AUTHORED_STEP_KEYS = ('step', 'assertions')
CALLS_READ_FIELDS = ('callId', 'project', 'response')     # documentation of what is read; only 'response' content is kept
DEV_PROJECTS = ('dolibarr',)
DIAGNOSIS_INPUT_KEYS = ('item', 'authored')


class JoinError(ValueError):
    """The executed test and its authored form do not line up (or cannot be found)."""


class LeakStop(ValueError):
    """A stop pattern (harness-only identifier) was found in the authored block."""


def authored_fingerprint():
    spec = json.dumps({'read': CALLS_READ_FIELDS, 'assertion': AUTHORED_ASSERTION_FIELDS, 'output': AUTHORED_OUTPUT_KEYS,
                       'step': AUTHORED_STEP_KEYS, 'diagnosis_input': DIAGNOSIS_INPUT_KEYS}, sort_keys=True)
    return hashlib.sha256(spec.encode()).hexdigest()


def _reduce_suite(response_text):
    """Parsed suite -> [test][step][assertion] with whitelisted fields only; None if the text is not a suite."""
    if not isinstance(response_text, str):
        return None
    try:
        suite = json.loads(response_text)
    except ValueError:
        return None
    tests = suite.get('tests') if isinstance(suite, dict) else None
    if not isinstance(tests, list):
        return None
    out = []
    for t in tests:
        steps = t.get('steps') if isinstance(t, dict) else None
        red_steps = []
        for s in steps if isinstance(steps, list) else []:
            asr = s.get('assertions') if isinstance(s, dict) else None
            red_steps.append([{k: a[k] for k in AUTHORED_ASSERTION_FIELDS if k in a}
                              for a in (asr if isinstance(asr, list) else []) if isinstance(a, dict)])
        out.append(red_steps)
    return out


def load_calls(path, allowed_projects=DEV_PROJECTS):
    """{callId: reduced suite} for every line of calls.jsonl. Raises on a non-development project or a duplicate call ID.
    The returned index holds call IDs only as keys; values contain whitelisted assertion fields only."""
    index = {}
    with open(path, encoding='utf-8') as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            rec = json.loads(line)
            project = str(rec.get('project', '')).lower()
            if project not in allowed_projects:
                raise ValueError(f'line {n}: project is not a development project; the loader is development-only')
            cid = rec.get('callId')
            if not cid:
                raise ValueError(f'line {n}: record without call ID')
            if cid in index:
                raise ValueError(f'line {n}: duplicate call ID')
            index[cid] = _reduce_suite(rec.get('response'))
            del rec
    return index


def _redact_value(v, idents):
    if isinstance(v, str):
        return ev._redact(v, idents)
    if isinstance(v, (list, dict)):
        return json.loads(ev._redact(json.dumps(v, sort_keys=True), idents))
    return v


def authored_for(ctx, test, index, catalogue_dir):
    """Whitelisted authored assertions of the EXECUTED steps of one test: {'steps': [{'step', 'assertions'}]}.
    Join checks: call ID and test index exist; for each executed step the authored and executed assertion counts are
    equal and every (type, op) pair matches. Identifiers are redacted as in the item; a stop pattern raises LeakStop."""
    cid = ctx.get('callId')
    if cid not in index:
        raise JoinError('call ID not in the calls index')
    suite = index[cid]
    ti = test.get('index')
    if suite is None or not isinstance(ti, int) or not (0 <= ti < len(suite)):
        raise JoinError('test index not in the authored suite')
    authored_steps = suite[ti]
    run = test.get('run') or {}
    idents = [cid, ctx.get('label'), run.get('uid')]
    out_steps = []
    for s in run.get('steps', []):
        n = s.get('step')
        if not isinstance(n, int) or not (1 <= n <= len(authored_steps)):
            raise JoinError('executed step has no authored counterpart')
        auth, execd = authored_steps[n - 1], s.get('assertions', [])
        if len(auth) != len(execd):
            raise JoinError(f'step {n}: authored and executed assertion counts differ')
        rows = []
        for x in execd:
            k = x.get('index')
            if not isinstance(k, int) or not (0 <= k < len(auth)):
                raise JoinError(f'step {n}: executed assertion index out of range')
            a = auth[k]
            if (a.get('type'), a.get('op')) != (x.get('type'), x.get('op')):
                raise JoinError(f'step {n}: assertion {k + 1} type/op differ between authored and executed')
            rows.append({'index': k} | {f: _redact_value(a[f], idents) for f in AUTHORED_ASSERTION_FIELDS if f in a})
        out_steps.append({'step': n, 'assertions': rows})
    authored = {'steps': out_steps}
    counts = ev.leak_counts(json.dumps(authored, sort_keys=True), catalogue_dir)
    if any(name in ev.STOP_PATTERNS for (name, _loc) in counts):
        raise LeakStop('stop pattern in the authored block: ' + ', '.join(sorted({n for (n, _l) in counts if n in ev.STOP_PATTERNS})))
    return authored


def diagnosis_input(ctx, test, catalogue_dir, index):
    """The ONLY diagnosis input (D79): identical for all seven methods. 'item' comes only from evidence.method_item
    (masked title, sheet whitelist); 'authored' only from authored_for. Nothing else."""
    terms = ev.catalogue_terms(catalogue_dir)
    return {'item': ev.method_item(ctx, test, terms), 'authored': authored_for(ctx, test, index, catalogue_dir)}
