import json
import os
import tempfile
import unittest

import check_generation as cg


def make_run(d, ops, drop=0, dup=False, commit=cg.FREEZE_COMMIT, invalid=0, dirty=False):
    want = cg.PROJECTS["podman"]
    m = {"project": "podman", "gitCommit": commit, "gitDirty": dirty, "s": 3, "arms": ["A", "B", "C"],
         "seeds": [1, 2, 3, 4, 5], "operations": ops, "operationCount": want["ops"], "operationListSha256": want["opsSha"],
         "featureRecordSha256": want["record"], "systemPromptSha256": cg.SYSTEM_PROMPT, "armsShareOneConfiguration": True,
         "model": {"name": cg.MODEL, "digest": cg.DIGEST_PREFIX + "ab"}, "options": dict(cg.OPTIONS, think=False),
         "finishedAt": "x", "wallMs": 3600000, "summary": {"pauses": 0, "pausedMs": 0}}
    json.dump(m, open(os.path.join(d, "manifest.json"), "w"))
    rows = []
    for o in ops:
        for s in cg.SEEDS:
            for a in cg.ARMS:
                rows.append({"callId": f"podman|{a}|{s}|{o}", "arm": a, "seed": s, "operation": o, "totalMs": 9000,
                             "doneReason": "stop", "validation": {"schemaValid": True, "tests": [{"structurallyValid": True}]}})
    for r in rows[:invalid]:
        r["validation"] = {"schemaValid": False, "tests": []}
    rows = rows[drop:]
    if dup:
        rows.append(rows[0])
    with open(os.path.join(d, "calls.jsonl"), "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in rows)
    with open(os.path.join(d, "selection.jsonl"), "w") as f:
        f.writelines("{}\n" for _ in range(2 * 5 * len(ops)))


class T(unittest.TestCase):
    def test_complete_run_ok_and_schema_failures_only_reported(self):
        with tempfile.TemporaryDirectory() as d:
            make_run(d, ["GET /a", "POST /b"], invalid=2)
            out = cg.check(d, "podman")
            self.assertTrue(out["ok"], out["problems"])
            self.assertEqual(out["presentCalls"], 30)
            self.assertEqual(out["arms"]["A"]["schemaValid"] + out["arms"]["B"]["schemaValid"], 18)

    def test_missing_and_duplicate_fail(self):
        with tempfile.TemporaryDirectory() as d:
            make_run(d, ["GET /a"], drop=2, dup=True)
            out = cg.check(d, "podman")
            self.assertFalse(out["ok"])
            self.assertEqual(len(out["missing"]), 2)
            self.assertEqual(len(out["duplicates"]), 1)

    def test_wrong_commit_fails(self):
        with tempfile.TemporaryDirectory() as d:
            make_run(d, ["GET /a"], commit="deadbeef")
            out = cg.check(d, "podman")
            self.assertFalse(out["ok"])
            self.assertTrue(any("gitCommit" in p for p in out["problems"]))

    def test_dirty_fails_unless_explained(self):
        with tempfile.TemporaryDirectory() as d:
            make_run(d, ["GET /a"], dirty=True)
            self.assertFalse(cg.check(d, "podman")["ok"])
            out = cg.check(d, "podman", dirty_note="untracked g1 folders only")
            self.assertTrue(out["ok"], out["problems"])
            self.assertEqual(out["gitDirtyNote"], "untracked g1 folders only")


if __name__ == "__main__":
    unittest.main()
