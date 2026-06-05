#!/usr/bin/env python3
"""Generate sample batch CSV files for testing."""
import csv, os
from pathlib import Path

from sample_batches import batch_01, batch_02, batch_03

data_dir = Path(__file__).parent
header = ['Name', 'RetTime', 'Area', 'Height', 'Amount', 'Type']

for i, rows in enumerate([batch_01, batch_02, batch_03], 1):
    path = data_dir / f'batch_{i:02d}_caffeine_assay.csv'
    with open(path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in rows:
            w.writerow([r['name'], r['rt'], r['area'], r['height'], r['amount'], r['type']])
    print(f"  ✓ {path.name} ({len(rows)} rows)")

print("\nDone. 3 sample CSV files created in data/")
