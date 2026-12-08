"""Follow-up study: aggregate-only check that the frozen exclusion list is applied to the frozen frame (protocol 6.3).

Reads the two git-ignored key files; PRINTS ONLY counts, booleans and SHA-256 values (no key, call ID, test or defect is printed).
Checks: fingerprints equal the frozen ones (DAY1_RECORD section 1); exclusions = 250 unique keys (Podman 130, nocodb 120);
frame = 2,130 unique units (Podman 1,310, nocodb 820); no excluded key is in the frame; the two individually inspected Podman
tests are in the exclusion list and not in the frame; every frame stratum count equals frame_summary.json.
It cannot show the 46 frame units that exclusion removed (they are not in the frozen frame): that needs frame_verify.py rerun.
Usage: python3 exclusion_check.py <out-dir-with-frame_units.txt-exclusions.txt-frame_summary.json>   (exit 1 on any FAIL)
"""
import collections, hashlib, json, os, sys

FROZEN = {'frame_units.txt': '99917578c3a7b26311c9c7ff297f426ae837ed9862f859d2b7af06027d0a5d64',
          'exclusions.txt': 'ae34db27ce6733b80690c0d7bf26059fd991e6e6c7c2b6109cbcee9cfdb677f4',
          'frame_summary.json': '03e5206f39061c030552f0f1e474a91c856a00c3c75f759bb52c98953e9a612d'}
# Key format in the key files: project|callId|index, where callId itself starts with the project (e.g. 'podman|A|1|<op>'),
# so keys look like 'podman|podman|A|1|<op>|<index>'. Named tests are therefore matched by the call-ID tail, not by prefix.
NAMED_WHOLE_CALL = ('podman', 'A|1|DELETE /images/{name}')      # 3 tests, excluded as a whole call
NAMED_ONE_TEST = ('podman', 'C|4|POST /images/create', '1')     # the review candidate


def has_call(key, project, call):
    return key.split('|')[0] == project and f'|{call}|' in key + '|' and key.rsplit('|', 1)[0].endswith('|' + call)


def sha_lines(lines):
    h = hashlib.sha256()
    for l in lines: h.update((l + '\n').encode())
    return h.hexdigest()


def _sha_file(p):
    with open(p, 'rb') as fh: return hashlib.sha256(fh.read()).hexdigest()


def frame_key(line):            # project|callId|index|defect|stratum
    p = line.split('|')
    return f'{p[0]}|{"|".join(p[1:-3])}|{p[-3]}', p[0], p[-1]


def run(d):
    res = []
    ck = lambda name, ok, info='': res.append((name, bool(ok), info))
    path = lambda f: os.path.join(d, f)
    def lines(f):
        with open(path(f), encoding='utf-8') as fh: return [l.rstrip('\n') for l in fh if l.strip()]
    flines, elines = lines('frame_units.txt'), lines('exclusions.txt')
    ck('frame_units.txt SHA-256 = frozen', sha_lines(flines) == FROZEN['frame_units.txt'])
    ck('exclusions.txt SHA-256 = frozen', sha_lines(elines) == FROZEN['exclusions.txt'])
    ck('frame_summary.json SHA-256 = frozen', _sha_file(path('frame_summary.json')) == FROZEN['frame_summary.json'])
    ck('exclusions: 250 lines, all unique', len(elines) == 250 and len(set(elines)) == 250, f'{len(elines)} lines, {len(set(elines))} unique')
    ec = collections.Counter(l.split('|')[0] for l in elines)
    ck('exclusions per project: podman 130, nocodb 120', ec == {'podman': 130, 'nocodb': 120}, dict(ec))
    fr = [frame_key(l) for l in flines]
    keys = [k for k, _, _ in fr]
    ck('frame: 2,130 lines, keys unique', len(fr) == 2130 and len(set(keys)) == 2130, f'{len(fr)} lines, {len(set(keys))} unique keys')
    fc = collections.Counter(p for _, p, _ in fr)
    ck('frame per project: podman 1,310, nocodb 820', fc == {'podman': 1310, 'nocodb': 820}, dict(fc))
    ex = set(elines)
    ck('no excluded key is in the frame (overlap = 0)', not (ex & set(keys)), f'overlap {len(ex & set(keys))}')
    pj, call = NAMED_WHOLE_CALL
    whole = [k for k in ex if has_call(k, pj, call)]
    ck('named exclusion 1 (whole call): >= 3 keys excluded, none in frame', len(whole) >= 3 and not any(has_call(k, pj, call) for k in keys), f'{len(whole)} excluded')
    p2, c2, i2 = NAMED_ONE_TEST
    one_ex = [k for k in ex if has_call(k, p2, c2) and k.rsplit('|', 1)[1] == i2]
    one_fr = [k for k in keys if has_call(k, p2, c2) and k.rsplit('|', 1)[1] == i2]
    ck('named exclusion 2 (one test): excluded, not in frame', len(one_ex) == 1 and not one_fr, f'{len(one_ex)} excluded, {len(one_fr)} in frame')
    # positive control: the overlap test above is only meaningful if both files use the same key format
    frame_calls = {k.rsplit('|', 1)[0] for k in keys}
    shared = sum(1 for k in ex if k.rsplit('|', 1)[0] in frame_calls)
    ck('format control: some excluded keys share a call ID with frame units (overlap check not vacuous)', shared > 0, f'{shared} of {len(ex)}')
    with open(path('frame_summary.json'), encoding='utf-8') as fh: summ = json.load(fh)
    for proj in ('podman', 'nocodb'):
        got = collections.Counter(s for _, p, s in fr if p == proj)
        ck(f'{proj}: stratum counts equal frame_summary.json', dict(got) == summ[proj]['frame'], '' if dict(got) == summ[proj]['frame'] else 'mismatch')
        ck(f'{proj}: N_h sums to N and allocation sums to {150 if proj == "podman" else 90}',
           sum(summ[proj]['frame'].values()) == summ[proj]['N'] and sum(summ[proj]['alloc'].values()) == (150 if proj == 'podman' else 90))
    return res


if __name__ == '__main__':
    out = run(sys.argv[1])
    for n, ok, info in out: print(('PASS ' if ok else 'FAIL ') + n + (f'  [{info}]' if info else ''))
    print('RESULT:', 'ALL PASS' if all(ok for _, ok, _ in out) else 'FAILURES')
    sys.exit(0 if all(ok for _, ok, _ in out) else 1)
