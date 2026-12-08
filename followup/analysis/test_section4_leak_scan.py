"""Unit tests for section4_leak_scan.py (synthetic reference; no protocol text needed)."""
import unittest
import section4_leak_scan as s

REF = """## 4. Rules
### 4.2 Implemented [V: `X.y`]
`type` (incl. arrays); `nullable` (3.0) honoured; `required`; **vendor `x-*` dropped**.

### 4.3 Not implemented / unreliable
SILENT: format, pattern, numeric min/max; `additionalProperties` → SILENT for map paths. **Evidence only:** null on a field not marked nullable; 5.0 vs integer.

### 4.5 Rules
| SC-B4 | x | CONTRA | → A2 |
| PV | provenance | — | evidence only |
"""


class Terms(unittest.TestCase):
    def test_ids_and_items_come_from_reference(self):
        ids, items = s.reference_terms(REF)
        self.assertIn('SC-B4', ids); self.assertIn('PV', ids); self.assertIn('evidence only', ids)
        self.assertNotIn('SC-S1', ids)  # not in this reference
        names = [x for _, x in items]
        for t in ('nullable', 'format', 'numeric min/max', 'additionalProperties', 'null on a field not marked nullable'):
            self.assertIn(t, names)
        self.assertFalse(any('SILENT' in n or 'Evidence only' in n for n in names))

    def test_hits_and_changed_lines(self):
        guide = "Label S1 (see SC-B4).\nA value outside the documented format.\nNothing here."
        _, _, hits = s.scan(REF, guide, base_text="Label S1 (see SC-B4).\nNothing here.")
        kinds = {(h[1], h[2], h[3]) for h in hits}
        self.assertIn(('SC-B4', 1, False), kinds)
        self.assertIn(('format', 2, True), kinds)
        self.assertEqual(len(hits), 2)

    def test_whole_word_only(self):
        _, _, hits = s.scan(REF, "information about P10 and SC-B40 and formatting", None)
        self.assertEqual(hits, [])


if __name__ == '__main__':
    unittest.main()
