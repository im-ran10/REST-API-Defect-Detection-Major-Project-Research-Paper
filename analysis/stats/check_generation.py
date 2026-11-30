#!/usr/bin/env python3
"""check_generation.py — completeness and configuration check of a held-out generation run (freeze condition 6,
friend's priority 1: "verify the call counts; check missing calls and schema failures").

    python3 analysis/stats/check_generation.py system/runs/heldout-podman --project podman
    python3 analysis/stats/check_generation.py system/runs/heldout-nocodb --project nocodb

Reads only the run's own files (manifest.json, calls.jsonl, selection.jsonl); never benchmark ground truth.

Hard checks (exit code 1 if any fails):
  - manifest matches the frozen configuration (FREEZE_MANIFEST): commit, clean tree, model, decoding, s, arms,
    seeds, system prompt, operation list, exploration record; the run finished;
  - every expected call (arm x seed x operation) is present exactly once, and nothing unexpected is present;
  - selection.jsonl has one row per B/C call.
Reported, not failed (they are results, kept as data): schema-invalid calls, prompt-too-long errors, outputs cut at
the token cap, thinking output, cached calls, model time. Writes generation-check.json next to calls.jsonl.
"""
import argparse
import json
import os
import statistics
import sys
from collections import Counter, defaultdict

FREEZE_COMMIT = "9ca246e1114a13d73eb78fb7c7cd01b13dddbaa8"
MODEL = "qwen3:4b-instruct-2507-q4_K_M"
DIGEST_PREFIX = "0edcdef34593"
SYSTEM_PROMPT = "5b759f15501b8a2748320562ab434b78f7e6dfc4313902a8456a3ba3e01212ec"
OPTIONS = {"numCtx": 16384, "numPredict": 2048, "temperature": 0.7, "topP": 0.8, "topK": 20,
           "repeatPenalty": 1.0, "presencePenalty": 1.5}
ARMS = ["A", "B", "C"]
SEEDS = [1, 2, 3, 4, 5]
S = 3
PROJECTS = {
    "podman": {"ops": 165, "opsSha": "15d58cec3c2a436c3dde452ceb23103e33621ec0408458faf4378b322e03891c",
               "record": "eb00fb4e08a9439e021eb06bac18d1cf4c7630d994cfedb1c5065455d5562eca"},
    "nocodb": {"ops": 126, "opsSha": "095f71ce6db0e538cf0a69e13ae7e8d64cffb632eb796b9613227706c8c7e9fa",
               "record": "7766a96847909e94c71973d9dc976b53f0e5ec9abbd805a2c6b02c7f8432e38e"},
}


def check_manifest(m, project, dirty_note=None):
    want = PROJECTS[project]
    problems = []

    def need(ok, what):
        if not ok:
            problems.append(what)

    need(m.get("gitCommit") == FREEZE_COMMIT, f"gitCommit {m.get('gitCommit')} != freeze-v1 {FREEZE_COMMIT}")
    if not dirty_note:  # a dirty tree may be explained (e.g. untracked folders only); the note is kept in the output
        need(m.get("gitDirty") is False, f"gitDirty {m.get('gitDirty')} (working tree must be clean)")
    model = m.get("model", {})
    need(model.get("name") == MODEL, f"model {model.get('name')}")
    need(str(model.get("digest", "")).startswith(DIGEST_PREFIX), f"model digest {model.get('digest')}")
    opts = m.get("options", {})
    for k, v in OPTIONS.items():
        need(opts.get(k) == v, f"option {k} = {opts.get(k)} (frozen {v})")
    need(opts.get("think") in (False, None), f"think = {opts.get('think')}")
    need(m.get("s") == S, f"s = {m.get('s')}")
    need(m.get("arms") == ARMS, f"arms {m.get('arms')}")
    need(m.get("seeds") == SEEDS, f"seeds {m.get('seeds')}")
    need(m.get("systemPromptSha256") == SYSTEM_PROMPT, f"system prompt {m.get('systemPromptSha256')}")
    need(m.get("operationCount") == want["ops"], f"operationCount {m.get('operationCount')} (frozen {want['ops']})")
    need(m.get("operationListSha256") == want["opsSha"], f"operationListSha256 {m.get('operationListSha256')}")
    need(m.get("featureRecordSha256") == want["record"], f"featureRecordSha256 {m.get('featureRecordSha256')}")
    need(m.get("armsShareOneConfiguration") is True, "armsShareOneConfiguration not true")
    need("finishedAt" in m, "run not finished (no finishedAt in manifest)")
    return problems


def check(work, project, dirty_note=None):
    m = json.load(open(os.path.join(work, "manifest.json")))
    problems = check_manifest(m, project, dirty_note)
    ops = m.get("operations", [])
    expected = {f"{project}|{a}|{s}|{o}" for o in ops for s in SEEDS for a in ARMS}

    seen = Counter()
    per_arm = defaultdict(lambda: {"calls": 0, "schemaValid": 0, "promptTooLong": 0, "otherError": 0,
                                   "cutAtCap": 0, "thinking": 0, "cached": 0, "tests": 0, "validTests": 0, "ms": []})
    per_arm_seed = defaultdict(lambda: [0, 0])
    invalid_ops = Counter()
    for line in open(os.path.join(work, "calls.jsonl")):
        if not line.strip():
            continue
        c = json.loads(line)
        seen[c["callId"]] += 1
        a = per_arm[c["arm"]]
        a["calls"] += 1
        err = c.get("error")
        if err:
            a["promptTooLong" if err.startswith("PROMPT_TOO_LONG") else "otherError"] += 1
        if c.get("doneReason") == "length":
            a["cutAtCap"] += 1
        if c.get("thinkingDetected"):
            a["thinking"] += 1
        if c.get("fromCache"):
            a["cached"] += 1
        elif c.get("totalMs") is not None:
            a["ms"].append(c["totalMs"])
        v = c.get("validation", {})
        pas = per_arm_seed[(c["arm"], c["seed"])]
        pas[0] += 1
        if v.get("schemaValid"):
            a["schemaValid"] += 1
            pas[1] += 1
        else:
            invalid_ops[c["operation"]] += 1
        for t in v.get("tests", []):
            a["tests"] += 1
            a["validTests"] += bool(t.get("structurallyValid"))

    missing = sorted(expected - set(seen))
    unexpected = sorted(set(seen) - expected)
    duplicates = sorted(k for k, n in seen.items() if n > 1)
    if missing:
        problems.append(f"{len(missing)} expected calls missing")
    if unexpected:
        problems.append(f"{len(unexpected)} unexpected calls")
    if duplicates:
        problems.append(f"{len(duplicates)} calls present more than once")

    sel_path = os.path.join(work, "selection.jsonl")
    sel_rows = sum(1 for line in open(sel_path) if line.strip()) if os.path.exists(sel_path) else 0
    want_sel = 2 * len(SEEDS) * len(ops)
    if sel_rows != want_sel:
        problems.append(f"selection.jsonl has {sel_rows} rows (expected {want_sel})")

    arms_out = {}
    for arm in ARMS:
        a = per_arm[arm]
        ms = a.pop("ms")
        a["freshCallSeconds"] = ({"median": round(statistics.median(ms) / 1000, 1),
                                  "mean": round(statistics.mean(ms) / 1000, 1),
                                  "totalHours": round(sum(ms) / 3.6e6, 2)} if ms else None)
        a["schemaValidPct"] = round(100 * a["schemaValid"] / a["calls"], 1) if a["calls"] else None
        a["schemaValidBySeed"] = {str(s): f"{per_arm_seed[(arm, s)][1]}/{per_arm_seed[(arm, s)][0]}" for s in SEEDS}
        arms_out[arm] = a

    summary = m.get("summary", {})
    out = {
        "project": project, "work": os.path.abspath(work), "ok": not problems, "problems": problems,
        "gitDirty": m.get("gitDirty"), "gitDirtyNote": dirty_note,
        "expectedCalls": len(expected), "presentCalls": sum(seen.values()), "distinctCalls": len(seen),
        "missing": missing, "unexpected": unexpected, "duplicates": duplicates,
        "selectionRows": sel_rows, "arms": arms_out,
        "operationsWithSchemaInvalidCalls": len(invalid_ops),
        "wallHours": round(m["wallMs"] / 3.6e6, 2) if "wallMs" in m else None,
        "gpuPauses": summary.get("pauses"), "gpuPausedMinutes": round(summary["pausedMs"] / 60000, 1)
        if summary.get("pausedMs") is not None else None,
    }
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("work", help="generation work folder (manifest.json, calls.jsonl)")
    p.add_argument("--project", required=True, choices=sorted(PROJECTS))
    p.add_argument("--dirty-note", help="only if gitDirty was inspected and explained (e.g. untracked folders only, "
                                        "no tracked change); the note is written to generation-check.json")
    a = p.parse_args()
    out = check(a.work, a.project, a.dirty_note)
    with open(os.path.join(a.work, "generation-check.json"), "w") as f:
        json.dump(out, f, indent=2)
    print(f"{out['project']}: {out['presentCalls']} calls present, {out['expectedCalls']} expected; "
          f"missing {len(out['missing'])}, unexpected {len(out['unexpected'])}, duplicates {len(out['duplicates'])}; "
          f"selection rows {out['selectionRows']}")
    if out["gitDirtyNote"]:
        print(f"gitDirty {out['gitDirty']} — explained: {out['gitDirtyNote']}")
    print(f"wall {out['wallHours']} h, GPU pauses {out['gpuPauses']} ({out['gpuPausedMinutes']} min)")
    for arm, s in out["arms"].items():
        fc = s["freshCallSeconds"] or {}
        print(f"  {arm}: schema-valid {s['schemaValid']}/{s['calls']} ({s['schemaValidPct']}%) | valid tests "
              f"{s['validTests']}/{s['tests']} | prompt too long {s['promptTooLong']} | cut at cap {s['cutAtCap']} | "
              f"thinking {s['thinking']} | cached {s['cached']} | median {fc.get('median')} s")
        print(f"     schema-valid by seed: {s['schemaValidBySeed']}")
    if out["problems"]:
        print("CHECK FAILED:")
        for pr in out["problems"]:
            print("  - " + pr)
        sys.exit(1)
    print("CHECK OK — configuration matches freeze-v1 and every expected call is present exactly once")


if __name__ == "__main__":
    main()
