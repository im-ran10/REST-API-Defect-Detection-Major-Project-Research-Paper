#!/usr/bin/env python3
"""check_shas.py — are the benchmark's buggy and patched Podman commits present in the clone inside the Podman
distribution? (validator; D65). Run with the benchmark's Python environment, from the repository root:

    ~/tools/defects4rest-env/bin/python scripts/heldout/check_shas.py [--fetch] [--only podman#17763 ...]

For every eligible Podman defect in the validator record it looks up the buggy commit and every patched commit with
the benchmark's own lookup (get_bug_info) and tests `git cat-file -e <sha>^{commit}` in the clone the benchmark's
checkout uses. With --fetch, a missing commit is fetched by its SHA from the clone's origin (GitHub serves commits by
SHA, including ones only reachable from pull-request refs); nothing else changes. Prints present/missing per commit,
never the SHA (the record stays private).

Why: `defects4rest checkout` runs `git fetch --all --tags` and then `git checkout <sha>`; a commit reachable only
from a pull-request ref is not fetched that way ("reference is not a tree", podman#17763 patched, 30 Nov 2026).
"""
import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path

CLONE = "/home/imran123/Defects4REST/defects4rest/data/temp_project_data/podman"


def in_distro(script, distro):
    if distro is None:  # nocodb: the local mirror in the main Ubuntu
        return subprocess.run(["bash", "-c", script], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return subprocess.run(["wsl.exe", "-d", distro, "--cd", "/", "-u", "root", "--", "bash", "-lc", script],
                          capture_output=True, text=True, stdin=subprocess.DEVNULL)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--project", choices=["podman", "nocodb"], default="podman")
    p.add_argument("--record", help="default ~/restdd-validator/x6x7-<project>.json")
    p.add_argument("--pin", action="store_true", help="nocodb mirror: add a branch refs/heads/restdd-pin/<sha> for "
                   "every commit, so a clone of the mirror contains it (clones copy branches and tags only)")
    p.add_argument("--d4r-dir", default="~/tools/Defects4REST", help="benchmark checkout in the main Ubuntu (lookups)")
    p.add_argument("--clone", help="default: the Podman clone in Ubuntu-24.04, or ~/mirrors/nocodb.git for nocodb")
    p.add_argument("--distro", default="Ubuntu-24.04")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--only", action="append")
    a = p.parse_args()
    a.record = a.record or f"~/restdd-validator/x6x7-{a.project}.json"
    if a.project == "nocodb":
        a.clone, distro = str(Path(a.clone or "~/mirrors/nocodb.git").expanduser()), None
    else:
        a.clone, distro = a.clone or CLONE, a.distro
    sys.path.insert(0, str(Path(a.d4r_dir).expanduser()))
    from defects4rest.src.utils.issue_metadata import get_bug_info  # benchmark's own lookup

    record = json.loads(Path(a.record).expanduser().read_text(encoding="utf-8"))
    defects = [d for d, e in sorted(record.items()) if e.get("status") == "eligible"]
    if a.only:
        defects = [d for d in defects if d in a.only]
    git = f"git -c safe.directory='*' -C {shlex.quote(a.clone)}"
    missing = 0
    for d in defects:
        info = get_bug_info(a.project, int(d.split("#", 1)[1])) or {}
        commits = [("buggy", info.get("buggy"))] + [(f"patched{i}", s) for i, s in enumerate(info.get("patched") or [], 1)]
        states = []
        for name, sha in commits:
            if not sha:
                states.append(f"{name}=none")
                continue
            ok = in_distro(f"{git} cat-file -e {shlex.quote(sha)}^{{commit}}", distro).returncode == 0
            if not ok and a.fetch:
                f = in_distro(f"{git} fetch -q origin {shlex.quote(sha)}", distro)
                ok = in_distro(f"{git} cat-file -e {shlex.quote(sha)}^{{commit}}", distro).returncode == 0
                name += "(fetched)" if ok else f"(fetch failed: {f.stderr.strip().splitlines()[-1:] or ['?']})"
            if ok and a.pin:
                in_distro(f"{git} update-ref refs/heads/restdd-pin/{shlex.quote(sha)} {shlex.quote(sha)}", distro)
            missing += not ok
            states.append(f"{name}={'present' if ok else 'MISSING'}")
        print(f"{d}: patchIndex {record[d].get('patchIndex', 1)} | " + ", ".join(states))
    print(f"missing commits: {missing}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
