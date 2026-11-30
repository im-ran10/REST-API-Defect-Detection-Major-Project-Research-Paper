#!/usr/bin/env python3
"""x6_rerun.py — adapted X6 re-probes for Podman (validator only; EXPERIMENT_PROTOCOL §9, D30, D65).

    python3 scripts/heldout/x6_rerun.py --probes ~/restdd-validator/x6-adapted-probes [--only podman#17204 ...]

When the README's own commands could not reach the triggering request for a mechanical reason (an image the
fixture does not hold, a port or a container id copied from the README author's machine, a missing build-context
file, a broken line or quote in the README), the validator writes a minimally adapted probe that performs the same
requests: `<probes>/<defect>.sh` (bash; private, never in the repository). For each such defect this script deploys
the buggy version, restores the fixture snapshot, runs the probe, then does the same on the patched version, and
saves the outputs to ~/restdd-validator/x6-adapted/<defect>-<version>.txt (mode 600). It reuses the execution
driver's Podman deployment (benchmark checkout in Ubuntu-24.04, API service on 127.0.0.1:8082). Prints step lines
only. The adaptation rule was fixed before any probe output or any candidate was inspected per defect (E94).
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_heldout as rh  # noqa: E402


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--probes", required=True, help="private folder with <defect>.sh adapted probes")
    p.add_argument("--out-dir", default="~/restdd-validator/x6-adapted")
    p.add_argument("--record", default="~/restdd-validator/x6x7-podman.json")
    p.add_argument("--only", action="append")
    p.add_argument("--podman-distro", default="Ubuntu-24.04")
    p.add_argument("--d4r-dir", default="/home/imran123/Defects4REST")
    p.add_argument("--d4r-bin", default="/home/imran123/d4r-env/bin/defects4rest")
    p.add_argument("--target", default="~/restdd-targets/podman.json")
    p.add_argument("--readmes", default="~/tools/Defects4REST/bug_replication")
    p.add_argument("--timeout", type=int, default=600)
    a = p.parse_args(argv)
    import json
    record = json.loads(Path(a.record).expanduser().read_text(encoding="utf-8"))
    probes, out = Path(a.probes).expanduser(), Path(a.out_dir).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    out.chmod(0o700)
    files = sorted(probes.glob("podman#*.sh"))
    defects = [f.stem for f in files if (not a.only or f.stem in a.only)]
    unknown = [d for d in defects if d not in record]
    if unknown:
        raise SystemExit(f"probes for defects not in the record: {unknown}")
    runner = rh.Runner(out / "log.jsonl")
    adapter = rh.PodmanAdapter(a)
    print(f"adapted X6 re-probes: {len(defects)} defects")
    for d in defects:
        entry = record[d]
        for version in ("buggy", "patched"):
            adapter.deploy(runner, d, version, entry)
            runner.run(["bash", str(rh.REPO / "scripts/reset/podman_reset.sh"), "restore"], d, "restore", version,
                       timeout=600)
            t0 = time.time()
            try:
                pr = subprocess.run(["bash", str(probes / f"{d}.sh")], capture_output=True, text=True,
                                    stdin=subprocess.DEVNULL, timeout=a.timeout)
                body, code = (pr.stdout or "") + (pr.stderr or ""), pr.returncode
            except subprocess.TimeoutExpired as e:
                body, code = f"{e.stdout or ''}{e.stderr or ''}\n[timeout after {a.timeout} s]", -1
            f = out / f"{rh.safe(d)}-{version}.txt"
            f.write_text(f"# {d} {version} adapted {time.strftime('%Y-%m-%dT%H:%M:%S%z')} exit {code} "
                         f"seconds {round(time.time() - t0, 1)}\n{body}", encoding="utf-8")
            f.chmod(0o600)
            print(f"{d} probe {version}: exit {code} (output saved privately)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
