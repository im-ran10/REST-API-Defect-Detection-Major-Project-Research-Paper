"""Day 4 development evaluation of the seven methods (D80; protocol section 7 definitions; development data only).

Refuses to run without the operating-point record (op_point.py) and only evaluates the predictions file that record
names as adopted (checked by SHA-256). Joins predictions with the development consensus by sheet ID.

Usage (from followup/analysis):
  python3 dev_eval.py <run_dir> --op-point op_point.json --consensus ../labels/dev-consensus-v2/consensus_dev60.csv \
      --inputs <diag_inputs.jsonl> --spec <spec.json> --out <dir>
Writes <out>/dev_eval.json (aggregates) and <out>/dev_eval_items.csv (one row per development item: consensus and each
method's forced label and answer flags; development data only).

Metrics (consensus U and U-disagree excluded from every classification metric):
  - unweighted forced-label macro-F1 and accuracy in the five-group space and in the fine-label space; macro-F1 over
    the classes with at least one evaluable reference item; P, R, F1 of a class are 0 when undefined;
  - FDR space (descriptive): hybrid (projection) vs FDR rules (fed from the method items);
  - H2 comparator selection (D80 (5)): status-code heuristic, rules only, LLM only; five-group macro-F1 rounded to two
    decimals (half up, exact arithmetic); LLM only wins any tie it is in; status vs rules only tie -> rules only;
  - hybrid and hybrid without checks: coverage (all items; non-U), selective accuracy (five-group, fine), abstention
    on U items; decisive vs non-decisive breakdown (exploratory);
  - majority class (D80 (4) sort key) - an IN-SAMPLE development baseline;
  - D80 (7) counts and cost per item.
"""
import argparse, collections, csv, hashlib, json, os, sys
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'fdr'))

FINE = ['A1', 'A2', 'A3', 'E1', 'R1', 'R2', 'R3a', 'R3b', 'R4', 'R5', 'S1', 'S2']
GROUP = {'R1': 'Request', 'R2': 'Request', 'R3a': 'Request', 'R3b': 'Request', 'R4': 'Request', 'R5': 'Request',
         'A1': 'Assertion', 'A2': 'Assertion', 'A3': 'Assertion', 'S1': 'API', 'S2': 'Server', 'E1': 'Environment'}
TO_FDR = {'R1': 1, 'R3a': 2, 'R3b': 3, 'R2': 4, 'R4': 5, 'R5': 6}
NOT_EVALUABLE = {'U', 'U-disagree', ''}
METHODS = ('majority', 'status', 'rulesOnly', 'llmOnly', 'hybridNoChecks', 'hybrid')


def sha_file(path):
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def majority_label(consensus):
    """D80 (4): sort all 12 labels by (count desc, group size desc, ASCII asc); first wins. Evaluable labels only."""
    labels = [c for c in consensus.values() if c not in NOT_EVALUABLE]
    count = collections.Counter(labels)
    gsize = collections.Counter(GROUP[l] for l in labels)
    return sorted(FINE, key=lambda l: (-count[l], -gsize[GROUP[l]], l))[0]


def macro(ref, pred):
    """(macro-F1, accuracy, per-class {P,R,F1,n}) as Fractions; class set = classes with >= 1 reference item."""
    classes = sorted(set(ref))
    per = {}
    for c in classes:
        tp = sum(1 for r, p in zip(ref, pred) if r == c and p == c)
        npred = sum(1 for p in pred if p == c)
        nref = sum(1 for r in ref if r == c)
        P = Fraction(tp, npred) if npred else Fraction(0)
        R = Fraction(tp, nref)
        F = 2 * P * R / (P + R) if P + R else Fraction(0)
        per[c] = {'P': P, 'R': R, 'F1': F, 'n': nref}
    m = sum(v['F1'] for v in per.values()) / len(classes) if classes else Fraction(0)
    acc = Fraction(sum(1 for r, p in zip(ref, pred) if r == p), len(ref)) if ref else Fraction(0)
    return m, acc, per


def round2(x):
    """Two decimals, half up, from the exact fraction (28 significant digits before rounding)."""
    return (Decimal(x.numerator) / Decimal(x.denominator)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def select_h2(scores):
    """D80 (5). scores: {'status','rulesOnly','llmOnly'} -> exact five-group macro-F1. Returns (winner, rounded)."""
    r = {k: round2(v) for k, v in scores.items()}
    top = max(r.values())
    tied = [k for k in ('status', 'rulesOnly', 'llmOnly') if r[k] == top]
    if 'llmOnly' in tied:
        return 'llmOnly', r
    if 'rulesOnly' in tied:
        return 'rulesOnly', r
    return tied[0], r


def f4(x):
    return round(float(x), 4)


def confusion(ref, pred, space):
    c = collections.Counter(zip(ref, pred))
    return {f'{r} -> {p}': n for (r, p), n in sorted(c.items())} if space else {}


def evaluate(preds, consensus, fdr_pred):
    ids = sorted(preds)
    maj = majority_label(consensus)
    forced = {i: {'majority': maj, 'status': preds[i]['status'], 'rulesOnly': preds[i]['rulesOnly'],
                  'llmOnly': preds[i]['llmOnly']['label'], 'hybridNoChecks': preds[i]['hybridNoChecks']['label'],
                  'hybrid': preds[i]['hybrid']['label']} for i in ids}
    ev = [i for i in ids if consensus[i] not in NOT_EVALUABLE]
    ref_f = [consensus[i] for i in ev]
    ref_g = [GROUP[x] for x in ref_f]
    out = {'items': len(ids), 'evaluable': len(ev), 'consensus_U': len(ids) - len(ev),
           'majority_label': maj, 'majority_note': 'in-sample development baseline: its label is computed from the same '
           'development consensus items on which it is evaluated (D80 (4))', 'methods': {}}
    group_scores = {}
    for m in METHODS:
        pf = [forced[i][m] for i in ev]
        pg = [GROUP[x] for x in pf]
        mg, ag, perg = macro(ref_g, pg)
        mf, af, perf = macro(ref_f, pf)
        group_scores[m] = mg
        out['methods'][m] = {
            'five_group': {'macro_f1': f4(mg), 'accuracy': f4(ag),
                           'per_class': {c: {k: (f4(v) if k != 'n' else v) for k, v in d.items()} for c, d in perg.items() if d['n'] >= 10},
                           'confusion': confusion(ref_g, pg, True)},
            'fine': {'macro_f1': f4(mf), 'accuracy': f4(af),
                     'per_class': {c: {k: (f4(v) if k != 'n' else v) for k, v in d.items()} for c, d in perf.items() if d['n'] >= 10}}}
    win, rounded = select_h2({k: group_scores[k] for k in ('status', 'rulesOnly', 'llmOnly')})
    out['h2_selection'] = {'scores_rounded': {k: str(v) for k, v in rounded.items()}, 'selected': win,
                           'rule': 'D80 (5): LLM only wins any tie it is in; status vs rules only -> rules only'}
    # FDR space (descriptive)
    ref_fdr = [TO_FDR.get(x, 7) for x in ref_f]
    hyb_fdr = [TO_FDR.get(forced[i]['hybrid'], 7) for i in ev]
    fdr = [fdr_pred[i] for i in ev]
    mh, ah, _ = macro(ref_fdr, hyb_fdr)
    mr, ar, _ = macro(ref_fdr, fdr)
    out['fdr_space'] = {'hybrid': {'macro_f1': f4(mh), 'accuracy': f4(ah)}, 'fdr_rules': {'macro_f1': f4(mr), 'accuracy': f4(ar)},
                        'reference_distribution': dict(sorted(collections.Counter(ref_fdr).items())),
                        'fdr_distribution': dict(sorted(collections.Counter(fdr).items()))}
    # abstention (hybrid and hybrid without checks)
    sel = {}
    evs = set(ev)
    for m in ('hybrid', 'hybridNoChecks'):
        ans = [i for i in ids if preds[i][m]['answered']]
        ans_ev = [i for i in ans if i in evs]
        u = [i for i in ids if consensus[i] in NOT_EVALUABLE]
        sel[m] = {'coverage_all': f'{len(ans)}/{len(ids)}', 'coverage_non_U': f'{len(ans_ev)}/{len(ev)}',
                  'selective_accuracy_five_group': f4(Fraction(sum(GROUP[forced[i][m]] == GROUP[consensus[i]] for i in ans_ev), len(ans_ev))) if ans_ev else None,
                  'selective_accuracy_fine': f4(Fraction(sum(forced[i][m] == consensus[i] for i in ans_ev), len(ans_ev))) if ans_ev else None,
                  'abstained_on_U': f'{sum(1 for i in u if not preds[i][m]["answered"])}/{len(u)}'}
    out['abstention'] = sel
    # decisive vs non-decisive (exploratory)
    br = {}
    for b in ('decisive', 'nondecisive'):
        sub = [i for i in ev if preds[i]['hybrid']['branch'] == b]
        br[b] = {'evaluable_items': len(sub)}
        for m in ('hybrid', win, 'llmOnly'):
            if sub:
                br[b][m] = {'five_group_accuracy': f4(Fraction(sum(GROUP[forced[i][m]] == GROUP[consensus[i]] for i in sub), len(sub))),
                            'fine_accuracy': f4(Fraction(sum(forced[i][m] == consensus[i] for i in sub), len(sub)))}
    out['decisive_breakdown_exploratory'] = br
    # D80 (7) counts and cost
    c = collections.Counter()
    cost = collections.defaultdict(list)
    for i in ids:
        r = preds[i]
        for kind in ('plain', 'verdict'):
            s = r['samples'][kind]
            if isinstance(s, list):
                for x in s:
                    c[f'samples_{kind}'] += 1
                    if x['label'] is None:
                        c[f'invalid_{kind}_{x["invalid"]}'] += 1
        c['verdict_same_as_plain'] += r['samples']['verdict'] == 'same-as-plain'
        c['fallback_c_llm_only'] += r['llmOnly']['rule'] == 'c'
        c['fallback_c_hybrid'] += r['hybrid'].get('rule') == 'c'
        c['three_way_split_plain'] += bool(r['llmOnly']['threeWaySplit'])
        c['three_way_split_verdict'] += bool(r['hybrid'].get('threeWaySplit'))
        c['decisive_labels_disagree'] += r['decisiveLabels'] > 1
        c['prompt_failing_operation_unmatched'] += not r['prompt']['failingOperationMatched']
        for cap in r['prompt']['capsApplied']:
            c[f'cap_{cap}'] += 1
        for k in ('calls', 'promptTokens', 'evalTokens', 'seconds'):
            cost[k].append(r['cost'].get(k, 0))
    out['counts'] = dict(sorted(c.items()))
    out['cost_per_item'] = {k: {'mean': round(sum(v) / len(v), 2), 'max': round(max(v), 2), 'total': round(sum(v), 2)}
                            for k, v in cost.items()}
    return out, forced


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run_dir'); ap.add_argument('--op-point', required=True); ap.add_argument('--consensus', required=True)
    ap.add_argument('--inputs', required=True); ap.add_argument('--spec', required=True); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    if not os.path.isfile(a.op_point):
        sys.exit('refused: no operating-point record (run op_point.py first)')
    with open(a.op_point, encoding='utf-8') as fh:
        op = json.load(fh)
    pred_path = os.path.join(a.run_dir, 'predictions.jsonl')
    if op.get('adopted_rule') is None or op.get('adopted_predictions_sha256') != sha_file(pred_path):
        sys.exit('refused: the predictions file is not the one the operating-point record adopted')
    preds = {}
    with open(pred_path, encoding='utf-8') as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line); preds[r['id']] = r
    with open(a.consensus, encoding='utf-8', newline='') as fh:
        consensus = {row['sheet_id']: row['agreed_primary'].strip() for row in csv.DictReader(fh)}
    if set(consensus) != set(preds):
        sys.exit(f'refused: consensus ids ({len(consensus)}) and prediction ids ({len(preds)}) differ')
    import fdr_rules as fr
    with open(a.spec, encoding='utf-8') as fh:
        spec = json.load(fh)
    ops, fields = fr.spec_operations(spec), fr.response_fields(spec)
    fdr_pred = {}
    with open(a.inputs, encoding='utf-8') as fh:
        for line in fh:
            row = json.loads(line)
            if row['id'] in preds:
                fdr_pred[row['id']] = fr.fdr_diagnose_item(row['input']['item'], ops, fields)['index']
    if set(fdr_pred) != set(preds):
        sys.exit('refused: the inputs file does not contain every predicted id')
    out, forced = evaluate(preds, consensus, fdr_pred)
    out['sources'] = {'predictions_sha256': sha_file(pred_path), 'op_point_sha256': sha_file(a.op_point),
                      'adopted_rule': op['adopted_rule'], 'consensus_sha256': sha_file(a.consensus),
                      'inputs_sha256': sha_file(a.inputs), 'spec_sha256': sha_file(a.spec)}
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'dev_eval.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(out, fh, indent=1, sort_keys=True); fh.write('\n')
    with open(os.path.join(a.out, 'dev_eval_items.csv'), 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['sheet_id', 'consensus', 'fdr', *METHODS, 'hybrid_answered', 'hybrid_branch', 'hybridNoChecks_answered'])
        for i in sorted(preds):
            w.writerow([i, consensus[i], fdr_pred[i], *[forced[i][m] for m in METHODS], preds[i]['hybrid']['answered'],
                        preds[i]['hybrid']['branch'], preds[i]['hybridNoChecks']['answered']])
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
