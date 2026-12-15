"""Unit tests for build_diag_inputs.py (synthetic records only).
Run: python3 -m unittest -v test_build_diag_inputs   (from followup/analysis)"""
import hashlib, json, os, subprocess, sys, tempfile, unittest
import build_diag_inputs as bdi
from test_evidence import CALL, CTX, UID, test
from test_authored_assertions import CATALOGUES, STATUS_IN, record, suite

HERE = os.path.dirname(os.path.abspath(__file__))
CALL_B = 'dolibarr|B|2|DELETE /contacts/{id}'
CALL_C = 'dolibarr|C|3|DELETE /contacts/{id}'


def read(path):
    with open(path, encoding='utf-8') as fh:
        return fh.read()


def exec_line(call, tests):
    return {'callId': call, 'record': {'meta': {'label': CTX['label']}, 'resetRecord': CTX['resetRecord'], 'tests': tests}}


class Build(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.calls = os.path.join(self.d, 'calls.jsonl'); self.ex = os.path.join(self.d, 'exec.jsonl')
        self.key = os.path.join(self.d, 'id_key.csv')
        with open(self.calls, 'w', encoding='utf-8') as fh:
            for c in (CALL, CALL_B, CALL_C):
                fh.write(json.dumps(record(suite([[STATUS_IN]]), call=c)) + '\n')
        with open(self.ex, 'w', encoding='utf-8') as fh:
            for c in (CALL, CALL_B, CALL_C):
                fh.write(json.dumps(exec_line(c, [test()])) + '\n')
        with open(self.key, 'w', encoding='utf-8') as fh:
            fh.write(f'position,sheet_id,unit_key,stratum\n1,S5000,"{CALL_B}|0",401_403\n')

    def run_cli(self, *extra):
        out = os.path.join(self.d, 'out')
        r = subprocess.run([sys.executable, os.path.join(HERE, 'build_diag_inputs.py'), self.ex, self.calls,
                            '--catalogues', CATALOGUES, '--id-key', self.key, '--out', out, *extra],
                           capture_output=True, text=True, cwd=HERE)
        return r, out

    def test_file_ids_and_no_keys(self):
        r, out = self.run_cli()
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = [json.loads(l) for l in read(os.path.join(out, 'diag_inputs.jsonl')).splitlines()]
        self.assertEqual([l['id'] for l in lines], ['S5000', 'F0001', 'F0002'])
        for l in lines:
            self.assertEqual(set(l), {'id', 'input'}); self.assertEqual(set(l['input']), {'item', 'authored'})
        text = read(os.path.join(out, 'diag_inputs.jsonl'))
        for s in (CALL, CALL_B, CALL_C, 'dolibarr|', UID):
            self.assertNotIn(s, text)
        self.assertNotIn('dolibarr|', r.stdout)
        self.assertEqual(read(os.path.join(out, 'dev_ids.txt')), 'S5000\n')
        rep = json.loads(r.stdout)
        self.assertEqual((rep['units'], rep['dev_items'], rep['other_units']), (3, 1, 2))

    def test_input_set_hash_matches_check_script_definition(self):
        r, out = self.run_cli()
        rep = json.loads(r.stdout)
        lines = [json.loads(l) for l in read(os.path.join(out, 'diag_inputs.jsonl')).splitlines()]
        hs = sorted(hashlib.sha256(json.dumps(l['input'], sort_keys=True).encode()).hexdigest() for l in lines)
        self.assertEqual(rep['frame_input_set_sha256'], hashlib.sha256('\n'.join(hs).encode()).hexdigest())

    def test_f_ids_do_not_follow_key_order(self):
        keys = [f'dolibarr|{a}|{i}|GET /x|0' for a in 'ABC' for i in range(30)]
        order = [k for _, k in bdi.frame_ids(keys, {})]
        self.assertNotEqual(order, sorted(keys))
        self.assertEqual(order, sorted(keys, key=lambda k: hashlib.sha256(k.encode()).hexdigest()))

    def test_refusals(self):
        with self.assertRaises(SystemExit):
            bdi.build({'podman|A|1|x|0': (CTX, test())}, {}, {}, CATALOGUES)
        with self.assertRaises(ValueError):
            bdi.build({CALL + '|0': (CTX, test())}, {CALL_B + '|0': 'S1'}, {}, CATALOGUES)
        with open(self.key, 'a', encoding='utf-8') as fh:
            fh.write(f'2,S5000,"{CALL}|0",404\n')
        with self.assertRaises(ValueError):
            bdi.read_id_keys([self.key])


if __name__ == '__main__':
    unittest.main()
