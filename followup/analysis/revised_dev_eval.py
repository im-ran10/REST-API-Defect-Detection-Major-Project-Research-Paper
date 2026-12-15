"""D81 (Option G): the one development evaluation of the hybrid with the corrected (scope-qualified) provenance gloss.

Development data only. Reported next to E134 (the original hybrid, "hybrid-v0"), which is NOT re-run and NOT changed.

What the revised run must be (checked; any failure refuses the evaluation):
  - one run of `restdd.cli.Diagnose --pv-rendering scoped --adjust none` on the same 60 development items, into a NEW
    directory, with the default run's `cache/` directory copied in first (so every prompt that did not change is a
    cache hit and returns the identical sample);
  - same inputs, specification, model and digest, guide, system prompt, schema, options, seeds and adjust as the
    E134 run; `pvRendering` = SCOPED; not dirty;
  - the E134 run is the one `op_point.json` adopted (by SHA-256);
  - everything the correction cannot change is identical, item by item: SC summary, status-code heuristic, rules
    only, every plain sample (label and reason), LLM only, hybrid without checks, decisive fields, branch.
So the only possible differences are the verdict samples of items whose verdict prompt changed.

Usage (from followup/analysis):
  python3 revised_dev_eval.py <v0_run_dir> <revised_run_dir> --op-point op_point.json \
      --consensus ../labels/dev-consensus-v2/consensus_dev60.csv --inputs <diag_inputs.jsonl> --spec <spec.json> --out <dir>
Writes <out>/revised_dev_eval.json (aggregates) and <out>/revised_dev_eval_items.csv (development items only).

Reported (pre-stated in D81 before the run; nothing here is tuned on its output):
  - every D80 method on the 60 items with metrics exactly as dev_eval.py computes them, hybrid-v0 (E134) and the
    revised hybrid side by side: five-group and fine forced-label macro-F1 and accuracy, per-class (n >= 10),
    five-group confusion, coverage and selective accuracy;
  - which items' verdict prompts changed (new LLM calls) and every label change hybrid-v0 -> revised (fine, group,
    answered), with right/wrong against the consensus; group changes LLM only -> revised hybrid (E136 found 10 for v0);
  - exact two-sided sign (McNemar) tests on five-group correctness, revised vs hybrid-v0 and revised vs LLM only
    (exploratory; development set; the correction was identified after E134, so these numbers are not evidence of
    improvement);
  - cost: the revised run's cost per item as in E134, and the new calls only.
"weaker" (owner's point 5) is defined in advance as: revised hybrid five-group forced-label macro-F1 below LLM only's
on these 60 items.
"""
import argparse, collections, csv, json, os, sys
from fractions import Fraction
from math import comb

import dev_eval as de

SAME_RUN_KEYS = ('inputsSha256', 'specSha256', 'model', 'modelDigest', 'guideSha256', 'systemPromptSha256', 'schemaSha256',
                 'options', 'seeds', 'adjust')
UNCHANGEABLE = ('sc', 'status', 'rulesOnly', 'llmOnly', 'hybridNoChecks', 'decisiveRule', 'decisiveLabels')


def refuse(msg):
    sys.exit('refused: ' + msg)


def load(run_dir):
    with open(os.path.join(run_dir, 'manifest.json'), encoding='utf-8') as fh:
        manifest = json.load(fh)
    preds = {}
    with open(os.path.join(run_dir, 'predictions.jsonl'), encoding='utf-8') as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                preds[r['id']] = r
    return manifest, preds


def plain_key(r):
    return [(x.get('seed'), x.get('label'), x.get('reason'), x.get('invalid')) for x in r['samples']['plain']]


def check_pair(m0, p0, m1, p1):
    """Refuses unless the revised run differs from v0 only where the corrected gloss can make it differ."""
    for k in SAME_RUN_KEYS:
        if m0.get(k) != m1.get(k):
            refuse(f'manifest field {k} differs between the v0 and the revised run')
    if m1.get('pvRendering') != 'SCOPED':
        refuse('the revised run is not a --pv-rendering scoped run')
    if m0.get('pvRendering') not in (None, 'V0'):
        refuse('the v0 run is not an original-rendering run')
    if m1.get('adjust') != 'NONE':
        refuse('the adopted operating point is the default (adjust NONE)')
    if m1.get('gitDirty') is not False:
        refuse('the revised run was made from a dirty working tree')
    if set(p0) != set(p1):
        refuse('the two runs do not cover the same items')
    for i in sorted(p0):
        a, b = p0[i], p1[i]
        for k in UNCHANGEABLE:
            if a.get(k) != b.get(k):
                refuse(f'{k} differs for an item; the correction cannot change it (was the cache copied in?)')
        if plain_key(a) != plain_key(b):
            refuse('a plain sample differs for an item (was the default run\'s cache copied in?)')
        if a['hybrid']['branch'] != b['hybrid']['branch']:
            refuse('a hybrid branch differs for an item')
        if a['prompt'].get('verdictBlock') != b['prompt'].get('verdictBlock'):
            refuse('the presence of the verdict block differs for an item')


def verdict_changed(r):
    """True iff the item's verdict prompt was new in this run (any verdict sample drawn, not read from the cache)."""
    v = r['samples']['verdict']
    return isinstance(v, list) and any(not x.get('fromCache', False) for x in v)


def sign_test(b, c):
    """Exact two-sided binomial test on the discordant pairs (b, c); p = 1 when there are none."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = 2 * sum(comb(n, j) for j in range(k + 1)) / 2 ** n
    return min(1.0, p)


def compare(p0, p1, consensus):
    ev = [i for i in sorted(p1) if consensus[i] not in de.NOT_EVALUABLE]
    G = de.GROUP
    out = {'items': len(p1), 'evaluable': len(ev)}
    changed_prompt = {i for i in p1 if verdict_changed(p1[i])}
    out['verdict_prompt_changed_items'] = len(changed_prompt)
    out['verdict_prompt_unchanged_items_with_block'] = sum(1 for i in p1 if isinstance(p1[i]['samples']['verdict'], list)
                                                           and i not in changed_prompt)
    fine_changes, group_changes, ans_changes = [], [], collections.Counter()
    for i in sorted(p1):
        a, b = p0[i]['hybrid'], p1[i]['hybrid']
        if a['label'] != b['label']:
            fine_changes.append(i)
            if i not in changed_prompt:
                refuse('a hybrid label changed on an item whose verdict prompt did not change')
            if G[a['label']] != G[b['label']]:
                group_changes.append(i)
        if a['answered'] != b['answered']:
            ans_changes[f"{'answered' if a['answered'] else 'abstained'} -> {'answered' if b['answered'] else 'abstained'}"] += 1
    trans = collections.Counter(f"{G[p0[i]['hybrid']['label']]} -> {G[p1[i]['hybrid']['label']]}" for i in group_changes)

    def correctness(ids, old, new, space):
        c = collections.Counter()
        for i in ids:
            if consensus[i] in de.NOT_EVALUABLE:
                c['not evaluable'] += 1
                continue
            ref = consensus[i] if space == 'fine' else G[consensus[i]]
            o = old(i) if space == 'fine' else G[old(i)]
            n = new(i) if space == 'fine' else G[new(i)]
            c[f"{'right' if o == ref else 'wrong'} -> {'right' if n == ref else 'wrong'}"] += 1
        return dict(sorted(c.items()))

    v0 = lambda i: p0[i]['hybrid']['label']
    rv = lambda i: p1[i]['hybrid']['label']
    llm = lambda i: p1[i]['llmOnly']['label']
    out['hybrid_v0_to_revised'] = {
        'fine_label_changes': len(fine_changes), 'group_changes': len(group_changes),
        'group_transitions': dict(sorted(trans.items())),
        'fine_correctness_of_fine_changes': correctness(fine_changes, v0, rv, 'fine'),
        'group_correctness_of_group_changes': correctness(group_changes, v0, rv, 'group'),
        'answered_changes': dict(sorted(ans_changes.items()))}
    llm_changes = [i for i in sorted(p1) if G[llm(i)] != G[rv(i)]]
    out['llm_only_to_revised_group_changes'] = {
        'n': len(llm_changes),
        'transitions': dict(sorted(collections.Counter(f'{G[llm(i)]} -> {G[rv(i)]}' for i in llm_changes).items())),
        'correctness': correctness(llm_changes, llm, rv, 'group')}
    llm_changes_v0 = [i for i in sorted(p1) if G[llm(i)] != G[v0(i)]]
    out['llm_only_to_v0_group_changes'] = {'n': len(llm_changes_v0), 'correctness': correctness(llm_changes_v0, llm, v0, 'group')}

    def mcnemar(x, y):
        rx = [G[x(i)] == G[consensus[i]] for i in ev]
        ry = [G[y(i)] == G[consensus[i]] for i in ev]
        b = sum(1 for p, q in zip(rx, ry) if p and not q)
        c = sum(1 for p, q in zip(rx, ry) if q and not p)
        return {'only_first_right': b, 'only_second_right': c, 'p_two_sided_exact': round(sign_test(b, c), 4)}
    out['exploratory_sign_tests_five_group_correctness'] = {
        'revised_vs_hybrid_v0': mcnemar(rv, v0), 'revised_vs_llm_only': mcnemar(rv, llm),
        'note': 'exploratory; development set; correction identified after E134, so not evidence of improvement'}
    return out, changed_prompt


def cost(p1):
    per = collections.defaultdict(list)
    new = collections.Counter()
    for r in p1.values():
        for k in ('calls', 'cacheHits', 'promptTokens', 'evalTokens', 'seconds'):
            per[k].append(r['cost'].get(k, 0))
        for kind in ('plain', 'verdict'):
            s = r['samples'][kind]
            if isinstance(s, list):
                for x in s:
                    if not x.get('fromCache', False):
                        new['calls'] += 1
                        new['promptTokens'] += x.get('promptTokens', 0)
                        new['evalTokens'] += x.get('evalTokens', 0)
                        new['seconds'] += x.get('seconds', 0)
    return ({k: {'mean': round(sum(v) / len(v), 2), 'max': round(max(v), 2), 'total': round(sum(v), 2)} for k, v in per.items()},
            {k: round(v, 2) for k, v in new.items()})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('v0_run'); ap.add_argument('revised_run')
    ap.add_argument('--op-point', required=True); ap.add_argument('--consensus', required=True)
    ap.add_argument('--inputs', required=True); ap.add_argument('--spec', required=True); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    if os.path.abspath(a.v0_run) == os.path.abspath(a.revised_run):
        refuse('the revised run must be in its own directory')
    with open(a.op_point, encoding='utf-8') as fh:
        op = json.load(fh)
    v0_pred = os.path.join(a.v0_run, 'predictions.jsonl')
    if op.get('adopted_rule') is None or op.get('adopted_predictions_sha256') != de.sha_file(v0_pred):
        refuse('the v0 run is not the run the operating-point record adopted (E134)')
    m0, p0 = load(a.v0_run)
    m1, p1 = load(a.revised_run)
    check_pair(m0, p0, m1, p1)
    with open(a.consensus, encoding='utf-8', newline='') as fh:
        consensus = {row['sheet_id']: row['agreed_primary'].strip() for row in csv.DictReader(fh)}
    if set(consensus) != set(p1):
        refuse(f'consensus ids ({len(consensus)}) and prediction ids ({len(p1)}) differ')
    import fdr_rules as fr
    with open(a.spec, encoding='utf-8') as fh:
        spec = json.load(fh)
    ops, fields = fr.spec_operations(spec), fr.response_fields(spec)
    fdr_pred = {}
    with open(a.inputs, encoding='utf-8') as fh:
        for line in fh:
            row = json.loads(line)
            if row['id'] in p1:
                fdr_pred[row['id']] = fr.fdr_diagnose_item(row['input']['item'], ops, fields)['index']
    if set(fdr_pred) != set(p1):
        refuse('the inputs file does not contain every predicted id')

    ev0, forced0 = de.evaluate(p0, consensus, fdr_pred)
    ev1, forced1 = de.evaluate(p1, consensus, fdr_pred)
    for m in ('majority', 'status', 'rulesOnly', 'llmOnly', 'hybridNoChecks'):
        if ev0['methods'][m] != ev1['methods'][m]:
            refuse(f'{m} metrics differ between the runs; they cannot')
    methods = {m: ev1['methods'][m] for m in ('majority', 'status', 'rulesOnly', 'llmOnly', 'hybridNoChecks')}
    methods['hybrid_v0_E134'] = ev0['methods']['hybrid']
    methods['hybrid_revised'] = ev1['methods']['hybrid']
    out = {'methods': methods,
           'abstention': {'hybrid_v0_E134': ev0['abstention']['hybrid'], 'hybrid_revised': ev1['abstention']['hybrid'],
                          'hybridNoChecks': ev1['abstention']['hybridNoChecks']},
           'fdr_space': {'hybrid_v0_E134': ev0['fdr_space']['hybrid'], 'hybrid_revised': ev1['fdr_space']['hybrid'],
                         'fdr_rules': ev1['fdr_space']['fdr_rules']},
           'h2_selection_unchanged': ev1['h2_selection'],
           'counts_revised': ev1['counts'],
           'weaker_than_llm_only': methods['hybrid_revised']['five_group']['macro_f1'] < methods['llmOnly']['five_group']['macro_f1']}
    cmp, changed = compare(p0, p1, consensus)
    out['changes'] = cmp
    out['cost_per_item_revised_run'], out['cost_new_calls_only'] = cost(p1)
    out['sources'] = {'v0_predictions_sha256': de.sha_file(v0_pred),
                      'revised_predictions_sha256': de.sha_file(os.path.join(a.revised_run, 'predictions.jsonl')),
                      'revised_manifest_sha256': de.sha_file(os.path.join(a.revised_run, 'manifest.json')),
                      'revised_git_commit': m1.get('gitCommit'), 'op_point_sha256': de.sha_file(a.op_point),
                      'consensus_sha256': de.sha_file(a.consensus), 'inputs_sha256': de.sha_file(a.inputs),
                      'spec_sha256': de.sha_file(a.spec)}
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, 'revised_dev_eval.json'), 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(out, fh, indent=1, sort_keys=True); fh.write('\n')
    with open(os.path.join(a.out, 'revised_dev_eval_items.csv'), 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(['sheet_id', 'consensus', 'llmOnly', 'hybrid_v0', 'hybrid_revised', 'v0_answered', 'revised_answered',
                    'verdict_prompt_changed'])
        for i in sorted(p1):
            w.writerow([i, consensus[i], forced1[i]['llmOnly'], forced0[i]['hybrid'], forced1[i]['hybrid'],
                        p0[i]['hybrid']['answered'], p1[i]['hybrid']['answered'], i in changed])
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
