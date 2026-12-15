"""D80 (4) parity check: the FDR rules fed from the diagnosis-method input (fdr_diagnose_item on
authored_assertions.diagnosis_input(...)['item']) must give the same result as the verified raw-record adapter
(fdr_diagnose on the execution record, E125) for every first episode of the development run.

Compared per unit: FDR category index, matched operation, ambiguous/unmatched route flags and the r2b producer-edge flag.
Prints aggregate counts only; development (Dolibarr) data only.

Usage (from followup/fdr):
  python3 fdr_parity.py <exec-day5.jsonl> <calls.jsonl> <spec.json> --catalogues <dir> [--json out.json]
Exit 0 only if every unit agrees on every compared field.
"""
import argparse, collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'analysis'))
import fdr_rules as fr                        # noqa: E402
import authored_assertions as aa              # noqa: E402
from evidence import load_first_episodes      # noqa: E402

FIELDS = ('index', 'operation', 'ambiguous_route', 'unmatched_route', 'producer_edge_unsatisfied')


def parity(first, index, catalogue_dir, ops, base, fields):
    c = collections.Counter(); diff = collections.Counter(); cats = collections.Counter()
    for key, (ctx, test) in first.items():
        if not key.startswith('dolibarr|'):
            sys.exit('refused: development data only')
        raw = fr.fdr_diagnose(test, ops, base, fields)
        item = aa.diagnosis_input(ctx, test, catalogue_dir, index)['item']
        new = fr.fdr_diagnose_item(item, ops, fields)
        c['units'] += 1
        bad = [f for f in FIELDS if raw.get(f) != new.get(f)]
        if bad:
            c['units_differing'] += 1
            for f in bad:
                diff[f] += 1
        cats[new['index']] += 1
    return {'counts': dict(c), 'differences_by_field': dict(sorted(diff.items())),
            'category_from_item': {str(k): v for k, v in sorted(cats.items())}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('exec_jsonl'); ap.add_argument('calls_jsonl'); ap.add_argument('spec')
    ap.add_argument('--catalogues', required=True); ap.add_argument('--json')
    a = ap.parse_args()
    spec = json.load(open(a.spec, encoding='utf-8'))
    ops, base, fields = fr.spec_operations(spec), fr.spec_base_path(spec), fr.response_fields(spec)
    out = parity(load_first_episodes(a.exec_jsonl), aa.load_calls(a.calls_jsonl), a.catalogues, ops, base, fields)
    out['base_path'] = base
    print(json.dumps(out, indent=1, sort_keys=True))
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as fh:
            json.dump(out, fh, indent=1, sort_keys=True); fh.write('\n')
    ok = out['counts'].get('units', 0) > 0 and not out['counts'].get('units_differing')
    print('PARITY', 'PASS' if ok else 'FAIL')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
