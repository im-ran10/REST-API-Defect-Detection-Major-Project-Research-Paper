#!/usr/bin/env python3
"""heldout_audit.py — independent recomputation of the held-out results from the raw run records (paper audit).

    python3 analysis/audit/heldout_audit.py EVIDENCE_ROOT --out docs/paper/audit/heldout_audit.json

EVIDENCE_ROOT is an unpacked copy of the owner's records (`heldout-evidence.tgz`): projects/…/system/runs/heldout-*,
restdd-validator/, a4-podman/, a4-nocodb/. Researcher-side only (reads validator records); never imported by system
code. Written independently of analysis/stats and analysis/review: it does not import them. It re-derives the D4.1
classes from the execution records, the analysis set from the validator records, Y from candidates + attribution +
reviewer CSVs, and the statistics (exact sign-flip, Holm, bootstrap, McNemar, kappa, Wilson) from scratch, then
compares each with the pipeline's own outputs and lists every mismatch. Writes aggregates only (counts, ids of
defects); no README text, no test bodies.
"""
import argparse
import csv
import glob
import itertools
import json
import math
import os
import random
import re
from collections import Counter, defaultdict

ARMS = ("A", "B", "C")
SEEDS = (1, 2, 3, 4, 5)
PROJECTS = ("podman", "nocodb")


def jl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def arm_of(call_id):
    return call_id.split("|")[1]


def seed_of(call_id):
    return int(call_id.split("|")[2])


# ---------------------------------------------------------------- D4.1 classes (independent re-statement of §8–§9)
def classify(outs):
    if not outs or "INFRA_ERROR" in outs:
        return "ERROR_INFRA"
    if "INVALID" in outs:
        return "ERROR_TEST"
    npass = outs.count("PASS")
    if npass == len(outs):
        return "PASS"
    if npass:
        return "FLAKY"
    return "SETUP" if outs.count("SETUP_ERROR") == len(outs) else "FAIL"


def resolve(b, p):
    if b == "SETUP" and p == "SETUP":
        return "ERROR_TEST", "ERROR_TEST"
    return ("FAIL" if b == "SETUP" else b), ("FAIL" if p == "SETUP" else p)


def is_candidate(bo, po):
    b, p = resolve(classify(bo), classify(po))
    return b == "FAIL" and p == "PASS"


# ---------------------------------------------------------------- statistics (from scratch)
def sign_flip_exact(d):
    nz = [x for x in d if x != 0]
    n = len(d)
    obs = abs(sum(d) / n)
    if not nz:
        return 1.0, 0
    hits = 0
    for signs in itertools.product((1, -1), repeat=len(nz)):
        if abs(sum(s * x for s, x in zip(signs, nz)) / n) >= obs - 1e-12:
            hits += 1
    return hits / 2 ** len(nz), len(nz)


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = run
    return adj


def bootstrap(d, n=20000, seed=7):
    rnd = random.Random(seed)
    means = sorted(sum(rnd.choice(d) for _ in d) / len(d) for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n) - 1]


def mcnemar(b_only, a_only):
    n = b_only + a_only
    if n == 0:
        return 1.0
    k = min(b_only, a_only)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n * 2
    return min(1.0, p)


def wilson(k, n, z=1.959964):
    if n == 0:
        return None
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return round(c - h, 4), round(c + h, 4)


def kappa(a, b):
    cats = sorted(set(a) | set(b))
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


# ---------------------------------------------------------------- per project
def generation(work):
    out = {}
    for arm in ARMS:
        out[arm] = Counter()
    for c in jl(os.path.join(work, "calls.jsonl")):
        g = out[c["arm"]]
        g["calls"] += 1
        v = c.get("validation") or {}
        g["schemaValidCalls"] += bool(v.get("schemaValid"))
        g["cutAtCap"] += c.get("doneReason") == "length"
        g["promptTokens"] += c.get("promptTokens") or 0
        g["outputTokens"] += c.get("outputTokens") or 0
        g["modelMs"] += c.get("totalMs") or 0
        if v.get("schemaValid"):
            for t in v.get("tests", []):
                g["testsGenerated"] += 1
                if t.get("structurallyValid"):
                    g["testsStructurallyValid"] += 1
                    g["rt4_" + t.get("assertionClass", "?")] += 1
    return {a: dict(out[a]) for a in ARMS}


def default_slots(work):
    c = Counter()
    tot = Counter()
    for r in jl(os.path.join(work, "selection.jsonl")):
        for s in r["slots"]:
            tot[r["arm"]] += 1
            c[r["arm"]] += s["reason"].startswith("default")
    return {a: {"default": c[a], "slots": tot[a]} for a in ("B", "C")}


def load_runs(work):
    """exec-<safe>-<bug|fix>-<label>.jsonl -> {(safe, version, label): {testKey: (outcome, test)}}"""
    runs, suites = {}, {}
    for f in glob.glob(os.path.join(work, "exec-*.jsonl")):
        m = re.match(r"exec-(.+)-(bug|fix)-([sfi]\d)\.jsonl$", os.path.basename(f))
        if not m:
            continue
        key = (m.group(1), m.group(2), m.group(3))
        tests, n_suites = {}, 0
        for r in jl(f):
            n_suites += 1
            rec = r.get("record") or {}
            for t in rec.get("tests", []):
                tests[f"{r['callId']}#{t['index']}"] = (t.get("outcome"), t)
        runs[key], suites[key] = tests, n_suites
    return runs, suites


def defect_stages(runs, safe):
    """Re-derive screening, full and isolated stages for one defect from its runs."""
    sb, sp = runs.get((safe, "bug", "s1")), runs.get((safe, "fix", "s1"))
    if sb is None or sp is None:
        return None
    st = {"screenTests": len(sb), "screenClasses": Counter(), "screenCandidatesByArm": Counter(),
          "patchedFailByArm": Counter(), "patchedEvaluableByArm": Counter(), "screenCandidateTests": [],
          "screenClassesByArm": defaultdict(Counter), "versionDifferingTests": []}
    rerun = set()
    for k, (ob, _) in sb.items():
        op = sp.get(k, (None, None))[0]
        b, p = resolve(classify([ob]), classify([op] if op else []))
        st["screenClasses"][f"{b}/{p}"] += 1
        arm = arm_of(k)
        st["screenClassesByArm"][arm][f"{b}/{p}"] += 1
        if b != p:
            st["versionDifferingTests"].append({"test": k, "buggy": b, "patched": p})
        if p in ("PASS", "FAIL", "FLAKY"):
            st["patchedEvaluableByArm"][arm] += 1
            st["patchedFailByArm"][arm] += p == "FAIL"
        if is_candidate([ob], [op] if op else []):
            st["screenCandidatesByArm"][arm] += 1
            st["screenCandidateTests"].append(k)
            rerun.add(k.rsplit("#", 1)[0])
    full_labels = ["s1", "f2", "f3"]
    has_full = all((safe, v, l) in runs for v in ("bug", "fix") for l in full_labels)
    st["fullRun"] = has_full
    iso = []
    if has_full:
        flaky = Counter()
        n_rerun_tests = 0
        for k in sb:
            if k.rsplit("#", 1)[0] not in rerun:
                continue
            n_rerun_tests += 1
            bo = [runs[(safe, "bug", l)].get(k, ("INFRA_ERROR",))[0] for l in full_labels]
            po = [runs[(safe, "fix", l)].get(k, ("INFRA_ERROR",))[0] for l in full_labels]
            b, p = resolve(classify(bo), classify(po))
            if "FLAKY" in (b, p):
                flaky[arm_of(k)] += 1
            if is_candidate(bo, po):
                iso.append(k)
        st["fullRerunTests"] = n_rerun_tests
        st["fullFlakyByArm"] = dict(flaky)
        st["afterFull"] = sorted(iso)
    iso_labels = ["i1", "i2", "i3"]
    if iso and all((safe, v, l) in runs for v in ("bug", "fix") for l in iso_labels):
        st["afterIsolated"] = sorted(k for k in iso if is_candidate(
            [runs[(safe, "bug", l)].get(k, ("INFRA_ERROR",))[0] for l in iso_labels],
            [runs[(safe, "fix", l)].get(k, ("INFRA_ERROR",))[0] for l in iso_labels]))
    st["screenClasses"] = dict(st["screenClasses"])
    st["screenClassesByArm"] = {a: dict(v) for a, v in sorted(st["screenClassesByArm"].items())}
    for f in ("screenCandidatesByArm", "patchedFailByArm", "patchedEvaluableByArm"):
        st[f] = dict(st[f])
    return st


def execution_totals(runs, suites):
    out = defaultdict(Counter)  # arm -> outcome counts over all runs
    s1 = defaultdict(Counter)   # arm -> outcome counts over screening runs (both versions)
    rt4 = defaultdict(Counter)  # arm -> assertion class over screening buggy tests that executed
    for (safe, ver, lab), tests in runs.items():
        for k, (o, t) in tests.items():
            a = arm_of(k)
            out[a][o] += 1
            if lab == "s1":
                s1[a][o] += 1
                if ver == "bug" and o not in ("INVALID", "INFRA_ERROR"):
                    rt4[a][t.get("assertionClass", "?")] += 1
    suite_runs = sum(suites.values())
    return ({a: dict(out[a]) for a in sorted(out)}, {a: dict(s1[a]) for a in sorted(s1)},
            {a: dict(rt4[a]) for a in sorted(rt4)}, suite_runs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    R = a.root
    runs_dir = os.path.join(R, "projects/rest-api-defect-detection/system/runs")
    issues, res = [], {"projects": {}}

    analysis_set = {"main": [], "sens": []}
    all_y = {"primary": {}, "secondary": {}}
    for proj in PROJECTS:
        work = os.path.join(runs_dir, f"heldout-{proj}")
        rec = json.load(open(os.path.join(R, "restdd-validator", f"x6x7-{proj}.json")))
        P = res["projects"][proj] = {}
        P["generation"] = generation(work)
        P["defaultSlots"] = default_slots(work)
        runs, suites = load_runs(work)
        P["executedTestRunsByArm"], P["screeningRunsByArm"], P["rt4ExecutedBuggyS1"], P["suiteRuns"] = \
            execution_totals(runs, suites)
        P["executedTestRunsTotal"] = sum(sum(v.values()) for v in P["executedTestRunsByArm"].values())
        # selection plans vs screening suites
        plans = {}
        for f in glob.glob(os.path.join(R, "restdd-validator", f"select-{proj}", "plan-select-*.txt")):
            safe = os.path.basename(f)[len("plan-select-"):-4]
            plans[safe] = [x.strip() for x in open(f).read().splitlines() if x.strip()]
        P["selectedSuitesByArm"] = dict(Counter(arm_of(c) for v in plans.values() for c in v))
        P["selectedSuitesTotal"] = sum(len(v) for v in plans.values())
        # defects
        D = P["defects"] = {}
        for d, e in sorted(rec.items()):
            safe = d.replace("#", "_")
            stg = defect_stages(runs, safe)
            cands = jl(os.path.join(work, f"candidates-{safe}.jsonl")) if os.path.exists(
                os.path.join(work, f"candidates-{safe}.jsonl")) else []
            att = {x["candidateId"]: x["attribution"] for x in jl(os.path.join(work, f"attribution-{safe}.jsonl"))} \
                if os.path.exists(os.path.join(work, f"attribution-{safe}.jsonl")) else {}
            D[d] = {"status": e.get("status"), "x6": e.get("x6"), "primary": e.get("primary", True),
                    "selectedSuites": len(plans.get(safe, [])),
                    "selectedByArm": dict(Counter(arm_of(c) for c in plans.get(safe, []))),
                    "screeningSuitesRun": (suites.get((safe, "bug", "s1")), suites.get((safe, "fix", "s1"))),
                    "stages": stg, "candidates": [{k: c[k] for k in ("candidateId", "callId", "index", "arm", "seed",
                                                                      "strategy", "assertionClass")} | {
                        "attribution": att.get(c["candidateId"])} for c in cands]}
            # consistency: recomputed final candidates == exported candidates (only exported for X6 pass)
            if stg and "afterIsolated" in stg:
                exp = sorted(f"{c['callId']}#{c['index']}" for c in cands)
                if e.get("x6") == "pass" and exp != stg["afterIsolated"]:
                    issues.append(f"{d}: recomputed isolated candidates {stg['afterIsolated']} != exported {exp}")
            if plans.get(safe) and stg and D[d]["screeningSuitesRun"][0] != len(plans[safe]):
                issues.append(f"{d}: selected {len(plans[safe])} suites, screening ran {D[d]['screeningSuitesRun'][0]} "
                              "(buggy)")
            in_main = e.get("status") == "eligible" and e.get("x6") == "pass" and e.get("primary", True)
            in_sens = e.get("status") == "eligible" and e.get("x6") in ("pass", "not-established") and \
                e.get("primary", True)
            if in_main:
                analysis_set["main"].append((proj, d))
            if in_sens:
                analysis_set["sens"].append((proj, d))
        # reviewer verdicts
        rv = os.path.join(work, "review")
        if os.path.isdir(rv):
            c1 = {r["groupId"]: r["verdict"] for r in csv.DictReader(open(os.path.join(rv, "coder1_podman.csv"),
                                                                            encoding="utf-8-sig"))}
            c2 = {r["groupId"]: r["verdict"] for r in csv.DictReader(open(os.path.join(rv, "coder2_podman.csv"),
                                                                            encoding="utf-8-sig"))}
            gids = sorted(set(c1) | set(c2))
            exp = jl(os.path.join(rv, "expanded.jsonl"))
            P["review"] = {"groups": len(gids), "reviewer1": dict(Counter(c1.values())),
                           "reviewer2": dict(Counter(c2.values())),
                           "kappa": kappa([c1.get(g) for g in gids], [c2.get(g) for g in gids]) if gids else None,
                           "confirmedByBoth": sum(c1.get(g) == "Confirmed" and c2.get(g) == "Confirmed" for g in gids),
                           "expandedRows": len(exp)}
            for x in exp:
                both = x["reviewer1"] == "Confirmed" and x["reviewer2"] == "Confirmed"
                if both != x.get("confirmedByBoth"):
                    issues.append(f"expanded {x['candidateId']}: confirmedByBoth {x.get('confirmedByBoth')} vs rule {both}")
            P["_expanded"] = {x["candidateId"]: x for x in exp}
        # Y per defect/arm/seed
        for d, info in D.items():
            for out_kind in ("primary", "secondary"):
                for arm in ARMS:
                    for s in SEEDS:
                        hit = 0
                        for c in info["candidates"]:
                            if c["arm"] == arm and c["seed"] == s:
                                if out_kind == "primary" and c["attribution"] == "Attributed":
                                    hit = 1
                                if out_kind == "secondary":
                                    ex = P.get("_expanded", {}).get(c["candidateId"])
                                    if ex and ex["reviewer1"] == "Confirmed" and ex["reviewer2"] == "Confirmed":
                                        hit = 1
                        all_y[out_kind][(proj, d, arm, s)] = hit
        P.pop("_expanded", None)

    # compare Y with the pipeline's y csvs
    an = os.path.join(runs_dir, "heldout-analysis")
    for kind in ("primary", "secondary"):
        for st in ("main", "sens"):
            rows = list(csv.DictReader(open(os.path.join(an, f"y-{kind}-{st}.csv"))))
            want = {(proj, d) for proj, d in analysis_set[st]}
            got = {(r["project"], r["defect"]) for r in rows}
            if got != want:
                issues.append(f"y-{kind}-{st}: defect set differs: only pipeline {sorted(got - want)}, "
                              f"only audit {sorted(want - got)}")
            for r in rows:
                mine = all_y[kind][(r["project"], r["defect"], r["arm"], int(r["seed"]))]
                if str(mine) != r["y"]:
                    issues.append(f"y-{kind}-{st}: {r['defect']} {r['arm']} s{r['seed']}: pipeline {r['y']} vs audit {mine}")
            if len(rows) != len(want) * 15:
                issues.append(f"y-{kind}-{st}: {len(rows)} rows, expected {len(want) * 15}")

    # statistics from scratch
    res["analysis"] = {}
    for kind in ("primary", "secondary"):
        for st in ("main", "sens"):
            defs = analysis_set[st]
            p = {(proj, d, arm): sum(all_y[kind][(proj, d, arm, s)] for s in SEEDS) / 5 for proj, d in defs
                 for arm in ARMS}
            out = {"defects": len(defs), "byProject": dict(Counter(x[0] for x in defs)),
                   "rateByArm": {arm: round(sum(p[(pr, d, arm)] for pr, d in defs) / len(defs), 4) for arm in ARMS},
                   "rateByArmProject": {proj: {arm: round(sum(p[(pr, d, arm)] for pr, d in defs if pr == proj) /
                                                          max(1, sum(pr == proj for pr, _ in defs)), 4) for arm in ARMS}
                                        for proj in sorted({x[0] for x in defs})},
                   "detectedAnySeed": {arm: sorted(d for pr, d in defs if p[(pr, d, arm)] > 0) for arm in ARMS},
                   "comparisons": {}}
            praw = []
            for name, x, y in (("RQ1 B-A", "A", "B"), ("RQ2 C-B", "B", "C"), ("C-A (descriptive, §10)", "A", "C")):
                dd = [p[(pr, d, y)] - p[(pr, d, x)] for pr, d in defs]
                pv, nz = sign_flip_exact(dd)
                lo, hi = bootstrap(dd)
                projs = sorted({pr for pr, _ in defs})
                per_proj = {pr: round(sum(p[(q, d, y)] - p[(q, d, x)] for q, d in defs if q == pr) /
                                      sum(q == pr for q, _ in defs), 4) for pr in projs}
                y_only = sum(p[(pr, d, y)] > 0 and p[(pr, d, x)] == 0 for pr, d in defs)
                x_only = sum(p[(pr, d, x)] > 0 and p[(pr, d, y)] == 0 for pr, d in defs)
                sd = (sum((v - sum(dd) / len(dd)) ** 2 for v in dd) / (len(dd) - 1)) ** 0.5 if len(dd) > 1 else 0
                out["comparisons"][name] = {
                    "meanD": round(sum(dd) / len(dd), 4), "nonzero": nz,
                    "signFlipExactP": round(pv, 4), "bootstrap95": [round(lo, 4), round(hi, 4)],
                    "perProjectMeanD": per_proj, "projectBalancedMeanD": round(sum(per_proj.values()) / len(projs), 4),
                    "pairedEffect_dz": round(sum(dd) / len(dd) / sd, 3) if sd else None,
                    "mcnemar": {f"only_{y}": y_only, f"only_{x}": x_only, "p": round(mcnemar(y_only, x_only), 4)}}
                praw.append(pv)
            for (name, c), adj in zip(list(out["comparisons"].items())[:2], holm(praw[:2])):
                c["holmP"] = round(adj, 4)  # Holm over RQ1 and RQ2 only (§10); C-A is descriptive
            res["analysis"][f"{kind}-{st}"] = out
            # compare with the pipeline's result json
            pj = json.load(open(os.path.join(an, f"result-{kind}-{st}.json")))
            for name in ("RQ1 B-A", "RQ2 C-B"):
                mine, theirs = out["comparisons"][name], pj["comparisons"][name]
                for k_m, k_t in (("meanD", "mean_D"), ("signFlipExactP", "sign_flip_p"), ("nonzero", "nonzero")):
                    if abs(float(mine[k_m]) - float(theirs[k_t])) > 1e-4:  # audit rounds to 4 places
                        issues.append(f"result-{kind}-{st} {name} {k_t}: pipeline {theirs[k_t]} vs audit {mine[k_m]}")
                if abs(mine["holmP"] - theirs["holm"]["p_holm"]) > 1e-6:
                    issues.append(f"result-{kind}-{st} {name} holm: pipeline {theirs['holm']['p_holm']} vs audit {mine['holmP']}")
                tb, mb = theirs["bootstrap_95ci"], mine["bootstrap95"]
                if abs(tb[0] - mb[0]) > 0.011 or abs(tb[1] - mb[1]) > 0.011:
                    issues.append(f"result-{kind}-{st} {name} bootstrap: pipeline {tb} vs audit {mb} (different RNG)")
                if abs(theirs["project_balanced_mean"] - mine["projectBalancedMeanD"]) > 1e-6:
                    issues.append(f"result-{kind}-{st} {name} project-balanced: pipeline {theirs['project_balanced_mean']} "
                                  f"vs audit {mine['projectBalancedMeanD']}")

    # A4 adherence from the raw coder files
    res["a4"] = {}
    for proj in PROJECTS:
        d = os.path.join(R, f"a4-{proj}")
        key = json.load(open(os.path.join(d, "sample_key.json")))
        c1 = {r["sampleId"]: r["code"].strip() for r in csv.DictReader(open(os.path.join(d, "coding_owner.csv"),
                                                                              encoding="utf-8-sig"))}
        c2 = {r["sampleId"]: r["code"].strip() for r in csv.DictReader(open(os.path.join(d, "coding_second.csv"),
                                                                              encoding="utf-8-sig"))}
        ids = sorted(key["key"])
        if set(ids) != set(c1) or set(ids) != set(c2):
            issues.append(f"a4 {proj}: coder files do not cover exactly the sample "
                          f"(sample {len(ids)}, coder1 {len(c1)}, coder2 {len(c2)})")
        out = {"seed": key.get("seed"), "kappa": round(kappa([c1.get(i) for i in ids], [c2.get(i) for i in ids]), 4),
               "disagreements": sum(c1.get(i) != c2.get(i) for i in ids)}
        for arm in ("B", "C"):
            aid = [i for i in ids if key["key"][i]["arm"] == arm]
            both = sum(c1.get(i) == "Adherent" and c2.get(i) == "Adherent" for i in aid)
            out[arm] = {"n": len(aid), "adherentBoth": both, "share": round(both / len(aid), 4),
                        "wilson95": wilson(both, len(aid)),
                        "coder1Share": round(sum(c1.get(i) == "Adherent" for i in aid) / len(aid), 4),
                        "coder2Share": round(sum(c2.get(i) == "Adherent" for i in aid) / len(aid), 4),
                        "codesBoth": dict(Counter((c1.get(i), c2.get(i)) for i in aid).most_common())}
            out[arm]["codesBoth"] = {f"{k[0]}|{k[1]}": v for k, v in out[arm]["codesBoth"].items()}
        res["a4"][proj] = out

    # exploratory (descriptive, not pre-registered as outcomes): screening classes per arm over each analysis set
    res["exploratory"] = {}
    for st_name, defs in analysis_set.items():
        cls = defaultdict(Counter)
        differing = []
        for proj, d in defs:
            stg = res["projects"][proj]["defects"][d]["stages"]
            if not stg:
                continue
            for arm, c in stg["screenClassesByArm"].items():
                cls[arm].update(c)
            differing += [dict(x, defect=d) for x in stg["versionDifferingTests"]]
        summ = {}
        for arm in ARMS:
            c = cls[arm]
            n = sum(c.values())
            ev_p = sum(v for k, v in c.items() if k.split("/")[1] in ("PASS", "FAIL", "FLAKY"))
            summ[arm] = {"screenedTests": n, "classes": dict(c),
                         "errorTest": c.get("ERROR_TEST/ERROR_TEST", 0), "errorInfra": sum(v for k, v in c.items()
                                                                                         if "ERROR_INFRA" in k),
                         "patchedEvaluable": ev_p,
                         "failOnPatched": sum(v for k, v in c.items() if k.split("/")[1] == "FAIL"),
                         "passOnBoth": c.get("PASS/PASS", 0), "failOnBoth": c.get("FAIL/FAIL", 0)}
            summ[arm]["failOnPatchedShare"] = round(summ[arm]["failOnPatched"] / ev_p, 4) if ev_p else None
        res["exploratory"][st_name] = {"byArm": summ, "versionDifferingTests": differing}
    res["analysisSet"] = {k: [f"{p}:{d}" for p, d in v] for k, v in analysis_set.items()}
    res["issues"] = issues
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(res, open(a.out, "w"), indent=1, default=str)
    print(f"wrote {a.out}; {len(issues)} issues")
    for i in issues:
        print("  ISSUE:", i)


if __name__ == "__main__":
    main()
