"""Day-1 rerun of the synthetic power / sensitivity simulation (protocol Rev. 9, sections 6.3 step 6 and 7.1).

Changes from the provisional runs (sim2.py rev 3 / sim3.py rev 4), nothing else:
  * FRAMES = verified N_h from followup/analysis/frame_verify.py (frame_summary.json; exclusions applied;
    Podman SETUP_ERROR counted, no placeholder). The allocation must equal the frame script's allocation.
  * P = 10,000 permutations per test (p = (1 + b) / (P + 1)).
  * perm_test replaced by an algebraically identical vectorised form (same random mask draws, same RNG
    consumption); equivalence with simlib.perm_test is checked before any run (identical p and observed value).
  * Each job has its own generator: default_rng([SEED, job_number]); jobs run in parallel.
  * The sim3 grid's SETUP_N=100 variant is dropped (the placeholder no longer exists).
Synthetic labels only. All cause distributions, accuracies and error mechanisms are the ASSUMPTIONS in simlib.py.

Usage: python3 sim4.py <frame_summary.json> [--workers 2] [--check-only]
"""
import sys, json, time, argparse, numpy as np
from multiprocessing import Pool
sys.path.insert(0, '/home/claude/power')
import simlib as S

P_FINAL = 10000
_orig_perm = S.perm_test


def fast_perm_test(y, p0, p1, w, K, rng):
    present = [k for k in range(K) if np.any(y == k)]
    if not present: return 1.0, 0.0
    mask = (rng.random((S.P, len(y))) < 0.5).astype(float)       # identical draw to simlib.perm_test
    cols, base, refs, tot = [], [], [], []
    obs1, obs0 = [], []
    for k in present:
        wy = w * (y == k); ref = wy.sum()
        I0 = (p0 == k).astype(float); I1 = (p1 == k).astype(float)
        cols += [(I0 - I1) * wy, (I0 - I1) * w]
        base.append((I1 @ wy, I1 @ w)); tot.append(((I0 + I1) @ wy, (I0 + I1) @ w)); refs.append(ref)
        obs1.append(2 * (I1 @ wy) / (I1 @ w + ref)); obs0.append(2 * (I0 @ wy) / (I0 @ w + ref))
    M = mask @ np.stack(cols, axis=1)                              # P x 2|present|
    fA, fB = [], []
    for j, k in enumerate(present):
        tpA = base[j][0] + M[:, 2 * j]; predA = base[j][1] + M[:, 2 * j + 1]
        tpB = tot[j][0] - tpA; predB = tot[j][1] - predA
        fA.append(2 * tpA / (predA + refs[j])); fB.append(2 * tpB / (predB + refs[j]))
    d_perm = np.mean(fA, axis=0) - np.mean(fB, axis=0)
    obs = np.mean(obs1) - np.mean(obs0)
    pval = (1 + np.sum(np.abs(d_perm) >= abs(obs) - 1e-12)) / (S.P + 1)
    return pval, obs


def load_frames(path):
    fs = json.load(open(path))
    frames = {}
    for proj in ('podman', 'nocodb'):
        fr = {('SETUP' if h == 'SETUP_ERROR' else h): n for h, n in fs[proj]['frame'].items()}
        frames[proj] = fr
        alloc = S.allocate(fr, S.N_SAMPLE[proj])
        want = {('SETUP' if h == 'SETUP_ERROR' else h): n for h, n in fs[proj]['alloc'].items()}
        assert alloc == want, (proj, alloc, want)
        assert sum(fr.values()) == fs[proj]['N']
    return frames


def equivalence_check():
    """Run whole scenarios with both implementations from the same seed; outputs must be identical."""
    S.R = 150; S.P = 999
    items, _ = S.build_design()
    for hyp, a1, mech in (('H2', 0.70, 'uniform'), ('H1', 0.75, 'collapse'), ('H1', 0.70, 'concentrated')):
        S.perm_test = _orig_perm
        a = S.scenario(hyp, 0.60, a1, mech, np.random.default_rng(7), items)
        S.perm_test = fast_perm_test
        b = S.scenario(hyp, 0.60, a1, mech, np.random.default_rng(7), items)
        same = all(np.allclose(a[k], b[k], rtol=0, atol=1e-12) for k in a)
        print(f'equivalence {hyp} {mech} a1={a1}: {"IDENTICAL" if same else "DIFFERENT"}', flush=True)
        if not same:
            print(a, b); sys.exit(1)
    # raw p-value comparison on many random problems
    rng = np.random.default_rng(11); diff = 0
    for i in range(300):
        n = int(rng.integers(20, 220)); K = int(rng.choice([5, 7]))
        y = rng.integers(0, K, n); p0 = rng.integers(0, K, n); p1 = np.where(rng.random(n) < .7, y, p0); w = rng.uniform(1, 12, n)
        s = int(rng.integers(1e9))
        r1 = _orig_perm(y, p0, p1, w, K, np.random.default_rng(s)); r2 = fast_perm_test(y, p0, p1, w, K, np.random.default_rng(s))
        diff += (r1[0] != r2[0]) or abs(r1[1] - r2[1]) > 1e-12
    print('equivalence random problems: differing results', diff, 'of 300', flush=True)
    if diff: sys.exit(1)


MAIN = [('H2', .60, a1, 'uniform') for a1 in (.60, .65, .70, .75, .80)] + \
       [('H2', .60, a1, m) for m in ('concentrated', 'collapse') for a1 in (.70, .75)] + \
       [('H1', .60, a1, 'uniform') for a1 in (.60, .65, .70, .75, .80)] + \
       [('H1', .60, a1, m) for m in ('concentrated', 'collapse') for a1 in (.70, .75)]
GRID = [(hyp, name, v, d) for hyp in ('H2', 'H1')
        for name, v in (('U=0.25', dict(u=0.25)), ('flattened', dict(flat=True)), ('a0=0.50', dict(a0=0.50)), ('a0=0.70', dict(a0=0.70)))
        for d in (0.10, 0.15)]
JOBS = [('main',) + m for m in MAIN] + [('grid',) + g for g in GRID]


def run_job(args):
    j, frames = args
    S.FRAMES = frames; S.R = 5000; S.P = P_FINAL; S.perm_test = fast_perm_test
    items, _ = S.build_design()
    rng = np.random.default_rng([S.SEED, j])
    job = JOBS[j]; t = time.time()
    if job[0] == 'main':
        _, hyp, a0, a1, mech = job
        o = S.scenario(hyp, a0, a1, mech, rng, items)
        f = lambda k: f"{o[k][0]:.3f} [{o[k][1]:.3f},{o[k][2]:.3f}]"
        return j, (f"MAIN {hyp} {mech:12s} acc {a0:.2f}->{a1:.2f} | est dF1(pooled,w)={o['mean_est_dF1_pooled_w']:+.3f} | eval n={o['mean_eval_items']:.0f}"
                   f" | pooled_w a.025 {f('pooled_w_025')} a.05 {f('pooled_w_05')} | pooled_unw a.025 {f('pooled_u_025')}"
                   f" | podman_w a.05 {f('podman_w_05')} | nocodb_w a.05 {f('nocodb_w_05')} | job {j} {time.time()-t:.0f}s")
    _, hyp, name, v, d = job
    a0 = v.get('a0', 0.60)
    o = S.scenario(hyp, a0, min(0.95, a0 + d), 'uniform', rng, items, u_rate=v.get('u'), flatten=v.get('flat', False), tests=('pooled_w',))
    return j, (f"GRID {hyp} {name:10s} dAcc={d:.2f} est_dF1={o['mean_est_dF1_pooled_w']:+.3f} eval_n={o['mean_eval_items']:.0f} "
               f"pooled_w a.025={o['pooled_w_025'][0]:.3f} [{o['pooled_w_025'][1]:.3f},{o['pooled_w_025'][2]:.3f}] "
               f"a.05={o['pooled_w_05'][0]:.3f} | job {j} {time.time()-t:.0f}s")


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('frames'); ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--check-only', action='store_true'); ap.add_argument('--jobs', default='')
    a = ap.parse_args()
    frames = load_frames(a.frames)
    S.FRAMES = frames
    items, alloc = S.build_design()
    w = np.array([i[2] for i in items]); pj = np.array([i[0] for i in items])
    print('frames', json.dumps(frames)); print('allocation', json.dumps(alloc))
    print('pooled sum_w', round(w.sum(), 1), '| Podman share of pooled weight', round(w[pj == 'podman'].sum() / w.sum(), 3),
          '| Podman share of sample', round((pj == 'podman').mean(), 3), flush=True)
    equivalence_check()
    if a.check_only: sys.exit(0)
    S.FRAMES = frames
    sel = [int(x) for x in a.jobs.split(',')] if a.jobs else list(range(len(JOBS)))
    print(f'running {len(sel)} jobs, R=5000, P={P_FINAL}, seed {S.SEED} (per job default_rng([seed, job]))', flush=True)
    with Pool(a.workers) as pool:
        for j, line in pool.imap_unordered(run_job, [(j, frames) for j in sel]):
            print(line, flush=True)
