"""
Statistics engine for batch QC: per-analyte stats, cross-batch consistency,
and pass/fail judgement against configurable acceptance criteria.
"""

import json
from pathlib import Path
from collections import defaultdict

import numpy as np


def _stats(values):
    """Compute mean, std, %RSD for a list of values."""
    vals = np.asarray(values, dtype=float)
    mean = float(np.mean(vals))
    std = float(np.std(vals, ddof=1))
    rsd = (std / mean * 100) if mean != 0 else 0.0
    return {'n': len(vals), 'mean': mean, 'std': std, 'rsd_pct': rsd,
            'min': float(np.min(vals)), 'max': float(np.max(vals))}


def load_criteria(path='config/criteria.json'):
    """Load acceptance criteria from a JSON file."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Criteria file not found: {p.absolute()}")
    with open(p) as f:
        return json.load(f)


def evaluate(value, spec):
    """
    Evaluate a value against a spec dict with optional 'min' and/or 'max'.

    Returns dict: {'value': ..., 'criteria': ..., 'pass': bool | None}
    """
    criteria_str = spec.get('label', str(spec))
    has_min = spec.get('min') is not None
    has_max = spec.get('max') is not None
    passed = True

    if has_min and value < spec['min']:
        passed = False
    if has_max and value > spec['max']:
        passed = False
    if not has_min and not has_max:
        passed = None  # informational

    return {'value': round(value, 4), 'criteria': criteria_str, 'pass': passed}


def analyze_batch(batch_results, criteria=None):
    """
    Given a list of parsed batch dicts (from parser.parse_all),
    compute within-batch and cross-batch statistics and evaluate pass/fail.

    Parameters
    ----------
    batch_results : list of dict
        Each from parser.parse_csv().
    criteria : dict or None
        Acceptance criteria dict. Loaded from config/criteria.json if None.

    Returns
    -------
    dict with keys:
        - batches          : list of per-batch summaries
        - summary          : cross-batch stats keyed by analyte name
        - qc_judgements    : list of judgement dicts (pass/fail)
        - overall_verdict  : 'PASS' if all pass, 'FAIL' if any fail, 'INFO' otherwise
        - instrument_info  : merged from first available batch metadata
        - criteria_used    : the criteria dict
    """
    if criteria is None:
        criteria = load_criteria()

    qc = criteria.get('qc', {})
    batch_cons = criteria.get('batch_consistency', {})

    # --- Flatten all records ---
    all_records = [r for b in batch_results for r in b['records']]

    # --- Per-batch stats (grouped by analyte name) ---
    per_batch_summary = []
    for br in batch_results:
        recs = br['records']
        if not recs:
            continue
        # Group within this batch by analyte name
        by_name = defaultdict(list)
        for r in recs:
            by_name[r.get('name', 'Unknown')].append(r)
        analyte_stats = {}
        for name, group in sorted(by_name.items()):
            areas = [g.get('area') for g in group if g.get('area') is not None]
            amounts = [g.get('amount') for g in group if g.get('amount') is not None]
            rts = [g.get('rt') for g in group if g.get('rt') is not None]
            analyte_stats[name] = {
                'n': len(group),
                'area_stats': _stats(areas) if len(areas) >= 2 else None,
                'amount_stats': _stats(amounts) if len(amounts) >= 2 else None,
                'rt_stats': _stats(rts) if len(rts) >= 2 else None,
            }
        per_batch_summary.append({
            'batch': br['batch'],
            'n_records': br['raw_count'],
            'analytes': analyte_stats,
            'rt_stats_raw': _stats([r.get('rt') for r in recs if r.get('rt') is not None]) if any(r.get('rt') is not None for r in recs) else None,
        })

    # --- Cross-batch stats per analyte ---
    analyte_groups = defaultdict(list)
    for rec in all_records:
        name = rec.get('name', 'Unknown')
        analyte_groups[name].append(rec)

    summary = {}
    for name, recs in sorted(analyte_groups.items()):
        areas = [r.get('area') for r in recs if r.get('area') is not None]
        amounts = [r.get('amount') for r in recs if r.get('amount') is not None]
        rts = [r.get('rt') for r in recs if r.get('rt') is not None]
        summary[name] = {
            'n_total': len(recs),
            'batches': sorted(set(r['_batch'] for r in recs)),
            'cross_batch_area': _stats(areas) if len(areas) >= 2 else None,
            'cross_batch_amount': _stats(amounts) if len(amounts) >= 2 else None,
            'cross_batch_rt': _stats(rts) if len(rts) >= 2 else None,
        }

    # --- Judgements ---
    judgements = []

    # Within-batch QC (per analyte, only for analytes with ≥2 replicates)
    for bs in per_batch_summary:
        for name, astats in bs.get('analytes', {}).items():
            if astats.get('area_stats'):
                j = evaluate(astats['area_stats']['rsd_pct'], qc.get('area_rsd_pct', {}))
                j['test'] = f"{bs['batch']} — Area %RSD ({name})"
                j['label'] = f"{j['value']:.2f}%"
                judgements.append(j)
            if astats.get('amount_stats'):
                j = evaluate(astats['amount_stats']['rsd_pct'], qc.get('amount_rsd_pct', {}))
                j['test'] = f"{bs['batch']} — Amount %RSD ({name})"
                j['label'] = f"{j['value']:.2f}%"
                judgements.append(j)
            if astats.get('rt_stats'):
                j = evaluate(astats['rt_stats']['rsd_pct'], qc.get('rt_rsd_pct', {}))
                j['test'] = f"{bs['batch']} — RT %RSD ({name})"
                j['label'] = f"{j['value']:.2f}%"
                judgements.append(j)
                rng = astats['rt_stats'].get('range')
                if rng is not None:
                    j2 = evaluate(rng, qc.get('rt_range_min', {}))
                    j2['test'] = f"{bs['batch']} — RT Shift range ({name})"
                    j2['label'] = f"{j2['value']:.4f} min"
                    judgements.append(j2)

    # Cross-batch consistency
    for name, s in summary.items():
        if s.get('cross_batch_amount'):
            j = evaluate(s['cross_batch_amount']['rsd_pct'],
                         batch_cons.get('cross_batch_amount_rsd_pct', {}))
            j['test'] = f"Cross-batch Amount %RSD — {name}"
            j['label'] = f"{j['value']:.2f}%   (n={s['cross_batch_amount']['n']})"
            judgements.append(j)
        if s.get('cross_batch_rt'):
            j = evaluate(s['cross_batch_rt']['rsd_pct'],
                         batch_cons.get('cross_batch_rt_rsd_pct', {}))
            j['test'] = f"Cross-batch RT %RSD — {name}"
            j['label'] = f"{j['value']:.2f}%   (n={s['cross_batch_rt']['n']})"
            judgements.append(j)

    # --- Overall verdict ---
    pass_count = sum(1 for j in judgements if j.get('pass') is True)
    fail_count = sum(1 for j in judgements if j.get('pass') is False)
    info_count = sum(1 for j in judgements if j.get('pass') is None)

    if fail_count > 0:
        overall = 'FAIL'
    elif pass_count > 0:
        overall = 'PASS'
    else:
        overall = 'INFO'

    return {
        'batches': per_batch_summary,
        'summary': summary,
        'qc_judgements': judgements,
        'overall_verdict': overall,
        'pass_count': pass_count,
        'fail_count': fail_count,
        'info_count': info_count,
        'total_checks': len(judgements),
        'instrument_info': {},  # populated by run.py
        'criteria_used': criteria,
    }


def print_judgements(analysis):
    """Pretty-print the judgement table to console."""
    print(f"\n{'─' * 70}")
    print(f"{'QC Check':<40} {'Result':<20} {'Criteria':<20} {'Status'}")
    print(f"{'─' * 70}")
    for j in analysis['qc_judgements']:
        status = '✅ PASS' if j.get('pass') is True else ('❌ FAIL' if j.get('pass') is False else 'ℹ️  INFO')
        criteria = j.get('criteria', '')
        result = j.get('label', str(j.get('value', '')))
        print(f"{j['test']:<40} {result:<20} {criteria:<20} {status}")
    print(f"{'─' * 70}")
    verdict = analysis['overall_verdict']
    if verdict == 'PASS':
        print(f"\n🔵 Overall Verdict: PASS  ({analysis['pass_count']}/{analysis['total_checks']} checks passed)")
    elif verdict == 'FAIL':
        print(f"\n🔴 Overall Verdict: FAIL  ({analysis['fail_count']} check(s) failed, "
              f"{analysis['pass_count']}/{analysis['total_checks']} passed)")
    else:
        print(f"\n⚪ Overall Verdict: INFO  ({analysis['total_checks']} informational checks)")
    print(f"{'─' * 70}\n")
