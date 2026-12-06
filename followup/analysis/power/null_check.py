"""Declared before running (6 Dec 2026, after the H2 null of the main rerun came out at 0.030 [0.025, 0.035]):
type-I error check of the pooled weighted permutation test, both hypotheses, no effect (acc 0.60 -> 0.60),
R = 20,000 studies, P = 10,000, fresh generators default_rng([SEED, 100]) (H2) and ([SEED, 101]) (H1).
Reading rule fixed in advance: the test is treated as calibrated if the Wilson 95% interval at alpha = .025 contains .025."""
import sys, json, numpy as np
sys.path.insert(0, '/home/claude/power')
import simlib as S, sim4
frames = sim4.load_frames(sys.argv[1]); S.FRAMES = frames
S.R = 20000; S.P = 10000; S.perm_test = sim4.fast_perm_test
items, _ = S.build_design()
for j, hyp in ((100, 'H2'), (101, 'H1')):
    o = S.scenario(hyp, 0.60, 0.60, 'uniform', np.random.default_rng([S.SEED, j]), items, tests=('pooled_w',))
    print(f"NULL {hyp} R=20000 pooled_w a.025={o['pooled_w_025'][0]:.4f} [{o['pooled_w_025'][1]:.4f},{o['pooled_w_025'][2]:.4f}] "
          f"a.05={o['pooled_w_05'][0]:.4f} [{o['pooled_w_05'][1]:.4f},{o['pooled_w_05'][2]:.4f}]", flush=True)
