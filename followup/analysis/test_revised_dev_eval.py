"""Unit tests for revised_dev_eval.py (D81; synthetic predictions only; no real data).
Run: python3 -m unittest -v test_revised_dev_eval   (from followup/analysis)"""
import copy, unittest
import revised_dev_eval as rde
from test_day4_eval import IDS, pred

MANIFEST = {'inputsSha256': 'i', 'specSha256': 's', 'model': 'm', 'modelDigest': 'd', 'guideSha256': 'g',
            'systemPromptSha256': 'p', 'schemaSha256': 'x', 'options': {'t': 0.7}, 'seeds': '[1, 2, 3]', 'adjust': 'NONE',
            'gitDirty': False}


def runs():
    p0 = {}
    for i in IDS:
        r = pred(i)
        r['samples']['verdict'] = [{'seed': s, 'label': 'A1', 'fromCache': False, 'promptTokens': 10, 'evalTokens': 1,
                                    'seconds': 1.0} for s in (1, 2, 3)]
        r['hybrid']['label'] = 'A1'
        p0[i] = r
    p1 = copy.deepcopy(p0)
    for r in p1.values():                               # unchanged prompts: every sample read from the cache
        for x in r['samples']['verdict'] + r['samples']['plain']:
            x['fromCache'] = True
    m0 = dict(MANIFEST)
    m1 = dict(MANIFEST, pvRendering='SCOPED')
    return m0, p0, m1, p1


def change(p1, i, label):
    p1[i]['hybrid']['label'] = label
    for x in p1[i]['samples']['verdict']:
        x['fromCache'] = False
        x['label'] = label


class Checks(unittest.TestCase):
    def test_identical_apart_from_rendering_is_accepted(self):
        m0, p0, m1, p1 = runs()
        change(p1, IDS[0], 'R1')
        rde.check_pair(m0, p0, m1, p1)

    def test_refusals(self):
        cases = [
            lambda m0, p0, m1, p1: m1.__setitem__('modelDigest', 'other'),
            lambda m0, p0, m1, p1: m1.__setitem__('pvRendering', 'V0'),
            lambda m0, p0, m1, p1: m1.pop('pvRendering'),
            lambda m0, p0, m1, p1: m0.__setitem__('pvRendering', 'SCOPED'),
            lambda m0, p0, m1, p1: m1.__setitem__('gitDirty', True),
            lambda m0, p0, m1, p1: p1[IDS[3]]['samples']['plain'][0].__setitem__('reason', 'redrawn'),
            lambda m0, p0, m1, p1: p1[IDS[4]]['llmOnly'].__setitem__('label', 'A2'),
            lambda m0, p0, m1, p1: p1[IDS[5]].__setitem__('status', 'A1'),
            lambda m0, p0, m1, p1: p1[IDS[6]]['sc']['findings'].append({'rule': 'SC-S2'}),
            lambda m0, p0, m1, p1: p1.pop(IDS[7]),
        ]
        for k, f in enumerate(cases):
            m0, p0, m1, p1 = runs()
            f(m0, p0, m1, p1)
            with self.assertRaises(SystemExit, msg=f'case {k}'):
                rde.check_pair(m0, p0, m1, p1)


class Compare(unittest.TestCase):
    def test_changes_and_correctness(self):
        m0, p0, m1, p1 = runs()
        consensus = {i: 'R1' for i in IDS}
        consensus[IDS[2]] = 'A1'
        change(p1, IDS[0], 'R1')          # Assertion -> Request, wrong -> right
        change(p1, IDS[1], 'A2')          # fine change within Assertion, wrong -> wrong
        change(p1, IDS[2], 'R2')          # Assertion -> Request, right -> wrong
        out, changed = rde.compare(p0, p1, consensus)
        self.assertEqual(changed, {IDS[0], IDS[1], IDS[2]})
        self.assertEqual(out['verdict_prompt_changed_items'], 3)
        h = out['hybrid_v0_to_revised']
        self.assertEqual(h['fine_label_changes'], 3)
        self.assertEqual(h['group_changes'], 2)
        self.assertEqual(h['group_transitions'], {'Assertion -> Request': 2})
        self.assertEqual(h['group_correctness_of_group_changes'], {'right -> wrong': 1, 'wrong -> right': 1})
        self.assertEqual(h['fine_correctness_of_fine_changes'], {'right -> wrong': 1, 'wrong -> right': 1, 'wrong -> wrong': 1})
        # LLM only is R1 everywhere: v0 differs in group on all 60, revised on 58
        self.assertEqual(out['llm_only_to_v0_group_changes']['n'], 60)
        self.assertEqual(out['llm_only_to_revised_group_changes']['n'], 58)
        t = out['exploratory_sign_tests_five_group_correctness']['revised_vs_hybrid_v0']
        self.assertEqual((t['only_first_right'], t['only_second_right']), (1, 1))

    def test_label_change_without_a_new_prompt_is_refused(self):
        m0, p0, m1, p1 = runs()
        p1[IDS[0]]['hybrid']['label'] = 'R1'          # samples still from the cache
        with self.assertRaises(SystemExit):
            rde.compare(p0, p1, {i: 'R1' for i in IDS})

    def test_sign_test_matches_e136(self):
        self.assertEqual(rde.sign_test(0, 0), 1.0)
        self.assertAlmostEqual(rde.sign_test(9, 1), 22 / 1024)
        self.assertAlmostEqual(rde.sign_test(1, 9), 22 / 1024)
        self.assertEqual(rde.sign_test(3, 3), 1.0)

    def test_cost_counts_new_calls_only(self):
        m0, p0, m1, p1 = runs()
        change(p1, IDS[0], 'R1')
        per, new = rde.cost(p1)
        self.assertEqual(new['calls'], 3)
        self.assertEqual(new['promptTokens'], 30)
        self.assertEqual(per['calls']['total'], 180)


if __name__ == '__main__':
    unittest.main()
