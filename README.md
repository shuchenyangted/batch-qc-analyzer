# Batch QC Analyzer

Multi-batch HPLC data aggregation and compliance reporting.  
Takes multiple ChemStation-exported CSV files, computes statistics across batches, and generates a PDF report with pass/fail verdict.

## Quick Start

```bash
# 1. Drop your CSV files into data/
# 2. Edit config/criteria.json for your method acceptance limits
# 3. Run
python3 run.py
```

## Usage

```bash
# Use default data/*.csv and config/criteria.json
python3 run.py

# Custom directories
python3 run.py --csv-dir ./my_batches --criteria ./my_rules.json

# Custom output path
python3 run.py --out ./reports/my_report.pdf

# Skip figures (text + tables only, faster)
python3 run.py --no-figures

# CSV pattern
python3 run.py --pattern "batch_*.csv"
```

## Project Structure

```
batch-qc-analyzer/
├── run.py                    # Entry point
├── config/
│   └── criteria.json         # Acceptance criteria (edit this!)
├── data/                     # Put your CSVs here
│   ├── batch_01_*.csv
│   ├── batch_02_*.csv
│   └── ...
├── batch_qc/
│   ├── __init__.py
│   ├── parser.py             # CSV parsing (ChemStation compatible)
│   ├── analyzer.py           # Statistics + pass/fail judgement
│   ├── visualization.py      # Matplotlib figures
│   └── report.py             # WeasyPrint PDF generation
├── output/                   # Generated reports
└── requirements.txt
```

## CSV Format

The parser is flexible — columns are matched by name, not position:

| Column | Aliases | Required |
|--------|---------|----------|
| Name | Sample, Compound, Peak | ✅ |
| Area | — | ✅ |
| RetTime | RT, Retention | ✅ |
| Amount | Conc, Concentration | ❌ (use for QC stats) |
| Height | — | ❌ |
| Type | Level, Peak Type | ❌ |

Each CSV should contain replicate injections of the same QC sample.  
Within-batch %RSD is computed per analyte name (only where ≥2 replicates).

## Acceptance Criteria

Edit `config/criteria.json`:

```json
{
  "qc": {
    "area_rsd_pct":     { "max": 2.0,  "label": "Area %RSD ≤ 2.0%" },
    "amount_rsd_pct":   { "max": 2.0,  "label": "Amount %RSD ≤ 2.0%" },
    "rt_rsd_pct":       { "max": 1.0,  "label": "RT %RSD ≤ 1.0%" },
    "rt_range_min":     { "max": 0.05, "label": "RT Shift ≤ 0.05 min" }
  },
  "batch_consistency": {
    "cross_batch_amount_rsd_pct": { "max": 5.0, "label": "Cross-batch Amount %RSD ≤ 5.0%" },
    "cross_batch_rt_rsd_pct":     { "max": 2.0, "label": "Cross-batch RT %RSD ≤ 2.0%" }
  }
}
```

Use `"min"` for lower limits (e.g. R² ≥ 0.995), `"max"` for upper limits.

## Dependencies

- Python 3.9+
- NumPy, SciPy, Matplotlib
- WeasyPrint

```bash
pip install -r requirements.txt
```

## Sample Data

Run to generate 3 test CSVs:

```bash
python3 data/generate_samples.py
python3 run.py
```

## Output

Produces a PDF report with:
- Source file listing
- Per-batch statistics (per analyte)
- Cross-batch consistency summary
- QC judgement table (✅/❌ per check)
- Overall verdict: PASS / FAIL
- Cross-batch comparison figures

## Author

x1aoyang / 3H Pharmaceuticals R&D
