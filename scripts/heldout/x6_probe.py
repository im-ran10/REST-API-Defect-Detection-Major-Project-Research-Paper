#!/usr/bin/env python3
"""x6_probe.py — X6 pre-run validation material (EXPERIMENT_PROTOCOL §9 "Pre-run validation (X6)", D30).
Validator tooling, after the freeze only. Reads a held-out replication README, so its output is ground truth:
it is written to a private folder outside the repository (default ~/restdd-validator/x6) and never printed.

    python3 scripts/heldout/x6_probe.py extract README.md OUT.sh      # the README's triggering commands, in order
    python3 scripts/heldout/x6_probe.py run DEFECT VERSION README.md [--out-dir DIR] [--timeout 300]
                                       [--podman-distro Ubuntu-24.04]   (README `podman`/`sudo podman` commands run there)

`run` executes the extracted commands in one bash session against the version that is currently deployed
(errors do not stop it) and saves the combined output as <out-dir>/<defect>-<version>.txt with a header.
The validator compares the buggy and patched outputs with the README's buggy and expected responses and records the
X6 verdict (pass / fail + reason) in the validator record before any candidate of that defect is exported.
"""
import re
import subprocess
import sys
import time
from pathlib import Path

_BEHAVIOUR = re.compile(r"^#+[^\n]*triggering[^\n]*behaviou?r[^\n]*$(.*?)(?=^##\s(?![^\n]*step)|\Z)", re.S | re.M | re.I)
_FENCE = re.compile(r"^```([A-Za-z]*)\s*\n(.*?)^```", re.S | re.M)


def extract(readme):
    """Shell commands of the triggering-behaviour section, in order: fenced blocks marked bash/sh/shell/console or
    unmarked blocks that contain a command, plus indented (4-space) blocks; JSON/response blocks are skipped."""
    m = _BEHAVIOUR.search(readme)
    text = m.group(1) if m else readme
    cmds = []
    pos = 0
    for f in _FENCE.finditer(text):
        cmds.extend(_indented(text[pos:f.start()]))
        lang, body = f.group(1).lower(), f.group(2)
        if lang in ("bash", "sh", "shell", "console", "zsh") or (lang == "" and re.search(r"^\s*(curl|podman|docker|http)\b", body, re.M)):
            cmds.append("\n".join(line[2:] if line.startswith("$ ") else line for line in body.rstrip().splitlines()))
        pos = f.end()
    cmds.extend(_indented(text[pos:]))
    return cmds


def _indented(chunk):
    out, block = [], []
    for line in chunk.splitlines() + [""]:
        if line.startswith("    ") and line.strip():
            block.append(line[4:])
        else:
            if block and re.search(r"^\s*(curl|podman|docker)\b", "\n".join(block), re.M):
                out.append("\n".join(block).rstrip())
            block = []
    return out


PODMAN_SHIM = """podman() { wsl.exe -d "$RESTDD_PODMAN_DISTRO" --cd / -u root -- podman "$@"; }
sudo() { "$@"; }
"""


def run(defect, version, readme_path, out_dir, timeout=300, podman_distro=None):
    cmds = extract(Path(readme_path).read_text(encoding="utf-8", errors="replace"))
    out_dir = Path(out_dir).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    out_dir.chmod(0o700)
    script = "set +e\n" + (f"export RESTDD_PODMAN_DISTRO={podman_distro}\n" + PODMAN_SHIM if podman_distro else "") \
        + "\n".join(f"echo '=== step {i} ==='\n{c}\necho" for i, c in enumerate(cmds, 1))
    t0 = time.time()
    try:
        p = subprocess.run(["bash", "-c", script], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=timeout)
        body, code = (p.stdout or "") + (p.stderr or ""), p.returncode
    except subprocess.TimeoutExpired as e:
        body, code = f"{e.stdout or ''}{e.stderr or ''}\n[timeout after {timeout} s]", -1
    target = out_dir / f"{re.sub(r'[^A-Za-z0-9_.-]', '_', defect)}-{version}.txt"
    target.write_text(f"# {defect} {version} {time.strftime('%Y-%m-%dT%H:%M:%S%z')} commands {len(cmds)} "
                      f"exit {code} seconds {round(time.time() - t0, 1)}\n{body}", encoding="utf-8")
    target.chmod(0o600)
    print(f"x6 probe {defect} {version}: {len(cmds)} command blocks, exit {code} (output saved privately)")
    return target


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["extract"] and len(argv) == 3:
        Path(argv[2]).write_text("\n\n".join(extract(Path(argv[1]).read_text(encoding="utf-8"))) + "\n", encoding="utf-8")
        return 0
    if argv[:1] == ["run"] and len(argv) >= 4:
        out_dir = argv[argv.index("--out-dir") + 1] if "--out-dir" in argv else "~/restdd-validator/x6"
        timeout = int(argv[argv.index("--timeout") + 1]) if "--timeout" in argv else 300
        distro = argv[argv.index("--podman-distro") + 1] if "--podman-distro" in argv else None
        run(argv[1], argv[2], argv[3], out_dir, timeout, distro)
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
