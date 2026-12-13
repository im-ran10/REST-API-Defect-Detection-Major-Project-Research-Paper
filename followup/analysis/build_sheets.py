"""Follow-up study, Day 2 step 2: build anonymised annotation sheets from a frozen sample (protocol 6.4).

Opaque 4-digit IDs and the item order come from numpy default_rng([seed, 4]) (IDs first, then one order permutation
per project). The private key file (ID -> unit key, stratum) is written to <out>/private/ and is for the data
controller only. Sheets contain only whitelisted fields (evidence.py). A leak scan runs over every sheet; hits are
reported and the script exits 1 so they are resolved before issue.

Usage: python3 build_sheets.py <exec-day5.jsonl> <sample_keys.txt> --out <dir> [--project Dolibarr] [--seed 20261207]
                               [--catalogues <system/src/main/resources/catalogues>] [--mask-titles] [--exclude-ids ids.txt]

--exclude-ids: file with sheet IDs already issued (one per line, e.g. S6690); they are never reused (added 9 Dec 2026, D76:
without it a second batch would get the same first IDs as the first batch).

--mask-titles (default OFF; requires --catalogues) replaces catalogue entry names in titles by a placeholder and writes every
change to <out>/private/title_mask_log.tsv. Development sheets use the original titles (owner decision, 7 Dec 2026).

--heldout (D73 option B+; requires --catalogues): titles via evidence.mask_title_heldout (catalogue names and every other
leak-pattern match -> placeholder; every change logged privately, only the count printed). The leak report is aggregate
counts per pattern and place (title / exchange), with no matched text; the build exits 1 only on a title hit or a
stop-pattern hit (evidence.STOP_PATTERNS); other exchange hits are server data, kept verbatim and counted. Writes
README_TITLE_NOTE.md (the one sentence for all annotators). Without --heldout, a sample containing any non-Dolibarr unit is
refused, so held-out sheets can never be built in development mode.
"""
import argparse, os, sys
import numpy as np
from evidence import (load_first_episodes, frame_strata, build_item, render_sheet, leak_scan, whitelist_fingerprint, sha_lines,
                      catalogue_terms, mask_title, mask_title_heldout, leak_counts, heldout_stop, HELDOUT_TITLE_NOTE)


def heldout_report_lines(counts):
    """Aggregate report (pattern, place, count), sorted; the only leak output of a held-out build."""
    return [f'{n}\t{loc}\t{c}' for (n, loc), c in sorted(counts.items())]


def assign_ids(keys, seed, exclude_ids=()):
    """Deterministic opaque IDs and order (stream 4). keys: sorted list of unit keys of ONE project.
    exclude_ids: sheet IDs already issued (e.g. 'S6690'); they are skipped in the same ID permutation, so a later
    batch (the stream-3 fresh items) never reuses an earlier ID. Empty (default) = the original behaviour."""
    rng = np.random.default_rng([seed, 4])
    used = set(exclude_ids)
    ids = [int(x) for x in rng.permutation(np.arange(1000, 10000)) if f'S{int(x)}' not in used][:len(keys)]
    order = [int(x) for x in rng.permutation(len(keys))]
    return {k: f'S{i}' for k, i in zip(keys, ids)}, [keys[i] for i in order]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('exec_jsonl'); ap.add_argument('sample_keys'); ap.add_argument('--out', required=True)
    ap.add_argument('--project', default='Dolibarr'); ap.add_argument('--seed', type=int, default=20261207)
    ap.add_argument('--catalogues'); ap.add_argument('--mask-titles', action='store_true'); ap.add_argument('--exclude-ids')
    ap.add_argument('--heldout', action='store_true')
    a = ap.parse_args()
    excl = [l.strip() for l in open(a.exclude_ids, encoding='utf-8') if l.strip()] if a.exclude_ids else []
    if excl: print('sheet IDs excluded (already issued):', len(excl))
    keys = sorted((l.rstrip('\n') for l in open(a.sample_keys, encoding='utf-8') if l.strip()), key=lambda k: k.encode('utf-8'))
    first = load_first_episodes(a.exec_jsonl)
    missing = [k for k in keys if k not in first]
    if missing: sys.exit(f'{len(missing)} sample keys not in the run file')
    if not a.heldout and any(not k.startswith('dolibarr|') for k in keys):
        sys.exit('refused: non-development units need --heldout (D73)')
    if a.heldout and not a.catalogues: sys.exit('--heldout needs --catalogues')
    strata_of = frame_strata(first)
    if a.mask_titles and not a.catalogues: sys.exit('--mask-titles needs --catalogues')
    terms = catalogue_terms(a.catalogues) if (a.mask_titles or a.heldout) else None
    total_counts = {}
    mask_log = []
    idmap, order = assign_ids(keys, a.seed, excl)
    os.makedirs(os.path.join(a.out, 'sheets'), exist_ok=True); os.makedirs(os.path.join(a.out, 'private'), exist_ok=True)
    report, total = [], 0
    for pos, k in enumerate(order, 1):
        ctx, t = first[k]
        if terms:
            m, hit = (mask_title_heldout if a.heldout else mask_title)(t.get('title', ''), terms)
            if hit: mask_log.append(f'{idmap[k]}\t{t.get("title")}\t{m}\t{";".join(hit)}')
        sheet = render_sheet(idmap[k], build_item(ctx, t, mask_terms=terms, heldout=a.heldout), project_label=a.project)
        open(os.path.join(a.out, 'sheets', f'{idmap[k]}.md'), 'w', encoding='utf-8').write(sheet)
        if a.heldout:
            for key, c in leak_counts(sheet, a.catalogues).items():
                total_counts[key] = total_counts.get(key, 0) + c
            continue
        for name, m, c in leak_scan(sheet, a.catalogues):
            report.append(f'{idmap[k]}\t{name}\t{m!r}\t...{c}...'); total += 1
    open(os.path.join(a.out, 'index.md'), 'w', encoding='utf-8').write('# Sheet order\n\n' + '\n'.join(f'{i}. {idmap[k]}' for i, k in enumerate(order, 1)) + '\n')
    open(os.path.join(a.out, 'private', 'id_key.csv'), 'w', encoding='utf-8').write(
        'position,sheet_id,unit_key,stratum\n' + '\n'.join(f'{i},{idmap[k]},"{k}",{strata_of[k]}' for i, k in enumerate(order, 1)) + '\n')
    if a.heldout:
        report = heldout_report_lines(total_counts)
        open(os.path.join(a.out, 'README_TITLE_NOTE.md'), 'w', encoding='utf-8').write(HELDOUT_TITLE_NOTE + '\n')
    open(os.path.join(a.out, 'leak_scan_report.tsv'), 'w', encoding='utf-8').write('\n'.join(report) + ('\n' if report else ''))
    if terms:
        open(os.path.join(a.out, 'private', 'title_mask_log.tsv'), 'w', encoding='utf-8').write('sheet_id\toriginal\tmasked\tterms\n' + '\n'.join(mask_log) + '\n')
        print('titles masked:', len(mask_log), 'of', len(order), '(see private/title_mask_log.tsv)')
    if a.heldout:
        stop = heldout_stop(total_counts)
        print(f'sheets built: {len(order)} | leak report (pattern, place, count):')
        for line in report: print('  ' + line)
        print('STOP: title or harness-only pattern hit; report counts to the owner, do not open sheets' if stop else 'no stop-pattern hit')
        print('whitelist fingerprint:', whitelist_fingerprint())
        print('sheet-set fingerprint (sheet files, ID order):', sha_lines([open(os.path.join(a.out, "sheets", f"{idmap[k]}.md"), encoding="utf-8").read() for k in order]))
        sys.exit(1 if stop else 0)
    print(f'sheets built: {len(order)} | leak-scan hits: {total} (see leak_scan_report.tsv)')
    print('whitelist fingerprint:', whitelist_fingerprint())
    print('sheet-set fingerprint (sheet files, ID order):', sha_lines([open(os.path.join(a.out, "sheets", f"{idmap[k]}.md"), encoding="utf-8").read() for k in order]))
    sys.exit(1 if total else 0)

if __name__ == '__main__':
    main()
