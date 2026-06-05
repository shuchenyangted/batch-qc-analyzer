#!/usr/bin/env python3
"""
Batch QC Analyzer — Entry Point

Usage:
    python run.py                          # Use data/*.csv + config/criteria.json
    python run.py --csv-dir ./my_data      # Custom CSV directory
    python run.py --criteria ./my_rules.json
    python run.py --out ./my_output/report.pdf
"""

import argparse
import json
import os
import sys
from pathlib import Path

# Ensure project root is on path
PROJECT_ROOT = Path(__file__).parent.absolute()
sys.path.insert(0, str(PROJECT_ROOT))

from batch_qc import parser, analyzer, report, visualization

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def main():
    parser_cli = argparse.ArgumentParser(
        description='Batch QC Analyzer — Aggregate multiple HPLC batch CSVs and generate a compliance report.')
    parser_cli.add_argument('--csv-dir', default=None,
                            help='Directory containing CSV files (default: ./data)')
    parser_cli.add_argument('--pattern', default='*.csv',
                            help='Glob pattern for CSV files (default: *.csv)')
    parser_cli.add_argument('--criteria', default=None,
                            help='Path to acceptance criteria JSON (default: ./config/criteria.json)')
    parser_cli.add_argument('--out', default=None,
                            help='Output PDF path (default: ./output/Batch_QC_Report_<date>.pdf)')
    parser_cli.add_argument('--no-figures', action='store_true',
                            help='Skip figure generation (faster, text-only report)')
    args = parser_cli.parse_args()

    # Resolve paths
    csv_dir = Path(args.csv_dir) if args.csv_dir else PROJECT_ROOT / 'data'
    criteria_path = Path(args.criteria) if args.criteria else PROJECT_ROOT / 'config' / 'criteria.json'
    output_dir = PROJECT_ROOT / 'output'
    output_dir.mkdir(exist_ok=True)

    if args.out:
        out_path = Path(args.out)
    else:
        from datetime import datetime
        ts = datetime.now().strftime('%Y%m%d_%H%M')
        out_path = output_dir / f'Batch_QC_Report_{ts}.pdf'

    print(f"{'=' * 60}")
    print(f"  Batch QC Analyzer")
    print(f"  CSVs     : {csv_dir / args.pattern}")
    print(f"  Criteria : {criteria_path}")
    print(f"  Output   : {out_path}")
    print(f"{'=' * 60}")

    # 1. Parse CSVs
    print("\n[1/4] Parsing CSV files...")
    try:
        batch_results = parser.parse_all(csv_dir, pattern=args.pattern)
    except FileNotFoundError as e:
        print(f"\n❌ {e}")
        print(f"\nPlace CSV files in {csv_dir} or specify --csv-dir.")
        sys.exit(1)

    all_records = [r for b in batch_results for r in b['records']]
    print(f"  Total records: {len(all_records)}")

    # 2. Analyze
    print("\n[2/4] Running statistics & compliance check...")
    crit = analyzer.load_criteria(criteria_path)
    analysis = analyzer.analyze_batch(batch_results, criteria=crit)
    analyzer.print_judgements(analysis)

    # 3. Generate figures
    fig_paths = {}
    if not args.no_figures:
        print("[3/4] Generating figures...")

        # Cross-batch analyte figures
        for name, s in analysis['summary'].items():
            if not s.get('cross_batch_amount') or s['cross_batch_amount']['n'] < 2:
                continue
            # Group amounts by batch
            batch_amounts = {br['batch']: [] for br in batch_results}
            for rec in all_records:
                if rec.get('name') == name and rec.get('amount') is not None:
                    batch_amounts[rec['_batch']].append(rec['amount'])
            batch_labels = sorted(batch_amounts.keys())
            amounts_by_batch = [batch_amounts[bl] for bl in batch_labels]
            fig = visualization.plot_cross_batch_amounts(
                name, batch_labels, amounts_by_batch,
                y_label='Amount', title=f'{name} — Cross-Batch Comparison')
            fp = output_dir / f'_fig_{name.replace(" ", "_")}.png'
            fig.savefig(fp, dpi=180, bbox_inches='tight')
            fig_paths[f'cross_batch_{name}'] = str(fp)

        # QC bars for all records
        if len(all_records) >= 2:
            sample_names = [r.get('name', 'Unknown') for r in all_records]
            areas = [r.get('area', 0) or 0 for r in all_records]
            amounts = [r.get('amount', 0) or 0 for r in all_records]
            fig = visualization.plot_qc_bars(sample_names, areas, amounts)
            fp = output_dir / '_fig_qc_bars.png'
            fig.savefig(fp, dpi=180, bbox_inches='tight')
            fig_paths['qc_bars'] = str(fp)

        plt.close('all')

    # 4. Generate PDF report
    print("[4/4] Generating PDF report...")
    pdf = report.generate_pdf(
        analysis, batch_results,
        output_path=out_path,
        sample_csvs=[br['source'] for br in batch_results],
        fig_paths=fig_paths if fig_paths else None,
    )

    print(f"\n{'=' * 60}")
    print(f" ✅ Report generated: {pdf}")
    print(f"    Size: {pdf.stat().st_size:,} bytes")
    print(f"    File: {pdf.absolute()}")
    print(f"{'=' * 60}")

    # Cleanup temp figure files
    if fig_paths:
        for fp in fig_paths.values():
            p = Path(fp)
            if p.exists():
                p.unlink()

    return analysis


if __name__ == '__main__':
    main()
