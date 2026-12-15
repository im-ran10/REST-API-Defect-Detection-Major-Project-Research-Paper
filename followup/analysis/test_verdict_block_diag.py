"""Unit tests for verdict_block_diag.py (synthetic items only). Run: python3 -m unittest -v test_verdict_block_diag"""
import unittest
import verdict_block_diag as vb

SPEC = {'swagger': '2.0', 'paths': {'/orders/{id}': {'get': {'responses': {'200': {}, '404': {}}}},
                                    '/orders': {'post': {'responses': {'default': {}}}}}}


def inp(atype, value, method='GET', url='http://api.local/orders/7'):
    return {'item': {'marked': {'kind': 'assertion', 'step': 1, 'assertion': 1, 'type': atype, 'op': 'equals'},
                     'steps': [{'step': 1, 'request': {'method': method, 'url': url}, 'response': {'status': 404}}]},
            'authored': {'steps': [{'step': 1, 'assertions': [{'index': 0, 'type': atype, 'op': 'equals',
                                                               'value': value}]}]}}


def pred(llm, hyb, ug, block, reasons=None):
    v = [{'seed': s, 'label': hyb, 'reason': r} for s, r in zip((1, 2, 3), reasons)] if reasons else 'same-as-plain'
    return {'sc': {'provenanceUngrounded': ug, 'findings': []}, 'prompt': {'verdictBlock': block},
            'samples': {'plain': [{'seed': 1, 'label': llm, 'reason': 'the order was never created'}], 'verdict': v},
            'llmOnly': {'label': llm}, 'hybrid': {'label': hyb}}


class Diag(unittest.TestCase):
    def test_status_doc(self):
        ops = vb.fr.spec_operations(SPEC)
        self.assertEqual(vb.status_doc(SPEC, ops, {'method': 'GET', 'url': 'http://api.local/orders/7'}, [200]), 'explicit')
        self.assertEqual(vb.status_doc(SPEC, ops, {'method': 'GET', 'url': 'http://api.local/orders/7'}, [201]), 'none')
        self.assertEqual(vb.status_doc(SPEC, ops, {'method': 'GET', 'url': 'http://api.local/orders/7'}, [200, 201]),
                         'partly')
        self.assertEqual(vb.status_doc(SPEC, ops, {'method': 'POST', 'url': 'http://api.local/orders'}, [201]),
                         'range_or_default')
        self.assertEqual(vb.status_doc(SPEC, ops, {'method': 'GET', 'url': 'http://api.local/x'}, [200]), 'no_operation')

    def test_analyse(self):
        preds = {'a': pred('R1', 'A1', 1, True, ['expected 200 is UNGROUNDED', 'x', 'y']),
                 'b': pred('A3', 'A3', 1, True, ['value not found in the test', 'z', 'w']),
                 'c': pred('S1', 'S1', 0, False)}
        inputs = {'a': inp('status', 200), 'b': inp('body', 'paid'), 'c': inp('body', 'x')}
        out = vb.analyse(preds, inputs, {'a': 'R1', 'b': 'A3', 'c': 'S1'}, SPEC)
        self.assertEqual(out['block_category_items'], {'ug_status_literal': 1, 'ug_value_literal': 1, 'no_block': 1})
        self.assertEqual(out['group_changes_llm_only_to_hybrid'], {'ug_status_literal': {'Request->Assertion': 1}})
        self.assertEqual(out['group_changes_vs_consensus'], {'ug_status_literal': {'llm_only_right': 1}})
        self.assertEqual(out['group_changes_hybrid_fine_label'], {'ug_status_literal': {'A1': 1}})
        self.assertEqual(out['items_with_verdict_reason_citing_pv']['moved_into_assertion'], {'citing': 1, 'items': 1})
        self.assertEqual(out['items_with_verdict_reason_citing_pv']['other_with_block'], {'citing': 1, 'items': 1})
        self.assertEqual(out['status_anchor_expected_code_documentation'], {'ungrounded_explicit': 1})
        self.assertEqual(out['gloss_accuracy'], {'items_with_ungrounded': 2,
                                                 'ungrounded_where_gloss_claims_unperformed_spec_search': 1})
        self.assertEqual(out['samples_citing_pv']['plain_samples_matching_pattern'], 0)


if __name__ == '__main__':
    unittest.main()
