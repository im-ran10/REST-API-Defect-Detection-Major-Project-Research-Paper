"""One-off check (14 Dec 2026, before Day 4): run the authored-assertion loader on REAL development data.

Runs authored_assertions.load_calls on the development calls.jsonl and authored_assertions.diagnosis_input on every
first episode of the development run (the 745-unit frame) and, separately, on the development items given by key files
(the 40 + 20 consensus items). Join checks, leak stops and output whitelist are exercised on real Dolibarr records.

Prints AGGREGATE COUNTS AND HASHES ONLY: no call ID, unit key, title, path, value or other record content. Error
messages are reduced to their class (numbers replaced) before counting. Development data only: a non-Dolibarr unit key
or calls record is refused (the loader itself also refuses non-development records).

Usage (from followup/analysis):
  python3 check_authored_dev.py <exec-day5.jsonl> <calls.jsonl> --catalogues <dir> [--keys k1.txt k2.txt] [--json out.json]
Exit 0 = every unit in every scope produced a valid diagnosis input and no guard was violated; 1 otherwise.
"""
import argparse, collections, hashlib, json, re, sys

import authored_assertions as aa
import evidence as ev

PRESENCE_OPS = {'exists', 'notExists', 'isEmpty', 'isNotEmpty'}


def _sha_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _reason_class(exc):
    """Exception -> message class with every number replaced (no record content is ever in these messages)."""
    return f'{type(exc).__name__}: ' + re.sub(r'\d+', 'N', str(exc).split(':')[0] if isinstance(exc, aa.LeakStop) else str(exc))


def _required_fields(typ, op):
    """Authored fields the SC engine needs for an anchor of this type/op (design rev. 3, section 4)."""
    if typ == 'status':
        return ('value',)
    if typ == 'body':
        return ('path',) if op in PRESENCE_OPS else ('path', 'value')     # isType carries the type name in 'value'
    if typ == 'header':
        return ('name',) if op in PRESENCE_OPS else ('name', 'value')
    if typ == 'compare':
        return ('left', 'right')
    return ()                                  # responseSchema and unknown types need no authored field


def check_scope(units, index, catalogue_dir):
    """Aggregate counts for {key: (ctx, test)}. Returns (summary dict, sorted list of per-input content hashes)."""
    c = collections.Counter(); fails = collections.Counter(); anchors = collections.Counter(); hashes = []
    for key, (ctx, test) in units.items():
        if not key.startswith('dolibarr|'):
            sys.exit('refused: development data only')
        c['units'] += 1
        try:
            di = aa.diagnosis_input(ctx, test, catalogue_dir, index)
        except (aa.JoinError, aa.LeakStop, ValueError, KeyError, TypeError) as e:
            fails[_reason_class(e)] += 1
            continue
        c['inputs_ok'] += 1
        text = json.dumps(di, sort_keys=True)
        hashes.append(hashlib.sha256(text.encode()).hexdigest())
        if set(di) != set(aa.DIAGNOSIS_INPUT_KEYS):
            c['guard_top_level_keys_wrong'] += 1
        run = test.get('run') or {}
        for ident in (ctx.get('callId'), run.get('uid')):
            if ident and ident in text:
                c['guard_identifier_in_output'] += 1
        executed = run.get('steps', [])
        if len(di['authored']['steps']) != len(executed):
            c['guard_step_count_differs'] += 1
        for s in di['authored']['steps']:
            c['steps_joined'] += 1
            c['assertions_joined'] += len(s['assertions'])
            for row in s['assertions']:
                if set(row) - {'index', *aa.AUTHORED_ASSERTION_FIELDS}:
                    c['guard_field_outside_whitelist'] += 1
        m = di['item']['marked']
        if m.get('kind') != 'assertion':
            anchors['extraction (SETUP_ERROR)'] += 1
            continue
        step = next((s for s in di['authored']['steps'] if s['step'] == m['step']), None)
        row = next((r for r in (step or {}).get('assertions', []) if r['index'] == m['assertion'] - 1), None)
        if row is None:
            anchors['assertion: authored row NOT found'] += 1
            continue
        if (row.get('type'), row.get('op')) != (m.get('type'), m.get('op')):
            anchors['assertion: type/op differ from marked'] += 1
            continue
        missing = [f for f in _required_fields(m['type'], m['op']) if f not in row]
        anchors[f"{m['type']}: {'fields complete' if not missing else 'MISSING ' + '+'.join(missing)}"] += 1
    summary = {'counts': dict(sorted(c.items())), 'failures_by_class': dict(sorted(fails.items())),
               'anchor_field_coverage': dict(sorted(anchors.items())),
               'input_set_sha256': hashlib.sha256('\n'.join(sorted(hashes)).encode()).hexdigest()}
    return summary, sorted(hashes)


def scope_ok(s):
    k = s['counts']
    return (not s['failures_by_class'] and k.get('inputs_ok', 0) == k.get('units', -1)
            and not any(n.startswith('guard_') for n in k)
            and not any('NOT found' in a or 'differ' in a for a in s['anchor_field_coverage']))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('exec_jsonl'); ap.add_argument('calls_jsonl'); ap.add_argument('--catalogues', required=True)
    ap.add_argument('--keys', nargs='*', default=[]); ap.add_argument('--json')
    a = ap.parse_args()
    index = aa.load_calls(a.calls_jsonl)
    first = ev.load_first_episodes(a.exec_jsonl)
    out = {'fingerprints': {'authored': aa.authored_fingerprint(), 'sheet_whitelist': ev.whitelist_fingerprint()},
           'input_sha256': {'exec_jsonl': _sha_file(a.exec_jsonl), 'calls_jsonl': _sha_file(a.calls_jsonl)},
           'calls': {'records': len(index), 'response_not_a_suite': sum(1 for v in index.values() if v is None)}}
    out['frame'], _ = check_scope(first, index, a.catalogues)
    if a.keys:
        keys = [l.strip() for k in a.keys for l in open(k, encoding='utf-8') if l.strip()]
        absent = [k for k in keys if k not in first]
        out['dev_items'], _ = check_scope({k: first[k] for k in keys if k in first}, index, a.catalogues)
        out['dev_items']['counts']['keys_given'] = len(keys)
        out['dev_items']['counts']['keys_unique'] = len(set(keys))
        out['dev_items']['counts']['keys_not_in_run'] = len(absent)
    print(json.dumps(out, indent=1, sort_keys=True))
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as fh:
            json.dump(out, fh, indent=1, sort_keys=True); fh.write('\n')
    ok = all(scope_ok(v) for k, v in out.items() if k in ('frame', 'dev_items'))
    if 'dev_items' in out:
        d = out['dev_items']['counts']
        ok = ok and d['keys_not_in_run'] == 0 and d['keys_unique'] == d['keys_given']
    print('CHECK', 'PASS' if ok else 'FAIL')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
