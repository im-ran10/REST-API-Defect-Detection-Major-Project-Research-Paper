"""Unit tests for authored_assertions.py (design 2026-12-13 rev. 3; separation-audit canary evidence).
Synthetic records only; no real data. Run: python3 -m unittest -v test_authored_assertions   (from followup/analysis)"""
import json, os, tempfile, unittest
import evidence as ev
import authored_assertions as aa
from test_evidence import BASE, CALL, CTX, UID, step, test

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOGUES = os.path.normpath(os.path.join(HERE, '..', '..', 'system', 'src', 'main', 'resources', 'catalogues'))
CANARIES = ['ARMCANARY', 'STRATCANARY', 'PROMPTCANARY', 'REASONCANARY', '987654321', 'TITLECANARY', 'STEPNAMECANARY',
            'DESCCANARY', 'REQCANARY', 'NOTECANARY', 'EXTRACTCANARY', 'VALIDCANARY', 'CACHECANARY', 'GPUCANARY']


def suite(assertions_per_step, extra_test_keys=True):
    steps = []
    for i, asr in enumerate(assertions_per_step):
        steps.append({'name': 'STEPNAMECANARY', 'description': 'DESCCANARY', 'method': 'DELETE', 'path': '/contacts/{id}',
                      'body': {'x': 'REQCANARY'}, 'extract': {'EXTRACTCANARY': '$.id'}, 'assertions': asr})
    t = {'title': 'TITLECANARY', 'steps': steps}
    if extra_test_keys:
        t['description'] = 'DESCCANARY'
    return {'tests': [t], 'notes': 'DESCCANARY'}


def record(s, call=CALL, project='dolibarr'):
    return {'callId': call, 'project': project, 'arm': 'ARMCANARY', 'seed': 987654321, 'operation': 'DELETE /contacts/{id}',
            's': 3, 'strategies': ['STRATCANARY'], 'selectionReasons': ['REASONCANARY'], 'userPrompt': 'PROMPTCANARY',
            'cacheKey': 'CACHECANARY', 'fromCache': False, 'promptTokens': 1, 'outputTokens': 2, 'gpu': {'t': 'GPUCANARY'},
            'response': json.dumps(s), 'validation': {'note': 'VALIDCANARY'}}


STATUS_IN = {'type': 'status', 'op': 'in', 'value': [401, 403], 'note': 'NOTECANARY'}
EXEC_STATUS_IN = {'index': 0, 'type': 'status', 'op': 'in', 'passed': False, 'detail': 'status 404: is 404, not in [401,403]'}


class Loader(unittest.TestCase):
    def write(self, *recs):
        d = tempfile.mkdtemp()
        p = os.path.join(d, 'calls.jsonl')
        with open(p, 'w', encoding='utf-8') as fh:
            for r in recs:
                fh.write(json.dumps(r) + '\n')
        return p

    def index(self, assertions_per_step, **kw):
        return aa.load_calls(self.write(record(suite(assertions_per_step), **kw)))

    # ---- canary / whitelist -------------------------------------------------------------------------------------
    def test_canary_nothing_outside_whitelist_reaches_output(self):
        idx = self.index([[STATUS_IN]])
        out = aa.authored_for(CTX, test(), idx, CATALOGUES)
        text = json.dumps(out)
        for c in CANARIES:
            self.assertNotIn(c, text, c)
        self.assertNotIn(CALL, text); self.assertNotIn('dolibarr|', text.lower())
        self.assertEqual(out, {'steps': [{'step': 1, 'assertions': [{'index': 0, 'type': 'status', 'op': 'in', 'value': [401, 403]}]}]})

    def test_canary_diagnosis_input_whole(self):
        di = aa.diagnosis_input(CTX, test(), CATALOGUES, self.index([[STATUS_IN]]))
        text = json.dumps(di)
        for c in CANARIES:
            self.assertNotIn(c, text, c)
        self.assertNotIn(CALL, text); self.assertNotIn(UID, text)

    def test_index_holds_only_whitelisted_assertion_fields(self):
        idx = self.index([[STATUS_IN]])
        self.assertEqual(list(idx), [CALL])
        text = json.dumps(idx[CALL])
        for c in CANARIES:
            self.assertNotIn(c, text, c)

    def test_exact_output_keys(self):
        body = {'type': 'body', 'op': 'equals', 'path': '$.ref', 'value': 'x'}
        hdr = {'type': 'header', 'op': 'contains', 'name': 'Content-Type', 'value': 'json'}
        cmp_ = {'type': 'compare', 'op': 'equals', 'left': '${a}', 'right': '${b}'}
        ex = [{'index': i, 'type': a['type'], 'op': a['op'], 'passed': i != 0, 'detail': 'd'} for i, a in enumerate([body, hdr, cmp_])]
        out = aa.authored_for(CTX, test(steps=[step(1, 200, ex)]), self.index([[body, hdr, cmp_]]), CATALOGUES)
        self.assertEqual(set(out), set(aa.AUTHORED_OUTPUT_KEYS))
        for s in out['steps']:
            self.assertEqual(set(s), set(aa.AUTHORED_STEP_KEYS))
            for a in s['assertions']:
                self.assertTrue(set(a) <= {'index', *aa.AUTHORED_ASSERTION_FIELDS})
        self.assertEqual(out['steps'][0]['assertions'][2], {'index': 2, 'type': 'compare', 'op': 'equals', 'left': '${a}', 'right': '${b}'})

    def test_diagnosis_input_keys_and_item_is_method_item(self):
        di = aa.diagnosis_input(CTX, test(), CATALOGUES, self.index([[STATUS_IN]]))
        self.assertEqual(tuple(di), aa.DIAGNOSIS_INPUT_KEYS)
        self.assertEqual(di['item'], ev.method_item(CTX, test(), ev.catalogue_terms(CATALOGUES)))

    def test_only_executed_steps_emitted(self):
        idx = self.index([[STATUS_IN], [{'type': 'status', 'op': 'equals', 'value': 200}]])
        out = aa.authored_for(CTX, test(), idx, CATALOGUES)          # test() executed step 1 only
        self.assertEqual([s['step'] for s in out['steps']], [1])

    # ---- development-only guard ---------------------------------------------------------------------------------
    def test_non_development_project_refused(self):
        for proj in ('podman', 'nocodb', ''):
            with self.assertRaises(ValueError):
                aa.load_calls(self.write(record(suite([[STATUS_IN]]), project=proj)))

    def test_refusal_message_has_no_record_content(self):
        with self.assertRaises(ValueError) as cm:
            aa.load_calls(self.write(record(suite([[STATUS_IN]]), project='podman')))
        self.assertNotIn('podman', str(cm.exception)); self.assertNotIn('CANARY', str(cm.exception))

    def test_duplicate_call_id_refused(self):
        r = record(suite([[STATUS_IN]]))
        with self.assertRaises(ValueError):
            aa.load_calls(self.write(r, r))

    # ---- join checks --------------------------------------------------------------------------------------------
    def test_type_op_mismatch_raises(self):
        idx = self.index([[{'type': 'status', 'op': 'equals', 'value': 200}]])
        with self.assertRaises(aa.JoinError):
            aa.authored_for(CTX, test(), idx, CATALOGUES)

    def test_count_mismatch_raises(self):
        idx = self.index([[STATUS_IN, {'type': 'body', 'op': 'exists', 'path': '$.id'}]])
        with self.assertRaises(aa.JoinError):
            aa.authored_for(CTX, test(), idx, CATALOGUES)

    def test_missing_call_id_raises(self):
        idx = self.index([[STATUS_IN]], call='dolibarr|A|1|GET /other')
        with self.assertRaises(aa.JoinError):
            aa.authored_for(CTX, test(), idx, CATALOGUES)

    def test_missing_test_index_raises(self):
        with self.assertRaises(aa.JoinError):
            aa.authored_for(CTX, test(idx=1), self.index([[STATUS_IN]]), CATALOGUES)

    def test_unparseable_response_raises_on_join(self):
        r = record(suite([[STATUS_IN]])); r['response'] = 'not json'
        idx = aa.load_calls(self.write(r))
        with self.assertRaises(aa.JoinError):
            aa.authored_for(CTX, test(), idx, CATALOGUES)

    def test_executed_step_beyond_authored_raises(self):
        with self.assertRaises(aa.JoinError):
            aa.authored_for(CTX, test(steps=[step(1), step(2)]), self.index([[STATUS_IN]]), CATALOGUES)

    # ---- redaction and leak stop --------------------------------------------------------------------------------
    def test_identifiers_and_base_url_redacted(self):
        a = {'type': 'body', 'op': 'equals', 'path': '$.self', 'value': BASE + '/contacts/2?r=' + UID}
        b = {'type': 'body', 'op': 'in', 'path': '$.tags', 'value': ['run ' + UID, 7]}
        ex = [{'index': 0, 'type': 'body', 'op': 'equals', 'passed': False, 'detail': 'd'},
              {'index': 1, 'type': 'body', 'op': 'in', 'passed': True, 'detail': 'd'}]
        out = aa.authored_for(CTX, test(steps=[step(1, 200, ex)]), self.index([[a, b]]), CATALOGUES)
        rows = out['steps'][0]['assertions']
        self.assertEqual(rows[0]['value'], 'http://api.local/contacts/2?r=<id>')
        self.assertEqual(rows[1]['value'], ['run <id>', 7])           # numbers stay numbers

    def test_stop_pattern_raises(self):
        for v in ('podman|B|2|GET /x', 'see |C|3 here'):
            a = {'type': 'body', 'op': 'equals', 'path': '$.v', 'value': v}
            ex = [{'index': 0, 'type': 'body', 'op': 'equals', 'passed': False, 'detail': 'd'}]
            with self.assertRaises(aa.LeakStop):
                aa.authored_for(CTX, test(steps=[step(1, 200, ex)]), self.index([[a]]), CATALOGUES)

    def test_catalogue_entry_name_stops(self):
        name = sorted(ev.catalogue_terms(CATALOGUES))[0]
        a = {'type': 'body', 'op': 'equals', 'path': '$.v', 'value': name}
        ex = [{'index': 0, 'type': 'body', 'op': 'equals', 'passed': False, 'detail': 'd'}]
        with self.assertRaises(aa.LeakStop):
            aa.authored_for(CTX, test(steps=[step(1, 200, ex)]), self.index([[a]]), CATALOGUES)

    def test_non_stop_hits_do_not_stop(self):            # e.g. a SHA-like server ID stays verbatim (as on sheets)
        a = {'type': 'body', 'op': 'equals', 'path': '$.id', 'value': 'a3f1c9e0b7d24c6f'}
        ex = [{'index': 0, 'type': 'body', 'op': 'equals', 'passed': False, 'detail': 'd'}]
        out = aa.authored_for(CTX, test(steps=[step(1, 200, ex)]), self.index([[a]]), CATALOGUES)
        self.assertEqual(out['steps'][0]['assertions'][0]['value'], 'a3f1c9e0b7d24c6f')

    # ---- fingerprints -------------------------------------------------------------------------------------------
    def test_fingerprint_pinned(self):
        self.assertEqual(aa.authored_fingerprint(), PINNED_AUTHORED_FINGERPRINT)

    def test_sheet_whitelist_fingerprint_unchanged(self):
        self.assertEqual(ev.whitelist_fingerprint(), PINNED_SHEET_FINGERPRINT)


PINNED_AUTHORED_FINGERPRINT = 'dc32354043ab07497461afee13abffe950ef2b51c109357f496b5d98fb998e9d'
PINNED_SHEET_FINGERPRINT = 'a68e4e03c57d4d93212968c64eaa11c1b0bb51d5dc0a90751d5783a394461c47'   # E110, unchanged

if __name__ == '__main__':
    unittest.main()
