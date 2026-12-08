"""Tests for exclusion_check.py on synthetic key files (frozen hashes are patched; no real keys)."""
import json, os, tempfile, unittest
import exclusion_check as xc


class T(unittest.TestCase):
    @staticmethod
    def w(d, name, text):
        with open(os.path.join(d, name), 'w') as fh: fh.write(text)

    def make(self, d, overlap=False):
        excl = []
        # realistic format: callId starts with the project -> keys 'podman|podman|<call>|<index>'; frame lines add |defect|stratum
        frame = [f'podman|podman|C|{i}|GET /x|0|D|404' for i in range(1310)] + [f'nocodb|nocodb|G|{i}|GET /y|0|D|404' for i in range(820)]
        for i in range(130): excl.append(f'podman|podman|EX|{i}|GET /e|0')
        excl += [f'nocodb|nocodb|EX|{i}|GET /e|0' for i in range(120)]
        excl[0:3] = ['podman|podman|A|1|DELETE /images/{name}|0', 'podman|podman|A|1|DELETE /images/{name}|1', 'podman|podman|A|1|DELETE /images/{name}|2']
        excl[3] = 'podman|podman|C|4|POST /images/create|1'
        excl[4] = 'podman|podman|C|0|GET /x|1'          # shares a call ID with frame unit 'podman|podman|C|0|GET /x|0'
        if overlap: frame[0] = 'podman|podman|A|1|DELETE /images/{name}|0|D|404'
        self.w(d, 'frame_units.txt', '\n'.join(frame) + '\n'); self.w(d, 'exclusions.txt', '\n'.join(excl) + '\n')
        with open(os.path.join(d, 'frame_summary.json'), 'w') as fh: json.dump({'podman': {'N': 1310, 'frame': {'404': 1310}, 'alloc': {'404': 150}},
                   'nocodb': {'N': 820, 'frame': {'404': 820}, 'alloc': {'404': 90}}}, fh)
        xc.FROZEN = {'frame_units.txt': xc.sha_lines(frame), 'exclusions.txt': xc.sha_lines(excl),
                     'frame_summary.json': xc._sha_file(os.path.join(d, 'frame_summary.json'))}

    def test_pass(self):
        with tempfile.TemporaryDirectory() as d:
            self.make(d); r = xc.run(d)
            self.assertTrue(all(ok for _, ok, _ in r), [n for n, ok, _ in r if not ok])

    def test_overlap_detected(self):
        with tempfile.TemporaryDirectory() as d:
            self.make(d, overlap=True); r = dict((n, ok) for n, ok, _ in xc.run(d))
            self.assertFalse(r['no excluded key is in the frame (overlap = 0)'])

    def test_old_wrong_key_format_is_caught_not_silently_passed(self):
        # keys WITHOUT the doubled project prefix never share a call ID with the frame -> format control must FAIL
        with tempfile.TemporaryDirectory() as d:
            self.make(d)
            with open(os.path.join(d, 'frame_units.txt')) as fh: raw = fh.read()
            fl = [l.replace('podman|podman|', 'podman|').replace('nocodb|nocodb|', 'nocodb|') for l in raw.split('\n') if l]
            self.w(d, 'frame_units.txt', '\n'.join(fl) + '\n')
            xc.FROZEN['frame_units.txt'] = xc.sha_lines(fl)
            r = dict((n, ok) for n, ok, _ in xc.run(d))
            self.assertFalse(r['format control: some excluded keys share a call ID with frame units (overlap check not vacuous)'])

    def test_hash_mismatch_detected(self):
        with tempfile.TemporaryDirectory() as d:
            self.make(d)
            with open(os.path.join(d, 'exclusions.txt'), 'a') as fh: fh.write('podman|NEW|0\n')
            r = dict((n, ok) for n, ok, _ in xc.run(d))
            self.assertFalse(r['exclusions.txt SHA-256 = frozen']); self.assertFalse(r['exclusions: 250 lines, all unique'])

    def test_output_prints_no_keys(self):
        with tempfile.TemporaryDirectory() as d:
            self.make(d)
            text = ' '.join(f'{n} {i}' for n, _, i in xc.run(d))
            self.assertNotIn('DELETE', text); self.assertNotIn('GET /e', text); self.assertNotIn('EX|1', text)


if __name__ == '__main__':
    unittest.main()
