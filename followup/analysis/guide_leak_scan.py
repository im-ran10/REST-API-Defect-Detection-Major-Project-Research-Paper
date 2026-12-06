"""Separation-audit item (1): scan the annotation guide for the hybrid's mechanical vocabulary (protocol 2.3).
Case-sensitive for rule/verdict tokens, case-insensitive for words. Prints term -> hit count. Exit 1 on any hit.
Usage: python3 guide_leak_scan.py <guide.md>"""
import re, sys
CS = [r'SC-[SB]\d', r'\bP[1-4]\b', r'\bL[0-4]\b', r'\bCONTRA\b', r'\bDEVIATES\b', r'\bUNSUPPORTED\b', r'\bSILENT\b', r'\bUNGROUNDED\b', r'\bPV\b', r'\bMUE\b']
CI = [r'level[- ]1', r'decisive', r'entail', r'evidence only', r'isType only', r'provenance', r'hybrid', r'\bFDR', r'stratum|strata', r'\barm\b',
      r'\bseed\b', r'contract level', r'self-consistency', r'abstain|abstention', r'Qwen|Gemma|\bLLM\b', r'catalogue', r'strateg', r'podman|nocodb',
      r'#\d{3,}', r'composition|allOf|oneOf|anyOf', r'additionalProperties', r'x-nullable', r'depth 1[23]', r'deviat', r'precondition', r'gate']
txt = open(sys.argv[1], encoding='utf-8').read()
bad = 0
for t in CS + CI:
    n = len(re.findall(t, txt, 0 if t in CS else re.I))
    bad += n
    print(f'{t:34s} {n}')
print('TOTAL HITS', bad)
sys.exit(1 if bad else 0)
