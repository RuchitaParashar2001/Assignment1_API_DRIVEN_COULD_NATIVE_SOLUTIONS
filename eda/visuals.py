"""M2.04 Correlation heatmap, M2.07 Univariate charts,
M2.08 Bivariate charts, M2.10 Feature-importance chart.

All functions save PNGs and return the list of file paths.
"""
import os

import matplotlib

matplotlib.use("Agg")  # headless - works on cloud VMs / containers
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from . import config as C
from .logger import log_activity

DPI = 150
FOOTNOTE = None  # set by run_eda(data_note=...) e.g. "SAMPLE DATA - not real results"


def _fmt(v):
    return f"{v:,.0f}" if abs(v) >= 100 else f"{v:,.2f}"
LABEL = {
    "person_age": "Age (years)", "person_income": "Annual income",
    "person_emp_length": "Employment length (years)", "loan_amnt": "Loan amount",
    "loan_int_rate": "Interest rate (%)", "loan_percent_income": "Loan as share of income",
    "cb_person_cred_hist_length": "Credit history (years)",
    "person_home_ownership": "Home ownership", "loan_intent": "Loan purpose",
    "loan_grade": "Loan grade", "cb_person_default_on_file": "Prior default on file",
    "person_age_group": "Age group", "person_income_group": "Income group",
    "loan_amnt_group": "Loan amount group", "loan_status": "Loan status (default)",
}


def _style(ax, title, xlabel="", ylabel=""):
    ax.set_title(title, loc="left", fontsize=11, color=C.INK, pad=10)
    ax.set_xlabel(xlabel, color=C.INK_MUTED, fontsize=9)
    ax.set_ylabel(ylabel, color=C.INK_MUTED, fontsize=9)
    ax.tick_params(colors=C.INK_MUTED, labelsize=8, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(C.AXIS)
    ax.grid(axis="y", color=C.GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _save(fig, out_dir, name):
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, name)
    fig.tight_layout()
    if FOOTNOTE:
        fig.subplots_adjust(bottom=fig.subplotpars.bottom + 0.05)
        fig.text(0.01, 0.01, FOOTNOTE, fontsize=8, color="#c42c2d", ha="left", va="bottom")
    fig.savefig(path, dpi=DPI, facecolor="white")
    plt.close(fig)
    return path


# ---------------------------------------------------------------- M2.04
@log_activity("M2.04", "Correlation heatmap")
def plot_correlation_heatmap(corr: pd.DataFrame, out_dir: str,
                             name: str = "correlation_heatmap.png",
                             title: str = "Pearson correlation - numeric features and default",
                             sequential: bool = False) -> list:
    """Diverging blue-grey-red for r in [-1, 1]; sequential blue for 0-1 measures (Cramér's V)."""
    if sequential:
        cmap = LinearSegmentedColormap.from_list("seq", C.SEQ_CMAP)
        vmin = 0
    else:
        cmap = LinearSegmentedColormap.from_list("div", C.HEATMAP_CMAP)
        vmin = -1
    n = len(corr)
    fig, ax = plt.subplots(figsize=(max(0.75 * n + 3, 7.5), 0.65 * n + 2))
    im = ax.imshow(corr.values, cmap=cmap, vmin=vmin, vmax=1)
    labels = [LABEL.get(c, c) for c in corr.columns]
    ax.set_xticks(range(n), labels, rotation=40, ha="right")
    ax.set_yticks(range(n), labels)
    for i in range(n):
        for j in range(n):
            v = corr.values[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=9,
                    color="white" if abs(v) >= 0.6 else C.INK)
    ax.set_xticks(np.arange(-.5, n, 1), minor=True)
    ax.set_yticks(np.arange(-.5, n, 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="both", length=0, colors=C.INK_MUTED, labelsize=9)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.suptitle(title, x=0.02, ha="left", fontsize=11, color=C.INK)
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=8, colors=C.INK_MUTED, length=0)
    return [_save(fig, out_dir, name)]


# ---------------------------------------------------------------- M2.07
@log_activity("M2.07", "Univariate analysis charts")
def plot_univariate(df: pd.DataFrame, out_dir: str) -> list:
    """Histogram for every numeric feature, bar chart for every categorical one."""
    paths = []
    for col in C.NUMERIC_COLS:
        s = df[col].dropna()
        hi = s.quantile(0.99)  # keep long income tails readable
        fig, ax = plt.subplots(figsize=(6.4, 3.8))
        ax.hist(s.clip(upper=hi), bins=30, color=C.COLOR_PRIMARY, edgecolor="white", linewidth=1)
        ax.axvline(s.median(), color=C.INK, linestyle="--", linewidth=1)
        ax.text(s.median(), ax.get_ylim()[1] * 0.95, f"  median {_fmt(s.median())}",
                color=C.INK, fontsize=8, va="top")
        note = "  (top 1% clipped)" if s.max() > hi else ""
        _style(ax, f"Distribution of {LABEL.get(col, col).lower()}{note}", LABEL.get(col, col), "Applicants")
        paths.append(_save(fig, out_dir, f"uni_hist_{col}.png"))

    for col in C.CATEGORICAL_COLS + [C.TARGET]:
        vc = df[col].value_counts()
        if col == "loan_grade":
            vc = vc.sort_index()
        fig, ax = plt.subplots(figsize=(6.4, 3.8))
        bars = ax.bar(vc.index.astype(str), vc.values, color=C.COLOR_PRIMARY, width=0.6)
        for b, v in zip(bars, vc.values):
            ax.text(b.get_x() + b.get_width() / 2, v, f"{v:,}\n({v / vc.sum():.0%})",
                    ha="center", va="bottom", fontsize=7.5, color=C.INK)
        ax.set_ylim(0, vc.max() * 1.22)
        _style(ax, f"{LABEL.get(col, col)} - counts", "", "Applicants")
        if len(vc) > 4:
            plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
        paths.append(_save(fig, out_dir, f"uni_bar_{col}.png"))
    return paths


# ---------------------------------------------------------------- M2.08
def _default_rate_bar(df, col, out_dir):
    g = df.groupby(col, observed=True)[C.TARGET].agg(["mean", "size"])
    if col != "loan_grade" and not col.endswith("_group"):
        g = g.sort_values("mean", ascending=False)
    overall = df[C.TARGET].mean()
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    bars = ax.bar(g.index.astype(str), g["mean"] * 100, color=C.COLOR_DEFAULT, width=0.6)
    for b, (rate, n) in zip(bars, g.values):
        ax.text(b.get_x() + b.get_width() / 2, rate * 100 + 0.5, f"{rate:.0%}\nn={int(n):,}",
                ha="center", va="bottom", fontsize=7.5, color=C.INK, zorder=5,
                bbox=dict(facecolor="white", edgecolor="none", pad=1))
    ax.axhline(overall * 100, color=C.INK, linestyle="--", linewidth=1, zorder=0)
    ax.set_ylim(0, max(g["mean"].max() * 100 * 1.25, 10))
    _style(ax, f"Default rate by {LABEL.get(col, col).lower()}\n"
               f"dashed line = overall default rate ({overall:.0%})", "", "Default rate (%)")
    if len(g) > 4:
        plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    return _save(fig, out_dir, f"bi_default_rate_by_{col}.png")


def _box_by_status(df, col, out_dir):
    groups = [df.loc[df[C.TARGET] == k, col].dropna() for k in (0, 1)]
    hi = df[col].quantile(0.99)
    fig, ax = plt.subplots(figsize=(5.2, 3.8))
    bp = ax.boxplot([g.clip(upper=hi) for g in groups], widths=0.5, patch_artist=True,
                    showfliers=False, medianprops=dict(color=C.INK, linewidth=1.5))
    for patch, color in zip(bp["boxes"], (C.COLOR_PRIMARY, C.COLOR_DEFAULT)):
        patch.set_facecolor(color)
        patch.set_edgecolor("white")
    for i, g in enumerate(groups, start=1):
        ax.text(i + 0.3, g.median(), f"median {_fmt(g.median())}", fontsize=7.5, color=C.INK, va="center")
    ax.set_xticks([1, 2], ["Non-default (0)", "Default (1)"])
    _style(ax, f"{LABEL.get(col, col)} by loan status", "", LABEL.get(col, col))
    return _save(fig, out_dir, f"bi_box_{col}_by_status.png")


@log_activity("M2.08", "Bivariate analysis charts (feature vs loan status)")
def plot_bivariate(df: pd.DataFrame, out_dir: str, binned_cols: list) -> list:
    """Default rate per category / bin, and box plots of numeric features split by loan status."""
    paths = [_default_rate_bar(df, c, out_dir) for c in C.CATEGORICAL_COLS + binned_cols]
    paths += [_box_by_status(df, c, out_dir) for c in C.NUMERIC_COLS]
    return paths


# ---------------------------------------------------------------- M2.10
@log_activity("M2.10", "Feature importance chart")
def plot_feature_importance(importance: pd.DataFrame, out_dir: str, top_n: int = 15,
                            name: str = "feature_importance.png",
                            title: str = "Random Forest feature importance") -> list:
    top = importance.head(top_n).iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 0.38 * len(top) + 1.4))
    bars = ax.barh(top["feature"].map(lambda f: LABEL.get(f, f)), top["importance"],
                   color=C.COLOR_PRIMARY, height=0.6)
    for b, v in zip(bars, top["importance"]):
        ax.text(v, b.get_y() + b.get_height() / 2, f" {v:.3f}", va="center", fontsize=8, color=C.INK)
    ax.set_xlim(0, top["importance"].max() * 1.15)
    _style(ax, title, "Mean decrease in impurity", "")
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=C.GRID, linewidth=0.8)
    return [_save(fig, out_dir, name)]
