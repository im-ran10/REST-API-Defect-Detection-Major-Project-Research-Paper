"""Day 4 (D79, D80 (1)): build the diagnosis-method input file for the development run.

Every line is {"id": <opaque id>, "input": diagnosis_input(ctx, test)} - the input is built ONLY by
authored_assertions.diagnosis_input, identical for all seven methods. Ids: the sheet ID for the development items
(from the private id_key.csv files written by build_sheets.py); every other first episode of the development run gets
F0001, F0002, ... in the order of SHA-256(unit key), so neither the id nor the line order follows the unit key (which
starts with the arm). No unit key or call ID is written. Development (Dolibarr) data only.

Usage (from followup/analysis):
  python3 build_diag_inputs.py <exec-day5.jsonl> <calls.jsonl> --catalogues <dir> --id-key k1.csv k2.csv --out <dir>
Writes <out>/diag_inputs.jsonl (development items first, in sheet-ID order, then the F ids) and <out>/dev_ids.txt
(the sheet IDs). Prints counts and hashes only; the development input-set hash must equal E129.
"""
import argparse, csv, hashlib, json, os, sys

import authored_assertions as aa
import evidence as ev


def _sha_file(path):
    with open(path, 'rb') as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def read_id_keys(paths):
    """{unit_key: sheet_id} from build_sheets' private id_key.csv files; ids and keys must be unique."""
    idmap = {}
    for p in paths:
        with open(p, encoding='utf-8', newline='') as fh:
            for row in csv.DictReader(fh):
                k, sid = row['unit_key'], row['sheet_id']
                if k in idmap or sid in idmap.values():
                    raise ValueError('duplicate unit key or sheet ID across id_key files')
                idmap[k] = sid
    return idmap


def frame_ids(keys, idmap):
    """[(id, key)]: development items in sheet-ID order, then the rest as F#### in SHA-256(key) order."""
    dev = sorted(((idmap[k], k) for k in keys if k in idmap))
    rest = sorted((k for k in keys if k not in idmap), key=lambda k: hashlib.sha256(k.encode()).hexdigest())
    width = max(4, len(str(len(rest))))
    return dev + [(f'F{i:0{width}d}', k) for i, k in enumerate(rest, 1)]


def input_set_sha256(inputs):
    """Same definition as check_authored_dev.py (E129): hash of the sorted per-input content hashes."""
    hs = sorted(hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest() for d in inputs)
    return hashlib.sha256('\n'.join(hs).encode()).hexdigest()


def build(first, idmap, index, catalogue_dir):
    """[(id, input)] for every unit; raises on any join failure or leak stop (no partial file)."""
    if any(not k.startswith('dolibarr|') for k in first) or any(not k.startswith('dolibarr|') for k in idmap):
        sys.exit('refused: development data only')
    missing = [k for k in idmap if k not in first]
    if missing:
        raise ValueError(f'{len(missing)} development keys are not in the run')
    return [(i, aa.diagnosis_input(*first[k], catalogue_dir, index)) for i, k in frame_ids(first, idmap)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('exec_jsonl'); ap.add_argument('calls_jsonl'); ap.add_argument('--catalogues', required=True)
    ap.add_argument('--id-key', nargs='+', required=True); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    idmap = read_id_keys(a.id_key)
    rows = build(ev.load_first_episodes(a.exec_jsonl), idmap, aa.load_calls(a.calls_jsonl), a.catalogues)
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, 'diag_inputs.jsonl')
    with open(path, 'w', encoding='utf-8', newline='\n') as fh:
        for i, d in rows:
            fh.write(json.dumps({'id': i, 'input': d}, sort_keys=True, ensure_ascii=False) + '\n')
    dev = [i for i, _ in rows if not i.startswith('F')]
    with open(os.path.join(a.out, 'dev_ids.txt'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(dev) + '\n')
    out = {'units': len(rows), 'dev_items': len(dev), 'other_units': len(rows) - len(dev),
           'dev_input_set_sha256': input_set_sha256([d for i, d in rows if not i.startswith('F')]),
           'frame_input_set_sha256': input_set_sha256([d for _, d in rows]),
           'diag_inputs_sha256': _sha_file(path),
           'authored_fingerprint': aa.authored_fingerprint()}
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == '__main__':
    main()
