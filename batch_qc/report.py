"""
PDF report generation for batch QC analysis.
Uses WeasyPrint with a clean, publication-ready HTML template.
"""

import os
from pathlib import Path
from datetime import datetime


def _verdict_badge(verdict):
    """HTML badge for PASS / FAIL / INFO."""
    colors = {
        'PASS': ('#1b7a3d', '#e6f4ea'),
        'FAIL': ('#b71c1c', '#fce8e8'),
        'INFO': ('#5f6368', '#f1f3f4'),
    }
    fg, bg = colors.get(verdict, ('#333', '#eee'))
    return f'<span style="background:{bg};color:{fg};font-weight:bold;padding:3px 12px;border-radius:4px;font-size:11pt;">{verdict}</span>'


def generate_html(analysis, batch_results, sample_csvs=None, fig_paths=None):
    """
    Generate a complete HTML string for the batch QC report.

    Parameters
    ----------
    analysis : dict
        Result from analyzer.analyze_batch()
    batch_results : list of dict
        Raw batch results from parser.
    sample_csvs : list of str, optional
        CSV filenames processed.
    fig_paths : dict, optional
        {'calibration': ..., 'qc_bars': ...} image paths.

    Returns
    -------
    str : Full HTML document.
    """
    now = datetime.now().strftime('%Y-%m-%d %H:%M')
    sample_csvs = sample_csvs or [br['source'] for br in batch_results]

    # ── Source files table ──
    src_rows = ''
    for b in batch_results:
        src_rows += f'<tr><td>{b["source"]}</td><td>{b["batch"]}</td><td>{b["raw_count"]}</td></tr>\n'

    # ── Per-batch stats (per analyte) ──
    batch_rows = ''
    for bs in analysis['batches']:
        batch = bs['batch']
        n = bs.get('n_records', 0)
        for name, astats in bs.get('analytes', {}).items():
            area_str = f'{astats["area_stats"]["rsd_pct"]:.2f}%' if astats.get('area_stats') else '—'
            amt_str = f'{astats["amount_stats"]["rsd_pct"]:.2f}%' if astats.get('amount_stats') else '—'
            rt_str = f'{astats["rt_stats"]["rsd_pct"]:.2f}%' if astats.get('rt_stats') else '—'
            n_rep = astats.get('n', 0)
            batch_rows += f'<tr><td>{batch}</td><td>{name}</td><td>{n_rep}</td><td>{area_str}</td><td>{amt_str}</td><td>{rt_str}</td></tr>\n'

    # ── Cross-batch summary ──
    cross_rows = ''
    for name, s in analysis['summary'].items():
        n = s['n_total']
        batches = ', '.join(s['batches'])
        amt_mean = f'{s["cross_batch_amount"]["mean"]:.2f}' if s.get('cross_batch_amount') else '—'
        amt_rsd = f'{s["cross_batch_amount"]["rsd_pct"]:.2f}%' if s.get('cross_batch_amount') else '—'
        rt_mean = f'{s["cross_batch_rt"]["mean"]:.4f}' if s.get('cross_batch_rt') else '—'
        rt_rsd = f'{s["cross_batch_rt"]["rsd_pct"]:.2f}%' if s.get('cross_batch_rt') else '—'
        cross_rows += f'<tr><td>{name}</td><td>{n}</td><td>{batches}</td><td>{amt_mean}</td><td>{amt_rsd}</td><td>{rt_mean}</td><td>{rt_rsd}</td></tr>\n'

    # ── Judgement table ──
    judge_rows = ''
    for j in analysis['qc_judgements']:
        status = '✅ PASS' if j.get('pass') is True else ('❌ FAIL' if j.get('pass') is False else 'ℹ️ INFO')
        color = '#1b7a3d' if j.get('pass') is True else ('#b71c1c' if j.get('pass') is False else '#5f6368')
        judge_rows += f'<tr><td>{j["test"]}</td><td>{j.get("label", str(j.get("value", "")))}</td>'
        judge_rows += f'<td>{j.get("criteria", "")}</td>'
        judge_rows += f'<td style="color:{color};font-weight:bold;">{status}</td></tr>\n'

    # ── Figures ──
    cal_fig_html = ''
    qc_fig_html = ''
    if fig_paths:
        for kind, attr in [('calibration', 'cal_fig_html'), ('qc_bars', 'qc_fig_html')]:
            if kind in fig_paths and os.path.exists(fig_paths[kind]):
                locals()[attr] = f'<img src="file://{fig_paths[kind]}" alt="{kind}" style="width:100%;"/>'

    # ── Instrument info (placeholder) ──
    inst_rows = ''
    if analysis.get('instrument_info'):
        for k, v in analysis['instrument_info'].items():
            inst_rows += f'<tr><td>{k}</td><td>{str(v)}</td></tr>\n'
    else:
        inst_rows = '<tr><td colspan="2" style="color:#888;">(Instrument info not provided)</td></tr>'

    overall_badge = _verdict_badge(analysis['overall_verdict'])

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<style>
@page {{ size: letter; margin: 0.5in; }}
@page :first {{ margin-top: 0.4in; }}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{
    font-family: 'DejaVu Sans', 'Helvetica Neue', sans-serif;
    font-size: 9pt;
    color: #2d2d2d;
    line-height: 1.45;
}}
h1 {{ font-size: 17pt; font-weight: bold; color: #1a3a5c; margin-bottom: 2px; }}
h2 {{ font-size: 12pt; font-weight: bold; color: #1a3a5c; margin-top: 12px; margin-bottom: 4px;
      border-bottom: 1.5px solid #1a3a5c; padding-bottom: 2px; }}
h3 {{ font-size: 10pt; font-weight: bold; color: #1a3a5c; margin-top: 8px; margin-bottom: 3px; }}
p  {{ margin-bottom: 4px; }}
.meta {{ color: #888; font-size: 8pt; margin-bottom: 6px; }}
table {{ width: 100%; border-collapse: collapse; margin: 4px 0; font-size: 8pt; }}
th {{ background: #1a3a5c; color: #fff; padding: 4px 5px; text-align: left; font-weight: bold; font-size: 7.5pt; }}
td {{ padding: 3px 5px; border-bottom: 1px solid #ddd; }}
tr:nth-child(even) td {{ background: #f8f9fc; }}
img {{ width: 100%; margin: 5px 0; }}
.highlight {{ background: #eef3fa; padding: 6px 10px; border-left: 3px solid #1a3a5c; margin: 6px 0; font-size: 8.5pt; }}
.page-break {{ page-break-before: always; }}
.verdict-box {{ text-align: center; padding: 14px; margin: 10px 0; background: #f8f9fc; border: 1.5px solid #1a3a5c; border-radius: 6px; }}
.verdict-box p {{ margin: 0; }}
.footer {{ margin-top: 10px; color: #888; font-size: 7.5pt; text-align: center; }}
.pass {{ color: #1b7a3d; font-weight: bold; }}
.fail {{ color: #b71c1c; font-weight: bold; }}
.info {{ color: #5f6368; }}
ul {{ margin-left: 16px; font-size: 8.5pt; }}
li {{ margin-bottom: 2px; }}
</style>
</head>
<body>

<h1>HPLC Batch QC Analysis Report</h1>
<p class="meta">Generated: {now} &nbsp;|&nbsp; Batches: {len(batch_results)} &nbsp;|&nbsp; Total checks: {analysis['total_checks']}</p>

<!-- ===== 1. Source Files ===== -->
<h2>1. Source Files</h2>
<table>
<tr><th>Filename</th><th>Batch Label</th><th>Records</th></tr>
{src_rows}
</table>

<!-- ===== 2. Instrument Info ===== -->
<h2>2. Instrument & Method</h2>
<table>
<tr><th style="width:30%;">Parameter</th><th>Value</th></tr>
{inst_rows}
</table>

<!-- ===== 3. Per-Batch Summary ===== -->
<h2>3. Per-Batch Statistics (%RSD)</h2>
<table>
<tr><th>Batch</th><th>Analyte</th><th>Replicates</th><th>Area %RSD</th><th>Amount %RSD</th><th>RT %RSD</th></tr>
{batch_rows}
</table>

<!-- ===== 4. Cross-Batch Summary ===== -->
<h2>4. Cross-Batch Consistency (per Analyte)</h2>
<table>
<tr><th>Analyte</th><th>n</th><th>Batches</th><th>Amount Mean</th><th>Amount %RSD</th><th>RT Mean (min)</th><th>RT %RSD</th></tr>
{cross_rows}
</table>

<!-- ===== 5. Figures ===== -->
{cal_fig_html}
{qc_fig_html}

<!-- ===== 6. QC Judgements ===== -->
<div class="page-break"></div>
<h2>5. QC Judgement &mdash; Compliance Check</h2>
<table>
<tr><th style="width:38%;">Test</th><th style="width:20%;">Result</th><th style="width:20%;">Acceptance</th><th style="width:22%;">Status</th></tr>
{judge_rows}
</table>

<!-- ===== 7. Verdict ===== -->
<h2>6. Overall Verdict</h2>
<div class="verdict-box">
    <p style="font-size:14pt;margin-bottom:4px;">{overall_badge}</p>
    <p style="font-size:9pt;color:#555;">
        {analysis['pass_count']} passed &nbsp;|&nbsp; {analysis['fail_count']} failed &nbsp;|&nbsp; {analysis['info_count']} informational
        &nbsp;·&nbsp; {analysis['total_checks']} total checks
    </p>
</div>

<!-- ===== 8. Summary ===== -->
<div class="highlight">
<p><strong>Summary:</strong></p>
<ul>
    <li>Batches analyzed: {len(batch_results)} ({", ".join(bs["source"] for bs in batch_results)})</li>
    <li>Unique analytes detected: {len(analysis['summary'])}</li>
    <li>{analysis['pass_count']} of {analysis['total_checks']} QC checks passed</li>
    <li>Overall batch run: {"QUALIFIED — all criteria met" if analysis['overall_verdict'] == 'PASS' else
        "NOT QUALIFIED — see failed checks above" if analysis['overall_verdict'] == 'FAIL' else
        "INFORMATIONAL — no pass/fail criteria applied"}</li>
</ul>
</div>

<p class="footer">— Report generated by Batch QC Analyzer —</p>

</body></html>'''
    return html


def generate_pdf(analysis, batch_results, output_path, sample_csvs=None, fig_paths=None):
    """
    Generate a PDF report file.

    Returns the output Path.
    """
    html = generate_html(analysis, batch_results, sample_csvs=sample_csvs, fig_paths=fig_paths)

    html_path = Path(output_path).with_suffix('.html')
    pdf_path = Path(output_path).with_suffix('.pdf')

    with open(html_path, 'w') as f:
        f.write(html)

    from weasyprint import HTML
    HTML(str(html_path)).write_pdf(str(pdf_path))

    # Cleanup HTML temp file
    html_path.unlink(missing_ok=True)

    return pdf_path
