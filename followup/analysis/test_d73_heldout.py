"""Unit tests for the D73 option B+ held-out title policy (evidence.mask_title_heldout, item_title, leak_counts,
heldout_stop; build_sheets --heldout). Synthetic records only; no real data.
Run: python3 -m unittest -v test_d73_heldout   (from followup/analysis)"""
import inspect, json, os, re, subprocess, sys, tempfile, unittest
import evidence as ev
from test_evidence import CTX, step, test

TERMS = ['Access control is enforced', 'Invalid input is rejected', 'Workflow and state transitions']
P = ev.MASK_PLACEHOLDER
HERE = os.path.dirname(os.path.abspath(__file__))
def read(p):
    with open(p, encoding='utf-8') as fh:
        return fh.read()


SHA = 'a3f1c9e0b7d24c6f8e1a9b3c5d7e0f2a4b6c8d0e1f3a5b7c9d1e3f5a7b9c1d3e'   # 64-hex, like a Podman container ID


class HeldoutTitle(unittest.TestCase):
    def test_catalogue_name_masked_rest_kept(self):
        self.assertEqual(ev.mask_title_heldout('Invalid input is rejected: bad limit', TERMS),
                         (f'{P}: bad limit', ['Invalid input is rejected']))

    def test_other_leak_patterns_masked_and_logged(self):
        m, hit = ev.mask_title_heldout('Order #12 with seed and strategy B4', TERMS)
        self.assertEqual(ev.leak_scan(m), [])
        self.assertNotIn('#12', m); self.assertNotIn('seed', m); self.assertNotIn('B4', m)
        self.assertIn('pattern:hash-number (#\\d+)', hit); self.assertIn('pattern:word "seed"', hit)
        self.assertIn('Order', m)

    def test_clean_title_unchanged_and_masking_idempotent(self):
        self.assertEqual(ev.mask_title_heldout('Delete a container', TERMS), ('Delete a container', []))
        m, _ = ev.mask_title_heldout('Workflow and state transitions', TERMS)
        self.assertEqual(m, P)
        self.assertEqual(ev.mask_title_heldout(m, TERMS), (m, []))   # the placeholder itself never matches a pattern

    def test_heldout_needs_terms(self):
        with self.assertRaises(ValueError):
            ev.item_title(CTX, test(), None, heldout=True)


class Parity(unittest.TestCase):
    """DEV-1 rules 1-2: every method gets the held-out title transform on development AND held-out items, from one
    function with no switch; for a held-out item the method input equals the held-out sheet item."""
    DEV_CTX = dict(CTX, callId='dolibarr|B|1|GET /orders/{id}')
    HO_CTX = dict(CTX, callId='podman|B|1|GET /containers/json')

    def titled(self, title='Access control is enforced on #3'):
        t = test(); t['title'] = title
        return t

    def test_development_method_input_is_masked(self):
        item = ev.method_item(self.DEV_CTX, self.titled(), TERMS)
        self.assertEqual(item['title'], f'{P} on {P}')

    def test_method_input_equals_heldout_sheet_item(self):
        for ctx in (self.DEV_CTX, self.HO_CTX):
            t = self.titled()
            self.assertEqual(ev.method_item(ctx, t, TERMS), ev.build_item(ctx, t, mask_terms=TERMS, heldout=True))
            sheet = ev.render_sheet('S1', ev.build_item(ctx, t, mask_terms=TERMS, heldout=True))
            self.assertIn(ev.TITLE_LINE_PREFIX + ev.method_item(ctx, t, TERMS)['title'], sheet)

    def test_same_title_whatever_the_project(self):
        t = self.titled()
        self.assertEqual(ev.method_item(self.DEV_CTX, t, TERMS)['title'], ev.method_item(self.HO_CTX, t, TERMS)['title'])

    def test_no_switch_and_no_unmasked_variant(self):
        self.assertEqual(list(inspect.signature(ev.method_item).parameters), ['ctx', 'test', 'mask_terms'])
        for terms in (None, []):
            with self.assertRaises(ValueError):
                ev.method_item(self.DEV_CTX, self.titled(), terms)

    def test_method_input_is_the_whitelist_only(self):
        self.assertEqual(set(ev.method_item(self.DEV_CTX, self.titled(), TERMS)), set(ev.ITEM_FIELDS))

    def test_development_sheets_keep_original_titles(self):
        """D73 (development annotator sheets) unchanged; the difference to method inputs is the disclosed one."""
        t = self.titled()
        self.assertEqual(ev.build_item(self.DEV_CTX, t)['title'], 'Access control is enforced on #3')
        self.assertEqual(ev.build_item(self.DEV_CTX, t, mask_terms=TERMS)['title'], f'{P} on #3')   # old D73 transform

    def test_no_other_code_builds_items_directly(self):
        """Guard: outside evidence.py and the sheet builder, nothing under followup/ may call build_item( or
        item_title(; method code must use method_item, so the parity rule cannot be bypassed later."""
        allowed = {'evidence.py', 'build_sheets.py'}
        root = os.path.normpath(os.path.join(HERE, '..'))
        offenders = []
        for d, _, files in os.walk(root):
            for f in files:
                if f.endswith('.py') and f not in allowed and not f.startswith('test_'):
                    src = read(os.path.join(d, f))
                    if re.search(r'\b(build_item|item_title)\s*\(', src):
                        offenders.append(os.path.relpath(os.path.join(d, f), root))
        self.assertEqual(offenders, [])


class LeakReport(unittest.TestCase):
    def sheet(self, body='{"error":"Not Found"}', title='Delete a container'):
        t = test(steps=[step(1, body=body)]); t['title'] = title
        return ev.render_sheet('S1', ev.build_item(CTX, t, mask_terms=TERMS, heldout=True))

    def test_server_ids_in_exchange_counted_not_stopping(self):
        c = ev.leak_counts(self.sheet(body=json.dumps({'Id': SHA})))
        self.assertEqual(c, {('SHA-like string', 'exchange'): 1})
        self.assertFalse(ev.heldout_stop(c))

    def test_harness_identifier_in_exchange_stops(self):
        c = ev.leak_counts(self.sheet(body='{"note":"podman|C|4|POST /images/create"}'))
        self.assertIn(('call-id format', 'exchange'), c)
        self.assertTrue(ev.heldout_stop(c))

    def test_any_title_hit_stops(self):
        self.assertTrue(ev.heldout_stop({('word "seed"', 'title'): 1}))

    def test_report_has_counts_only(self):
        c = ev.leak_counts(self.sheet(body=json.dumps({'Id': SHA})))
        for (name, loc), n in c.items():
            self.assertIn(loc, ('title', 'exchange')); self.assertIsInstance(n, int)
            self.assertNotIn(SHA, name)

    def test_masked_title_line_is_clean(self):
        c = ev.leak_counts(self.sheet(title='Invalid input is rejected #7'))
        self.assertFalse(any(loc == 'title' for _, loc in c))


class Cli(unittest.TestCase):
    """build_sheets.py end to end on a synthetic run file."""
    def run_build(self, call_id, body, heldout, catalogues):
        d = tempfile.mkdtemp()
        t = test(steps=[step(1, body=body)]); t['title'] = 'Access control is enforced'
        with open(os.path.join(d, 'run.jsonl'), 'w', encoding='utf-8') as fh:
            fh.write(json.dumps({'callId': call_id, 'record': {'meta': {'label': 'x'}, 'resetRecord': None, 'tests': [t]}}) + '\n')
        with open(os.path.join(d, 'keys.txt'), 'w', encoding='utf-8') as fh:
            fh.write(f'{call_id}|0\n')
        args = [sys.executable, os.path.join(HERE, 'build_sheets.py'), os.path.join(d, 'run.jsonl'), os.path.join(d, 'keys.txt'),
                '--out', os.path.join(d, 'out'), '--project', 'Podman', '--catalogues', catalogues] + (['--heldout'] if heldout else [])
        return subprocess.run(args, cwd=HERE, capture_output=True, text=True), os.path.join(d, 'out')

    def catalogues(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, 'B.json'), 'w', encoding='utf-8') as fh:
            json.dump({'entries': [{'name': n} for n in TERMS]}, fh)
        return d

    def test_development_mode_refuses_heldout_units(self):
        r, _ = self.run_build('podman|B|1|GET /containers/json', '{}', False, self.catalogues())
        self.assertNotEqual(r.returncode, 0); self.assertIn('need --heldout', r.stdout + r.stderr)

    def test_heldout_build_masks_counts_and_writes_note(self):
        r, out = self.run_build('podman|B|1|GET /containers/json', json.dumps({'Id': SHA}), True, self.catalogues())
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        sheet = read(os.path.join(out, 'sheets', os.listdir(os.path.join(out, 'sheets'))[0]))
        self.assertIn(f'**Test title:** {P}', sheet); self.assertIn(SHA, sheet)          # title masked, exchange verbatim
        self.assertEqual(read(os.path.join(out, 'leak_scan_report.tsv')), 'SHA-like string\texchange\t1\n')
        self.assertEqual(read(os.path.join(out, 'README_TITLE_NOTE.md')).strip(), ev.HELDOUT_TITLE_NOTE)
        self.assertNotIn('Access control', r.stdout)                                      # no original title printed

    def test_heldout_build_stops_on_harness_identifier(self):
        r, _ = self.run_build('podman|B|1|GET /containers/json', '{"x":"nocodb|A|2|GET /x"}', True, self.catalogues())
        self.assertEqual(r.returncode, 1); self.assertIn('STOP', r.stdout)


if __name__ == '__main__':
    unittest.main()
