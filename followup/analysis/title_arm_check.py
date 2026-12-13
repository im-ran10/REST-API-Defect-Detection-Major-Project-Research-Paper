"""Follow-up study, D73 evidence (13 Dec 2026): how much do test titles reveal the arm, with and without masking?

DEVELOPMENT DATA ONLY. The script refuses any unit whose key is not a Dolibarr key, so it cannot be run on held-out
(Podman, nocodb) records by mistake. It prints aggregates only: no title, key or test content.

For every first episode of the run file (the development frame, protocol section 3) it applies evidence.mask_title with
the catalogue B and C entry names and counts, per arm:
  n           units in the frame
  named       titles that contain a catalogue entry name (these name the arm exactly: the B and C name sets are disjoint)
  bare        titles that are only a catalogue name, so the masked title is the placeholder alone
  cross       titles naming an entry of the OTHER catalogue (B name in an arm-C test or vice versa)
  base_after  masked titles that still hit a base leak pattern (identifier formats, #N, "arm", "seed", paths, ...)

Usage: python3 title_arm_check.py <exec-day5.jsonl> <catalogue dir> [--json out.json]
"""
import argparse, json, re, sys
from evidence import load_first_episodes, catalogue_terms, mask_title, leak_scan, MASK_PLACEHOLDER


def count(first, terms, b_names):
    out = {}
    for key, (_ctx, test) in first.items():
        parts = key.split('|')
        if parts[0] != 'dolibarr':
            sys.exit('refused: non-development unit in the input (D73 evidence uses Dolibarr development data only)')
        arm = parts[1]
        title = test.get('title') or ''
        masked, hit = mask_title(title, terms)
        c = out.setdefault(arm, {'n': 0, 'named': 0, 'bare': 0, 'cross': 0, 'base_after': 0})
        c['n'] += 1
        c['named'] += bool(hit)
        c['bare'] += bool(hit) and masked.replace(MASK_PLACEHOLDER, '').strip(' :-—–,.;()/|') == ''
        c['cross'] += any((h in b_names) != (arm == 'B') for h in hit)
        c['base_after'] += bool(leak_scan(masked))
    return dict(sorted(out.items()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('exec_jsonl'); ap.add_argument('catalogues'); ap.add_argument('--json')
    a = ap.parse_args()
    terms = catalogue_terms(a.catalogues)
    with open(f'{a.catalogues}/B.json', encoding='utf-8') as fh:
        b_names = {e['name'] for e in json.load(fh)['entries']}
    res = count(load_first_episodes(a.exec_jsonl), terms, b_names)
    for arm, c in res.items():
        print(arm, ' '.join(f'{k}={v}' for k, v in c.items()))
    if a.json:
        with open(a.json, 'w', encoding='utf-8') as fh:
            json.dump({'catalogue_terms': len(terms), 'per_arm': res}, fh, indent=1, sort_keys=True)
            fh.write('\n')


if __name__ == '__main__':
    main()
