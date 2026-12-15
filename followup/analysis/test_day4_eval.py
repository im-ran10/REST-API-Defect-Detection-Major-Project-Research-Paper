"""Unit tests for op_point.py and dev_eval.py (synthetic predictions only; no real data, no labels of real items).
Run: python3 -m unittest -v test_day4_eval   (from followup/analysis)"""
import csv, json, os, subprocess, sys, tempfile, unittest
from fractions import Fraction
import dev_eval as de
import op_point as opp

HERE = os.path.dirname(os.path.abspath(__file__))
IDS = [f'S{i:04d}' for i in range(1, 61)]


def pred(i, answered=True, branch='nondecisive', label='R1', llm='R1', status='R1', rules='R1', nc=None):
    return {'id': i, 'status': status, 'rulesOnly': rules, 'decisiveRule': None, 'decisiveLabels': 0,
            'sc': {'findings': []},
            'samples': {'plain': [{'seed': s, 'label': llm} for s in (1, 2, 3)], 'verdict': 'same-as-plain'},
            'llmOnly': {'label': llm, 'rule': 'a', 'threeWaySplit': False},
            'hybridNoChecks': {'label': llm, 'answered': answered if nc is None else nc},
            'hybrid': {'label': label, 'answered': answered, 'branch': branch, 'rule': 'a', 'threeWaySplit': False},
            'prompt': {'capsApplied': [], 'failingOperationMatched': True, 'specOperations': 1, 'specOperationsOmitted': 0,
                       'verdictBlock': False},
            'cost': {'calls': 3, 'cacheHits': 0, 'promptTokens': 3000, 'evalTokens': 300, 'seconds': 9.0}}


def write_run(d, answered_n, adjust='NONE', extra=None, change_label=False):
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'predictions.jsonl'), 'w', encoding='utf-8') as fh:
        for k, i in enumerate(IDS):
            p = pred(i, answered=k < answered_n, label='A1' if change_label and k == 0 else 'R1')
            fh.write(json.dumps(p) + '\n')
    m = {'adjust': adjust, 'inputsSha256': 'i', 'specSha256': 's', 'model': 'm', 'modelDigest': 'd', 'guideSha256': 'g',
         'systemPromptSha256': 'p', 'schemaSha256': 'x', **(extra or {})}
    with open(os.path.join(d, 'manifest.json'), 'w', encoding='utf-8') as fh:
        json.dump(m, fh)
    return d


class OpPoint(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.ids = os.path.join(self.d, 'ids.txt')
        with open(self.ids, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(IDS) + '\n')

    def cli(self, run, cand=None):
        out = os.path.join(self.d, 'op.json')
        args = [sys.executable, os.path.join(HERE, 'op_point.py'), run, '--ids', self.ids, '--out', out]
        if cand:
            args += ['--candidate-run', cand]
        r = subprocess.run(args, capture_output=True, text=True, cwd=HERE)
        rec = None
        if os.path.exists(out) and r.returncode == 0:
            with open(out, encoding='utf-8') as fh:
                rec = json.load(fh)
        return r, rec

    def test_distance_exact_boundaries(self):
        self.assertEqual(opp.distance(Fraction(18, 60)), 0)
        self.assertEqual(opp.distance(Fraction(54, 60)), 0)
        self.assertEqual(opp.distance(Fraction(17, 60)), Fraction(1, 60))
        self.assertEqual(opp.distance(Fraction(55, 60)), Fraction(1, 60))
        self.assertEqual(opp.candidate_for(Fraction(17, 60)), 'A1')
        self.assertEqual(opp.candidate_for(Fraction(55, 60)), 'A2')
        self.assertEqual(opp.candidate_for(Fraction(30, 60)), 'NONE')

    def test_in_range_adopts_default_and_refuses_any_candidate_run(self):
        r, rec = self.cli(write_run(os.path.join(self.d, 'r0'), 30))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((rec['candidate'], rec['adopted_rule'], rec['range_met']), ('NONE', 'NONE', True))
        self.assertEqual(rec['adopted_predictions_sha256'], rec['default_run']['predictions_sha256'])
        r, _ = self.cli(os.path.join(self.d, 'r0'), write_run(os.path.join(self.d, 'r1'), 30, 'A1'))
        self.assertNotEqual(r.returncode, 0)

    def test_low_coverage_names_A1_then_adopts_on_reaching_the_range(self):
        r0 = write_run(os.path.join(self.d, 'r0'), 10)
        r, rec = self.cli(r0)
        self.assertEqual((rec['candidate'], rec['adopted_rule']), ('A1', None))
        self.assertIn('NEXT', r.stdout)
        r, rec = self.cli(r0, write_run(os.path.join(self.d, 'r1'), 25, 'A1'))
        self.assertEqual((rec['adopted_rule'], rec['range_met']), ('A1', True))
        self.assertEqual(rec['adopted_predictions_sha256'], rec['candidate_run']['predictions_sha256'])

    def test_strictly_smaller_distance_needed(self):
        r0 = write_run(os.path.join(self.d, 'r0'), 17)                       # d = 1/60
        _, rec = self.cli(r0, write_run(os.path.join(self.d, 'eq'), 55, 'A1'))   # overshoot, d = 1/60: equal -> keep default
        self.assertEqual((rec['adopted_rule'], rec['range_met']), ('NONE', False))
        _, rec = self.cli(r0, write_run(os.path.join(self.d, 'far'), 57, 'A1'))
        self.assertEqual(rec['adopted_rule'], 'NONE')
        r0 = write_run(os.path.join(self.d, 'low'), 5)                       # d = 13/60
        _, rec = self.cli(r0, write_run(os.path.join(self.d, 'closer'), 12, 'A1'))
        self.assertEqual((rec['adopted_rule'], rec['range_met']), ('A1', False))

    def test_high_coverage_names_A2(self):
        _, rec = self.cli(write_run(os.path.join(self.d, 'r0'), 58))
        self.assertEqual(rec['candidate'], 'A2')

    def test_refusals(self):
        r0 = write_run(os.path.join(self.d, 'r0'), 10)
        self.assertNotEqual(self.cli(r0, write_run(os.path.join(self.d, 'a2'), 25, 'A2'))[0].returncode, 0)    # wrong candidate
        self.assertNotEqual(self.cli(r0, write_run(os.path.join(self.d, 'm'), 25, 'A1', {'model': 'other'}))[0].returncode, 0)
        self.assertNotEqual(self.cli(r0, write_run(os.path.join(self.d, 'lab'), 25, 'A1', change_label=True))[0].returncode, 0)
        self.assertNotEqual(self.cli(write_run(os.path.join(self.d, 'adj'), 30, 'A1'))[0].returncode, 0)        # first run adjusted
        with open(self.ids, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(IDS[:59]) + '\n')
        self.assertNotEqual(self.cli(r0)[0].returncode, 0)                                                     # id set differs


class DevEval(unittest.TestCase):
    def test_majority_sort_key(self):
        c = {f'S{i}': l for i, l in enumerate(['R1', 'R1', 'A2', 'A2', 'R3a', 'U'])}
        self.assertEqual(de.majority_label(c), 'R1')               # tie on count; Request group larger
        c = {f'S{i}': l for i, l in enumerate(['A1', 'A1', 'A2', 'R1', 'R1', 'R3a'])}
        self.assertEqual(de.majority_label(c), 'A1')               # tie on count and group size; ASCII order
        c = {f'S{i}': l for i, l in enumerate(['S1', 'S1', 'S1', 'R1', 'R2'])}
        self.assertEqual(de.majority_label(c), 'S1')               # count first

    def test_macro_f1_and_zero_when_undefined(self):
        m, acc, per = de.macro(['a', 'a', 'b', 'b'], ['a', 'a', 'a', 'c'])
        self.assertEqual(per['a']['P'], Fraction(2, 3)); self.assertEqual(per['a']['R'], 1)
        self.assertEqual(per['b']['F1'], 0)
        self.assertEqual(m, (Fraction(4, 5) + 0) / 2)
        self.assertEqual(acc, Fraction(1, 2))
        self.assertNotIn('c', per)                                   # class set = reference classes

    def test_h2_tie_order(self):
        self.assertEqual(de.select_h2({'status': Fraction(1, 2), 'rulesOnly': Fraction(1, 2), 'llmOnly': Fraction(1, 2)})[0], 'llmOnly')
        self.assertEqual(de.select_h2({'status': Fraction(501, 1000), 'rulesOnly': Fraction(5, 10), 'llmOnly': Fraction(4, 10)})[0], 'rulesOnly')
        self.assertEqual(de.select_h2({'status': Fraction(7, 10), 'rulesOnly': Fraction(5, 10), 'llmOnly': Fraction(4, 10)})[0], 'status')
        self.assertEqual(de.select_h2({'status': Fraction(1, 2), 'rulesOnly': Fraction(1, 2), 'llmOnly': Fraction(6, 10)})[0], 'llmOnly')
        self.assertEqual(str(de.round2(Fraction(5, 1000))), '0.01')    # half up
        self.assertEqual(str(de.round2(Fraction(4999, 1000000))), '0.00')

    def test_evaluate_counts_coverage_and_in_sample_note(self):
        preds = {i: pred(i, answered=k % 2 == 0, label='R1' if k < 40 else 'A2', llm='R1', status='A1', rules='A1')
                 for k, i in enumerate(IDS)}
        cons = {i: ('R1' if k < 30 else 'A2') for k, i in enumerate(IDS)}
        cons[IDS[59]] = 'U'
        out, forced = de.evaluate(preds, cons, {i: 1 for i in IDS})
        self.assertEqual((out['items'], out['evaluable'], out['consensus_U']), (60, 59, 1))
        self.assertEqual(out['majority_label'], 'R1')
        self.assertIn('in-sample', out['majority_note'])
        self.assertEqual(out['methods']['llmOnly']['five_group']['accuracy'], round(30 / 59, 4))
        self.assertEqual(out['abstention']['hybrid']['coverage_all'], '30/60')
        self.assertEqual(out['abstention']['hybrid']['abstained_on_U'], '1/1')
        self.assertEqual(out['h2_selection']['selected'], 'llmOnly')
        self.assertEqual(out['counts']['samples_plain'], 180)
        self.assertEqual(out['cost_per_item']['calls']['mean'], 3)

    def test_refuses_without_or_with_a_different_op_point(self):
        d = tempfile.mkdtemp()
        write_run(os.path.join(d, 'r0'), 30)
        args = [sys.executable, os.path.join(HERE, 'dev_eval.py'), os.path.join(d, 'r0'), '--op-point', os.path.join(d, 'none.json'),
                '--consensus', 'x', '--inputs', 'x', '--spec', 'x', '--out', os.path.join(d, 'o')]
        r = subprocess.run(args, capture_output=True, text=True, cwd=HERE)
        self.assertNotEqual(r.returncode, 0); self.assertIn('no operating-point record', r.stderr)
        with open(os.path.join(d, 'op.json'), 'w', encoding='utf-8') as fh:
            json.dump({'adopted_rule': 'NONE', 'adopted_predictions_sha256': '0' * 64}, fh)
        args[4] = os.path.join(d, 'op.json')
        r = subprocess.run(args, capture_output=True, text=True, cwd=HERE)
        self.assertNotEqual(r.returncode, 0); self.assertIn('not the one the operating-point record adopted', r.stderr)
        with open(os.path.join(d, 'op.json'), 'w', encoding='utf-8') as fh:
            json.dump({'adopted_rule': None}, fh)
        r = subprocess.run(args, capture_output=True, text=True, cwd=HERE)
        self.assertNotEqual(r.returncode, 0)

    def test_end_to_end_with_op_point_record(self):
        import authored_assertions as aa
        from test_evidence import CTX, test
        from test_authored_assertions import CATALOGUES, STATUS_IN, record, suite
        d = tempfile.mkdtemp()
        calls = os.path.join(d, 'calls.jsonl')
        with open(calls, 'w', encoding='utf-8') as fh:
            fh.write(json.dumps(record(suite([[STATUS_IN]]))) + '\n')
        di = aa.diagnosis_input(CTX, test(), CATALOGUES, aa.load_calls(calls))
        inputs = os.path.join(d, 'diag_inputs.jsonl')
        with open(inputs, 'w', encoding='utf-8') as fh:
            for i in IDS:
                fh.write(json.dumps({'id': i, 'input': di}) + '\n')
        spec = os.path.join(d, 'spec.json')
        with open(spec, 'w', encoding='utf-8') as fh:
            json.dump({'swagger': '2.0', 'basePath': '/api/index.php', 'paths': {'/contacts/{id}': {'delete': {'responses': {'200': {'description': 'ok'}}}}}}, fh)
        cons = os.path.join(d, 'consensus.csv')
        with open(cons, 'w', encoding='utf-8', newline='') as fh:
            w = csv.writer(fh); w.writerow(['sheet_id', 'agreed_primary'])
            for k, i in enumerate(IDS):
                w.writerow([i, 'R4' if k < 50 else 'A1'])
        run = write_run(os.path.join(d, 'r0'), 30)
        ids = os.path.join(d, 'ids.txt')
        with open(ids, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(IDS) + '\n')
        op = os.path.join(d, 'op.json')
        subprocess.run([sys.executable, os.path.join(HERE, 'op_point.py'), run, '--ids', ids, '--out', op], check=True,
                       capture_output=True, cwd=HERE)
        r = subprocess.run([sys.executable, os.path.join(HERE, 'dev_eval.py'), run, '--op-point', op, '--consensus', cons,
                            '--inputs', inputs, '--spec', spec, '--out', os.path.join(d, 'o')], capture_output=True, text=True, cwd=HERE)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(d, 'o', 'dev_eval.json'), encoding='utf-8') as fh:
            out = json.load(fh)
        self.assertEqual(out['fdr_space']['fdr_distribution'], {'1': 60})        # 404 'Not Found' -> FDR category 1
        self.assertEqual(out['majority_label'], 'R4')
        self.assertEqual(out['sources']['adopted_rule'], 'NONE')
        with open(os.path.join(d, 'o', 'dev_eval_items.csv'), encoding='utf-8') as fh:
            self.assertEqual(len(fh.read().splitlines()), 61)


if __name__ == '__main__':
    unittest.main()
