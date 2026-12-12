"""Follow-up study: convert a consensus workbook (.xlsx) to CSV with the rules of xlsx_to_csv.py.

Same rules as xlsx_to_csv.py (first and only worksheet; formula cells refused; None -> ''; int -> decimal string;
float -> repr; str kept as is; trailing all-empty rows dropped; UTF-8 without BOM, '\n' line ends,
csv.QUOTE_MINIMAL), but the header must be the 12 consensus columns (as consensus_dev6.csv) instead of the
7 annotator columns. xlsx_to_csv.py itself is not changed.

Usage: python3 consensus_xlsx_to_csv.py <in.xlsx> <out.csv>
"""
import sys

import xlsx_to_csv

CONSENSUS_COLS = ['sheet_id', 'pre_label_annotator1', 'pre_label_annotator2', 'proposed_v2', 'agreed_primary',
                  'ambiguous_with', 'flags', 'secondary_causes', 'key_evidence_type', 'ct_json_pointers', 'rationale',
                  'u_disagree_reason']


def convert(src, dst):
    saved = xlsx_to_csv.COLS
    xlsx_to_csv.COLS = CONSENSUS_COLS
    try:
        return xlsx_to_csv.convert(src, dst)
    finally:
        xlsx_to_csv.COLS = saved


if __name__ == '__main__':
    print(convert(sys.argv[1], sys.argv[2]), 'data rows written')
