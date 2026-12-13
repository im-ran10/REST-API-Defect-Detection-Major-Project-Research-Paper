"""Protocol section 5 verification on development data (aggregates only; refuses non-Dolibarr units).

For every first episode of the development run (and separately for the development items given by key files):
  1. vendored analyzer vs the independent per-rule table, C rules only (graph=None)   -> must agree 100%
  2. the same with the r2b graph adapter                                              -> must agree 100%
  3. r2b correspondence: how often the producer edge fires, and how often it changes the category vs C rules only
  4. route-matching outcome counts (matched / ambiguous / unmatched) and the FDR category distribution

Usage: python3 verify_fdr.py <exec-day5.jsonl> <spec.json> [--keys k1.txt k2.txt ...] [--json out.json]
"""
import argparse, collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'analysis'))
import fdr_rules as fr                       # noqa: E402
from rule_table import table_category        # noqa: E402
from error_analyzer import ErrorAnalyzer     # noqa: E402
from evidence import load_first_episodes     # noqa: E402


def verify(units, ops, base, fields):
    c = collections.Counter(); cat_c = collections.Counter(); cat_g = collections.Counter(); change = collections.Counter()
    for key, (_ctx, test) in units.items():
        if not key.startswith('dolibarr|'):
            sys.exit('refused: development data only')
        resp, req, _g, info = fr.analyzer_inputs(test, ops, base, None)
        a0 = ErrorAnalyzer().analyze(resp, req, None)['index']; t0 = table_category(resp, req, None)
        resp, req, g, _ = fr.analyzer_inputs(test, ops, base, fields)
        r1 = ErrorAnalyzer().analyze(resp, req, g); a1 = r1['index']; t1 = table_category(resp, req, g)
        c['units'] += 1
        c['agree_C_only'] += a0 == t0
        c['agree_with_r2b'] += a1 == t1
        c['r2b_fired'] += bool(r1['evidence']['producer_edge_unsatisfied'])
        c['r2b_changed_category'] += a0 != a1
        c['route_unmatched'] += info['unmatched_route']; c['route_ambiguous'] += info['ambiguous_route']
        cat_c[a0] += 1; cat_g[a1] += 1
        if a0 != a1:
            change[f'{a0}->{a1}'] += 1
    return {'counts': dict(c), 'category_C_only': dict(sorted(cat_c.items())), 'category_with_r2b': dict(sorted(cat_g.items())),
            'r2b_changes': dict(sorted(change.items()))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('exec_jsonl'); ap.add_argument('spec'); ap.add_argument('--keys', nargs='*', default=[]); ap.add_argument('--json')
    a = ap.parse_args()
    spec = json.load(open(a.spec, encoding='utf-8'))
    ops, base, fields = fr.spec_operations(spec), fr.spec_base_path(spec), fr.response_fields(spec)
    first = load_first_episodes(a.exec_jsonl)
    out = {'operations': len(ops), 'base_path': base, 'operations_with_response_fields': sum(1 for v in fields.values() if v),
           'frame': verify(first, ops, base, fields)}
    if a.keys:
        keys = [l.strip() for k in a.keys for l in open(k, encoding='utf-8') if l.strip()]
        out['dev_items'] = verify({k: first[k] for k in keys}, ops, base, fields)
    print(json.dumps(out, indent=1, sort_keys=True))
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as fh:
            json.dump(out, fh, indent=1, sort_keys=True); fh.write('\n')
    ok = all(v['counts']['agree_C_only'] == v['counts']['units'] == v['counts']['agree_with_r2b'] for k, v in out.items() if isinstance(v, dict) and 'counts' in v)
    print('VERIFICATION', 'PASS (100% agreement, C rules and with r2b)' if ok else 'FAIL')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
