"""Unit tests for agreement.py (hand-computed values)."""
import csv, os, tempfile, unittest
import numpy as np
import agreement as ag


def write_csv(path, rows):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f); w.writerow(ag.COLS); w.writerows(rows)


class Stats(unittest.TestCase):
    def test_kappa_ac1_2x2(self):
        # po = .7; kappa: pe = .5*.6 + .5*.4 = .5 -> .4; AC1: pi = (.55, .45), pe = .495 -> .205/.505
        m = np.array([[20, 5], [10, 15]])
        self.assertAlmostEqual(ag.raw(m), 0.7)
        self.assertAlmostEqual(ag.kappa(m), 0.4)
        self.assertAlmostEqual(ag.ac1(m), 0.205 / 0.505)

    def test_ac1_uses_scale_size(self):
        # perfect agreement on one category in a 3-category scale: kappa undefined, AC1 = 1
        m = np.array([[10, 0, 0], [0, 0, 0], [0, 0, 0]])
        self.assertTrue(np.isnan(ag.kappa(m)))
        self.assertAlmostEqual(ag.ac1(m), 1.0)

    def test_per_category(self):
        m = np.array([[20, 5], [10, 15]])
        r = ag.per_category(m, ['x', 'y'])
        self.assertAlmostEqual(r[0]['specific_agreement'], 40 / 55)
        self.assertAlmostEqual(r[0]['prevalence_index'], abs(20 - 15) / 50)
        self.assertAlmostEqual(r[0]['bias_index'], abs(25 - 30) / 50)

    def test_group_map_complete(self):
        self.assertEqual(set(ag.GROUP), set(ag.FINE))
        self.assertEqual(set(ag.GROUP.values()), set(ag.COARSE))


class Files(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def test_validate_and_run(self):
        a = os.path.join(self.d, 'a.csv'); b = os.path.join(self.d, 'b.csv')
        write_csv(a, [['S1', 'R1', '3', 'A1', '', '', '', 'x', '5'], ['S2', 'A2', '2', '', '', '', '', 'y', '6']])
        write_csv(b, [['S1', 'R1', '3', '', '', '', '', 'x', '5'], ['S2', 'S1', '2', '', '', '', 'spec likely inaccurate', 'y', '6']])
        self.assertEqual(ag.validate(ag.read_labels(a), 'A'), [])
        self.assertEqual(ag.main([a, b, '--aggregate-only']), 0)

    def test_validate_catches_errors(self):
        a = os.path.join(self.d, 'a.csv')
        write_csv(a, [['S1', 'R9', '4', 'R9', '', '', 'bogus', '', '0'], ['S2', 'U', '1', '', '', '', '', 'z', '3']])
        p = ag.validate(ag.read_labels(a), 'A')
        self.assertEqual(len(p), 7)  # label, confidence, amb, flag, rationale, minutes (S1); missing U reason (S2)

    def test_mismatched_ids_fail(self):
        a = os.path.join(self.d, 'a.csv'); b = os.path.join(self.d, 'b.csv')
        write_csv(a, [['S1', 'R1', '3', '', '', '', '', 'x', '5']])
        write_csv(b, [['S2', 'R1', '3', '', '', '', '', 'x', '5']])
        self.assertEqual(ag.main([a, b, '--aggregate-only']), 1)


if __name__ == '__main__':
    unittest.main()
