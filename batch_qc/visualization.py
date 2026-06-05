"""
Matplotlib figures for batch QC: cross-batch bar charts, control charts.
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 9,
    'axes.titlesize': 11,
    'axes.labelsize': 9,
    'figure.dpi': 150,
})


def plot_cross_batch_amounts(analyte_name, batch_labels, amounts_by_batch, y_label='Amount', title=None):
    """
    Bar chart of amounts per batch for one analyte.

    Parameters
    ----------
    analyte_name : str
    batch_labels : list of str
    amounts_by_batch : list of lists (one per batch)
    y_label : str
    title : str, optional

    Returns
    -------
    matplotlib.figure.Figure
    """
    fig, ax = plt.subplots(figsize=(6, 3.2))
    x = np.arange(len(batch_labels))
    colors = plt.cm.Blues(np.linspace(0.35, 0.75, len(batch_labels)))

    for i, (label, amounts) in enumerate(zip(batch_labels, amounts_by_batch)):
        if len(amounts) == 0:
            continue
        mean = np.mean(amounts)
        std = np.std(amounts, ddof=1) if len(amounts) > 1 else 0
        ax.bar(i, mean, yerr=std, capsize=4, color=colors[i], edgecolor='white',
               width=0.5, error_kw={'lw': 1.2})

    ax.set_xticks(x)
    ax.set_xticklabels(batch_labels, fontsize=8)
    ax.set_ylabel(y_label)
    ax.set_title(title or f'{analyte_name} — Cross-Batch Comparison', fontweight='bold')
    ax.grid(True, alpha=0.3, axis='y')

    plt.tight_layout()
    return fig


def plot_qc_bars(sample_names, areas, amounts):
    """
    Standard three-panel QC overview figure (same style as original pipeline).
    """
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.2))
    n = len(sample_names)
    x = range(n)
    colors = plt.cm.Blues(np.linspace(0.35, 0.75, max(n, 1)))

    # Panel 1: Areas
    ax = axes[0]
    ax.bar(x, areas, color=colors, width=0.4, edgecolor='white')
    ax.set_xticks(list(x))
    ax.set_xticklabels(sample_names, fontsize=7, rotation=15)
    ax.set_ylabel('Peak Area (mAU·s)')
    ax.set_title('Peak Areas', fontweight='bold')
    for i, v in enumerate(areas):
        ax.text(i, v + max(areas)*0.01, f'{v:.0f}', ha='center', fontsize=6.5)
    ax.grid(True, alpha=0.3, axis='y')

    # Panel 2: Amounts
    ax = axes[1]
    ax.bar(x, amounts, color=colors, width=0.4, edgecolor='white')
    ax.set_xticks(list(x))
    ax.set_xticklabels(sample_names, fontsize=7, rotation=15)
    ax.set_ylabel('Amount')
    ax.set_title('Calculated Amount', fontweight='bold')
    for i, v in enumerate(amounts):
        ax.text(i, v + max(amounts)*0.01, f'{v:.1f}', ha='center', fontsize=6.5)
    ax.grid(True, alpha=0.3, axis='y')

    # Panel 3: Normalized
    ax = axes[2]
    max_am = max(amounts) if max(amounts) != 0 else 1
    norm = [a / max_am * 100 for a in amounts]
    ax.bar(x, norm, color=colors, width=0.4, edgecolor='white')
    ax.set_xticks(list(x))
    ax.set_xticklabels(sample_names, fontsize=7, rotation=15)
    ax.set_ylabel('Normalized (%)')
    ax.set_title('Relative Comparison', fontweight='bold')
    for i, v in enumerate(norm):
        ax.text(i, v + 1, f'{v:.1f}%', ha='center', fontsize=6.5)
    ax.grid(True, alpha=0.3, axis='y')

    plt.tight_layout()
    return fig
