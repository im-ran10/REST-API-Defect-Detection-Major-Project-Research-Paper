"""Synthetic power / sensitivity simulation for H1 and H2 (paired permutation test on macro-F1 difference)
under the planned stratified 150/90 design with population weighting.

No held-out labels are used. Stratum sizes are the already-disclosed aggregate frame counts (symptom counts for
FAIL tests; SETUP_ERROR count is an assumption to be replaced on Day 1). All cause distributions, accuracies and
error mechanisms are ASSUMPTIONS stated below.
"""
import numpy as np, json, sys, time
from math import sqrt

SEED = 20261205
R = 5000
P = 999                                                   # permutations per test
U_RATE = 0.15                                             # assumed share of consensus U / U-disagree (excluded)
KEEP = 0.90                                               # P(hybrid correct | baseline correct)

# ---- frames (FAIL symptom counts already disclosed; SETUP_ERROR Podman = assumption, 197 seen across 22 files) ----
FRAMES = {
    'podman': {'404': 304, '5xx': 211, 'other4xx': 39, '2xx3xx': 106, 'field_missing': 352, 'value': 124,
               'schema': 37, 'SETUP': 197, 'rare': 2 + 9},           # rare = 401/403 (2) + header (9), merged (<15)
    'nocodb': {'404': 36, 'other4xx': 178, '2xx3xx': 93, 'field_missing': 370, 'value': 119, 'schema': 35,
               'rare': 5 + 1},                                       # rare = 401/403 (5) + SETUP (1), merged (<15)
}
N_SAMPLE = {'podman': 150, 'nocodb': 90}
MIN_PER_STRATUM = 3

def allocate(frame, n):
    strata = list(frame)
    alloc = {s: min(MIN_PER_STRATUM, frame[s]) for s in strata}
    rest = n - sum(alloc.values())
    tot = sum(frame.values())
    raw = {s: rest * frame[s] / tot for s in strata}
    for s in strata: alloc[s] += int(raw[s])
    left = n - sum(alloc.values())
    for s in sorted(strata, key=lambda s: raw[s] - int(raw[s]), reverse=True)[:left]: alloc[s] += 1
    return alloc

# ---- assumed cause distributions per stratum ----
G5 = ['REQ', 'ASR', 'API', 'SRV', 'ENV']
DIST5 = {'404': [.65, .20, .05, .02, .08], '5xx': [.45, .05, .10, .35, .05], 'other4xx': [.60, .25, .05, .00, .10],
         '2xx3xx': [.25, .55, .15, .00, .05], 'field_missing': [.15, .65, .12, .00, .08],
         'value': [.15, .65, .12, .00, .08], 'schema': [.10, .50, .35, .00, .05], 'SETUP': [.30, .40, .10, .05, .15],
         'rare': [.40, .30, .10, .05, .15]}
F7 = ['1dep', '2malf', '3cons', '4stale', '5auth', '6route', '7other']
_assert = [.05, .02, .03, .05, .00, .00, .85]
DIST7 = {'404': [.45, .02, .02, .10, .01, .10, .30], '5xx': [.05, .15, .15, .05, .00, .02, .58],
         'other4xx': [.10, .20, .20, .10, .02, .03, .35], '2xx3xx': [.05, .03, .05, .05, .00, .02, .80],
         'field_missing': _assert, 'value': _assert, 'schema': _assert, 'SETUP': [.15, .05, .05, .05, .02, .03, .65],
         'rare': [.10, .05, .05, .05, .40, .05, .30]}
ASR_CLASS = {'H2': [1], 'H1': [6]}   # class(es) where the 'concentrated' advantage lives

def build_design():
    items = []  # (project, stratum, weight)
    for proj, fr in FRAMES.items():
        al = allocate(fr, N_SAMPLE[proj])
        for s, n in al.items():
            items += [(proj, s, fr[s] / n)] * n
    return items, {p: allocate(f, N_SAMPLE[p]) for p, f in FRAMES.items()}

def wilson(k, n, z=1.96):
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - h, c + h

def perm_test(y, p0, p1, w, K, rng):
    """two-sided paired permutation on weighted macro-F1 (hybrid p1 minus baseline p0). Returns (p, observed)."""
    present = [k for k in range(K) if np.any(y == k)]
    if not present: return 1.0, 0.0
    mask = rng.random((P, len(y))) < 0.5
    A = np.where(mask, p0, p1)          # permuted 'hybrid'
    dA = np.zeros(P); dB = np.zeros(P); obs1 = []; obs0 = []
    fA = []; fB = []
    for k in present:
        wy = w * (y == k); ref = wy.sum()
        I0 = (p0 == k).astype(float); I1 = (p1 == k).astype(float)
        Ak = (A == k).astype(float)
        tpA = Ak @ wy; predA = Ak @ w
        tpB = (I0 + I1) @ wy - tpA; predB = (I0 + I1) @ w - predA
        fA.append(2 * tpA / (predA + ref)); fB.append(2 * tpB / (predB + ref))
        obs1.append(2 * (I1 @ wy) / (I1 @ w + ref)); obs0.append(2 * (I0 @ wy) / (I0 @ w + ref))
    d_perm = np.mean(fA, axis=0) - np.mean(fB, axis=0)
    obs = np.mean(obs1) - np.mean(obs0)
    pval = (1 + np.sum(np.abs(d_perm) >= abs(obs) - 1e-12)) / (P + 1)
    return pval, obs

def scenario(hyp, a0, a1, mech, rng, items, u_rate=None, flatten=False, tests=('pooled_w','pooled_u','podman','nocodb')):
    global P
    u_rate = U_RATE if u_rate is None else u_rate
    dist = DIST5 if hyp == 'H2' else DIST7
    K = len(G5) if hyp == 'H2' else len(F7)
    proj = np.array([i[0] for i in items]); strat = [i[1] for i in items]; w_all = np.array([i[2] for i in items])
    probs = np.array([dist[s] for s in strat]); probs = probs / probs.sum(1, keepdims=True)
    if flatten: probs = 0.5 * probs + 0.5 / probs.shape[1]
    # population share of the 'advantage' class, for the concentrated mechanism
    pop_w = w_all / w_all.sum()
    share = float(np.sum(pop_w[:, None] * probs[:, ASR_CLASS[hyp]]))
    res = {k: 0 for k in ('pooled_w_025', 'pooled_w_05', 'pooled_u_025', 'podman_w_05', 'nocodb_w_05')}
    dsum = 0.0; n_eval = 0
    for _ in range(R):
        cum = probs.cumsum(1); u = rng.random(len(items))[:, None]
        y = (u > cum).sum(1)
        keep = rng.random(len(items)) >= u_rate
        a0i = np.full(len(items), a0); a1i = np.full(len(items), a1)
        if mech == 'concentrated':
            is_adv = np.isin(y, ASR_CLASS[hyp])
            a1i = np.where(is_adv, min(0.99, a0 + (a1 - a0) / share), a0)
        q = np.clip((a1i - a0i * KEEP) / (1 - a0i), 0, 1)
        c0 = rng.random(len(items)) < a0i
        c1 = np.where(c0, rng.random(len(items)) < KEEP, rng.random(len(items)) < q)
        def wrong(yv, pr):
            if mech == 'collapse':
                # 70% of errors go to the most likely *other* class of the item's stratum, else uniform
                pr2 = pr.copy(); pr2[np.arange(len(yv)), yv] = -1; top = pr2.argmax(1)
                wv = rng.integers(0, K - 1, size=len(yv)); uni = wv + (wv >= yv)
                return np.where(rng.random(len(yv)) < 0.7, top, uni)
            wv = rng.integers(0, K - 1, size=len(yv)); return wv + (wv >= yv)
        p0 = np.where(c0, y, wrong(y, probs)); p1 = np.where(c1, y, wrong(y, probs))
        ys, p0s, p1s, ws, pj = y[keep], p0[keep], p1[keep], w_all[keep], proj[keep]
        n_eval += len(ys)
        pv, obs = perm_test(ys, p0s, p1s, ws, K, rng); dsum += obs
        res['pooled_w_025'] += pv <= 0.025; res['pooled_w_05'] += pv <= 0.05
        if 'pooled_u' in tests:
            pv_u, _ = perm_test(ys, p0s, p1s, np.ones_like(ws), K, rng); res['pooled_u_025'] += pv_u <= 0.025
        for pr in ('podman', 'nocodb'):
            if pr not in tests: continue
            m = pj == pr
            pvp, _ = perm_test(ys[m], p0s[m], p1s[m], ws[m], K, rng); res[f'{pr}_w_05'] += pvp <= 0.05
    out = {k: (v / R, *wilson(v, R)) for k, v in res.items()}
    out['mean_est_dF1_pooled_w'] = dsum / R; out['mean_eval_items'] = n_eval / R; out['adv_share'] = share
    return out

