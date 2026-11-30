#!/usr/bin/env python3
"""x6_bundle.py — one private file for the validator's X6 review (EXPERIMENT_PROTOCOL §9, D30, D65).
Validator tooling, after the freeze only: it reads held-out replication READMEs, so its output is ground truth.

    python3 scripts/heldout/x6_bundle.py --project podman [--record ~/restdd-validator/x6x7-podman.json]
        [--readmes ~/tools/Defects4REST/bug_replication] [--x6-dir ~/restdd-validator/x6]
        [--out ~/restdd-validator/x6-bundle-podman.md]

For every defect in the validator record: its status, the README's triggering-behaviour section (expected buggy and
fixed responses) and the saved X6 probe outputs on the buggy and the patched version. Written with mode 600; prints
counts only.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from x6_probe import _BEHAVIOUR  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--project", required=True, choices=["podman", "nocodb"])
    p.add_argument("--record")
    p.add_argument("--readmes", default="~/tools/Defects4REST/bug_replication")
    p.add_argument("--x6-dir", default="~/restdd-validator/x6")
    p.add_argument("--out")
    a = p.parse_args()
    record = json.loads(Path(a.record or f"~/restdd-validator/x6x7-{a.project}.json").expanduser().read_text())
    out = Path(a.out or f"~/restdd-validator/x6-bundle-{a.project}.md").expanduser()
    root, x6 = Path(a.readmes).expanduser() / a.project, Path(a.x6_dir).expanduser()
    parts, n_out = [f"# X6 bundle — {a.project} (validator only; ground truth)\n"], 0
    for d, e in sorted(record.items()):
        readme = (root / d / "README.md").read_text(encoding="utf-8", errors="replace")
        m = _BEHAVIOUR.search(readme)
        parts.append(f"\n\n## {d} — status {e.get('status')}, x6 {e.get('x6')}, patchIndex {e.get('patchIndex', 1)}\n")
        parts.append("### README triggering behaviour\n" + (m.group(1).strip() if m else "(section not found; full README)\n" + readme))
        for v in ("buggy", "patched"):
            f = x6 / f"{re.sub(r'[^A-Za-z0-9_.-]', '_', d)}-{v}.txt"
            if f.exists():
                n_out += 1
                parts.append(f"\n### X6 output, {v}\n```\n{f.read_text(encoding='utf-8', errors='replace').strip()}\n```")
            else:
                parts.append(f"\n### X6 output, {v}\n(none)")
    out.write_text("\n".join(parts) + "\n", encoding="utf-8")
    out.chmod(0o600)
    print(f"{a.project}: {len(record)} defects, {n_out} X6 outputs -> {out} ({out.stat().st_size} bytes, private)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
