"""D80 (6) operating-point check on the development run. Reads predictions and manifests ONLY (no labels).

Coverage C = items answered by the hybrid / all development items (consensus U included; labels are not read here).
d(C) = max(0, 0.30 - C, C - 0.90), computed exactly (fractions). Default rule: protocol 3/3.

Step 1 (default run):    python3 op_point.py <run_dir> --ids dev_ids.txt --out op_point.json
    -> C0, d(C0), split by branch, and the candidate: none if d(C0) = 0; A1 if C0 < 0.30; A2 if C0 > 0.90.
Step 2 (only if a candidate is named; one run of `diagnose --adjust A1|A2` into a new directory):
    python3 op_point.py <run_dir> --ids dev_ids.txt --candidate-run <cand_dir> --out op_point.json
    -> C1, adopted iff d(C1) = 0 or d(C1) < d(C0) strictly; otherwise the default stays.
The candidate run must use the same inputs, specification, model and guide, and every forced label must be identical
to the default run (D80: the adjustment changes answer/abstain only). The record names the adopted run's predictions
by SHA-256; dev_eval.py refuses any other predictions file.
"""
import argparse, hashlib, json, os, sys
from fractions import Fraction

LOW, HIGH = Fraction(3, 10), Fraction(9, 10)
SAME_RUN_KEYS = ('inputsSha256', 'specSha256', 'model', 'modelDigest', 'guideSha256', 'systemPromptSha256', 'schemaSha256')
FORCED = (('llmOnly', 'label'), ('hybridNoChecks', 'label'), ('hybrid', 'label'), ('hybrid', 'branch'), ('rulesOnly', None),
          ('status', None))


def distance(c):
    return max(Fraction(0), LOW - c, c - HIGH)


def sha_file(path):
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def load_run(run_dir, ids):
    with open(os.path.join(run_dir, 'manifest.json'), encoding='utf-8') as fh:
        manifest = json.load(fh)
    rows = {}
    with open(os.path.join(run_dir, 'predictions.jsonl'), encoding='utf-8') as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                rows[r['id']] = r
    if set(rows) != set(ids):
        sys.exit(f'refused: predictions cover {len(rows)} ids, expected exactly the {len(ids)} development ids')
    return manifest, rows


def coverage(rows):
    n = len(rows)
    ans = sum(1 for r in rows.values() if r['hybrid']['answered'])
    split = {}
    for b in ('decisive', 'nondecisive'):
        sub = [r for r in rows.values() if r['hybrid']['branch'] == b]
        split[b] = {'items': len(sub), 'answered': sum(1 for r in sub if r['hybrid']['answered'])}
    c = Fraction(ans, n)
    return {'items': n, 'answered': ans, 'coverage': f'{ans}/{n}', 'coverage_decimal': round(float(c), 4),
            'distance': str(distance(c)), 'by_branch': split,
            'hybrid_without_checks_answered': sum(1 for r in rows.values() if r['hybridNoChecks']['answered'])}, c


def candidate_for(c0):
    if distance(c0) == 0:
        return 'NONE'
    return 'A1' if c0 < LOW else 'A2'


def forced_differences(a, b):
    diff = 0
    for i in a:
        for k, sub in FORCED:
            x = a[i][k][sub] if sub else a[i][k]
            y = b[i][k][sub] if sub else b[i][k]
            diff += x != y
    return diff


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run_dir'); ap.add_argument('--ids', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--candidate-run')
    a = ap.parse_args()
    with open(a.ids, encoding='utf-8') as fh:
        ids = [l.strip() for l in fh if l.strip()]
    if len(set(ids)) != len(ids) or any(i.startswith('F') for i in ids):
        sys.exit('refused: --ids must list the development sheet IDs, each once')
    m0, rows0 = load_run(a.run_dir, ids)
    if m0.get('adjust') != 'NONE':
        sys.exit('refused: the first run must use the default rule (adjust NONE)')
    base, c0 = coverage(rows0)
    rec = {'decision': 'D80 (6)', 'range': '[3/10, 9/10]', 'default_run': {
        'predictions_sha256': sha_file(os.path.join(a.run_dir, 'predictions.jsonl')),
        'manifest_sha256': sha_file(os.path.join(a.run_dir, 'manifest.json')), **base},
        'candidate': candidate_for(c0)}
    if a.candidate_run:
        if rec['candidate'] == 'NONE':
            sys.exit('refused: no candidate is named (d(C0) = 0); nothing may be adjusted')
        m1, rows1 = load_run(a.candidate_run, ids)
        if m1.get('adjust') != rec['candidate']:
            sys.exit(f"refused: the candidate run used adjust {m1.get('adjust')}, the named candidate is {rec['candidate']}")
        bad = [k for k in SAME_RUN_KEYS if m0.get(k) != m1.get(k)]
        if bad:
            sys.exit(f'refused: candidate run differs from the default run in {bad}')
        if forced_differences(rows0, rows1):
            sys.exit('refused: forced labels differ between the runs (the adjustment may change answer/abstain only)')
        cand, c1 = coverage(rows1)
        adopted = distance(c1) == 0 or distance(c1) < distance(c0)
        rec['candidate_run'] = {'predictions_sha256': sha_file(os.path.join(a.candidate_run, 'predictions.jsonl')),
                                'manifest_sha256': sha_file(os.path.join(a.candidate_run, 'manifest.json')), **cand}
        rec['adopted_rule'] = rec['candidate'] if adopted else 'NONE'
        final = c1 if adopted else c0
    else:
        rec['adopted_rule'] = 'NONE' if rec['candidate'] == 'NONE' else None   # None = candidate run still to be done
        final = c0
    if rec['adopted_rule'] is not None:
        rec['adopted_predictions_sha256'] = (rec['candidate_run'] if rec['adopted_rule'] != 'NONE' else rec['default_run'])['predictions_sha256']
        rec['range_met'] = distance(final) == 0
    out = json.dumps(rec, indent=1, sort_keys=True)
    print(out)
    with open(a.out, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(out + '\n')
    if rec['adopted_rule'] is None:
        print(f"NEXT: one run with --adjust {rec['candidate']} into a new directory, then rerun with --candidate-run")


if __name__ == '__main__':
    main()
