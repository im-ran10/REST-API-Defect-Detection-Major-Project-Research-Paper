"""Follow-up study: inter-annotator agreement for two annotators (protocol 7, "Reliability"; go/no-go B in 10).

Reads two label files with the guide 7 columns (CSV or XLSX, first sheet), validates them, and reports for the
fine labels (12 + U) and the coarse scale (five groups + U):
  raw agreement, Cohen's kappa, Gwet's AC1, per-category specific agreement, per-category prevalence and bias
  indices (one category vs the rest), and percentile bootstrap 95% CIs (items resampled with replacement).

Conventions (fixed here, before any held-out label exists):
- AC1 chance term uses q = number of categories in the scale (13 fine, 6 coarse), not only the categories observed.
- Bootstrap: B = 10,000, numpy default_rng(20261209); a resample where a statistic is undefined (expected
  agreement = 1) is skipped and the count of skips is printed.
- Specific agreement for category k: 2 n_kk / (n_k,A + n_k,B).
- Prevalence index (k vs rest): |n_kk - n_rest,rest| / N; bias index: |n_k,A - n_k,B| / N (Byrt et al. 1993).

--aggregate-only suppresses every per-item line (required for held-out labels: protocol 8, aggregates only).

Usage: python3 agreement.py <labels_A> <labels_B> [--aggregate-only] [--json out.json]
"""
import argparse, csv, json, os, sys
import numpy as np

FINE = ['R1', 'R2', 'R3a', 'R3b', 'R4', 'R5', 'A1', 'A2', 'A3', 'S1', 'S2', 'E1', 'U']
GROUP = {'R1': 'Request', 'R2': 'Request', 'R3a': 'Request', 'R3b': 'Request', 'R4': 'Request', 'R5': 'Request',
         'A1': 'Assertion', 'A2': 'Assertion', 'A3': 'Assertion', 'S1': 'API', 'S2': 'Server', 'E1': 'Environment', 'U': 'U'}
COARSE = ['Request', 'Assertion', 'API', 'Server', 'Environment', 'U']
FLAGS = {'5xx for client error', 'spec likely inaccurate', 'possible undocumented constraint'}
COLS = ['sheet_id', 'primary_label', 'confidence_1to3', 'ambiguous_with', 'u_reason', 'secondary_causes', 'flags',
        'rationale', 'minutes']


def _norm(v):
    return '' if v is None else str(v).strip()


def read_labels(path):
    """Return {sheet_id: row dict} with string values. Accepts .csv or .xlsx (first worksheet)."""
    if path.lower().endswith('.xlsx'):
        import openpyxl
        ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
        rows = list(ws.iter_rows(values_only=True))
        header = [_norm(h) for h in rows[0]]
        data = [dict(zip(header, (_norm(v) for v in r))) for r in rows[1:]]
    else:
        with open(path, encoding='utf-8-sig', newline='') as f:
            data = [{k: _norm(v) for k, v in r.items()} for r in csv.DictReader(f)]
        header = list(data[0].keys()) if data else []
    if header[:len(COLS)] != COLS:
        raise ValueError(f'{path}: columns {header} != guide 7 columns {COLS}')
    out = {}
    for r in data:
        if not any(r.values()):
            continue
        sid = r['sheet_id']
        if sid in out:
            raise ValueError(f'{path}: duplicate sheet_id {sid}')
        out[sid] = r
    return out


def validate(labels, name):
    """Return a list of problems (empty = valid)."""
    p = []
    for sid, r in labels.items():
        lab = r['primary_label']
        if lab not in FINE:
            p.append(f'{name} {sid}: primary label {lab!r} not in the guide')
        if r['confidence_1to3'] not in ('1', '2', '3'):
            p.append(f'{name} {sid}: confidence {r["confidence_1to3"]!r}')
        amb = r['ambiguous_with']
        if amb and (amb not in FINE or amb == lab):
            p.append(f'{name} {sid}: ambiguous-with {amb!r}')
        if (lab == 'U') != bool(r['u_reason']):
            p.append(f'{name} {sid}: U reason must be given exactly when the label is U')
        for fl in filter(None, (x.strip() for x in r['flags'].split(';'))):
            if fl not in FLAGS:
                p.append(f'{name} {sid}: unknown flag {fl!r}')
        if not r['rationale']:
            p.append(f'{name} {sid}: empty rationale')
        try:
            if float(r['minutes']) <= 0:
                raise ValueError
        except ValueError:
            p.append(f'{name} {sid}: minutes {r["minutes"]!r}')
    return p


def table(a, b, cats):
    idx = {c: i for i, c in enumerate(cats)}
    m = np.zeros((len(cats), len(cats)), dtype=int)
    for x, y in zip(a, b):
        m[idx[x], idx[y]] += 1
    return m


def kappa(m):
    n = m.sum()
    po = np.trace(m) / n
    pe = float((m.sum(1) / n) @ (m.sum(0) / n))
    return float('nan') if pe == 1 else (po - pe) / (1 - pe)


def ac1(m):
    n, q = m.sum(), m.shape[0]
    po = np.trace(m) / n
    pi = (m.sum(1) + m.sum(0)) / (2 * n)
    pe = float((pi * (1 - pi)).sum() / (q - 1))
    return float('nan') if pe == 1 else (po - pe) / (1 - pe)


def raw(m):
    return np.trace(m) / m.sum()


def per_category(m, cats):
    n = m.sum()
    rows = []
    for i, c in enumerate(cats):
        na, nb, nkk = m[i].sum(), m[:, i].sum(), m[i, i]
        if na + nb == 0:
            continue
        rest = n - na - nb + nkk
        rows.append({'category': c, 'n_A': int(na), 'n_B': int(nb), 'both': int(nkk),
                     'specific_agreement': 2 * nkk / (na + nb),
                     'prevalence_index': abs(int(nkk) - int(rest)) / n, 'bias_index': abs(int(na) - int(nb)) / n})
    return rows


def bootstrap(a, b, cats, B=10000, seed=20261209):
    rng = np.random.default_rng(seed)
    a, b, n = np.array(a), np.array(b), len(a)
    stats = {'raw': [], 'kappa': [], 'ac1': []}
    skipped = 0
    for _ in range(B):
        i = rng.integers(0, n, n)
        m = table(a[i], b[i], cats)
        k, g = kappa(m), ac1(m)
        if np.isnan(k) or np.isnan(g):
            skipped += 1
            continue
        stats['raw'].append(raw(m)); stats['kappa'].append(k); stats['ac1'].append(g)
    ci = {s: (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))) for s, v in stats.items()}
    return ci, skipped


def scale_report(a, b, cats, name):
    m = table(a, b, cats)
    ci, skipped = bootstrap(a, b, cats)
    return {'scale': name, 'n': int(m.sum()), 'q': len(cats), 'raw': float(raw(m)), 'kappa': float(kappa(m)),
            'ac1': float(ac1(m)), 'ci95': ci, 'bootstrap_skipped': skipped, 'per_category': per_category(m, cats),
            'matrix': {'rows_A': cats, 'cols_B': cats, 'counts': m.tolist()}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('labels_a'); ap.add_argument('labels_b')
    ap.add_argument('--aggregate-only', action='store_true'); ap.add_argument('--json')
    o = ap.parse_args(argv)
    A, B = read_labels(o.labels_a), read_labels(o.labels_b)
    probs = validate(A, 'A') + validate(B, 'B')
    if set(A) != set(B):
        probs.append(f'sheet ids differ: only A {len(set(A) - set(B))}, only B {len(set(B) - set(A))}')
    if probs:
        print('\n'.join(probs if not o.aggregate_only else [f'{len(probs)} validation problems']))
        return 1
    ids = sorted(A)
    fa, fb = [A[i]['primary_label'] for i in ids], [B[i]['primary_label'] for i in ids]
    ca, cb = [GROUP[x] for x in fa], [GROUP[x] for x in fb]
    rep = {'files': {k: os.path.basename(p) for k, p in (('A', o.labels_a), ('B', o.labels_b))},
           'fine': scale_report(fa, fb, FINE, 'fine'), 'coarse': scale_report(ca, cb, COARSE, 'coarse')}
    # soft agreement: one annotator's primary equals the other's primary or ambiguous-with
    soft = sum(1 for i in ids if A[i]['primary_label'] == B[i]['primary_label']
               or A[i]['primary_label'] == B[i]['ambiguous_with'] or B[i]['primary_label'] == A[i]['ambiguous_with'])
    rep['fine_soft_agreement'] = soft / len(ids)
    for k, L in (('A', A), ('B', B)):
        mins = [float(L[i]['minutes']) for i in ids]
        conf = [L[i]['confidence_1to3'] for i in ids]
        rep[f'annotator_{k}'] = {'minutes_total': sum(mins), 'minutes_median': float(np.median(mins)),
                                 'confidence_counts': {c: conf.count(c) for c in '123'},
                                 'u_count': sum(1 for i in ids if L[i]['primary_label'] == 'U'),
                                 'ambiguous_with_count': sum(1 for i in ids if L[i]['ambiguous_with'])}
    for s in ('fine', 'coarse'):
        r = rep[s]
        print(f"{s:6s} n={r['n']} q={r['q']}  raw={r['raw']:.3f} [{r['ci95']['raw'][0]:.3f}, {r['ci95']['raw'][1]:.3f}]  "
              f"kappa={r['kappa']:.3f} [{r['ci95']['kappa'][0]:.3f}, {r['ci95']['kappa'][1]:.3f}]  "
              f"AC1={r['ac1']:.3f} [{r['ci95']['ac1'][0]:.3f}, {r['ci95']['ac1'][1]:.3f}]  "
              f"(bootstrap skipped {r['bootstrap_skipped']})")
        for c in r['per_category']:
            print(f"   {c['category']:12s} A={c['n_A']:3d} B={c['n_B']:3d} both={c['both']:3d} "
                  f"specific={c['specific_agreement']:.2f} prev={c['prevalence_index']:.2f} bias={c['bias_index']:.2f}")
    print(f"fine soft agreement (primary or ambiguous-with): {rep['fine_soft_agreement']:.3f}")
    for k in ('A', 'B'):
        print(f'annotator {k}:', json.dumps(rep[f'annotator_{k}']))
    if not o.aggregate_only:
        print('disagreements (sheet, A primary/amb, B primary/amb):')
        for i in ids:
            if A[i]['primary_label'] != B[i]['primary_label']:
                g = 'coarse' if GROUP[A[i]['primary_label']] != GROUP[B[i]['primary_label']] else 'fine'
                print(f"  {i}  A {A[i]['primary_label']}/{A[i]['ambiguous_with'] or '-'}  "
                      f"B {B[i]['primary_label']}/{B[i]['ambiguous_with'] or '-'}  ({g})")
    if o.json:
        with open(o.json, 'w', encoding='utf-8') as f:
            json.dump(rep, f, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
