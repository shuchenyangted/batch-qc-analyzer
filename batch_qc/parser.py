"""
CSV parser for Agilent ChemStation / generic HPLC batch data.

Expected CSV columns (case-insensitive, whitespace-tolerant):
  - name / sample / compound  →  analyte name
  - rettime / rt / retention  →  retention time (min)
  - area                      →  peak area
  - height                    →  peak height (optional)
  - amount / conc / concentration →  calculated concentration
  - type / level              →  standard/sample/QC marker (optional)

If the CSV has a ChemStation-style header block before the data table,
the parser skips leading lines until it finds the column headers.
"""

import csv
import os
import re
from pathlib import Path
from datetime import datetime


# Canonical column mapping (lowercased input → standard key)
COLUMN_ALIASES = {
    'name': 'name', 'sample': 'name', 'compound': 'name', 'peak': 'name',
    'rettime': 'rt', 'rt': 'rt', 'retention': 'rt', 'retention time': 'rt',
    'area': 'area',
    'height': 'height',
    'amount': 'amount', 'conc': 'amount', 'concentration': 'amount', 'calculated amount': 'amount',
    'type': 'type', 'level': 'type', 'peak type': 'type',
}

REQUIRED_COLS = {'name', 'area', 'rt'}
VALUE_COLS = {'name', 'rt', 'area', 'height', 'amount', 'type'}


def _normalize_cols(headers):
    """Return a list of (index, canonical_key) for recognized columns."""
    mapping = []
    for i, raw in enumerate(headers):
        clean = raw.strip().lower()
        canonical = COLUMN_ALIASES.get(clean, None)
        if canonical:
            mapping.append((i, canonical))
    return mapping


def _pick_header_line(lines):
    """
    Scan lines for a header row that contains known HPLC column names.
    Returns (header_line_idx, header_words) or raises ValueError.
    """
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        words = [w.strip().strip('"').strip("'") for w in csv.reader([line]).__next__()]
        cleaned = [re.sub(r'[^a-zA-Z\s]', '', w).strip().lower() for w in words]
        score = sum(1 for c in cleaned if c in COLUMN_ALIASES or any(c.startswith(a) for a in COLUMN_ALIASES))
        if score >= 2:
            return i, words
    raise ValueError("Could not locate a header row with known HPLC columns.")


def parse_csv(path, batch_label=None):
    """
    Parse a single ChemStation CSV file.

    Parameters
    ----------
    path : str or Path
        Path to the CSV file.
    batch_label : str, optional
        Label for this batch (default: filename stem).

    Returns
    -------
    dict with keys:
        - batch     : str (batch label)
        - source    : str (filename)
        - records   : list of dict, each containing parsed columns
        - raw_count : int (number of data rows)
    """
    path = Path(path)
    batch = batch_label or path.stem

    with open(path, 'r', encoding='utf-8-sig') as f:
        raw_lines = f.readlines()

    # Locate header row
    hdr_idx, hdr_words = _pick_header_line(raw_lines)
    col_map = _normalize_cols(hdr_words)

    # Verify required columns
    found_keys = {k for _, k in col_map}
    missing = REQUIRED_COLS - found_keys
    if missing:
        raise ValueError(f"File {path.name}: missing required columns {missing}. "
                         f"Found: {found_keys}")

    # Parse data rows
    records = []
    for line in raw_lines[hdr_idx + 1:]:
        stripped = line.strip()
        if not stripped:
            continue
        # Skip separator lines (e.g., "---" or "======")
        if re.match(r'^[\s\-=_*]+$', stripped):
            continue
        # Skip summary/total rows
        if stripped.lower().startswith(('total', 'sum', 'average', 'mean', '***')):
            continue

        try:
            values = next(csv.reader([stripped]))
        except StopIteration:
            continue

        rec = {'_batch': batch, '_source': path.name}
        for idx, key in col_map:
            raw_val = values[idx].strip().strip('"').strip("'")
            if key == 'name':
                rec['name'] = raw_val
            elif key == 'type':
                rec['type'] = raw_val
            else:
                try:
                    rec[key] = float(raw_val)
                except (ValueError, IndexError):
                    rec[key] = None

        # Only keep rows with a valid name and at least one numeric value
        if 'name' in rec and rec['name'] and (rec.get('area') is not None or rec.get('amount') is not None):
            records.append(rec)

    return {
        'batch': batch,
        'source': path.name,
        'records': records,
        'raw_count': len(records),
    }


def parse_all(csv_dir, pattern='*.csv', batch_labels=None):
    """
    Parse all CSV files in a directory matching a glob pattern.

    Parameters
    ----------
    csv_dir : str or Path
        Directory containing CSV files.
    pattern : str
        Glob pattern (default: *.csv).
    batch_labels : dict of filename -> str, optional
        Override batch labels for specific filenames.

    Returns
    -------
    list of dict results from parse_csv()
    """
    csv_dir = Path(csv_dir)
    files = sorted(csv_dir.glob(pattern))
    if not files:
        raise FileNotFoundError(f"No CSV files matching '{pattern}' found in {csv_dir}")

    batches = []
    for f in files:
        label = batch_labels.get(f.name, None) if batch_labels else None
        result = parse_csv(f, batch_label=label)
        batches.append(result)
        print(f"  ✓ {f.name} → {len(result['records'])} records")

    return batches


if __name__ == '__main__':
    import sys
    import json
    if len(sys.argv) < 2:
        print("Usage: python -m batch_qc.parser <csv_file_or_dir>")
        sys.exit(1)

    path = Path(sys.argv[1])
    if path.is_dir():
        batches = parse_all(path)
        all_records = [r for b in batches for r in b['records']]
        print(f"\nTotal: {len(all_records)} records across {len(batches)} batches")
    else:
        result = parse_csv(path)
        print(json.dumps(result, indent=2, default=str))
