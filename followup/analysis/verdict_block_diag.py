"""Development-only diagnostic of the SC/PV verdict block (freeze-readiness note option B; E134 follow-up).

Question: why is the hybrid (verdict prompt) worse than LLM only (plain prompt) on the 60 development items, when the
two prompts differ only by the verdict block (no decisive item on the 60, E132)?

Hypothesis H-PV (stated before this script was run; Claude, 15 Dec 2026). For a status anchor, PV tags the expected
status code UNGROUNDED almost always, because a status code's natural source (the responses the specification documents
for the operation) is not a PV source (protocol 4.5 PV row; D78 #11). The prompt renders the tag with a fixed gloss
"not found in ... the specification's enum/example/default values ...", although the engine searches spec values only
for body anchors. Read against guide v2 A1 ("the expected status code is not supported by the evidence"), the line
reads as A1 evidence and pulls items whose request is at fault (step 2 of the guide) into the Assertion group.
H-PV predicts: (P1) the excess moves into Assertion are concentrated in items whose block holds an UNGROUNDED status
literal; (P2) most of those moves are wrong against the consensus; (P3) the verdict-prompt reasons of the moved items
cite the provenance line far more often than other items; (P4) most UNGROUNDED status literals are explicitly
documented for the matched operation (the absence claim is false in substance).
H-PV is refuted if the moves are spread evenly over block categories, or are mostly right against the consensus.

Output: aggregate counts only (no item ID, label of an item, or reason text). Development data only: refuses unless the
predictions, inputs and consensus hold exactly the same 60 sheet IDs.

Usage (from followup/analysis):
  python3 verdict_block_diag.py <run_dir> --inputs <diag_inputs.jsonl> \
      --consensus ../labels/dev-consensus-v2/consensus_dev60.csv --spec <spec.json> [--out <file.json>]
"""
import argparse, collections, csv, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'fdr'))
import fdr_rules as fr  # noqa: E402

GROUP = {'R1': 'Request', 'R2': 'Request', 'R3a': 'Request', 'R3b': 'Request', 'R4': 'Request', 'R5': 'Request',
         'A1': 'Assertion', 'A2': 'Assertion', 'A3': 'Assertion', 'S1': 'API', 'S2': 'Server', 'E1': 'Environment'}
CITES_PV = re.compile(r'ungrounded|provenance|not found in the test|not found in .{0,40}specification', re.I)
NOT_EVALUABLE = {'U', 'U-disagree', ''}


def sha_file(path):
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def anchor_of(inp):
    """(type, op, expected value) of the marked assertion; ('extraction', None, None) for a setup error."""
    m = inp['item'].get('marked') or {}
    if m.get('kind') != 'assertion':
        return 'extraction', None, None
    for s in (inp['authored'].get('steps') or []):
        if s.get('step') == m.get('step'):
            for a in s.get('assertions') or []:
                if a.get('index') == m.get('assertion') - 1:
                    return a.get('type'), a.get('op'), a.get('value')
    raise ValueError('marked assertion not found in authored assertions')


def failing_request(inp):
    step = (inp['item'].get('marked') or {}).get('step')
    for s in inp['item'].get('steps') or []:
        if s.get('step') == step:
            return s.get('request') or {}
    raise ValueError('marked step not found')


def status_doc(spec, ops, req, codes):
    """'explicit' if every expected code is an explicit response of the matched operation; 'range_or_default' if all are
    covered only with a range/default; 'partly' if some are; 'none'; 'no_operation' if the route is unmatched."""
    op, _, _ = fr.route_match(req.get('method', ''), req.get('url', ''), ops, '')
    if op is None:
        return 'no_operation'
    resp = (spec['paths'][op[1]].get(op[0].lower()) or {}).get('responses') or {}
    keys = {str(k).upper() for k in resp}
    kinds = []
    for c in codes:
        c = str(c)
        if c in keys:
            kinds.append('explicit')
        elif (c[:1] + 'XX') in keys or 'DEFAULT' in keys:
            kinds.append('range_or_default')
        else:
            kinds.append('none')
    if all(k == 'explicit' for k in kinds):
        return 'explicit'
    if all(k == 'none' for k in kinds):
        return 'none'
    if all(k != 'none' for k in kinds):
        return 'range_or_default'
    return 'partly'


def majority(labels):
    c = collections.Counter(x for x in labels if x)
    return c.most_common(1)[0][0] if c else None


def category(pred, atype):
    sc = pred.get('sc') or {}
    ug = sc.get('provenanceUngrounded', 0) > 0
    if not (pred.get('prompt') or {}).get('verdictBlock'):
        return 'no_block'
    if ug and atype == 'status':
        return 'ug_status_literal'
    if ug:
        return 'ug_value_literal'
    return 'findings_or_grounded_pv_only'


def analyse(preds, inputs, consensus, spec):
    ops = fr.spec_operations(spec)
    cat_n = collections.Counter()
    trans = collections.defaultdict(collections.Counter)       # category -> "llmGroup->hybridGroup" (changed only)
    vs_cons = collections.defaultdict(collections.Counter)     # category -> outcome of a group change
    fine_to = collections.defaultdict(collections.Counter)     # category -> hybrid fine label of a group change
    cite = collections.defaultdict(lambda: [0, 0])             # moved-into-Assertion vs other: [items citing, items]
    cite_samples = collections.Counter()
    doc = collections.Counter()
    gloss = collections.Counter()
    anchors = collections.Counter()
    for i in sorted(preds):
        p, inp, cons = preds[i], inputs[i], consensus[i]
        atype, _, value = anchor_of(inp)
        anchors[atype] += 1
        cat = category(p, atype)
        cat_n[cat] += 1
        ug = (p.get('sc') or {}).get('provenanceUngrounded', 0)
        if ug:
            gloss['items_with_ungrounded'] += 1
            if atype != 'body':
                gloss['ungrounded_where_gloss_claims_unperformed_spec_search'] += 1
        if atype == 'status' and value is not None:
            codes = value if isinstance(value, list) else [value]
            d = status_doc(spec, ops, failing_request(inp), codes)
            doc[('ungrounded_' if ug else 'not_ungrounded_') + d] += 1
        llm, hyb = p['llmOnly']['label'], p['hybrid']['label']
        gl, gh = GROUP[llm], GROUP[hyb]
        moved_to_a = gl != 'Assertion' and gh == 'Assertion'
        v = (p.get('samples') or {}).get('verdict')
        vreasons = [s.get('reason') or '' for s in v] if isinstance(v, list) else []
        n_cite = sum(1 for r in vreasons if CITES_PV.search(r))
        cite_samples['verdict_samples'] += len(vreasons)
        cite_samples['verdict_samples_citing_pv'] += n_cite
        plain = (p.get('samples') or {}).get('plain') or []
        cite_samples['plain_samples'] += len(plain)
        cite_samples['plain_samples_matching_pattern'] += sum(1 for s in plain if CITES_PV.search(s.get('reason') or ''))
        key = 'moved_into_assertion' if moved_to_a else 'other_with_block' if isinstance(v, list) else 'no_block'
        cite[key][1] += 1
        cite[key][0] += 1 if n_cite else 0
        if gl != gh:
            trans[cat][f'{gl}->{gh}'] += 1
            fine_to[cat][hyb] += 1
            if cons in NOT_EVALUABLE:
                vs_cons[cat]['consensus_U'] += 1
            else:
                gc = GROUP[cons]
                vs_cons[cat]['llm_only_right' if gc == gl else 'hybrid_right' if gc == gh else 'neither_right'] += 1
    return {'items': len(preds), 'anchor_types': dict(anchors), 'block_category_items': dict(cat_n),
            'group_changes_llm_only_to_hybrid': {k: dict(v) for k, v in trans.items()},
            'group_changes_vs_consensus': {k: dict(v) for k, v in vs_cons.items()},
            'group_changes_hybrid_fine_label': {k: dict(v) for k, v in fine_to.items()},
            'items_with_verdict_reason_citing_pv': {k: {'citing': v[0], 'items': v[1]} for k, v in cite.items()},
            'samples_citing_pv': dict(cite_samples),
            'status_anchor_expected_code_documentation': dict(doc),
            'gloss_accuracy': dict(gloss)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run_dir'); ap.add_argument('--inputs', required=True); ap.add_argument('--consensus', required=True)
    ap.add_argument('--spec', required=True); ap.add_argument('--out')
    a = ap.parse_args()
    pred_path = os.path.join(a.run_dir, 'predictions.jsonl')
    with open(pred_path, encoding='utf-8') as fh:
        preds = {r['id']: r for r in (json.loads(x) for x in fh if x.strip())}
    with open(a.consensus, encoding='utf-8', newline='') as fh:
        consensus = {row['sheet_id']: row['agreed_primary'].strip() for row in csv.DictReader(fh)}
    if set(preds) != set(consensus) or len(preds) != 60:
        sys.exit(f'refused: predictions ({len(preds)}) and development consensus ({len(consensus)}) ids differ')
    inputs = {}
    with open(a.inputs, encoding='utf-8') as fh:
        for line in fh:
            if line.strip():
                r = json.loads(line)
                if r['id'] in preds:
                    inputs[r['id']] = r['input']
    if set(inputs) != set(preds):
        sys.exit('refused: the inputs file does not contain every development id')
    with open(a.spec, encoding='utf-8') as fh:
        spec = json.load(fh)
    out = analyse(preds, inputs, consensus, spec)
    out['sources'] = {'predictions_sha256': sha_file(pred_path), 'inputs_sha256': sha_file(a.inputs),
                      'consensus_sha256': sha_file(a.consensus), 'spec_sha256': sha_file(a.spec)}
    text = json.dumps(out, indent=1, sort_keys=True)
    if a.out:
        with open(a.out, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(text + '\n')
    print(text)


if __name__ == '__main__':
    main()
