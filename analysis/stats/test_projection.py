"""Tests for projection.py. Run: python3 -m unittest analysis/stats/test_projection.py"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import projection  # noqa: E402


class Projection(unittest.TestCase):
    def test_fit(self):
        a, b = projection.fit([(1000, 12.0), (2000, 14.0), (3000, 16.0)])
        self.assertAlmostEqual(a, 10.0)
        self.assertAlmostEqual(b, 0.002)

    def test_projection(self):
        with tempfile.TemporaryDirectory() as d:
            dev = os.path.join(d, "calls.jsonl")
            with open(dev, "w") as f:
                for pt, ms in ((1000, 12000), (2000, 14000), (3000, 16000)):
                    f.write(json.dumps({"arm": "A", "promptTokens": pt, "totalMs": ms, "fromCache": False,
                                        "userPrompt": "x" * (pt * 4 - 400)}) + "\n")
                f.write(json.dumps({"arm": "A", "promptTokens": 9999, "totalMs": 1, "fromCache": True}) + "\n")
            rates = projection.dev_rates([f"A={dev}"], 400)
            self.assertEqual(rates["A"]["n"], 3)                      # cached call ignored
            self.assertAlmostEqual(rates["A"]["chars_per_token"], 4.0)
            held = [{"project": "p", "systemChars": 400,
                     "calls": [{"arm": "A", "seed": s, "chars": 8000} for s in (1, 2, 3, 4, 5)]}]
            secs, calls = projection.project(rates, held)
            self.assertEqual(calls["A"], 5)
            self.assertAlmostEqual(secs["A"], 5 * 14.0)               # 8000 chars / 4 = 2000 tokens -> 14 s
            secs3, calls3 = projection.project(rates, held, {1, 2, 3})
            self.assertEqual(calls3["A"], 3)


if __name__ == "__main__":
    unittest.main()
