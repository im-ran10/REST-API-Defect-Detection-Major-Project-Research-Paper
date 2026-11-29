#!/usr/bin/env python3
"""Planning power/precision estimate for the held-out comparison (freeze checklist item; E89).

No development detection variance exists (E87: 0 detections from generated tests on RESTCountries #235), so this is a
simulation under stated assumptions, not an estimate from data. Unit: defect (D = 28 primary defects: Podman 23,
nocodb 5); per defect and arm, k = 5 seeds, each a Bernoulli detection. A fraction `reach` of defects is reachable at
all; for those, the arm-A probability is drawn from Beta(mean m, concentration 4) and the comparison arm adds `delta`.
Test: two-sided sign-flip test on the per-defect difference in detection share (paired by seed-averaged defect),
alpha = 0.05 / 2 (Holm's first step for the two planned comparisons). Also reports the mean 95% half-width of the
difference in overall detection share (bootstrap over defects).
"""
import json
import random


def sign_flip_p(diffs, rng, n=2000):
    obs = abs(sum(diffs))
    if obs == 0:
        return 1.0
    hits = sum(1 for _ in range(n) if abs(sum(d if rng.random() < 0.5 else -d for d in diffs)) >= obs - 1e-12)
    return (hits + 1) / (n + 1)


def simulate(m, delta, reach, defects=28, k=5, reps=400, alpha=0.025, seed=20261129):
    rng = random.Random(seed)
    power, halfw = 0, 0.0
    for _ in range(reps):
        diffs = []
        for _ in range(defects):
            if rng.random() < reach:
                pa = rng.betavariate(m * 4, (1 - m) * 4)
                pb = min(max(pa + delta, 0.0), 1.0)
            else:
                pa = pb = 0.0
            a = sum(rng.random() < pa for _ in range(k)) / k
            b = sum(rng.random() < pb for _ in range(k)) / k
            diffs.append(b - a)
        if sign_flip_p(diffs, rng, 400) < alpha:
            power += 1
        boots = sorted(sum(rng.choice(diffs) for _ in diffs) / len(diffs) for _ in range(200))
        halfw += (boots[194] - boots[5]) / 2
    return power / reps, halfw / reps


def main():
    rows = []
    for reach in (0.3, 0.6):
        for m in (0.2, 0.4):
            for delta in (0.05, 0.10, 0.15, 0.20):
                p, h = simulate(m, delta, reach)
                rows.append({"reachable_share": reach, "armA_rate_if_reachable": m, "delta": delta,
                             "power": round(p, 2), "ci95_halfwidth": round(h, 3)})
    print(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
