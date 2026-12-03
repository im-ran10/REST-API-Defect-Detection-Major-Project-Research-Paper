#!/usr/bin/env python3
"""validator_record.py — the validator's per-defect record (D30, X6/X7), after the freeze only.

    ~/tools/defects4rest-env/bin/python scripts/heldout/validator_record.py init --project podman
    ~/tools/defects4rest-env/bin/python scripts/heldout/validator_record.py init --project nocodb
    python3 scripts/heldout/validator_record.py set --project podman --defect 'podman#123' x6=pass note='...'
    python3 scripts/heldout/validator_record.py show --project podman            (counts only)

`init` lists the project's executable defects (bug_replication folders), checks them against the pre-registered
inventory (count and SHA-256, docs/frozen/HOLDOUT_INVENTORY.md), and writes the record to a private file
(~/restdd-validator/x6x7-<project>.json, mode 600):
    status    "eligible" | "X7" (benchmark marks the defect as needing a rootless Podman service) | "skip"
    primary   false for the hooked reference defect (hook rule, EXPERIMENT_PROTOCOL §7), else true
    patchIndex 1 (the CLI default) unless the validator records another index before the runs
    x6        "pending" until the validator records "pass" or "fail" (before any export)
    nocodb:   buggyImage / patchedImage, the docker images the benchmark itself would deploy for those commits
It must run with the benchmark's Python environment (it imports the benchmark's own lookups). It prints counts only.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

INVENTORY = {"podman": (23, "f851ff54e6284cbacfced97a6e9f40cf8e0bb65a7b5e60394e20448380f50ff9"),
             "nocodb": (6, "278cb6237f8abedf3a0b668c02f83649fbe8725bdaadfe3f3ce835cfc0f57d44")}
REFERENCE_WITH_HOOK = {"nocodb": "cea2b4ad7348"}   # E32: the nocodb reference version's defect has a setup hook


def record_path(project):
    return Path.home() / "restdd-validator" / f"x6x7-{project}.json"


def save(project, rec):
    p = record_path(project)
    p.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(p.parent, 0o700)
    p.write_text(json.dumps(rec, indent=1, sort_keys=True), encoding="utf-8")
    os.chmod(p, 0o600)
    return p


def init(project, d4r_dir):
    d4r_dir = Path(d4r_dir).expanduser()
    sys.path.insert(0, str(d4r_dir))
    os.chdir(d4r_dir)
    from defects4rest.src.utils.issue_metadata import get_bug_info  # benchmark's own lookup
    ids = sorted(d.name for d in (d4r_dir / "bug_replication" / project).iterdir()
                 if "#" in d.name and (d / "README.md").is_file())
    count, sha = INVENTORY[project]
    if len(ids) != count or hashlib.sha256("\n".join(ids).encode()).hexdigest() != sha:
        raise SystemExit(f"inventory mismatch for {project}: {len(ids)} defects (expected {count})")
    rootless = set()
    if project == "podman":
        from defects4rest.src.deployment_scripts import deploy_podman
        rootless = {f"podman#{n}" for n in getattr(deploy_podman, "ROOTLESS_BUGS", [])}
    resolve = None
    if project == "nocodb":
        from defects4rest.src.deployment_scripts.deploy_nocodb import CSV_PATH, DOCKER_REPO, resolve_docker_tag_from_csv
        resolve = lambda s: f"{DOCKER_REPO}:{resolve_docker_tag_from_csv(s, CSV_PATH)}"  # noqa: E731
    rec = {}
    for d in ids:
        num = d.split("#", 1)[1]
        info = get_bug_info(project, int(num) if num.isdigit() else num) or {}
        if not info.get("buggy") or not info.get("patched"):
            raise SystemExit(f"{d}: the benchmark lookup found no buggy or patched commit")
        buggy, patched = info.get("buggy"), (info.get("patched") or [None])[0]
        e = {"status": "X7" if d in rootless else "eligible", "patchIndex": 1, "x6": "pending",
             "primary": not (project in REFERENCE_WITH_HOOK and (buggy or "").startswith(REFERENCE_WITH_HOOK[project])),
             "note": "benchmark deploys it with a rootless Podman service (extra environment)" if d in rootless else ""}
        if resolve:
            e["buggyImage"], e["patchedImage"] = resolve(buggy), resolve(patched)
            if e["buggyImage"] == e["patchedImage"]:
                e["note"] = (e["note"] + " buggy and patched resolve to the same image").strip()
        rec[d] = e
    p = save(project, rec)
    show(project)
    print(f"written to {p} (private)")


def show(project):
    rec = json.loads(record_path(project).read_text(encoding="utf-8"))
    from collections import Counter
    print(json.dumps({"project": project, "defects": len(rec),
                      "status": dict(Counter(e["status"] for e in rec.values())),
                      "x6": dict(Counter(e["x6"] for e in rec.values())),
                      "primary": sum(1 for e in rec.values() if e.get("primary")),
                      "same_image_pairs": sum(1 for e in rec.values() if "same image" in e.get("note", ""))}))


def analysis_csv(projects, works, out, accept=("pass",)):
    """defects.csv for build_y.py: the primary-analysis defects (status eligible, X6 pass, primary) of each project,
    with the generation work folder; the excluded ones are printed with their reason (counts and IDs only)."""
    import csv
    rows, excluded = [], []
    for project, work in zip(projects, works):
        rec = json.loads(Path(record_path(project)).expanduser().read_text(encoding="utf-8"))
        for d, e in sorted(rec.items()):
            if e.get("status") == "eligible" and e.get("x6") in accept and e.get("primary", True):
                rows.append({"project": project, "defect": d, "work": str(Path(work).expanduser())})
            else:
                why = (e.get("status") if e.get("status") != "eligible" else
                       f"x6 {e.get('x6')}" if e.get("x6") not in accept else "not primary")
                excluded.append(f"{d} ({why})")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["project", "defect", "work"]); w.writeheader(); w.writerows(rows)
    print(json.dumps({"analysis_defects": len(rows), "by_project": {p: sum(r["project"] == p for r in rows) for p in projects},
                      "excluded": excluded}))


def set_fields(project, defect, pairs):
    rec = json.loads(record_path(project).read_text(encoding="utf-8"))
    if defect not in rec:
        raise SystemExit(f"{defect} is not in the {project} record")
    for kv in pairs:
        k, v = kv.split("=", 1)
        if k not in ("x6", "status", "patchIndex", "note", "primary"):
            raise SystemExit(f"unknown field {k}")
        rec[defect][k] = int(v) if k == "patchIndex" else (v == "true") if k == "primary" else v
    save(project, rec)
    show(project)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["init", "set", "show", "analysis-csv"])
    p.add_argument("--project", choices=sorted(INVENTORY), action="append", required=True)
    p.add_argument("--work", action="append", help="analysis-csv: generation work folder per --project, same order")
    p.add_argument("--out", help="analysis-csv: output defects.csv")
    p.add_argument("--accept-x6", default="pass", help="analysis-csv: comma-separated X6 values to include "
                                                       "(sensitivity: pass,not-established)")
    p.add_argument("--defect")
    p.add_argument("--d4r-dir", default="~/tools/Defects4REST")
    p.add_argument("fields", nargs="*")
    # intermixed: `set --project P --defect D x6=pass` (options before the fields) must work too (30 Nov 2026)
    a = p.parse_intermixed_args(argv)
    if a.cmd == "analysis-csv":
        if not a.work or len(a.work) != len(a.project) or not a.out:
            p.error("analysis-csv needs one --work per --project and --out")
        analysis_csv(a.project, a.work, a.out, tuple(a.accept_x6.split(",")))
        return
    if len(a.project) != 1:
        p.error(f"{a.cmd} takes one --project")
    project = a.project[0]
    if a.cmd == "init":
        init(project, a.d4r_dir)
    elif a.cmd == "show":
        show(project)
    else:
        set_fields(project, a.defect, a.fields)


if __name__ == "__main__":
    main()
