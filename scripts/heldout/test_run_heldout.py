"""Tests for run_heldout.py (orchestration only). Run: python3 -m unittest scripts/heldout/test_run_heldout.py"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_heldout as rh  # noqa: E402


class FakeAdapter:
    def __init__(self):
        self.deploys = []

    def deploy(self, runner, defect, version, entry):
        self.deploys.append(version)
        runner.run(["deploy", version], defect, "deploy", version)
        return "T", {}


class Args:
    def __init__(self, d):
        self.work, self.plans, self.jar, self.spec, self.redo = d, d, "restdd.jar", "spec.yaml", False
        self.export_only, self.x6 = False, True


def labels(steps):
    out = []
    for s in steps:
        if " run-suites " in s:
            out.append(s.split("--label ")[1].split()[0])
        elif " verdicts " in s:
            out.append("verdicts")
        elif s.startswith("deploy "):
            out.append(s)
    return out


class Sequence(unittest.TestCase):
    def test_dry_run_full_cycle(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "plan-select-podman_1.txt").write_text("podman|A|1|op\n")
            r = rh.Runner(Path(d, "log.jsonl"), dry_run=True)
            ad = FakeAdapter()
            rh.run_defect(r, ad, Args(d), "podman#1", {"status": "eligible"})
            self.assertEqual(ad.deploys, ["buggy", "patched", "buggy", "patched"])     # four deployments
            self.assertEqual(labels(r.steps), [
                "deploy buggy", "podman_1-bug-s1", "deploy patched", "podman_1-fix-s1", "verdicts",
                "podman_1-fix-f2", "podman_1-fix-f3", "deploy buggy", "podman_1-bug-f2", "podman_1-bug-f3", "verdicts",
                "podman_1-bug-i1", "podman_1-bug-i2", "podman_1-bug-i3", "deploy patched",
                "podman_1-fix-i1", "podman_1-fix-i2", "podman_1-fix-i3"])          # export waits for X6
            self.assertTrue(all("--only" in s for s in r.steps if " run-suites " in s))
            self.assertIn("plan-select-podman_1.txt", next(s for s in r.steps if "bug-s1" in s))
            self.assertIn("plan-full-podman_1.txt", next(s for s in r.steps if "fix-f2" in s))
            self.assertIn("plan-isolated-podman_1.txt", next(s for s in r.steps if "bug-i1" in s))

    def test_empty_selection_runs_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "plan-select-podman_2.txt").write_text("\n")
            r = rh.Runner(Path(d, "log.jsonl"), dry_run=True)
            ad = FakeAdapter()
            rh.run_defect(r, ad, Args(d), "podman#2", {"status": "eligible"})
            self.assertEqual(ad.deploys, [])

    def test_already_exported_is_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "plan-select-podman_3.txt").write_text("x\n")
            Path(d, "blinded-podman_3.jsonl").write_text("{}\n")
            ad = FakeAdapter()
            rh.run_defect(rh.Runner(Path(d, "log.jsonl"), dry_run=True), ad, Args(d), "podman#3", {})
            self.assertEqual(ad.deploys, [])

    def test_stops_early_without_candidates(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "plan-select-podman_4.txt").write_text("x\n")
            r = rh.Runner(Path(d, "log.jsonl"), dry_run=False)
            r.run = lambda cmd, *args, **kw: (r.steps.append(" ".join(cmd) if isinstance(cmd, list) else cmd) or "")
            ad = FakeAdapter()
            rh.run_defect(r, ad, Args(d), "podman#4", {})
            self.assertEqual(ad.deploys, ["buggy", "patched"])            # no plan-full file → stop after screening


class ExportAndX6(unittest.TestCase):
    def test_x6_probes_after_first_deployments(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "plan-select-podman_1.txt").write_text("x\n")
            r = rh.Runner(Path(d, "log.jsonl"), dry_run=True)
            ad = FakeAdapter()
            ad.x6 = lambda runner, defect, version: runner.run(["x6", version], defect, "x6", version)
            rh.run_defect(r, ad, Args(d), "podman#1", {})
            seq = [s for s in r.steps if s.startswith(("x6", "deploy")) or "bug-s1" in s or "fix-s1" in s]
            self.assertEqual([s.split()[0] if not s.startswith("java") else s.split("--label ")[1].split()[0] for s in seq],
                             ["deploy", "x6", "podman_1-bug-s1", "deploy", "x6", "podman_1-fix-s1", "deploy", "deploy"])

    def test_export_only_needs_x6_pass(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "plan-select-podman_1.txt").write_text("x\n")
            a = Args(d)
            a.export_only = True
            r = rh.Runner(Path(d, "log.jsonl"), dry_run=True)
            ad = FakeAdapter()
            rh.run_defect(r, ad, a, "podman#1", {"x6": "fail"})
            self.assertEqual(r.steps, [])
            rh.run_defect(r, ad, a, "podman#1", {"x6": "pass"})
            self.assertEqual(len(r.steps), 1)
            self.assertIn(" verdicts ", r.steps[0])
            self.assertEqual(ad.deploys, [])


class Logging(unittest.TestCase):
    def test_runner_logs_and_summary(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d, "log.jsonl")
            r = rh.Runner(log)
            r.run(["bash", "-c", "echo 'suites run now: 7 tests {PASS=7}'"], "podman#1", "s1", "buggy")
            r.run(["true"], "podman#1", "deploy", "buggy")
            rec = [json.loads(x) for x in log.read_text().splitlines()]
            self.assertEqual(rec[0]["tests"], 7)
            s = rh.summarise(log, "podman")
            self.assertEqual(s["suite_test_runs"], 7)
            self.assertEqual(s["count_by_kind"], {"suites": 1, "deploy": 1})
            with self.assertRaises(RuntimeError):
                r.run(["false"], "podman#1", "s1", "buggy")

    def test_safe(self):
        self.assertEqual(rh.safe("podman#13986"), "podman_13986")


if __name__ == "__main__":
    unittest.main()


class PkillSelfMatch(unittest.TestCase):
    def test_pkill_pattern_does_not_match_its_own_shell(self):
        """pkill -f must not kill the bash -lc that runs it, even when that same shell later starts the service
        (held-out starts 2 and 3, 30 Nov 2026: the step exited with no output)."""
        import re
        src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "run_heldout.py")).read()
        pats = re.findall(r"pkill -f '([^']+)'", src)
        self.assertTrue(pats)
        for pat in pats:
            shell = (f"bash -lc pkill -f '{pat}' || true; sleep 1; setsid nohup podman system service -t 0 "
                     "tcp:127.0.0.1:8082 > /var/log/restdd-podman-service.log 2>&1 < /dev/null & sleep 2")
            wsl = "wsl.exe -d Ubuntu-24.04 --cd / -u root -- " + shell
            for own in (shell, wsl, "/bin/bash -lc " + shell[8:]):
                self.assertIsNone(re.search(pat, own), (pat, own))
            for service in ("podman system service -t 0 tcp:127.0.0.1:8082",
                            "/usr/bin/podman system service -t 0 tcp:127.0.0.1:8082",
                            "/usr/local/bin/podman system service -t 0 tcp:127.0.0.1:8082"):
                self.assertIsNotNone(re.search(pat, service), (pat, service))


class TimeoutIsAFailedStep(unittest.TestCase):
    def test_timeout_logged_and_raised_as_runtime_error(self):
        import tempfile
        import run_heldout as rh
        with tempfile.TemporaryDirectory() as d:
            r = rh.Runner(Path(d) / "log.jsonl")
            with self.assertRaises(RuntimeError):
                r.run("sleep 5", "x#1", "slow", "buggy", timeout=1)
            rec = json.loads((Path(d) / "log.jsonl").read_text().splitlines()[-1])
            self.assertEqual(rec["exit"], -9)
            self.assertIn("timed out", " ".join(rec["tail"]))
