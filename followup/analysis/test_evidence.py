"""Unit tests for evidence.py, dev_sampler.py, build_sheets.py (synthetic records only; no real data).
Run: python3 -m unittest -v test_evidence   (from followup/analysis)"""
import copy, json, os, re, tempfile, unittest
import numpy as np
import evidence as ev
from dev_sampler import draw
from build_sheets import assign_ids

BASE = 'http://localhost:8080/api/index.php'
CALL = 'dolibarr|A|1|DELETE /contacts/{id}'
UID = 'rdeedb415d'


def step(n, status=404, assertions=None, body='{"error":"Not Found"}', url=BASE + '/contacts/2', hdr=None):
    return {'step': n, 'request': {'method': 'DELETE', 'url': url, 'auth': 'default', 'headers': {}},
            'response': {'status': status, 'headers': {'date': 'Fri, 27 Nov 2026 17:10:37 GMT', 'content-type': 'application/json',
                                                        'location': BASE + '/contacts/9', **(hdr or {})},
                         'bodyBytes': len(body), 'body': body, 'bodyRecordedTruncated': False, 'bodyReadTruncated': False,
                         'bodyTimedOut': False, 'json': True, 'ms': 12},
            'assertions': assertions if assertions is not None else [
                {'index': 0, 'type': 'status', 'op': 'in', 'passed': False, 'detail': 'status 404: is 404, not in [401,403]'}]}


def test(idx=0, outcome='FAIL', steps=None, ops=('DELETE /contacts/{id}',)):
    return {'index': idx, 'title': 'Access control prevents deletion', 'assertionClass': 'MEANINGFUL', 'trivialAssertions': 0,
            'expectsClientError': True, 'operations': list(ops), 'structuralErrors': ['SECRET-STRUCT'],
            'conformanceIssues': ["step 1: undeclared query parameter 'auth'"],
            'run': {'title': 't', 'uid': UID, 'steps': steps if steps is not None else [step(1)], 'outcome': outcome, 'reason': 'r', 'durationMs': 5},
            'outcome': outcome, 'reason': f'step 1: assertion 1 (status in) failed [{UID}]'}


CTX = {'callId': CALL, 'label': 'day5', 'resetRecord': {'restore': {'exitCode': 0}}}


class Sigma(unittest.TestCase):
    def a(self, ty, op, status=200):
        return test(steps=[step(1, status, [{'index': 0, 'type': ty, 'op': op, 'passed': False, 'detail': 'd'}])])

    def test_strata(self):
        self.assertEqual(ev.sigma(self.a('status', 'in', 404))[0], '404')
        self.assertEqual(ev.sigma(self.a('status', 'in', 403))[0], '401_403')
        self.assertEqual(ev.sigma(self.a('status', 'in', 422))[0], 'other4xx')
        self.assertEqual(ev.sigma(self.a('status', 'in', 500))[0], '5xx')
        self.assertEqual(ev.sigma(self.a('status', 'equals', 200))[0], '2xx3xx')
        self.assertEqual(ev.sigma(self.a('body', 'exists'))[0], 'field_missing')
        self.assertEqual(ev.sigma(self.a('body', 'equals'))[0], 'value')
        self.assertEqual(ev.sigma(self.a('compare', 'x'))[0], 'value')
        self.assertEqual(ev.sigma(self.a('header', 'x'))[0], 'header')
        self.assertEqual(ev.sigma(self.a('responseSchema', 'x'))[0], 'schema')
        self.assertEqual(ev.sigma(test(outcome='SETUP_ERROR'))[0], 'SETUP_ERROR')
        self.assertEqual(ev.sigma(test(steps=[]))[0], 'ANOMALY_no_steps')

    def test_sigma_uses_authored_order_anchor_uses_precedence(self):
        asr = [{'index': 0, 'type': 'body', 'op': 'equals', 'passed': False, 'detail': 'b'},
               {'index': 1, 'type': 'status', 'op': 'in', 'passed': False, 'detail': 's'}]
        t = test(steps=[step(1, 404, asr)])
        self.assertEqual(ev.sigma(t)[0], 'value')              # authored order: body first
        self.assertEqual(ev.anchor(t)[1]['type'], 'status')    # precedence: status first
        item = ev.build_item(CTX, t)
        self.assertEqual(item['marked']['type'], 'status'); self.assertEqual(item['marked']['assertion'], 2)
        self.assertEqual(item['other_failed'][0]['type'], 'body')

    def test_setup_error_marked_as_extraction(self):
        item = ev.build_item(CTX, test(outcome='SETUP_ERROR', steps=[step(1, 200, [])]))
        self.assertEqual(item['marked']['kind'], 'extraction')


class Extractor(unittest.TestCase):
    def setUp(self):
        t = test(steps=[step(1, 404, None, body=f'{{"msg":"see {BASE}/x and {CALL} {UID}"}}')])
        t['run']['steps'][0]['extracted'] = {'id': UID}
        self.item = ev.build_item(CTX, t)
        self.sheet = ev.render_sheet('S1234', self.item)

    def test_item_keys_are_exactly_the_whitelist(self):
        self.assertEqual(set(self.item), set(ev.ITEM_FIELDS))
        s = self.item['steps'][0]
        self.assertLessEqual(set(s), set(ev.STEP_FIELDS))
        self.assertLessEqual(set(s['request']), set(ev.REQUEST_FIELDS))
        self.assertLessEqual(set(s['response']), set(ev.RESPONSE_FIELDS))
        self.assertLessEqual(set(s['assertions'][0]), set(ev.ASSERTION_FIELDS))

    def test_system_and_generator_fields_absent(self):
        for bad in ('SECRET-STRUCT', 'undeclared query parameter', 'MEANINGFUL', 'assertionClass', 'trivialAssertions',
                    'expectsClientError', 'conformanceIssues', 'structuralErrors', 'label', 'day5', UID, CALL, 'localhost', '8080', 'Nov 2026'):
            self.assertNotIn(bad, self.sheet, bad)

    def test_base_url_neutral_and_consistent(self):
        self.assertIn('http://api.local/contacts/2', self.sheet)
        self.assertIn('location: http://api.local/contacts/9', self.sheet)
        self.assertIn('http://api.local/x', self.sheet)

    def test_date_header_dropped_elapsed_kept(self):
        self.assertNotIn('date:', self.sheet.lower().replace('update', ''))
        self.assertIn('12 ms', self.sheet)

    def test_identifiers_replaced_by_placeholder(self):
        self.assertIn('<id>', self.sheet)

    def test_clean_sheet_has_no_leak_hits(self):
        self.assertEqual(ev.leak_scan(self.sheet), [])

    def test_pointer_escaping(self):
        self.assertEqual(ev.spec_pointer('DELETE /contacts/{id}'), '#/paths/~1contacts~1{id}/delete')
        self.assertEqual(ev.spec_pointer('GET /a~b/c'), '#/paths/~1a~0b~1c/get')
        self.assertIn('#/paths/~1contacts~1{id}/delete', self.sheet)

    def test_truncation_flag_shown(self):
        t = test(); t['run']['steps'][0]['response']['bodyRecordedTruncated'] = True
        self.assertIn('recorded body truncated', ev.render_sheet('S1', ev.build_item(CTX, t)))

    def test_fence_survives_backticks_and_tildes(self):
        t = test(steps=[step(1, 404, None, body='~~~~ ``` x')])
        s = ev.render_sheet('S1', ev.build_item(CTX, t))
        self.assertIn('~~~~~\n~~~~ ``` x\n~~~~~', s)

    def test_starting_state_reflects_reset_record(self):
        self.assertIn('restore succeeded', ev.build_item(CTX, test())['starting_state'])
        self.assertIn('does not show', ev.build_item({**CTX, 'resetRecord': None}, test())['starting_state'])
        for c in (CTX, {**CTX, 'resetRecord': None}):
            st = ev.build_item(c, test())['starting_state']
            self.assertIn(ev.SAME_SUITE_SENTENCE, st); self.assertNotIn('before each test', st)

    def test_whitelist_fingerprint_stable(self):
        self.assertEqual(ev.whitelist_fingerprint(), ev.whitelist_fingerprint())
        self.assertEqual(len(ev.whitelist_fingerprint()), 64)


class LeakScan(unittest.TestCase):
    def kinds(self, text, **kw):
        return {h[0] for h in ev.leak_scan(text, **kw)}

    def test_planted_leaks_are_found(self):
        self.assertIn('call-id format', self.kinds('dolibarr|A|1|GET /x'))
        self.assertIn('call-id arm segment', self.kinds('x|B|3|GET'))
        self.assertIn('hash-number (#\\d+)', self.kinds('see #1234'))
        self.assertIn('word "arm"', self.kinds('arm C'))
        self.assertIn('word "seed"', self.kinds('Seed 7'))
        self.assertIn('SHA-like string', self.kinds('commit 9ca246e'))
        self.assertIn('run uid format', self.kinds('rdeedb415d'))
        self.assertIn('path', self.kinds('/home/imran/x'))
        self.assertIn('path', self.kinds('C:\\Users\\x'))
        self.assertIn('local host', self.kinds('localhost:8080'))
        self.assertIn('run label / file names', self.kinds('day5'))
        self.assertIn('strategy/catalogue id', self.kinds('C7'))

    def test_catalogue_names(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, 'B.json'), 'w') as fh: json.dump({'entries': [{'name': 'Server-error robustness'}]}, fh)
            self.assertIn('catalogue entry name', self.kinds('a server-error robustness probe', catalogue_dir=d))

    def test_plain_numbers_and_words_not_flagged(self):
        self.assertEqual(ev.leak_scan('status 404 total 1795564800 id 12 name Armand'), [])


class Sampler(unittest.TestCase):
    def frame(self):
        s = {}
        for name, n in (('404', 300), ('value', 200), ('field_missing', 100), ('rare', 12), ('other4xx', 50)):
            for i in range(n): s[f'dolibarr|X|{i}|{name}'] = name
        return s

    def test_allocation_total_min_and_bounds(self):
        fr = {'a': 300, 'b': 200, 'c': 100, 'rare': 12, 'd': 2}
        al = ev.allocate(fr, 40)
        self.assertEqual(sum(al.values()), 40)
        self.assertTrue(all(al[s] >= min(3, fr[s]) and al[s] <= fr[s] for s in fr))
        self.assertEqual(al['d'], 2)

    def test_minimums_that_do_not_fit_raise_instead_of_overdrawing(self):
        # D76: 7 strata x 3 = 21 > 20; before 9 Dec 2026 allocate silently returned 27 items here
        fr = {s: 100 for s in 'abcdefg'}
        with self.assertRaises(ValueError):
            ev.allocate(fr, 20)
        with self.assertRaises(ValueError):
            draw({f'{s}{i}': s for s in 'abcdefg' for i in range(100)}, 20, 20261207, 3)

    def test_lower_minimum_gives_exactly_n(self):
        fr = {'2xx3xx': 86, '404': 268, 'field_missing': 116, 'other4xx': 110, 'rare': 17, 'schema': 20, 'value': 88}
        al = ev.allocate(fr, 20, 2)
        self.assertEqual(sum(al.values()), 20)
        self.assertTrue(all(2 <= al[s] <= fr[s] for s in fr))
        self.assertEqual(ev.allocate(fr, 40), ev.allocate(fr, 40, 3))   # default unchanged

    def test_draw_deterministic_and_matches_spec(self):
        fr = self.frame()
        a, frame, alloc = draw(fr, 40, 20261207, 2)
        b, _, _ = draw(fr, 40, 20261207, 2)
        self.assertEqual(a, b); self.assertEqual(len(a), 40); self.assertEqual(len(set(a)), 40)
        # independent re-implementation of the protocol text
        rng = np.random.default_rng([20261207, 2]); exp = []
        for s in sorted(frame):
            units = sorted((k for k, v in fr.items() if v == s), key=lambda k: k.encode())
            exp += [units[int(p)] for p in rng.permutation(len(units))[:alloc[s]]]
        self.assertEqual(a, sorted(exp, key=lambda k: k.encode()))
        for s in frame: self.assertEqual(sum(1 for k in a if fr[k] == s), alloc[s])

    def test_other_stream_or_seed_differs_and_exclusion_respected(self):
        fr = self.frame()
        a, _, _ = draw(fr, 40, 20261207, 2); c, _, _ = draw(fr, 40, 20261207, 3)
        self.assertNotEqual(a, c)
        rest = {k: v for k, v in fr.items() if k not in set(a)}
        d, _, _ = draw(rest, 20, 20261207, 3)
        self.assertFalse(set(a) & set(d))

    def test_frame_strata_merges_small(self):
        first = {}
        for i in range(14): first[f'k{i}'] = ({}, test(steps=[step(1, 403)]))
        for i in range(20): first[f'm{i}'] = ({}, test(steps=[step(1, 404)]))
        st = ev.frame_strata(first)
        self.assertEqual(st['k0'], 'rare'); self.assertEqual(st['m0'], '404')

    def test_load_first_episodes_takes_first_and_only_failures(self):
        recs = [{'callId': 'c1', 'record': {'meta': {'label': 'day5'}, 'tests': [dict(test(0)), dict(test(1, 'PASS')), dict(test(2, 'SETUP_ERROR'))]}}]
        with tempfile.NamedTemporaryFile('w', suffix='.jsonl', delete=False) as f:
            f.write(json.dumps(recs[0]) + '\n' + json.dumps(recs[0]) + '\n')
        try:
            first = ev.load_first_episodes(f.name)
        finally:
            os.unlink(f.name)
        self.assertEqual(sorted(first), ['c1|0', 'c1|2'])
        self.assertEqual(first['c1|0'][0]['label'], 'day5')


class TitleMask(unittest.TestCase):
    TERMS = ['Workflow and state transitions', 'Valid input is accepted', 'Access control is enforced']

    def test_default_keeps_title_unchanged(self):
        t = test(); t['title'] = 'Workflow and state transitions: create then delete'
        self.assertEqual(ev.build_item(CTX, t)['title'], t['title'])

    def test_masks_term_keeps_rest_and_reports(self):
        m, hit = ev.mask_title('Workflow and state transitions: create then delete', self.TERMS)
        self.assertEqual(m, '[term removed]: create then delete'); self.assertEqual(hit, ['Workflow and state transitions'])

    def test_case_insensitive_multiple_and_untouched_titles(self):
        m, hit = ev.mask_title('VALID INPUT IS ACCEPTED and access control is enforced', self.TERMS)
        self.assertEqual(m, '[term removed] and [term removed]'); self.assertEqual(len(hit), 2)
        self.assertEqual(ev.mask_title('Delete a contact', self.TERMS), ('Delete a contact', []))

    def test_longest_term_first(self):
        m, _ = ev.mask_title('Access control is enforced here', ['Access control', 'Access control is enforced'])
        self.assertEqual(m, '[term removed] here')

    def test_masked_item_has_no_catalogue_name_in_leak_scan(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, 'B.json'), 'w') as fh: json.dump({'entries': [{'name': n} for n in self.TERMS]}, fh)
            t = test(); t['title'] = 'Workflow and state transitions: create then delete'
            plain = ev.render_sheet('S1', ev.build_item(CTX, t))
            masked = ev.render_sheet('S1', ev.build_item(CTX, t, mask_terms=ev.catalogue_terms(d)))
            self.assertTrue(ev.leak_scan(plain, d)); self.assertEqual(ev.leak_scan(masked, d), [])
            self.assertEqual(ev.catalogue_terms(d), sorted(self.TERMS))


class Ids(unittest.TestCase):
    def test_ids_unique_deterministic_complete(self):
        keys = [f'k{i}' for i in range(40)]
        ids, order = assign_ids(keys, 20261207)
        self.assertEqual(len(set(ids.values())), 40); self.assertEqual(sorted(order), sorted(keys))
        self.assertEqual((ids, order), assign_ids(keys, 20261207))
        self.assertTrue(all(re.fullmatch(r'S[1-9]\d{3}', v) for v in ids.values()))
        self.assertNotEqual(order, keys)

    def test_second_batch_never_reuses_issued_ids(self):
        # D76: without exclusion a 20-key batch gets exactly the first 20 IDs of a 40-key batch
        first, _ = assign_ids([f'k{i}' for i in range(40)], 20261207)
        plain, _ = assign_ids([f'f{i}' for i in range(20)], 20261207)
        self.assertTrue(set(plain.values()) <= set(first.values()))
        fresh, order = assign_ids([f'f{i}' for i in range(20)], 20261207, set(first.values()))
        self.assertFalse(set(fresh.values()) & set(first.values()))
        self.assertEqual(len(set(fresh.values())), 20); self.assertEqual(sorted(order), sorted(fresh))
        self.assertEqual((fresh, order), assign_ids([f'f{i}' for i in range(20)], 20261207, set(first.values())))
        self.assertEqual(assign_ids([f'k{i}' for i in range(40)], 20261207, ()), assign_ids([f'k{i}' for i in range(40)], 20261207))


if __name__ == '__main__':
    unittest.main()
