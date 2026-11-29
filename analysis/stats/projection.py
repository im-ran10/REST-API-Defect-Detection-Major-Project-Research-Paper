#!/usr/bin/env python3
"""Binding 40-hour projection (EXPERIMENT_PROTOCOL §4, D26): projected held-out generation time.

    python3 analysis/stats/projection.py --dev A=runs/dev-dolibarr/calls.jsonl --dev B=runs/dev3-dolibarr/calls.jsonl
        --dev C=runs/dev3-dolibarr/calls.jsonl --heldout runs/stats-podman/prompt-stats.json
        --heldout runs/stats-nocodb/prompt-stats.json [--margin 0.15] [--limit-h 40]

Per arm, from the Day-5 development calls of the frozen configuration (fresh calls only): a least-squares line
model-time = a + b x prompt-tokens, and the development characters-per-token ratio. Each held-out call's prompt size
(from `generate --prompt-stats`, sizes only) is converted to tokens with that ratio and priced with its arm's line.
The sum, plus the margin, is compared with the limit for the declared seeds and for the 3-seed fallback.
Prints numbers only; reads no prompt text from the held-out files (they hold none).
"""
import argparse
import json
from collections import defaultdict


def fit(points):
    n = len(points)
    mx = sum(x for x, _ in points) / n
    my = sum(y for _, y in points) / n
    sxx = sum((x - mx) ** 2 for x, _ in points)
    b = 0.0 if sxx == 0 else sum((x - mx) * (y - my) for x, y in points) / sxx
    return my - b * mx, b


def dev_rates(specs, system_chars):
    rates = {}
    for spec in specs:
        arm, path = spec.split("=", 1)
        pts, ratios = [], []
        with open(path, encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                if r.get("arm") != arm or r.get("fromCache") or not r.get("promptTokens") or not r.get("totalMs"):
                    continue
                pts.append((r["promptTokens"], r["totalMs"] / 1000.0))
                ratios.append((system_chars + len(r.get("userPrompt", ""))) / r["promptTokens"])
        if not pts:
            raise SystemExit(f"no fresh arm-{arm} calls in {path}")
        a, b = fit(pts)
        rates[arm] = {"n": len(pts), "a_s": a, "b_s_per_token": b, "mean_s": sum(y for _, y in pts) / len(pts),
                      "chars_per_token": sum(ratios) / len(ratios),
                      "mean_prompt_tokens": sum(x for x, _ in pts) / len(pts)}
    return rates


def project(rates, heldout, seeds_keep=None):
    secs = defaultdict(float)
    calls = defaultdict(int)
    for h in heldout:
        for c in h["calls"]:
            if seeds_keep is not None and c["seed"] not in seeds_keep:
                continue
            r = rates[c["arm"]]
            tokens = c["chars"] / r["chars_per_token"]
            secs[c["arm"]] += max(r["a_s"] + r["b_s_per_token"] * tokens, 0.0)
            calls[c["arm"]] += 1
    return secs, calls


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dev", action="append", required=True, help="ARM=calls.jsonl (Day-5 development run)")
    p.add_argument("--heldout", action="append", required=True, help="prompt-stats.json of a held-out project")
    p.add_argument("--margin", type=float, default=0.15)
    p.add_argument("--limit-h", type=float, default=40.0)
    a = p.parse_args(argv)
    heldout = []
    for path in a.heldout:
        with open(path, encoding="utf-8") as f:
            heldout.append(json.load(f))
    system_chars = heldout[0]["systemChars"]
    rates = dev_rates(a.dev, system_chars)
    seeds = sorted({c["seed"] for h in heldout for c in h["calls"]})
    out = {"development_rates": {k: {x: round(v, 4) if isinstance(v, float) else v for x, v in r.items()}
                                 for k, r in rates.items()},
           "heldout_projects": [h["project"] for h in heldout], "seeds": seeds, "margin": a.margin, "limit_h": a.limit_h}
    for label, keep in (("declared_seeds", None), ("three_seed_fallback", set(seeds[:3]))):
        secs, calls = project(rates, heldout, keep)
        total_h = sum(secs.values()) / 3600
        out[label] = {"calls": dict(calls), "hours_by_arm": {k: round(v / 3600, 2) for k, v in secs.items()},
                      "hours": round(total_h, 2), "hours_with_margin": round(total_h * (1 + a.margin), 2),
                      "within_limit": total_h * (1 + a.margin) <= a.limit_h}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
