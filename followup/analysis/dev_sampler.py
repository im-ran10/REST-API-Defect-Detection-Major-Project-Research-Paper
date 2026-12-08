"""Follow-up study, Day 2 step 1: draw the Dolibarr development items (protocol 6.2, stream k=2; k=3 for fresh items).

Design (fixed in code BEFORE it is run; changing it after a run needs a recorded deviation):
  frame   = first FAIL/SETUP_ERROR episode of each unique test in the Dolibarr Day-5 run (745 expected);
            --exclude removes keys already drawn (used for the +20 fresh items, stream 3).
            --min-per-stratum (default 3, the stream-2 design) sets the per-stratum minimum; the minimums must fit into n
            (allocate raises otherwise). Added 9 Dec 2026 because 7 strata x 3 > 20 (D76).
  strata  = sigma (authored-order first failed assertion), strata with < 15 frame units merged into 'rare'.
  alloc   = >= 3 (or all) per stratum, remainder proportional, largest remainder, total n.
  draw    = rng = numpy default_rng([seed, stream]); strata in sorted order; units sorted by key (byte order);
            take the units at positions rng.permutation(N_h)[:n_h]. Simple random sampling without replacement.
Development data only (no held-out records). Prints counts, allocation and fingerprints.

Usage: python3 dev_sampler.py <exec-day5.jsonl> --out <dir> [--n 40] [--seed 20261207] [--stream 2] [--exclude keys.txt]
                              [--min-per-stratum 3]
"""
import argparse, collections, os
import numpy as np
from evidence import load_first_episodes, frame_strata, allocate, sha_lines


def draw(strata_of, n, seed, stream, min_per=3):
    """strata_of: {key: stratum}. Returns (sorted sample keys, {stratum: N_h}, {stratum: n_h})."""
    by = collections.defaultdict(list)
    for k, s in strata_of.items(): by[s].append(k)
    frame = {s: len(v) for s, v in by.items()}
    alloc = allocate(frame, n, min_per)
    rng = np.random.default_rng([seed, stream])
    sample = []
    for s in sorted(by):
        units = sorted(by[s], key=lambda k: k.encode('utf-8'))
        pos = rng.permutation(len(units))[:alloc[s]]
        sample += [units[int(p)] for p in pos]
    return sorted(sample, key=lambda k: k.encode('utf-8')), frame, alloc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('exec_jsonl'); ap.add_argument('--out', required=True)
    ap.add_argument('--n', type=int, default=40); ap.add_argument('--seed', type=int, default=20261207)
    ap.add_argument('--stream', type=int, default=2); ap.add_argument('--exclude')
    ap.add_argument('--min-per-stratum', type=int, default=3)
    a = ap.parse_args()
    first = load_first_episodes(a.exec_jsonl)
    if a.exclude:
        ex = {l.rstrip('\n') for l in open(a.exclude, encoding='utf-8') if l.strip()}
        first = {k: v for k, v in first.items() if k not in ex}
        print('excluded already-drawn keys:', len(ex))
    strata_of = frame_strata(first)
    anomalies = {s: c for s, c in collections.Counter(strata_of.values()).items() if s.startswith('ANOMALY')}
    print('frame units:', len(first), '| anomalies:', anomalies or 'none')
    sample, frame, alloc = draw(strata_of, a.n, a.seed, a.stream, a.min_per_stratum)
    for s in sorted(frame): print(f'  {s:14s} N_h={frame[s]:4d} n_h={alloc[s]:3d} pi_h={alloc[s]/frame[s]:.4f}')
    print(f'TOTAL N={sum(frame.values())} n={len(sample)} (stream {a.stream}, seed {a.seed}, min per stratum {a.min_per_stratum})')
    os.makedirs(a.out, exist_ok=True)
    frame_lines = sorted(f'{k}|{strata_of[k]}' for k in strata_of)
    open(os.path.join(a.out, f'dev_frame_units_s{a.stream}.txt'), 'w', encoding='utf-8').write('\n'.join(frame_lines) + '\n')
    open(os.path.join(a.out, f'dev_sample_keys_s{a.stream}.txt'), 'w', encoding='utf-8').write('\n'.join(sample) + '\n')
    print('fingerprints: frame', sha_lines(frame_lines), '| sample keys', sha_lines(sample))

if __name__ == '__main__':
    main()
