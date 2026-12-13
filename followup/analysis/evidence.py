"""Follow-up study, Day 2: episode selection, stratum function, evidence extractor, sheet renderer, leak scan.

Researcher-side library (protocol Rev. 9.1 sections 2.2, 3, 6.2, 6.4). Never imported by system code.

The extractor is a WHITELIST: build_item() copies only the fields listed in ITEM_FIELDS / STEP_FIELDS /
REQUEST_FIELDS / RESPONSE_FIELDS / ASSERTION_FIELDS out of a run record. Everything else in the record
(assertionClass, trivialAssertions, expectsClientError, structuralErrors, conformanceIssues, call ID,
label, run uid, arm, absolute timestamps, ...) is dropped by construction, not by a blacklist.
"""
import hashlib, json, re

PRESENCE_TYPE_OPS = {'exists', 'notExists', 'isEmpty', 'isNotEmpty', 'isType'}
MERGE_BELOW = 15
MIN_PER_STRATUM = 3
ANCHOR_ORDER = ['status', 'responseSchema', 'header', 'body', 'compare']   # protocol section 3

# ---- whitelist (fingerprinted; separation-audit item 2) -------------------------------------------------
ITEM_FIELDS = ('title', 'operations', 'starting_state', 'reason', 'marked', 'other_failed', 'steps')
STEP_FIELDS = ('step', 'request', 'response', 'assertions', 'extracted')
REQUEST_FIELDS = ('method', 'url', 'auth', 'headers', 'body')
RESPONSE_FIELDS = ('status', 'headers', 'body', 'bodyBytes', 'bodyRecordedTruncated', 'bodyReadTruncated', 'bodyTimedOut', 'json', 'ms')
ASSERTION_FIELDS = ('index', 'type', 'op', 'passed', 'detail')
DROPPED_RESPONSE_HEADERS = {'date'}           # absolute timestamp (protocol 6.4); elapsed time 'ms' is kept
# Base URLs of the three targets as the runner was configured (scripts/targets/*.example.json; nocodb: the default in
# scripts/nocodb/nocodb_setup.py, also the baseUrl of the nocodb run targets). Each with its server root; all -> http://api.local.
# Order matters: a URL with a base path must come before its server root.
BASE_URLS = ('http://localhost:8080/api/index.php', 'http://localhost:8080',   # Dolibarr
             'http://127.0.0.1:8082/v4.0.0', 'http://127.0.0.1:8082',         # Podman
             'http://localhost:8090')                                         # nocodb (no base path)
NEUTRAL_BASE = 'http://api.local'


def whitelist_fingerprint():
    spec = json.dumps({'item': ITEM_FIELDS, 'step': STEP_FIELDS, 'request': REQUEST_FIELDS, 'response': RESPONSE_FIELDS,
                       'assertion': ASSERTION_FIELDS, 'dropped_headers': sorted(DROPPED_RESPONSE_HEADERS)}, sort_keys=True)
    return hashlib.sha256(spec.encode()).hexdigest()


# ---- episodes, strata, anchor ---------------------------------------------------------------------------
def sigma(test):
    """Stratum from the AUTHORED-ORDER first failed assertion of the failing (last) step (protocol 6.2).
    Identical logic to frame_verify.sigma (Day 1)."""
    if test['outcome'] == 'SETUP_ERROR':
        return 'SETUP_ERROR', None
    steps = test['run']['steps']
    if not steps:
        return 'ANOMALY_no_steps', None
    st = steps[-1]
    fails = [a for a in st.get('assertions', []) if not a['passed']]
    if not fails:
        return 'ANOMALY_no_failed_assertion', None
    a = min(fails, key=lambda x: x['index'])
    ty = a['type']
    if ty == 'status':
        s = st['response']['status']
        if s == 404: return '404', a
        if s in (401, 403): return '401_403', a
        if 400 <= s < 500: return 'other4xx', a
        if s >= 500: return '5xx', a
        return '2xx3xx', a
    if ty == 'body':
        return ('field_missing' if a['op'] in PRESENCE_TYPE_OPS else 'value'), a
    if ty == 'compare': return 'value', a
    if ty == 'header': return 'header', a
    if ty == 'responseSchema': return 'schema', a
    return 'ANOMALY_type', a


def anchor(test):
    """Diagnosis anchor (NOT used for strata): failing step, assertion by type precedence, then authored order.
    SETUP_ERROR -> (last step, None)."""
    steps = test['run']['steps']
    st = steps[-1]
    if test['outcome'] == 'SETUP_ERROR':
        return st, None
    fails = [a for a in st.get('assertions', []) if not a['passed']]
    if not fails:
        return st, None
    rank = lambda a: (ANCHOR_ORDER.index(a['type']) if a['type'] in ANCHOR_ORDER else len(ANCHOR_ORDER), a['index'])
    return st, min(fails, key=rank)


def episode_key(call_id, index):
    return f'{call_id}|{index}'


def load_first_episodes(jsonl_path):
    """{key: (record_context, test)} for the first FAIL/SETUP_ERROR episode of each unique test, file order.
    record_context = dict(callId, label, resetRecord)."""
    first = {}
    with open(jsonl_path, encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            rec = r['record']
            ctx = {'callId': r['callId'], 'label': rec.get('meta', {}).get('label'), 'resetRecord': rec.get('resetRecord')}
            for t in rec.get('tests', []):
                if t['outcome'] in ('FAIL', 'SETUP_ERROR'):
                    first.setdefault(episode_key(r['callId'], t['index']), (ctx, t))
    return first


def frame_strata(first):
    """{key: stratum} with strata of fewer than MERGE_BELOW frame units merged into 'rare' (protocol 6.2)."""
    raw = {k: sigma(t)[0] for k, (_, t) in first.items()}
    cnt = {}
    for s in raw.values(): cnt[s] = cnt.get(s, 0) + 1
    return {k: ('rare' if cnt[s] < MERGE_BELOW else s) for k, s in raw.items()}


def allocate(frame, n, min_per=MIN_PER_STRATUM):
    """>= min_per (or all) per stratum, remainder proportional to N_h, largest remainder (same rule as Day 1).
    min_per defaults to MIN_PER_STRATUM (3); the minimums must fit into n, otherwise ValueError (no silent over-draw)."""
    strata = sorted(frame)
    alloc = {s: min(min_per, frame[s]) for s in strata}
    rest = n - sum(alloc.values())
    if rest < 0:
        raise ValueError(f'minimum allocation {sum(alloc.values())} exceeds n={n}')
    tot = sum(frame.values())
    raw = {s: rest * frame[s] / tot for s in strata}
    for s in strata: alloc[s] += int(raw[s])
    left = n - sum(alloc.values())
    for s in sorted(strata, key=lambda s: (-(raw[s] - int(raw[s])), s))[:left]: alloc[s] += 1
    if any(alloc[s] > frame[s] for s in strata):
        raise ValueError('allocation exceeds stratum size')
    if sum(alloc.values()) != n:
        raise ValueError('allocation does not sum to n')
    return alloc


def sha_lines(lines):
    h = hashlib.sha256()
    for l in lines: h.update((l + '\n').encode())
    return h.hexdigest()


# ---- extractor (whitelist) ------------------------------------------------------------------------------
def spec_pointer(operation):
    """'DELETE /contacts/{id}' -> '#/paths/~1contacts~1{id}/delete' (RFC 6901 escaping)."""
    method, _, path = operation.partition(' ')
    esc = path.replace('~', '~0').replace('/', '~1')
    return f'#/paths/{esc}/{method.lower()}'


SAME_SUITE_SENTENCE = ('Tests of the same suite ran one after another without a further restore, '
                       'so earlier tests may have changed the data.')   # runner restores once per suite (E111); owner approved 8 Dec 2026


def starting_state_text(reset_record):
    ok = bool(reset_record) and (reset_record.get('restore') or {}).get('exitCode') == 0
    if ok:
        return ('The system database and document store were restored from the standard test dump before the run '
                'that contains this test (the restore succeeded). ' + SAME_SUITE_SENTENCE)
    return 'The record does not show a successful restore of the starting state. ' + SAME_SUITE_SENTENCE


def _pick(d, fields):
    return {k: d[k] for k in fields if k in d}


def _redact(text, idents):
    if not isinstance(text, str):
        return text
    for b in BASE_URLS:
        text = text.replace(b, NEUTRAL_BASE)
    for i in sorted((i for i in idents if i), key=len, reverse=True):
        text = text.replace(i, '<id>')
    return text


def _redact_headers(h, idents, drop=()):
    return {k: _redact(v, idents) for k, v in (h or {}).items() if k.lower() not in drop}


MASK_PLACEHOLDER = '[term removed]'


def catalogue_terms(catalogue_dir):
    """Entry names of catalogues B and C (the strategy names a title may echo)."""
    import glob, os
    names = set()
    for p in glob.glob(os.path.join(catalogue_dir, '[BC].json')):
        with open(p, encoding='utf-8') as fh:
            names.update(e['name'] for e in json.load(fh).get('entries', []))
    return sorted(names)


def mask_title(title, terms):
    """OPTIONAL transform (default OFF; development sheets keep original titles, D73; held-out titles use mask_title_heldout). Replaces every case-insensitive
    occurrence of a catalogue entry name by MASK_PLACEHOLDER and keeps the rest of the title. Longest term first.
    Returns (masked title, [terms replaced]); callers must log every change. Paraphrases of a strategy are NOT detected."""
    out, hit = title, []
    for t in sorted(terms, key=len, reverse=True):
        pat = re.compile(re.escape(t), re.I)
        if pat.search(out):
            hit.append(t)
            out = pat.sub(MASK_PLACEHOLDER, out)
    return out, hit


def mask_title_heldout(title, terms, max_passes=5):
    """D73 option B+ (held-out titles). Rule 1: catalogue entry names -> MASK_PLACEHOLDER (mask_title, unchanged).
    Rule 2: every remaining match of a BASE_LEAK_PATTERNS pattern in the title -> MASK_PLACEHOLDER, mechanically.
    Repeats until the title has no leak-scan hit (catalogue names included). Returns (masked title, [what was replaced]:
    catalogue names as themselves, base-pattern matches as 'pattern:<name>'); callers must log every change.
    Paraphrases of a strategy are NOT detected."""
    out, hit = mask_title(title, terms)
    for _ in range(max_passes):
        found = False
        for name, pat in BASE_LEAK_PATTERNS.items():
            rx = re.compile(pat)
            if rx.search(out):
                found = True
                hit.append(f'pattern:{name}')
                out = rx.sub(MASK_PLACEHOLDER, out)
        if not found:
            return out, hit
    raise ValueError('title still matches a leak pattern after masking')


def item_title(ctx, test, mask_terms=None, heldout=False):
    """Title on an ANNOTATOR SHEET. mask_terms=None: unchanged (development sheets keep original titles, D73).
    heldout=True: mask_title_heldout (requires mask_terms) -- the held-out sheets (DEV-1 rule 1).
    Methods never call this with heldout=False: their inputs come only from method_item (DEV-1 rule 2)."""
    run = test.get('run') or {}
    title = _redact(test.get('title'), [ctx.get('callId'), ctx.get('label'), run.get('uid')])
    if heldout:
        if not mask_terms:
            raise ValueError('held-out titles need the catalogue terms')
        return mask_title_heldout(title, mask_terms)[0]
    if mask_terms:
        title, _ = mask_title(title, mask_terms)
    return title


def method_item(ctx, test, mask_terms):
    """The ONLY way to build a diagnosis-method input (DEV-1 rule 2, parity). Same whitelist as the sheets, and always
    the held-out title transform, on development and held-out items alike: there is deliberately no flag and no
    unmasked variant. For a held-out item the result equals the held-out annotator sheet item exactly."""
    if not mask_terms:
        raise ValueError('method inputs need the catalogue terms (titles are always masked for methods)')
    return build_item(ctx, test, mask_terms=mask_terms, heldout=True)


def build_item(ctx, test, mask_terms=None, heldout=False):
    """Whitelisted, redacted evidence item for one failing episode (a plain dict; keys exactly ITEM_FIELDS).
    mask_terms=None (default): the title is shown unchanged. heldout=True: D73 B+ title (item_title)."""
    run = test.get('run') or {}
    idents = [ctx.get('callId'), ctx.get('label'), run.get('uid')]
    st, a = anchor(test)
    steps = []
    for s in run.get('steps', []):
        o = _pick(s, STEP_FIELDS)
        if 'request' in o:
            rq = _pick(o['request'], REQUEST_FIELDS)
            rq['url'] = _redact(rq.get('url'), idents)
            rq['headers'] = _redact_headers(rq.get('headers'), idents)
            if 'body' in rq: rq['body'] = _redact(rq['body'] if isinstance(rq['body'], str) else json.dumps(rq['body'], sort_keys=True), idents)
            o['request'] = rq
        if 'response' in o:
            rs = _pick(o['response'], RESPONSE_FIELDS)
            rs['headers'] = _redact_headers(rs.get('headers'), idents, DROPPED_RESPONSE_HEADERS)
            rs['body'] = _redact(rs.get('body'), idents)
            o['response'] = rs
        o['assertions'] = [_pick(x, ASSERTION_FIELDS) | {'detail': _redact(x.get('detail'), idents)} for x in o.get('assertions', [])]
        if 'extracted' in o:
            o['extracted'] = json.loads(_redact(json.dumps(o['extracted'], sort_keys=True), idents))
        steps.append(o)
    failing_step = st['step'] if st else None
    if a is None:
        marked = {'kind': 'extraction', 'step': failing_step}
        other = []
    else:
        marked = {'kind': 'assertion', 'step': failing_step, 'assertion': a['index'] + 1, 'type': a['type'], 'op': a['op']}
        other = [{'step': failing_step, 'assertion': x['index'] + 1, 'type': x['type'], 'op': x['op']}
                 for x in st.get('assertions', []) if not x['passed'] and x['index'] != a['index']]
    title = item_title(ctx, test, mask_terms, heldout)
    return {
        'title': title,
        'operations': [o for o in test.get('operations', [])],
        'starting_state': starting_state_text(ctx.get('resetRecord')),
        'reason': _redact(test.get('reason'), idents),
        'marked': marked,
        'other_failed': other,
        'steps': steps,
    }


# ---- renderer -------------------------------------------------------------------------------------------
def _fence(text):
    f = '~~~~'
    while f in text: f += '~'
    return f


def _block(text):
    text = '' if text is None else str(text)
    f = _fence(text)
    return f'{f}\n{text}\n{f}'


def render_sheet(sheet_id, item, project_label='Dolibarr', spec_name='api-specification'):
    L = [f'# Item {sheet_id}', '',
         f'**API:** {project_label} API specification (file: `{spec_name}`)', '',
         f'**Test title:** {item["title"]}', '',
         '**Operations (links into the original specification):**']
    for op in item['operations']:
        L.append(f'- `{op}` → {project_label} API specification {spec_pointer(op)}')
    L += ['', f'**Starting state:** {item["starting_state"]}', '',
          f'**Runner failure reason:** {item["reason"]}', '']
    m = item['marked']
    if m['kind'] == 'assertion':
        L.append(f'**Marked for explanation:** step {m["step"]}, assertion {m["assertion"]} ({m["type"]} / {m["op"]}).')
        for o in item['other_failed']:
            L.append(f'- also failed in the same step (secondary, never scored): assertion {o["assertion"]} ({o["type"]} / {o["op"]})')
    else:
        L.append(f'**Marked for explanation:** step {m["step"]} — a value could not be extracted from the response (setup error).')
    L.append('')
    for s in item['steps']:
        L += [f'## Step {s["step"]}', '']
        rq = s.get('request')
        if rq is None:
            L += ['(no request was sent in this step)', '']
        else:
            L += [f'**Request:** `{rq["method"]} {rq["url"]}` (auth: {rq.get("auth")})', '']
            if rq.get('headers'): L += ['Request headers:', _block('\n'.join(f'{k}: {v}' for k, v in rq['headers'].items())), '']
            if 'body' in rq: L += ['Request body:', _block(rq['body']), '']
        rs = s.get('response')
        if rs is not None:
            flags = [n for n, k in (('recorded body truncated', 'bodyRecordedTruncated'), ('body read truncated', 'bodyReadTruncated'),
                                     ('body read timed out', 'bodyTimedOut')) if rs.get(k)]
            L += [f'**Response:** status {rs["status"]}, {rs.get("bodyBytes")} body bytes, {rs.get("ms")} ms'
                  + (f' — **{"; ".join(flags)}**' if flags else ''), '']
            if rs.get('headers'): L += ['Response headers:', _block('\n'.join(f'{k}: {v}' for k, v in rs['headers'].items())), '']
            L += ['Response body:', _block(rs.get('body')), '']
        if s.get('assertions'):
            L.append('Assertions (numbered from 1):')
            for x in s['assertions']:
                L.append(f'- {x["index"] + 1}. {x["type"]} / {x["op"]}: {"passed" if x["passed"] else "FAILED"} — {x["detail"]}')
            L.append('')
        if s.get('extracted'):
            L += ['Values extracted from this step:', _block(json.dumps(s['extracted'], indent=1, sort_keys=True)), '']
    return '\n'.join(L).rstrip() + '\n'


# ---- leak scan (protocol 6.4) ---------------------------------------------------------------------------
BASE_LEAK_PATTERNS = {
    'call-id format': r'(?i)\b(?:dolibarr|podman|nocodb|restcountries)\|',
    'call-id arm segment': r'\|[ABC]\|\d',
    'hash-number (#\\d+)': r'#\d+',
    'word "arm"': r'(?i)\barm\b',
    'word "seed"': r'(?i)\bseed\b',
    'strategy/catalogue id': r'\b[BC]\d{1,2}\b',
    'SHA-like string': r'\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{7,64}\b',
    'run uid format': r'\br[0-9a-f]{9}\b',
    'path': r'(?:/home/|/mnt/|~/|\b[A-Za-z]:\\|system/runs|\.jsonl\b|\.java\b|\.sh\b)',
    'local host': r'(?i)localhost|127\.0\.0\.1|:8080',
    'run label / file names': r'(?i)\bday5\b|\bexec-|\bcalls\.jsonl|\bmanifest\b',
    'method/prompt words': r'(?i)\b(?:qwen|gemma|ollama|prompt|catalogue|strateg\w*|defect|buggy|fixed version)\b',
}


def leak_patterns(catalogue_dir=None):
    pats = dict(BASE_LEAK_PATTERNS)
    if catalogue_dir:
        import glob, os
        names = set()
        for p in glob.glob(os.path.join(catalogue_dir, '[BC].json')):
            with open(p, encoding='utf-8') as fh:
                entries = json.load(fh).get('entries', [])
            for e in entries:
                names.add(e['name'])
        if names:
            pats['catalogue entry name'] = '(?i)(?:' + '|'.join(re.escape(n) for n in sorted(names)) + ')'
    return pats


def leak_scan(text, catalogue_dir=None, context=30):
    """Returns [(pattern name, matched text, surrounding context)]; empty = clean. Hits are reported, never auto-dismissed."""
    hits = []
    for name, pat in leak_patterns(catalogue_dir).items():
        for m in re.finditer(pat, text):
            a, b = max(0, m.start() - context), min(len(text), m.end() + context)
            hits.append((name, m.group(0), text[a:b].replace('\n', ' ')))
    return hits


# ---- held-out leak report (D73 option B+, rule 3) ------------------------------------------------------
# Patterns that can only come from our harness, never from a server response: any hit stops the held-out build.
STOP_PATTERNS = ('call-id format', 'call-id arm segment', 'run uid format', 'catalogue entry name')
TITLE_LINE_PREFIX = '**Test title:** '
HELDOUT_TITLE_NOTE = ('Where a title shows [term removed], words were removed automatically; '
                      'do not draw any conclusion from this.')


def leak_counts(sheet, catalogue_dir=None):
    """Aggregate leak report for one sheet: {(pattern, 'title' | 'exchange'): count}. No matched text or context is
    returned, so nobody reads held-out content to resolve a hit. 'title' = the test-title line; 'exchange' = the rest
    of the sheet (requests, responses, runner text), which stays verbatim (protocol 6.4)."""
    title_lines = [l for l in sheet.splitlines() if l.startswith(TITLE_LINE_PREFIX)]
    rest = '\n'.join(l for l in sheet.splitlines() if not l.startswith(TITLE_LINE_PREFIX))
    counts = {}
    for loc, text in (('title', '\n'.join(title_lines)), ('exchange', rest)):
        for name, _m, _c in leak_scan(text, catalogue_dir):
            counts[(name, loc)] = counts.get((name, loc), 0) + 1
    return counts


def heldout_stop(counts):
    """True if the held-out build must stop: any hit in a title (impossible after masking; a safety net) or any
    stop-pattern hit anywhere. Other exchange hits (e.g. 64-hex IDs returned by the server) are kept and counted."""
    return any(loc == 'title' or name in STOP_PATTERNS for (name, loc) in counts)
