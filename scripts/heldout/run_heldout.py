#!/usr/bin/env python3
"""run_heldout.py — held-out execution driver (EXPERIMENT_PROTOCOL §8, D4.1, D28, D64). Owner's machine, after the
freeze and after generation. Orchestration only: every rule it applies is already frozen.

For each eligible defect of one project (validator record, see below), in this order (4 deployments per defect):

    deploy BUGGY   → snapshot → screening  <d>-bug-s1   (D64 plan: plan-select-<d>.txt)
    deploy PATCHED → snapshot → screening  <d>-fix-s1
                     verdicts → plan-full-<d>.txt (suites with a screening candidate)
                     full runs <d>-fix-f2, <d>-fix-f3          (if the plan is not empty)
    deploy BUGGY   → snapshot → full runs <d>-bug-f2, <d>-bug-f3
                     verdicts → plan-isolated-<d>.txt
                     isolated runs <d>-bug-i1..i3              (if not empty)
    deploy PATCHED → snapshot → isolated runs <d>-fix-i1..i3
                     verdicts → candidates / blinded / mapping files

Every suite run is preceded by the target's restore (run-suites does it). Deployments that are not needed (empty
plans) are skipped. Everything is logged to <work>/execution-log.jsonl (one line per step: defect, phase, version,
command, start, seconds, exit code, parsed counts) and summarised per project at the end (condition 3 of the freeze
approval: actual times and selection counts per project).

Validator record (`--record`, JSON, written after the freeze and committed before any export):
    {"podman#13986": {"status": "eligible", "patchIndex": 1}, "podman#25881": {"status": "X7", "note": "..."}, ...}
    nocodb entries also carry "buggyImage" and "patchedImage" (docker tags resolved by the validator).
Only "eligible" defects run by default; `--include-x7` adds X7 ones (sensitivity subset).

Usage (dry run first, it only prints the steps):
    python3 scripts/heldout/run_heldout.py --project podman --work system/runs/heldout-podman \
        --plans system/runs/heldout-podman/select --record ~/restdd-validator/x6x7-podman.json --dry-run
"""
import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def safe(defect):
    return re.sub(r"[^A-Za-z0-9_.-]", "_", defect)


def nonempty(path):
    p = Path(path)
    return p.is_file() and any(line.strip() for line in p.read_text(encoding="utf-8").splitlines())


class Runner:
    """Runs (or, in dry-run mode, prints) shell steps and logs each one."""

    def __init__(self, log_path, dry_run=False, env=None):
        self.log_path, self.dry_run = Path(log_path), dry_run
        self.env = dict(os.environ if env is None else env)
        self.steps = []

    def run(self, cmd, defect="", phase="", version="", timeout=None, extra_env=None, check=True):
        shown = cmd if isinstance(cmd, str) else " ".join(shlex.quote(c) for c in cmd)
        self.steps.append(shown)
        rec = {"defect": defect, "phase": phase, "version": version, "command": shown,
               "start": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        if self.dry_run:
            print(f"[dry-run] {defect} {phase} {version}: {shown}")
            return ""
        t0 = time.time()
        env = dict(self.env)
        env.update(extra_env or {})
        # stdin=DEVNULL: under nohup stdin is an unreadable file, and wsl.exe then fails ("read failed 9: Bad file
        # descriptor", first held-out start, 30 Nov 2026)
        try:
            p = subprocess.run(cmd, shell=isinstance(cmd, str), env=env, text=True, capture_output=True,
                               stdin=subprocess.DEVNULL, timeout=timeout,
                               executable="/bin/bash" if isinstance(cmd, str) else None)
        except subprocess.TimeoutExpired as e:  # logged and raised like any failed step (3 Dec 2026), so retries apply
            def _s(x):
                return x.decode(errors="replace") if isinstance(x, bytes) else (x or "")
            p = subprocess.CompletedProcess(cmd, -9, _s(e.stdout), _s(e.stderr) + f"\n[timed out after {timeout} s]")
        out = (p.stdout or "") + (p.stderr or "")
        tail = out.strip().splitlines()[-3:]
        if phase == "token":  # never log the nocodb session token
            tail = ["(token hidden)"] if p.returncode == 0 else [t[:200] for t in tail]
        rec.update({"seconds": round(time.time() - t0, 1), "exit": p.returncode, "tail": tail})
        counts = re.search(r"suites run now: (\d+) tests (\{[^}]*\})", out)
        if counts:
            rec["tests"] = int(counts.group(1))
            rec["outcomes"] = counts.group(2)
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"{defect} {phase} {version}: exit {p.returncode}, {rec['seconds']} s" + (f", {rec['tests']} tests" if counts else ""))
        if check and p.returncode != 0:
            raise RuntimeError(f"step failed ({defect} {phase} {version}): {shown}\n{out[-2000:]}")
        return out


class PodmanAdapter:
    """Benchmark checkout inside the isolated distribution, then a persistent API service, then the generic
    fixture snapshot. Docker Desktop must be quit (R21); keep a tab open in that distribution."""

    def __init__(self, a):
        self.distro = a.podman_distro
        self.d4r_dir, self.d4r_bin = a.d4r_dir, a.d4r_bin
        self.target = str(Path(a.target).expanduser())
        self.readmes = a.readmes

    def wsl(self, script):
        return ["wsl.exe", "-d", self.distro, "--cd", "/", "-u", "root", "--", "bash", "-lc", script]

    def x6(self, runner, defect, version):
        readme = Path(self.readmes).expanduser() / "podman" / defect / "README.md"
        runner.run(["python3", str(REPO / "scripts/heldout/x6_probe.py"), "run", defect, version, str(readme),
                    "--podman-distro", self.distro], defect, "x6", version, timeout=900, check=False)

    def deploy(self, runner, defect, version, entry):
        num = defect.split("#", 1)[1]
        flag = "--buggy" if version == "buggy" else f"--patched {int(entry.get('patchIndex', 1))}"
        runner.run(self.wsl("pkill -f '^(/usr/(local/)?bin/)?podman system service' || true; "
                            f"cd {shlex.quote(self.d4r_dir)} && {shlex.quote(self.d4r_bin)} checkout -p podman -i {num} {flag}"),
                   defect, "deploy", version, timeout=3600)
        runner.run(self.wsl("pkill -f '^(/usr/(local/)?bin/)?podman system service' || true; sleep 1; "
                            "setsid nohup podman system service -t 0 tcp:127.0.0.1:8082 "
                            "> /var/log/restdd-podman-service.log 2>&1 < /dev/null & sleep 2"),
                   defect, "service", version, timeout=120)
        runner.run(["bash", str(REPO / "scripts/reset/podman_reset.sh"), "snapshot"], defect, "snapshot", version,
                   timeout=600)
        return self.target, {}


class NocodbAdapter:
    """The version's official image in our own container (fresh volume, no benchmark hook), the generic fixture
    (nocodb_setup.py, D63), a per-version target file and snapshot."""

    def __init__(self, a, work):
        self.targets = Path(work) / "targets"
        self.readmes = a.readmes
        self.d4r_main_dir, self.d4r_main_bin = a.d4r_main_dir, a.d4r_main_bin

    def x6_cycle(self, runner, defect, entry):
        """X6 in the benchmark's own environment (its checkout, container "nocodb" on port 8080, its setup hook),
        separate from the experiment's deployments: README commands on buggy, then on patched."""
        num = defect.split("#", 1)[1]
        readme = str(Path(self.readmes).expanduser() / "nocodb" / defect / "README.md")
        d4r = f"cd {shlex.quote(str(Path(self.d4r_main_dir).expanduser()))} && {shlex.quote(str(Path(self.d4r_main_bin).expanduser()))}"
        for version, flag in (("buggy", "--buggy"), ("patched", f"--patched {int(entry.get('patchIndex', 1))}")):
            # the benchmark's checkout clones the whole nocodb repository; a network timeout mid-clone ("RPC failed;
            # curl 56", 1 Dec 2026) is retried, at most three attempts in all
            for attempt in (1, 2, 3):
                try:
                    runner.run(f"{d4r} checkout -p nocodb -i {num} {flag}", defect, "x6-deploy", version, timeout=1800)
                    break
                except RuntimeError:
                    if attempt == 3:
                        raise
                    print(f"{defect} x6-deploy {version}: attempt {attempt} failed, retrying")
                    runner.run("docker rm -f nocodb >/dev/null 2>&1; true", defect, "x6-remove", version)
            runner.run(["python3", str(REPO / "scripts/heldout/x6_probe.py"), "run", defect, version, readme], defect,
                       "x6", version, timeout=900, check=False)
        runner.run("docker rm -f nocodb >/dev/null 2>&1; true", defect, "x6-remove", "")

    def deploy(self, runner, defect, version, entry):
        image = entry["buggyImage" if version == "buggy" else "patchedImage"]
        tag = f"{safe(defect)}-{version}"
        env = {"RESTDD_NOCODB_IMAGE": image,
               "RESTDD_NOCODB_SNAP_DIR": str(Path.home() / ".restdd/snapshots" / f"nocodb-{tag}")}
        prefix = " ".join(f"{k}={shlex.quote(v)}" for k, v in env.items())
        target = self.targets / f"nocodb-{tag}.json"
        self.targets.mkdir(parents=True, exist_ok=True)
        runner.run("docker rm -f restdd-nocodb >/dev/null 2>&1; docker volume rm -f restdd-nocodb-data >/dev/null 2>&1; true",
                   defect, "remove", version)
        runner.run(f"for i in 1 2 3; do docker image inspect {shlex.quote(image)} >/dev/null 2>&1 && exit 0; "
                   f"docker pull -q {shlex.quote(image)} && exit 0; sleep 20; done; exit 1", defect, "pull", version,
                   timeout=3600)  # network flakes (1 Dec 2026): pull first, three attempts
        runner.run(f"{prefix} bash {shlex.quote(str(REPO / 'scripts/nocodb/nocodb_start.sh'))}", defect, "deploy",
                   version, timeout=1800)
        runner.run(f"source ~/.nocodb_credentials && TARGET_FILE={shlex.quote(str(target))} "
                   f"python3 {shlex.quote(str(REPO / 'scripts/nocodb/nocodb_setup.py'))}", defect, "fixture", version,
                   timeout=600)
        if not runner.dry_run:  # reset commands of this target must use this version's image and snapshot folder
            t = json.loads(target.read_text(encoding="utf-8"))
            for k in ("snapshot", "restore"):
                if not t["reset"][k].startswith(prefix):
                    t["reset"][k] = f"{prefix} {t['reset'][k]}"
            target.write_text(json.dumps(t, indent=2), encoding="utf-8")
        runner.run(f"{prefix} bash {shlex.quote(str(REPO / 'scripts/reset/nocodb_reset.sh'))} snapshot", defect,
                   "snapshot", version, timeout=600)
        token = runner.run("source ~/.nocodb_credentials && python3 -c " + shlex.quote(
            "import json,os,urllib.request;r=urllib.request.Request('http://localhost:8090/api/v1/db/auth/user/signin',"
            "data=json.dumps({'email':os.environ['NOCODB_EMAIL'],'password':os.environ['NOCODB_PASSWORD']}).encode(),"
            "headers={'Content-Type':'application/json'},method='POST');"
            "print(json.loads(urllib.request.urlopen(r,timeout=30).read())['token'])"), defect, "token", version)
        return str(target), {"NOCODB_TOKEN": token.strip().splitlines()[-1] if token.strip() else ""}


def run_defect(runner, adapter, a, defect, entry):
    s = safe(defect)
    work = Path(a.work)
    plan_select = Path(a.plans) / f"plan-select-{s}.txt"
    if (work / f"blinded-{s}.jsonl").exists() and not a.redo:
        print(f"{defect}: already exported, skipped")
        return
    if not nonempty(plan_select):
        runner.run(["true"], defect, "no-suites-selected", "", check=False)
        print(f"{defect}: D64 selected no suite; nothing to run")
        return
    java = ["java", "-jar", str(Path(a.jar).expanduser())]
    spec = str(Path(a.spec).expanduser())

    def suites(label, plan, target, env, version):
        runner.run(java + ["run-suites", "--work", str(work), "--target", target, "--spec", spec, "--label", label,
                           "--only", str(plan)], defect, label.rsplit("-", 1)[1], version, timeout=6 * 3600,
                   extra_env=env)

    def verdicts():
        return runner.run(java + ["verdicts", "--work", str(work), "--defect", defect, "--buggy", f"{s}-bug",
                                  "--patched", f"{s}-fix"], defect, "verdicts", "")

    if a.export_only:
        if entry.get("x6") != "pass":
            print(f"{defect}: X6 is {entry.get('x6')!r}, not exported")
            return
        verdicts()
        return
    full, iso = work / f"plan-full-{s}.txt", work / f"plan-isolated-{s}.txt"
    x6 = getattr(adapter, "x6", None) if a.x6 else None
    target, env = adapter.deploy(runner, defect, "buggy", entry)
    if x6:
        x6(runner, defect, "buggy")
    suites(f"{s}-bug-s1", plan_select, target, env, "buggy")
    target, env = adapter.deploy(runner, defect, "patched", entry)
    if x6:
        x6(runner, defect, "patched")
    suites(f"{s}-fix-s1", plan_select, target, env, "patched")
    verdicts()
    if not (runner.dry_run or nonempty(full)):
        print(f"{defect}: no screening candidate")
        return
    for r in ("f2", "f3"):
        suites(f"{s}-fix-{r}", full, target, env, "patched")
    target, env = adapter.deploy(runner, defect, "buggy", entry)
    for r in ("f2", "f3"):
        suites(f"{s}-bug-{r}", full, target, env, "buggy")
    verdicts()
    if not (runner.dry_run or nonempty(iso)):
        print(f"{defect}: no candidate after full runs")
        return
    for r in ("i1", "i2", "i3"):
        suites(f"{s}-bug-{r}", iso, target, env, "buggy")
    target, env = adapter.deploy(runner, defect, "patched", entry)
    for r in ("i1", "i2", "i3"):
        suites(f"{s}-fix-{r}", iso, target, env, "patched")
    # the export (candidates / blinded / mapping) waits for the committed X6 verdict: run again with --export-only
    print(f"{defect}: runs complete; export after X6 with --export-only")


def summarise(log_path, project):
    rows = [json.loads(x) for x in Path(log_path).read_text(encoding="utf-8").splitlines() if x.strip()]
    by = {}
    for r in rows:
        k = r["phase"] if r["phase"] in ("deploy", "service", "snapshot", "fixture", "verdicts") else "suites"
        by.setdefault(k, [0, 0.0])
        by[k][0] += 1
        by[k][1] += r.get("seconds", 0)
    return {"project": project, "steps": len(rows), "defects": len({r["defect"] for r in rows if r["defect"]}),
            "suite_test_runs": sum(r.get("tests", 0) for r in rows),
            "hours_by_kind": {k: round(v[1] / 3600, 2) for k, v in by.items()},
            "count_by_kind": {k: v[0] for k, v in by.items()},
            "hours_total": round(sum(r.get("seconds", 0) for r in rows) / 3600, 2)}


def preflight(runner, a):
    """Cheap checks before hours of work: jar, plans, and the project's runtime (Podman distribution or Docker)."""
    missing = [x for x in (Path(a.jar).expanduser(), Path(a.plans), Path(a.spec).expanduser()) if not x.exists()]
    if missing and not runner.dry_run:
        raise SystemExit(f"missing: {', '.join(map(str, missing))}")
    if a.project == "podman":
        runner.run(["wsl.exe", "-d", a.podman_distro, "--cd", "/", "-u", "root", "--", "bash", "-lc",
                    f"test -x {shlex.quote(a.d4r_bin)} && test -d {shlex.quote(a.d4r_dir)} && command -v go >/dev/null "
                    "&& echo podman-distribution-ok"], "", "preflight", "", timeout=120)
    else:
        runner.run("docker info --format '{{.ServerVersion}}' && test -f ~/.nocodb_credentials && echo docker-ok",
                   "", "preflight", "", timeout=120)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", choices=["podman", "nocodb"], required=True)
    p.add_argument("--work", required=True, help="generation work folder (calls.jsonl)")
    p.add_argument("--plans", required=True, help="folder with plan-select-<defect>.txt from review.py select")
    p.add_argument("--record", required=True, help="validator record (X6/X7 status, patch index, nocodb images)")
    p.add_argument("--spec", help="spec file (default per project)")
    p.add_argument("--target", default="~/restdd-targets/podman.json", help="Podman target file")
    p.add_argument("--jar", default=str(REPO / "system/target/restdd.jar"))
    p.add_argument("--only", action="append", help="run only these defects")
    p.add_argument("--from", dest="start", help="resume: start at this defect (inclusive, sorted order); suites already "
                                                "recorded under a label are skipped by run-suites")
    p.add_argument("--include-x7", action="store_true")
    p.add_argument("--redo", action="store_true", help="re-run defects that were already exported")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--export-only", action="store_true",
                   help="only the final verdicts (export) for defects whose record has x6 = pass")
    p.add_argument("--no-x6", dest="x6", action="store_false", help="Podman: skip the X6 probes")
    p.add_argument("--readmes", default="~/tools/Defects4REST/bug_replication")
    p.add_argument("--x6-only", action="store_true", help="nocodb: X6 probes in the benchmark's environment only")
    p.add_argument("--d4r-main-dir", default="~/tools/Defects4REST")
    p.add_argument("--d4r-main-bin", default="~/tools/defects4rest-env/bin/defects4rest")
    p.add_argument("--podman-distro", default="Ubuntu-24.04")
    p.add_argument("--d4r-dir", default="/home/imran123/Defects4REST", help="benchmark checkout inside the Podman distribution (E37)")
    p.add_argument("--d4r-bin", default="/home/imran123/d4r-env/bin/defects4rest", help="its defects4rest command (E37)")
    a = p.parse_args(argv)
    if a.spec is None:
        a.spec = ("~/tools/Defects4REST/bug_replication/podman/podman#13986/podman#13986_spec.yaml" if a.project == "podman"
                  else "~/tools/nocodb_cea2b4ad7348_swagger.json")
    record = json.loads(Path(a.record).expanduser().read_text(encoding="utf-8"))
    wanted = {"eligible", "X7"} if a.include_x7 else {"eligible"}  # "skip" never runs
    defects = [d for d, e in sorted(record.items()) if e.get("status") in wanted and d.startswith(a.project + "#")]
    if a.only:
        defects = [d for d in defects if d in a.only]
    if a.start:
        if a.start not in defects:
            raise SystemExit(f"--from {a.start}: not among the defects to run")
        defects = defects[defects.index(a.start):]
    log = Path(a.work) / ("execution-log.dryrun.jsonl" if a.dry_run else "execution-log.jsonl")
    runner = Runner(log, a.dry_run)
    adapter = PodmanAdapter(a) if a.project == "podman" else NocodbAdapter(a, a.work)
    print(f"{a.project}: {len(defects)} defects to run ({', '.join(sorted(wanted))})")
    preflight(runner, a)
    if a.x6_only:
        if a.project != "nocodb":
            raise SystemExit("--x6-only is for nocodb (Podman's X6 probes run inside the execution cycle)")
        runner.run("! curl -s -o /dev/null --max-time 3 http://localhost:8080/", "", "port-8080-free", "")
        for d in defects:
            adapter.x6_cycle(runner, d, record[d])
        return 0
    for d in defects:
        run_defect(runner, adapter, a, d, record[d])
    if not a.dry_run and log.exists():
        summary = summarise(log, a.project)
        (Path(a.work) / "execution-summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
        print(json.dumps(summary))


if __name__ == "__main__":
    sys.exit(main())
