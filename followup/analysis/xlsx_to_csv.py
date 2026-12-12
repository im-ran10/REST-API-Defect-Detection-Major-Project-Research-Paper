"""Follow-up study: convert an annotator's label workbook (.xlsx) to CSV, deterministically.

Rules: first worksheet only; cell values as stored (data_only, no formula evaluation is needed: the script refuses
any formula cell); None -> ''; int -> decimal string; float -> repr (an integral float is NOT rewritten); str kept
as is (no strip). Trailing all-empty rows dropped. UTF-8 without BOM, '\n' line ends, csv.QUOTE_MINIMAL.
Refuses a workbook with more than one worksheet or a header that is not the guide 7 columns.

Usage: python3 xlsx_to_csv.py <in.xlsx> <out.csv>
"""
import csv, sys
import openpyxl

COLS = ['sheet_id', 'primary_label', 'confidence_1to3', 'ambiguous_with', 'u_reason', 'secondary_causes', 'flags',
        'rationale', 'minutes']


def cell(v):
    if v is None:
        return ''
    if isinstance(v, bool):
        raise ValueError(f'boolean cell {v!r}')
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return repr(v)
    if isinstance(v, str):
        return v
    raise ValueError(f'unsupported cell type {type(v).__name__}: {v!r}')


def convert(src, dst):
    wb = openpyxl.load_workbook(src, data_only=False)
    if len(wb.worksheets) != 1:
        raise ValueError(f'{src}: {len(wb.worksheets)} worksheets, expected 1')
    ws = wb.worksheets[0]
    for row in ws.iter_rows():
        for c in row:
            if c.data_type == 'f':
                raise ValueError(f'{src}: formula in {c.coordinate}')
    rows = [[cell(v) for v in r] for r in ws.iter_rows(values_only=True)]
    while rows and not any(rows[-1]):
        rows.pop()
    if rows[0][:len(COLS)] != COLS or any(rows[0][len(COLS):]):
        raise ValueError(f'{src}: header {rows[0]}')
    rows = [r[:len(COLS)] if not any(r[len(COLS):]) else None for r in rows]
    if None in rows:
        raise ValueError(f'{src}: data outside the guide columns')
    with open(dst, 'w', encoding='utf-8', newline='') as f:
        csv.writer(f, lineterminator='\n').writerows(rows)
    return len(rows) - 1


if __name__ == '__main__':
    print(convert(sys.argv[1], sys.argv[2]), 'data rows written')
