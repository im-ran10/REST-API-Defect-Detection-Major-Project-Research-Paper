"""Unit tests for the D80 FDR item adapter and fdr_parity.py (synthetic records only).
Run: python3 -m unittest -v test_fdr_parity   (from followup/fdr)"""
import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'analysis'))
import fdr_rules as fr                                              # noqa: E402
import fdr_parity                                                   # noqa: E402
import authored_assertions as aa                                    # noqa: E402
from test_evidence import BASE, CALL, CTX, step, test               # noqa: E402
from test_authored_assertions import CATALOGUES, STATUS_IN, record, suite   # noqa: E402

SPEC = {'swagger': '2.0', 'basePath': '/api/index.php', 'paths': {
    '/contacts/{id}': {'delete': {'responses': {'200': {'description': 'ok'}}},
                       'get': {'responses': {'200': {'description': 'ok', 'schema': {'type': 'object', 'properties': {
                           'id': {'type': 'integer'}, 'socid': {'type': 'integer'}}}}}}},
    '/contacts': {'get': {'responses': {'200': {'description': 'ok'}}}}}}
OPS, BASEPATH, FIELDS = fr.spec_operations(SPEC), fr.spec_base_path(SPEC), fr.response_fields(SPEC)


def index():
    p = os.path.join(tempfile.mkdtemp(), 'calls.jsonl')
    with open(p, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(record(suite([[STATUS_IN]]))) + '\n')
    return aa.load_calls(p)


def bodies():
    return [('{"error":{"code":404,"message":"Not found"}}', 404), ('{"error":{"code":400,"message":"Bad value for socid"}}', 400),
            ('{"error":{"code":401,"message":"Unauthorized"}}', 401), ('{"error":{"code":500,"message":"x"}}', 500),
            ('{"id": 3}', 200)]


class ItemAdapter(unittest.TestCase):
    def test_item_and_raw_agree_on_status_classes(self):
        for body, status in bodies():
            t = test(steps=[step(1, status, body=body)])
            raw = fr.fdr_diagnose(t, OPS, BASEPATH, FIELDS)
            item = aa.diagnosis_input(CTX, t, CATALOGUES, index())
            new = fr.fdr_diagnose_item(item['item'], OPS, FIELDS)
            for f in fdr_parity.FIELDS:
                self.assertEqual(raw.get(f), new.get(f), (status, f))
            self.assertEqual(new['operation'], ('DELETE', '/contacts/{id}'))

    def test_item_urls_need_no_base_path(self):
        item = {'steps': [step(1, 404, body='{"error":{"code":404}}', url='http://api.local/contacts/9')]}
        self.assertEqual(fr.fdr_diagnose_item(item, OPS, FIELDS)['operation'], ('DELETE', '/contacts/{id}'))
        self.assertTrue(fr.fdr_diagnose_item({'steps': []}, OPS, FIELDS)['unmatched_route'])

    def test_parity_counts_and_refusal(self):
        first = {CALL + '|0': (CTX, test())}
        out = fdr_parity.parity(first, index(), CATALOGUES, OPS, BASEPATH, FIELDS)
        self.assertEqual(out['counts'], {'units': 1})
        with self.assertRaises(SystemExit):
            fdr_parity.parity({'podman|A|1|x|0': (CTX, test())}, {}, CATALOGUES, OPS, BASEPATH, FIELDS)


if __name__ == '__main__':
    unittest.main()
