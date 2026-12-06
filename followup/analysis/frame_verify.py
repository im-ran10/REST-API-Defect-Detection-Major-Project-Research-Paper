"""Follow-up study, Day-1 frame verification (protocol Rev. 9, section 6.3 steps 1-5) and exclusion audit.

Researcher-side script. Reads the held-out evidence archive in place (no extraction) and PRINTS AGGREGATES ONLY:
no test content, titles, URLs, bodies, assertion values, operations, call IDs or defect IDs are printed.
Unit keys (project|callId|index) are written to files under --out for the frozen frame and exclusion list
(exclusions.txt = keys only; exclusion_sources.txt = key|sources, informational); the repo scan skips followup/;
those files are not to be displayed.

Never opens the archive's restdd-validator/ part.

Usage: python3 frame_verify.py <heldout-evidence.tgz> <repo-root> --out <dir>
"""
import argparse, collections, csv, hashlib, io, json, os, re, tarfile

RUNS = 'projects/rest-api-defect-detection/system/runs/'
PRESENCE_TYPE_OPS = {'exists', 'notExists', 'isEmpty', 'isNotEmpty', 'isType'}
MERGE_BELOW = 15
N_SAMPLE = {'podman': 150, 'nocodb': 90}
MIN_PER_STRATUM = 3


def sigma(test):
    """Stratum of the episode from the AUTHORED-ORDER first failed assertion (protocol 6.2)."""
    if test['outcome'] == 'SETUP_ERROR':
        return 'SETUP_ERROR', None
    steps = test['run']['steps']
    if not steps:
        return 'ANOMALY_no_steps', None
    st = steps[-1]
    fails = [a for a in st.get('assertions', []) if not a['passed']]
    if not fails:
        return 'ANOMALY_no_failed_assertion', None
    a = min(fails, key=lambda x: x['index'])
    ty = a['type']
    if ty == 'status':
        s = st['response']['status']
        if s == 404: return '404', a
        if s in (401, 403): return '401_403', a
        if 400 <= s < 500: return 'other4xx', a
        if s >= 500: return '5xx', a
        return '2xx3xx', a
    if ty == 'body':
        return ('field_missing' if a['op'] in PRESENCE_TYPE_OPS else 'value'), a
    if ty == 'compare': return 'value', a
    if ty == 'header': return 'header', a
    if ty == 'responseSchema': return 'schema', a
    return 'ANOMALY_type', a


def allocate(frame, n):
    """>= 3 (or all) per stratum, remainder proportional to N_h, largest remainder (same rule as simlib.allocate)."""
    strata = list(frame)
    alloc = {s: min(MIN_PER_STRATUM, frame[s]) for s in strata}
    rest = n - sum(alloc.values())
    tot = sum(frame.values())
    raw = {s: rest * frame[s] / tot for s in strata}
    for s in strata: alloc[s] += int(raw[s])
    left = n - sum(alloc.values())
    for s in sorted(strata, key=lambda s: raw[s] - int(raw[s]), reverse=True)[:left]: alloc[s] += 1
    over = {s: (alloc[s], frame[s]) for s in strata if alloc[s] > frame[s]}
    return alloc, over


def sha(lines):
    h = hashlib.sha256()
    for l in lines: h.update((l + '\n').encode())
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('tgz'); ap.add_argument('repo'); ap.add_argument('--out', required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    t = tarfile.open(args.tgz)
    members = {m.name: m for m in t.getmembers() if m.isfile() and 'restdd-validator' not in m.name}
    rd = lambda name: t.extractfile(members[name])
    jsonl = lambda name: [json.loads(l) for l in rd(name) if l.strip()]

    # ---------------- main set ----------------
    rows = list(csv.DictReader(io.TextIOWrapper(rd(RUNS + 'heldout-analysis/defects-main.csv'), encoding='utf-8')))
    main = collections.defaultdict(set)
    for r in rows: main[r['project']].add(str(r['defect']).split('#')[-1])
    print('main-set rows per project (defects-main.csv):', {p: len(v) for p, v in main.items()})

    # ---------------- generated test content (for content-identical duplicates) ----------------
    content = {}   # (proj, callId, index) -> (hash_full, hash_no_title)
    callids = {}
    for proj in ('podman', 'nocodb'):
        ids = set()
        for c in jsonl(RUNS + f'heldout-{proj}/calls.jsonl'):
            ids.add(c['callId'])
            try:
                tests = json.loads(c['response']).get('tests', [])
            except Exception:
                tests = []
            for i, tt in enumerate(tests):
                full = json.dumps(tt, sort_keys=True)
                nt = json.dumps({k: v for k, v in tt.items() if k != 'title'}, sort_keys=True) if isinstance(tt, dict) else full
                content[(proj, c['callId'], i)] = (hashlib.sha256(full.encode()).hexdigest(), hashlib.sha256(nt.encode()).hexdigest())
        callids[proj] = ids

    # ---------------- exclusion audit (files that displayed individual held-out tests) ----------------
    excl = collections.defaultdict(set)   # key -> sources
    cand_by_id = {}
    for name in members:
        m = re.search(r'heldout-(podman|nocodb)/candidates-\1_\d+\.jsonl$', name)
        if m:
            for c in jsonl(name):
                k = f"{m.group(1)}|{c['callId']}|{c['index']}"; excl[k].add('candidates (review packet / blinded export / attribution)')
                cand_by_id[c['candidateId']] = (m.group(1), c)
        m = re.search(r'heldout-(podman|nocodb)/mapping-\1_\d+\.jsonl$', name)
        if m:
            for c in jsonl(name):
                excl[f"{m.group(1)}|{c['callId']}|{c['index']}"].add('mapping (candidate id -> test)')
    other_refs = 0
    for name in members:
        if re.search(r'(blinded|attribution)-\w+_\d+\.jsonl$|review/(expanded|groups)\.jsonl$', name):
            for o in jsonl(name):
                ids = o.get('members') or [o.get('candidateId')]
                for cid in ids:
                    if cid not in cand_by_id: other_refs += 1
    print('review/blinded/attribution entries referring to a non-candidate test:', other_refs)
    a4 = {}
    for name in members:
        m = re.match(r'a\d+-(podman|nocodb)/sample_key\.json$', name)
        if m:
            key = json.load(rd(name))['key']
            a4[m.group(1)] = len(key)
            for sid, v in key.items():
                excl[f"{m.group(1)}|{v['callId']}|{v['index']}"].add('A4 adherence sample (AI-coder input)')
    print('A4 adherence sample sizes:', a4)
    # call -> test indexes (from generated content)
    idx_of = collections.defaultdict(set)
    for (pp, cid, i) in content: idx_of[(pp, cid)].add(i)

    def add_ref(proj, cid, index, source):
        """index None = the reference names the whole call -> every test of the call (conservative)."""
        for i in ([index] if index is not None else sorted(idx_of[(proj, cid)])):
            excl[f'{proj}|{cid}|{i}'].add(source)

    # named exclusions from the handoff, format callId[#index]
    named = ['podman|A|1|DELETE /images/{name}', 'podman|C|4|POST /images/create#1']
    for nk in named:
        cid, _, ix = nk.partition('#')
        known = cid in callids['podman']
        add_ref('podman', cid, int(ix) if ix else None, 'handoff named exclusion')
        print(f'named exclusion {named.index(nk)+1}: call found {known}; tests excluded',
              1 if ix else len(idx_of[('podman', cid)]))
    # repo files (outside system/runs, outside this folder) that name held-out call IDs
    allids = {cid: p for p in callids for cid in callids[p]}
    here = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))   # skip the follow-up's own folder
    repo_hits = {}
    for root, dirs, files in os.walk(args.repo):
        ar = os.path.abspath(root)
        if '.git' in root.split(os.sep) or os.path.join('system', 'runs') in root or ar.startswith(os.path.abspath(args.out)) or ar.startswith(here):
            continue
        for f in files:
            fp = os.path.join(root, f)
            try:
                if os.path.getsize(fp) > 50_000_000: continue
                txt = open(fp, encoding='utf-8', errors='ignore').read()
            except Exception:
                continue
            hit = [cid for cid in allids if cid in txt]
            if not hit: continue
            rel = os.path.relpath(fp, args.repo); whole = 0; indexed = 0
            for cid in hit:
                ixs = {m.group(1) for m in re.finditer(re.escape(cid) + r'(?:#(\d+))?', txt)}
                if None in ixs:
                    whole += 1; add_ref(allids[cid], cid, None, f'repo: {rel}')
                for ix in ixs - {None}:
                    indexed += 1; add_ref(allids[cid], cid, int(ix), f'repo: {rel}')
            repo_hits[rel] = (len(hit), whole, indexed)
    print('repo files (outside system/runs) naming held-out call IDs:', len(repo_hits))
    for f, (n, w, i) in sorted(repo_hits.items()):
        print(f'    {f} -> calls {n} (whole-call references {w}, call#index references {i})')
    print('exclusion keys by source:', dict(collections.Counter(s for v in excl.values() for s in v)))
    print('exclusion keys total (union):', len(excl), '| per project:', dict(collections.Counter(k.split('|')[0] for k in excl)))

    # ---------------- frame ----------------
    summary = {}
    frame_lines = []
    for proj in ('podman', 'nocodb'):
        files = []
        for name in members:
            m = re.search(rf'heldout-{proj}/exec-{proj}_(\d+)-fix-s1\.jsonl$', name)
            if m: files.append((int(m.group(1)), name))
        files.sort()
        n_files = len(files)
        if proj == 'podman':
            files = [f for f in files if str(f[0]) in main['podman']]
        print(f'\n=== {proj}: fixed-version screening files {n_files}; used {len(files)}'
              + (f' (main set; {len(main["podman"])} listed)' if proj == 'podman' else ''))
        dup_in_file = 0; meta_mismatch = 0; unknown_call = 0
        outcomes = collections.Counter()
        first = {}                      # key -> (defect, stratum, outcome)
        nfail = collections.Counter()   # key -> number of fixed versions failing
        for d, name in files:
            seen_file = set()
            for r in jsonl(name):
                cid = r['callId']
                if r['record'].get('meta', {}).get('callId', cid) != cid: meta_mismatch += 1
                if cid not in callids[proj]: unknown_call += 1
                for tt in r['record'].get('tests', []):
                    k = (cid, tt['index'])
                    if k in seen_file: dup_in_file += 1
                    seen_file.add(k)
                    outcomes[tt['outcome']] += 1
                    if tt['outcome'] in ('FAIL', 'SETUP_ERROR'):
                        nfail[k] += 1
                        if k not in first:
                            first[k] = (d, sigma(tt)[0], tt['outcome'])
        print(' key uniqueness: duplicate (callId,index) within a file', dup_in_file, '| meta callId mismatches', meta_mismatch,
              '| call IDs not in calls.jsonl', unknown_call)
        print(' test executions by outcome (all used files):', dict(outcomes))
        ep = collections.Counter(v[2] for v in first.values())
        print(' unique tests with a first episode:', len(first), dict(ep))
        print(' covariate - fixed versions failing per unit (distribution):', dict(sorted(collections.Counter(nfail.values()).items())))
        ch = collections.Counter(content.get((proj,) + k, (None, None))[0] for k in first)
        cn = collections.Counter(content.get((proj,) + k, (None, None))[1] for k in first)
        missing = ch.pop(None, 0); cn.pop(None, 0)
        print(' content-identical duplicates among frame units: extra copies (full test)', sum(v - 1 for v in ch.values()),
              'in', sum(1 for v in ch.values() if v > 1), 'groups | ignoring title', sum(v - 1 for v in cn.values()),
              '| units without generated content', missing)
        raw = collections.Counter(v[1] for v in first.values())
        print(' raw sigma counts (before exclusion):', dict(raw.most_common()))
        ex_keys = {k for k in first if f'{proj}|{k[0]}|{k[1]}' in excl}
        ex_by_src = collections.Counter(s for k in ex_keys for s in excl[f'{proj}|{k[0]}|{k[1]}'])
        print(' excluded frame units:', len(ex_keys), dict(ex_by_src))
        kept = {k: v for k, v in first.items() if k not in ex_keys}
        cnt = collections.Counter(v[1] for v in kept.values())
        anomalies = {s: c for s, c in cnt.items() if s.startswith('ANOMALY')}
        print(' anomalies:', anomalies or 'none')
        merged = collections.Counter()
        for s, c in cnt.items():
            merged['rare' if c < MERGE_BELOW else s] += c
        rare_parts = {s: c for s, c in cnt.items() if c < MERGE_BELOW}
        print(' N_h after exclusion and merging (<15 -> rare):', dict(merged.most_common()), '| rare =', rare_parts)
        alloc, over = allocate(dict(merged), N_SAMPLE[proj])
        tw = 0
        for h in merged:
            N, n = merged[h], alloc[h]; w = N / n; tw += w * n
            print(f'   {h:14s} N_h={N:5d} n_h={n:4d} pi_h={n/N:.4f} w_h={w:7.2f}')
        print(f'   TOTAL N={sum(merged.values())} n={sum(alloc.values())} sum_w={tw:.1f} (must equal N) | n_h>N_h: {over or "none"}')
        summary[proj] = dict(N=sum(merged.values()), frame=dict(merged), alloc=alloc, rare=rare_parts)
        for k, v in kept.items():
            h = 'rare' if cnt[v[1]] < MERGE_BELOW else v[1]
            frame_lines.append(f'{proj}|{k[0]}|{k[1]}|{v[0]}|{h}')

    Np, Nn = summary['podman']['N'], summary['nocodb']['N']
    share = Np / (Np + Nn)
    print(f'\nFeasibility: Podman share of combined frame {share:.3f} (target 0.625 +/- 0.05 -> {"OK" if abs(share-0.625) <= 0.05 else "OUTSIDE"});'
          f' 150/90 with n_h <= N_h: {"OK" if all(summary[p]["N"] >= N_SAMPLE[p] for p in summary) else "NO"}')
    frame_lines.sort(); excl_lines = sorted(excl)
    src_lines = sorted(f'{k}|{";".join(sorted(v))}' for k, v in excl.items())
    open(os.path.join(args.out, 'frame_units.txt'), 'w').write('\n'.join(frame_lines) + '\n')
    open(os.path.join(args.out, 'exclusions.txt'), 'w').write('\n'.join(excl_lines) + '\n')          # keys only (fingerprinted)
    open(os.path.join(args.out, 'exclusion_sources.txt'), 'w').write('\n'.join(src_lines) + '\n')   # key|sources (informational)
    json.dump(summary, open(os.path.join(args.out, 'frame_summary.json'), 'w'), indent=1, sort_keys=True)
    print('fingerprints: frame_units', sha(frame_lines), '| exclusions', sha(excl_lines), '| archive input members read: run records, calls, candidates/mapping/review, A4 keys, defects-main')

main()
