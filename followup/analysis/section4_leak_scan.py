"""Leak scan of an annotation guide against the deterministic rules ONLY (protocol section 4, extracted to a file).

Every term comes from the reference file itself, so every hit can be cited to a rule ID or a 4.2/4.3 list:
  (A) rule identifiers and verdict words that occur in the reference: SC-S*/SC-B*, PV, P1-P4, CONTRA, DEVIATES,
      UNSUPPORTED, SILENT, UNGROUNDED, and the "evidence only" marker;
  (B) list items of 4.2 ("Implemented") and 4.3 ("Not implemented / unreliable"), split on ';', ',' and sentence
      ends (bracketed notes and [V: ...] tags removed), plus the schema keywords of those sections (backticked in the
      reference, or camelCase), matched case-insensitively as whole phrases.
A hit is a candidate, not a verdict: list items include ordinary specification words (e.g. "required"), so each hit
is judged by hand. Lines changed from a base guide (--base) are marked '*'.

Usage: python3 section4_leak_scan.py <system_rules_section4.md> <guide.md> [--base <older_guide.md>]
"""
import argparse, re, sys

ID_RE = r'SC-[SB]\d|\bPV\b|\bP[1-4]\b|\bCONTRA\b|\bDEVIATES\b|\bUNSUPPORTED\b|\bSILENT\b|\bUNGROUNDED\b'


def reference_terms(ref_text):
    ids = sorted(set(re.findall(ID_RE, ref_text)))
    if 'evidence only' in ref_text.lower():
        ids.append('evidence only')
    items = []
    for sec in ('4.2', '4.3'):
        m = re.search(r'### ' + re.escape(sec) + r'[^\n]*\n(.*?)(?=\n### |\Z)', ref_text, re.S)
        if not m:
            raise SystemExit(f'section {sec} not found in reference')
        body = re.sub(r'\[V:[^\]]*\]', ' ', m.group(1))
        body = re.sub(r'\*\*|`', '', body)
        body = re.sub(r'\([^)]*\)', ' ', body)
        body = re.sub(r'→\s*SILENT for map paths', ' ', body)
        for part in re.split(r'[;,\n]|:\s|\.\s', body):
            p = re.sub(r'\s+', ' ', part).strip(' .→')
            p = re.sub(r'^(SILENT|Evidence only|Swagger 2\.0 converted by swagger-parser)\s*', '', p, flags=re.I).strip()
            if len(p) >= 4 and p.lower() not in (x.lower() for _, x in items):
                items.append((sec, p))
        # schema keywords: backticked in the reference section, or camelCase inside an item, scanned on their own too
        kws = re.findall(r'`\$?([A-Za-z]\w*)`', m.group(1)) + re.findall(r'\b[a-z]+[A-Z]\w*\b', body)
        for w in kws:
            if len(w) >= 4 and w.lower() not in (x.lower() for _, x in items):
                items.append((sec + 'k', w))
    return ids, items


def scan(ref_text, guide_text, base_text=None):
    ids, items = reference_terms(ref_text)
    base = set(base_text.split('\n')) if base_text is not None else set()
    hits = []
    for n, line in enumerate(guide_text.split('\n'), 1):
        changed = base_text is not None and line not in base
        for t in ids:
            pat = re.escape(t) if t == 'evidence only' else r'(?<![\w-])' + re.escape(t) + r'(?![\w-])'
            if re.search(pat, line, re.I if t == 'evidence only' else 0):
                hits.append(('A', t, n, changed, line))
        for sec, t in items:
            if re.search(r'(?<!\w)' + re.escape(t) + r'(?!\w)', line, re.I):
                hits.append(('B ' + sec, t, n, changed, line))
    return ids, items, hits


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('reference'); ap.add_argument('guide'); ap.add_argument('--base')
    a = ap.parse_args(argv)
    ref = open(a.reference, encoding='utf-8').read()
    base = open(a.base, encoding='utf-8').read() if a.base else None
    ids, items, hits = scan(ref, open(a.guide, encoding='utf-8').read(), base)
    print(f'reference: {len(ref.splitlines())} lines; {len(ids)} identifiers/markers; {len(items)} list items (4.2/4.3)')
    for kind, t, n, ch, line in hits:
        print(f"{'*' if ch else ' '} {kind:5s} {t!r:40s} line {n}: {line.strip()[:110]}")
    print(f'TOTAL HITS {len(hits)} (in changed lines: {sum(1 for h in hits if h[3])})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
