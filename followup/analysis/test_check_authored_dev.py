"""Unit tests for check_authored_dev.py (synthetic records only; no real data).
Run: python3 -m unittest -v test_check_authored_dev   (from followup/analysis)"""
import contextlib, io, json, os, subprocess, sys, tempfile, unittest
import check_authored_dev as cad
from test_evidence import CALL, CTX, UID, step, test
from test_authored_assertions import CATALOGUES, STATUS_IN, record, suite

HERE = os.path.dirname(os.path.abspath(__file__))
OTHER = 'dolibarr|B|2|GET /contacts/{id}'


def exec_line(call, tests):
    return {'callId': call, 'record': {'meta': {'label': CTX['label']}, 'resetRecord': CTX['resetRecord'], 'tests': tests}}


class Check(unittest.TestCase):
    def files(self, calls_recs, exec_recs):
        d = tempfile.mkdtemp()
        paths = []
        for name, recs in (('calls.jsonl', calls_recs), ('exec.jsonl', exec_recs)):
            p = os.path.join(d, name); paths.append(p)
            with open(p, 'w', encoding='utf-8') as fh:
                for r in recs:
                    fh.write(json.dumps(r) + '\n')
        return d, paths

    def run_cli(self, *args):
        return subprocess.run([sys.executable, os.path.join(HERE, 'check_authored_dev.py'), *args],
                              capture_output=True, text=True, cwd=HERE)

    def test_pass_on_joinable_units_and_counts(self):
        d, (calls, ex) = self.files([record(suite([[STATUS_IN]]))], [exec_line(CALL, [test()])])
        keys = os.path.join(d, 'k.txt')
        with open(keys, 'w', encoding='utf-8') as fh:
            fh.write(CALL + '|0\n')
        r = self.run_cli(ex, calls, '--catalogues', CATALOGUES, '--keys', keys)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        out = json.loads(r.stdout.rsplit('CHECK', 1)[0])
        self.assertEqual(out['frame']['counts'], {'assertions_joined': 1, 'inputs_ok': 1, 'steps_joined': 1, 'units': 1})
        self.assertEqual(out['frame']['anchor_field_coverage'], {'status: fields complete': 1})
        self.assertEqual(out['dev_items']['counts']['keys_not_in_run'], 0)
        self.assertEqual(out['frame']['input_set_sha256'], out['dev_items']['input_set_sha256'])
        self.assertTrue(r.stdout.strip().endswith('CHECK PASS'))

    def test_prints_no_record_content(self):
        d, (calls, ex) = self.files([record(suite([[STATUS_IN]]))],
                                    [exec_line(CALL, [test()]), exec_line(OTHER, [test()])])   # OTHER has no calls record
        r = self.run_cli(ex, calls, '--catalogues', CATALOGUES)
        self.assertEqual(r.returncode, 1)
        for s in (CALL, OTHER, UID, 'contacts', 'Access control', '401', 'ARMCANARY', 'PROMPTCANARY'):
            self.assertNotIn(s, r.stdout + r.stderr, s)
        out = json.loads(r.stdout.rsplit('CHECK', 1)[0])
        self.assertEqual(out['frame']['failures_by_class'], {'JoinError: call ID not in the calls index': 1})
        self.assertTrue(r.stdout.strip().endswith('CHECK FAIL'))

    def test_count_mismatch_is_a_failure_class_with_numbers_removed(self):
        two = [STATUS_IN, {'type': 'body', 'op': 'exists', 'path': '$.x'}]
        d, (calls, ex) = self.files([record(suite([two]))], [exec_line(CALL, [test()])])
        r = self.run_cli(ex, calls, '--catalogues', CATALOGUES)
        self.assertEqual(r.returncode, 1)
        out = json.loads(r.stdout.rsplit('CHECK', 1)[0])
        self.assertEqual(out['frame']['failures_by_class'], {'JoinError: step N: authored and executed assertion counts differ': 1})

    def test_missing_anchor_field_is_reported(self):
        no_value = {'type': 'status', 'op': 'in'}
        d, (calls, ex) = self.files([record(suite([[no_value]]))], [exec_line(CALL, [test()])])
        r = self.run_cli(ex, calls, '--catalogues', CATALOGUES)
        out = json.loads(r.stdout.rsplit('CHECK', 1)[0])
        self.assertEqual(out['frame']['anchor_field_coverage'], {'status: MISSING value': 1})

    def test_refuses_non_development(self):
        d, (calls, ex) = self.files([record(suite([[STATUS_IN]]), project='podman')], [exec_line(CALL, [test()])])
        r = self.run_cli(ex, calls, '--catalogues', CATALOGUES)
        self.assertNotEqual(r.returncode, 0)
        with self.assertRaises(SystemExit):
            cad.check_scope({'podman|A|1|x|0': (CTX, test())}, {}, CATALOGUES)

    def test_required_fields(self):
        self.assertEqual(cad._required_fields('body', 'exists'), ('path',))
        self.assertEqual(cad._required_fields('body', 'isType'), ('path', 'value'))
        self.assertEqual(cad._required_fields('header', 'equals'), ('name', 'value'))
        self.assertEqual(cad._required_fields('compare', 'equals'), ('left', 'right'))
        self.assertEqual(cad._required_fields('responseSchema', 'conforms'), ())


if __name__ == '__main__':
    unittest.main()
