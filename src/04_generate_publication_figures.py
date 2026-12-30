"""Step 4: Unified Publication-Grade Visual Design System for HEARTH (Social Science & Medicine).

Design Principles (Strict Editorial Uniformity):
  - Single Primary Scale in Main Figures 1 - 4: Portugal's 308 Municipalities (Concelhos).
    The 41 NHS Local Health Units (ULS) administrative translation is placed cleanly in
    Supplementary Figure S1 so main figures never oscillate between scales.
  - Consistent Word-Optimized Canvas Width: 10.2 - 10.5 inches (400 DPI PNG + vector PDF).
    When embedded at 6.45 inches in Word, scale is ~0.63x, keeping 8.5 - 10.5 pt text crisp.
  - Zero redundant figure-wide suptitle banners (Word/journal captions carry the title).
  - Strict 4-Color Semantic Editorial Palette (colorblind-safe & grayscale-distinguishable):
      * TERRACOTTA (#C2410C): Heating deprivation / High-priority deprived tier / Home & ERPI
      * NAVY_BLUE  (#1E3A8A): Primary municipal model / Affluent metro / Age-stratified DLNM
      * TEAL       (#0F766E): Spatial Error (SEM) / Protected central-heating / In-Hospital
      * SLATE_GREY (#64748B) & MUTED_GREY (#94A3B8): Crude baseline / Age >=65y / Neg. controls

Main Figures:
  - Fig 1 (fig1_targeting_blindspots_age_and_gini):
      (A) Demographic Masking (Crude vs ESP-2013 ASMR, N = 308);
      (B) Subnational Gini Inversion & 41.3% Misclassification Quadrant (N = 299).
  - Fig 2 (fig2_municipal_geography_heating_and_asmr):
      308-municipality choropleths with distinct colormaps (Exposure YlGnBu, Outcome OrRd,
      Heating-Attributable Excess ASMR Above National P10 Benchmark YlOrBr).
  - Fig 3 (fig3_spatial_identification_and_dominance):
      (A) Standardized effects (WLS-HC3, Spatial SEM k=6, Cancer Negative Control);
      (B) Shapley/LMG variance decomposition (Crude R2 = 0.784 vs ASMR R2 = 0.348).
  - Fig 4 (fig4_indoor_pathway_and_targeting_matrix):
      (A) Stage-1B National 21-day SICO DLNM (Home/ERPI 9.20% vs In-Hospital 5.16%);
      (B) Concrete 4-Quadrant Municipal Retrofit Targeting Matrix (N = 299).

Supplementary Figures:
  - Fig S1 (figS1_uls41_administrative_translation): 41-ULS ASMR map & top-20 avoidable deaths.
  - Fig S2 (figS2_methodological_validations): Referral bias, 2018-2024 Gini, 2.42M ADENE EPCs.
  - Fig S3 (figS3_sensitivity_forest_matrix): 16-specification multi-scale sensitivity forest.

Strict typography: ZERO en-dashes, ZERO em-dashes, ZERO middle dots.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.gridspec import GridSpec
from mpl_toolkits.axes_grid1.inset_locator import inset_axes

ROOT = Path(r"C:\Users\jonug\.gemini\antigravity\scratch\hearth_energy_poverty_pt")
PROC_DIR = ROOT / "data" / "processed"
RES_DIR = ROOT / "results"
FIG_DIR = ROOT / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Strict 4-color editorial palette
C = {
    "terracotta": "#C2410C",
    "terracotta_light": "#FFF7ED",
    "terracotta_mid": "#FDBA74",
    "navy": "#1E3A8A",
    "navy_light": "#EFF6FF",
    "teal": "#0F766E",
    "teal_light": "#F0FDFA",
    "slate": "#475569",
    "muted": "#94A3B8",
    "light_slate": "#CBD5E1",
    "ink": "#0F172A",
    "grid": "#E2E8F0",
}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.6,
    "axes.titlesize": 9.8,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.8,
    "axes.labelcolor": C["ink"],
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.85,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.labelsize": 8.0,
    "ytick.labelsize": 8.0,
    "xtick.color": "#334155",
    "ytick.color": "#334155",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def save_fig(fig: plt.Figure, stem: str) -> None:
    png_p = FIG_DIR / f"{stem}.png"
    pdf_p = FIG_DIR / f"{stem}.pdf"
    fig.savefig(png_p, dpi=400, bbox_inches="tight", facecolor="white", pad_inches=0.08)
    fig.savefig(pdf_p, bbox_inches="tight", facecolor="white", pad_inches=0.08)
    plt.close(fig)
    print(f"  [OK] Saved {png_p.name} and {pdf_p.name}")


def clean_all_previous_figures() -> None:
    for ext in ("*.png", "*.pdf"):
        for p in FIG_DIR.glob(ext):
            p.unlink()


# =============================================================================
# FIGURE 1: THE TWO TARGETING BLIND SPOTS (AGE MASKING & GINI INVERSION)
# =============================================================================
def build_fig1(df_mun: pd.DataFrame, res: Dict) -> None:
    fig = plt.figure(figsize=(10.2, 4.55), facecolor="white")
    gs = GridSpec(1, 2, top=0.90, bottom=0.14, left=0.075, right=0.975, wspace=0.30)

    # --- PANEL A: DEMOGRAPHIC MASKING (CRUDE vs ASMR, N = 308) ---
    axA = fig.add_subplot(gs[0, 0])
    xA = df_mun["crude_cardioresp_100k"].to_numpy()
    yA = df_mun["asmr_cardioresp_100k"].to_numpy()
    ageA = df_mun["pct_65p"].to_numpy()

    # Identity reference line (Crude == ASMR)
    axA.plot([200, 950], [200, 950], color=C["muted"], ls=":", lw=1.0, zorder=1)
    axA.text(465, 488, "Crude = ASMR", fontsize=7.2, color=C["slate"], rotation=32, ha="left")

    scA = axA.scatter(
        xA, yA, c=ageA, cmap="PuBu", vmin=15.0, vmax=44.0,
        s=26, edgecolors=C["ink"], linewidths=0.35, alpha=0.88, zorder=3,
    )

    # Highlight 3 young deprived industrial municipalities (masked in crude rates) + 1 aged interior
    m_idx = df_mun.set_index("municipality")
    callouts_A = [
        ("Cinfães", (225, 520), C["terracotta"], "Cinfaes\n(25% >=65y)"),
        ("Lousada", (200, 460), C["terracotta"], "Lousada\n(17% >=65y)"),
        ("Paços de Ferreira", (450, 250), C["terracotta"], "Pacos de Ferreira\n(18% >=65y)"),
        ("Idanha-a-Nova", (760, 480), C["navy"], "Idanha-a-Nova\n(44% >=65y)"),
    ]
    for name, (tx, ty), col, lbl in callouts_A:
        if name in m_idx.index:
            rx = float(m_idx.loc[name, "crude_cardioresp_100k"])
            ry = float(m_idx.loc[name, "asmr_cardioresp_100k"])
            axA.scatter([rx], [ry], s=62, facecolors="none", edgecolors=col, linewidths=1.6, zorder=6)
            axA.annotate(
                lbl, xy=(rx, ry), xytext=(tx, ty),
                fontsize=7.3, fontweight="bold", color=col,
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec=col, lw=0.7, alpha=0.94),
                arrowprops=dict(arrowstyle="->", color=col, lw=0.8, shrinkA=1, shrinkB=3),
                zorder=8,
            )

    cbA = plt.colorbar(scA, ax=axA, pad=0.025, fraction=0.045)
    cbA.set_label("Population >= 65y (%)", fontsize=8.0)
    cbA.ax.tick_params(labelsize=7.4)
    axA.set_xlim(180, 1080)
    axA.set_ylim(210, 610)
    axA.set_xlabel("Observed Crude Cardiorespiratory Rate (per 100,000)")
    axA.set_ylabel("Age-Standardised ASMR (per 100,000 ESP-2013)")
    axA.set_title("A   Demographic Masking in Crude Rates (N = 308)", loc="left", pad=8)
    axA.grid(color=C["grid"], lw=0.6)

    # --- PANEL B: SUBNATIONAL GINI INVERSION & MISCLASSIFICATION ZONE (N = 299) ---
    axB = fig.add_subplot(gs[0, 1])
    m299 = df_mun[df_mun["median_income_2024_eur"].notna() & df_mun["gini_2024_pct"].notna()].copy()
    xB = m299["median_income_2024_eur"].to_numpy() / 1000.0
    yB = m299["gini_2024_pct"].to_numpy()

    inc_q25 = float(np.percentile(xB, 25))
    gini_med = float(np.median(yB))
    misclass = (xB <= inc_q25) & (yB < gini_med)

    # Shaded misclassification quadrant
    axB.add_patch(mpatches.Rectangle(
        (8.4, 28.5), inc_q25 - 8.4, gini_med - 28.5,
        facecolor=C["terracotta_light"], edgecolor=C["terracotta"], ls="--", lw=0.9, zorder=1,
    ))
    axB.axvline(inc_q25, color=C["terracotta"], ls=":", lw=0.85, alpha=0.8, zorder=2)
    axB.axhline(gini_med, color=C["slate"], ls=":", lw=0.85, alpha=0.8, zorder=2)

    # OLS trend + 95% CI
    sl, ic = np.polyfit(xB, yB, 1)
    xs = np.linspace(8.8, 19.0, 120)
    ys = sl * xs + ic
    se = np.sqrt(np.sum((yB - (sl * xB + ic)) ** 2) / (len(xB) - 2))
    ci = 1.96 * se * np.sqrt(1.0 / len(xB) + (xs - xB.mean()) ** 2 / np.sum((xB - xB.mean()) ** 2))
    axB.fill_between(xs, ys - ci, ys + ci, color=C["navy"], alpha=0.14, zorder=2)
    axB.plot(xs, ys, color=C["navy"], lw=1.5, ls="--", zorder=3)

    axB.scatter(xB[~misclass], yB[~misclass], s=24, color=C["muted"], edgecolors=C["ink"], linewidths=0.35, alpha=0.82, zorder=4)
    axB.scatter(xB[misclass], yB[misclass], s=32, color=C["terracotta"], edgecolors=C["ink"], linewidths=0.45, alpha=0.92, zorder=5,
                label="Misclassified poorest quartile")

    m299_idx = m299.set_index("municipality")
    callouts_B = [
        ("Resende", (8.7, 43.2), C["terracotta"], "Resende\n(9.0k EUR)"),
        ("Paços de Ferreira", (10.7, 45.5), C["terracotta"], "Pacos de Ferreira\n(10.8k, 34.4%)"),
        ("Lisboa", (12.4, 49.4), C["navy"], "Lisboa (49.2% Gini)"),
        ("Oeiras", (16.2, 38.6), C["navy"], "Oeiras (18.7k EUR)"),
    ]
    for name, (tx, ty), col, lbl in callouts_B:
        if name in m299_idx.index:
            rx = float(m299_idx.loc[name, "median_income_2024_eur"]) / 1000.0
            ry = float(m299_idx.loc[name, "gini_2024_pct"])
            axB.scatter([rx], [ry], s=62, facecolors="none", edgecolors=col, linewidths=1.6, zorder=6)
            axB.annotate(
                lbl, xy=(rx, ry), xytext=(tx, ty),
                fontsize=7.3, fontweight="bold", color=col,
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec=col, lw=0.7, alpha=0.94),
                arrowprops=dict(arrowstyle="->", color=col, lw=0.8, shrinkA=1, shrinkB=3),
                zorder=8,
            )

    rq1 = res["rq1_gini_paradox"]["municipalities_299"]
    axB.text(
        0.97, 0.05,
        f"r = {rq1['gini_vs_income_2024']['pearson_r']:+.3f} (p < 0.0001)\n"
        f"41.3% (31/75) of poorest quartile\nfall below median Gini ({gini_med:.1f}%)",
        transform=axB.transAxes, ha="right", va="bottom", fontsize=7.4, fontweight="bold", color=C["ink"],
        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#CBD5E1", lw=0.8),
    )

    axB.set_xlim(8.4, 19.6)
    axB.set_ylim(28.5, 52.0)
    axB.set_xlabel("Median Household Income (thousand EUR/yr, INE 2024)")
    axB.set_ylabel("Income Gini Coefficient (%, INE 2024)")
    axB.set_title("B   The Subnational Gini Inversion (N = 299)", loc="left", pad=8)
    axB.grid(color=C["grid"], lw=0.6)

    save_fig(fig, "fig1_targeting_blindspots_age_and_gini")


# =============================================================================
# FIGURE 2: 308-MUNICIPALITY CHOROPLETHS (EXPOSURE, OUTCOME, AVOIDABLE EXCESS)
# =============================================================================
def _plot_308_map(ax: plt.Axes, g: gpd.GeoDataFrame, col: str, cmap: str, vmin: float, vmax: float, title: str) -> None:
    mainland = g[g["macro_region"] != "Açores e Madeira"]
    acores = g[g["DICO"].astype(str).str.zfill(4).str.startswith("4")]
    madeira = g[g["DICO"].astype(str).str.zfill(4).str.startswith("3")]

    mainland.plot(
        column=col, ax=ax, cmap=cmap, vmin=vmin, vmax=vmax,
        edgecolor="#475569", linewidth=0.22, missing_kwds={"color": "#E2E8F0"}, zorder=2,
    )
    ax.set_xlim(-9.65, -6.10)
    ax.set_ylim(36.85, 42.22)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor("#CBD5E1")
        sp.set_linewidth(0.8)
    ax.set_title(title, loc="left", fontsize=9.2, fontweight="bold", color=C["ink"], pad=6)

    # Acores inset
    ax_ac = inset_axes(ax, width="41%", height="16%", loc="upper left", borderpad=0.32)
    acores.plot(column=col, ax=ax_ac, cmap=cmap, vmin=vmin, vmax=vmax, edgecolor="#334155", linewidth=0.25)
    ax_ac.set_xlim(-31.4, -24.9)
    ax_ac.set_ylim(36.85, 39.85)
    ax_ac.set_xticks([])
    ax_ac.set_yticks([])
    ax_ac.set_facecolor("#F8FAFC")
    for sp in ax_ac.spines.values():
        sp.set_edgecolor("#64748B")
        sp.set_linewidth(0.65)
    ax_ac.text(0.05, 0.90, "Acores (19)", transform=ax_ac.transAxes, fontsize=6.4, fontweight="bold", color=C["ink"], va="top")

    # Madeira inset
    ax_md = inset_axes(ax, width="31%", height="14%", loc="lower left", borderpad=0.32)
    madeira.plot(column=col, ax=ax_md, cmap=cmap, vmin=vmin, vmax=vmax, edgecolor="#334155", linewidth=0.28)
    ax_md.set_xlim(-17.35, -16.25)
    ax_md.set_ylim(32.58, 33.16)
    ax_md.set_xticks([])
    ax_md.set_yticks([])
    ax_md.set_facecolor("#F8FAFC")
    for sp in ax_md.spines.values():
        sp.set_edgecolor("#64748B")
        sp.set_linewidth(0.65)
    ax_md.text(0.06, 0.90, "Madeira (11)", transform=ax_md.transAxes, fontsize=6.4, fontweight="bold", color=C["ink"], va="top")


def build_fig2(df_mun: pd.DataFrame, gdf_mun: gpd.GeoDataFrame, res: Dict) -> None:
    beta_heat = float(res["primary_municipal_299"]["WLS_sqrt_asmr"]["coefs"]["pct_inefficient_or_no_heating"]["beta"])
    p10_thr = float(res["rq3_national_counterfactuals"]["p10_municipal_ineff_heating_pct"])

    gdf = gdf_mun.copy()
    gdf["DICO"] = gdf["DICO"].astype(str).str.zfill(4)
    m = df_mun.copy()
    m["dico_str"] = m["dico_str"].astype(str).str.zfill(4)
    m["excess_asmr_p10"] = np.maximum(0.0, m["pct_ineficiente_ou_nenhum"] - p10_thr) * beta_heat
    g = gdf.merge(m[["dico_str", "pct_ineficiente_ou_nenhum", "asmr_cardioresp_100k", "excess_asmr_p10"]],
                  left_on="DICO", right_on="dico_str", how="left")

    fig = plt.figure(figsize=(10.5, 5.15), facecolor="white")
    gs = GridSpec(1, 3, top=0.92, bottom=0.16, left=0.025, right=0.975, wspace=0.09)
    panels = [
        ("pct_ineficiente_ou_nenhum", "YlGnBu", 35.0, 98.0, "A   % Without Efficient Heating", "% Dwellings (Censos 2021)"),
        ("asmr_cardioresp_100k", "OrRd", 240.0, 510.0, "B   Cardiorespiratory ASMR", "Deaths per 100,000 (ESP-2013)"),
        ("excess_asmr_p10", "YlOrBr", 0.0, 125.0, "C   Heating Excess Above P10", "Avoidable ASMR per 100,000 (<=48.8%)"),
    ]
    for i, (col, cmap, vmin, vmax, title, cb_lbl) in enumerate(panels):
        ax = fig.add_subplot(gs[0, i])
        _plot_308_map(ax, g, col, cmap, vmin, vmax, title)
        pos = ax.get_position()
        cax = fig.add_axes([pos.x0 + 0.015, 0.085, pos.width - 0.030, 0.026])
        cb = plt.colorbar(plt.cm.ScalarMappable(norm=mcolors.Normalize(vmin, vmax), cmap=cmap), cax=cax, orientation="horizontal")
        cb.set_label(cb_lbl, fontsize=7.8)
        cb.ax.tick_params(labelsize=7.4)

    save_fig(fig, "fig2_municipal_geography_heating_and_asmr")


# =============================================================================
# FIGURE 3: SPATIAL IDENTIFICATION & SHAPLEY VARIANCE DECOMPOSITION (N = 299)
# =============================================================================
def build_fig3(res: Dict) -> None:
    fig = plt.figure(figsize=(10.2, 4.55), facecolor="white")
    gs = GridSpec(1, 2, width_ratios=[1.12, 0.95], top=0.90, bottom=0.17, left=0.145, right=0.975, wspace=0.30)

    # --- PANEL A: STANDARDIZED FOREST (WLS, SEM k=6, CANCER NEGATIVE CONTROL) ---
    axA = fig.add_subplot(gs[0, 0])
    covs = ["pct_inefficient_or_no_heating", "median_income_kEUR", "gini_2024_pct", "elderly_65p_pct", "winter_tmean_c"]
    labels = [
        "Inefficient / No\nHeating (+1 SD)",
        "Median Income\n(+1 SD)",
        "Gini Coefficient\n(+1 SD)",
        "Population >= 65y\n(+1 SD)",
        "Winter Tmean\n(+1 SD)",
    ]
    wls_std = res["primary_municipal_299"]["std_WLS_sqrt_asmr"]["coefs"]
    sem_std = res["primary_municipal_299"]["spatial"]["SEM_std_299_knn6"]["coefs"]
    can_std = res["primary_municipal_299"]["std_WLS_sqrt_cancer"]["coefs"]

    y = np.arange(len(covs))[::-1]
    specs = [
        ("Primary WLS-HC3 (ASMR)", wls_std, +0.22, C["navy"], "o"),
        ("Spatial Error SEM k=6 (ASMR)", sem_std, 0.0, C["teal"], "s"),
        ("Cancer Negative Control (WLS)", can_std, -0.22, C["muted"], "^"),
    ]
    axA.axvline(0, color=C["ink"], lw=1.0, ls="--", alpha=0.8)
    for name, cdict, dy, col, mk in specs:
        for i, c in enumerate(covs):
            b = cdict[c]["beta"]
            lo = cdict[c]["ci_lo"]
            hi = cdict[c]["ci_hi"]
            axA.errorbar(
                b, y[i] + dy, xerr=[[b - lo], [hi - b]],
                fmt=mk, color=col, ecolor=col, elinewidth=1.6, capsize=3.0, markersize=5.6,
                label=name if i == 0 else None, zorder=4,
            )

    axA.set_yticks(y)
    axA.set_yticklabels(labels, fontsize=8.2, fontweight="bold")
    axA.set_xlim(-45, 65)
    axA.set_xlabel("Standardized Effect on ASMR (per 100,000 per +1 SD, 95% CI)")
    axA.set_title("A   Municipal Effects vs Cancer Control (N = 299)", loc="left", pad=8)
    axA.legend(loc="upper center", bbox_to_anchor=(0.48, -0.20), ncol=2, fontsize=7.2, frameon=False)
    axA.grid(axis="x", color=C["grid"], lw=0.6)

    # --- PANEL B: SHAPLEY / LMG VARIANCE SHARE (CRUDE vs ASMR) ---
    axB = fig.add_subplot(gs[0, 1])
    dom_cr = res["primary_municipal_299"]["dominance"]["crude_cardioresp"]
    dom_as = res["primary_municipal_299"]["dominance"]["asmr_cardioresp"]
    order = ["elderly_65p_pct", "pct_inefficient_or_no_heating", "median_income_kEUR", "gini_2024_pct", "winter_tmean_c"]
    d_lbls = ["Population >= 65y", "Inefficient/No Heating", "Median Income", "Gini (Urbanity)", "Winter Tmean"]
    d_cols = [C["slate"], C["terracotta"], C["navy"], C["teal"], C["light_slate"]]

    y_bars = [1, 0]
    for bi, dom_obj in enumerate([dom_cr, dom_as]):
        left = 0.0
        for c, dc in zip(order, d_cols):
            val = dom_obj["predictors"][c]["pct_of_r2"]
            axB.barh(y_bars[bi], val, left=left, height=0.44, color=dc, edgecolor="white", linewidth=1.0)
            if val >= 7.5:
                tcol = C["ink"] if dc == C["light_slate"] else "white"
                axB.text(left + val / 2.0, y_bars[bi], f"{val:.1f}%", ha="center", va="center",
                         fontsize=7.8, fontweight="bold", color=tcol)
            left += val

    # Annotate combined Socioeconomic & Housing bracket on ASMR bar
    age_as = dom_as["predictors"]["elderly_65p_pct"]["pct_of_r2"]
    ses_as = (
        dom_as["predictors"]["pct_inefficient_or_no_heating"]["pct_of_r2"]
        + dom_as["predictors"]["median_income_kEUR"]["pct_of_r2"]
        + dom_as["predictors"]["gini_2024_pct"]["pct_of_r2"]
    )
    axB.plot([age_as, age_as + ses_as], [0.30, 0.30], color=C["ink"], lw=1.1)
    axB.plot([age_as, age_as], [0.25, 0.30], color=C["ink"], lw=1.1)
    axB.plot([age_as + ses_as, age_as + ses_as], [0.25, 0.30], color=C["ink"], lw=1.1)
    axB.text(age_as + ses_as / 2.0, 0.34, f"Socioeconomic & Housing: {ses_as:.1f}%",
             ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=C["ink"])

    axB.set_yticks(y_bars)
    axB.set_yticklabels([
        f"Crude Rate\n(R2 = {dom_cr['total_r2']:.3f})",
        f"Age-Standardised\nASMR (R2 = {dom_as['total_r2']:.3f})",
    ], fontsize=8.3, fontweight="bold")
    axB.set_xlim(0, 100)
    axB.set_ylim(-0.45, 1.48)
    axB.set_xlabel("Share of Explained Variance (Shapley / LMG % of R2)")
    axB.set_title("B   Variance Dominance: Crude vs ASMR", loc="left", pad=8)
    handles = [mpatches.Patch(color=dc, label=dl) for dc, dl in zip(d_cols, d_lbls)]
    axB.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.48, -0.20), ncol=3, fontsize=7.2, frameon=False)
    axB.grid(axis="x", color=C["grid"], lw=0.6)

    save_fig(fig, "fig3_spatial_identification_and_dominance")


# =============================================================================
# FIGURE 4: INDOOR RESIDENTIAL PATHWAY & ACTIONABLE MUNICIPAL TARGETING MATRIX
# =============================================================================
def build_fig4(df_mun: pd.DataFrame, dlnm_df: pd.DataFrame, res: Dict) -> None:
    fig = plt.figure(figsize=(10.2, 4.65), facecolor="white")
    gs = GridSpec(1, 2, width_ratios=[1.05, 1.05], top=0.90, bottom=0.14, left=0.185, right=0.975, wspace=0.28)

    # --- PANEL A: STAGE-1B NATIONAL 21-DAY SICO DLNM (2014 - 2026) ---
    axA = fig.add_subplot(gs[0, 0])
    order_keys = [
        "All-Cause Total",
        "Age < 65 years",
        "Age 65 - 74 years",
        "Age 75 - 84 years",
        "Age >= 85 years",
        "In-Hospital Deaths",
        "Home & Residential Care (ERPI)",
        "External Causes (Negative Control)",
    ]
    short_labels = {
        "All-Cause Total": "All-Cause Total",
        "Age < 65 years": "Age < 65 years",
        "Age 65 - 74 years": "Age 65 - 74 years",
        "Age 75 - 84 years": "Age 75 - 84 years",
        "Age >= 85 years": "Age >= 85 years",
        "In-Hospital Deaths": "In-Hospital (MMT 15.1 C)",
        "Home & Residential Care (ERPI)": "Home / ERPI (MMT 21.6 C)",
        "External Causes (Negative Control)": "External Causes (Neg. Ctrl)",
    }
    col_map = {
        "All-Cause Total": C["ink"],
        "Age < 65 years": C["navy"],
        "Age 65 - 74 years": C["navy"],
        "Age 75 - 84 years": C["navy"],
        "Age >= 85 years": C["navy"],
        "In-Hospital Deaths": C["teal"],
        "Home & Residential Care (ERPI)": C["terracotta"],
        "External Causes (Negative Control)": C["muted"],
    }
    sub = dlnm_df.set_index("stratum_label").loc[order_keys].reset_index()
    yA = np.arange(len(sub))[::-1]
    axA.axvline(0, color=C["ink"], lw=0.9, ls="--")
    for i, r in sub.iterrows():
        lbl = r["stratum_label"]
        col = col_map[lbl]
        est, lo, hi = float(r["cold_af_pct"]), float(r["cold_af_ci_lo"]), float(r["cold_af_ci_hi"])
        lo_d, hi_d = max(lo, -8.5), min(hi, 17.5)
        axA.errorbar(
            est, yA[i], xerr=[[est - lo_d], [hi_d - est]],
            fmt="o", color=col, ecolor=col, elinewidth=1.8, capsize=3.2, markersize=6.0, zorder=4,
        )
        if lbl.startswith("External"):
            axA.text(est, yA[i] + 0.28, f"{est:.2f}% ({lo:.1f} to +{hi:.1f}%)",
                     va="bottom", ha="center", fontsize=6.9, color=C["slate"])
        else:
            axA.text(hi_d + 0.5, yA[i], f"{est:.2f}% ({lo:.2f} - {hi:.2f}%)",
                     va="center", ha="left", fontsize=7.2,
                     fontweight="bold" if "Home" in lbl else "normal", color=col)

    axA.set_yticks(yA)
    axA.set_yticklabels([short_labels[k] for k in order_keys], fontsize=7.9, fontweight="bold")
    axA.set_xlim(-9.5, 22.8)
    axA.set_ylim(-0.6, len(sub) - 0.35)
    axA.set_xlabel("Cold-Attributable Mortality Fraction (FA%, 95% eCI)")
    axA.set_title("A   Indoor Cold Pathway (21-Day SICO DLNM)", loc="left", pad=8)
    axA.grid(axis="x", color=C["grid"], lw=0.6)

    # --- PANEL B: CONCRETE MUNICIPAL RETROFIT TARGETING MATRIX (N = 299) ---
    axB = fig.add_subplot(gs[0, 1])
    m299 = df_mun[df_mun["median_income_2024_eur"].notna()].copy()
    xB = m299["median_income_2024_eur"].to_numpy() / 1000.0
    yB = m299["pct_ineficiente_ou_nenhum"].to_numpy()
    asmr = m299["asmr_cardioresp_100k"].to_numpy()
    sizes = 16.0 + 48.0 * np.clip((asmr - 240.0) / 260.0, 0.0, 1.2)

    inc_med = float(np.median(xB))
    p10_thr = float(res["rq3_national_counterfactuals"]["p10_municipal_ineff_heating_pct"])

    tier1 = (xB <= inc_med) & (yB > p10_thr)
    tier2 = (xB > inc_med) & (yB > p10_thr)
    bench = yB <= p10_thr

    # Soft shading for Priority Tier 1
    axB.add_patch(mpatches.Rectangle(
        (8.4, p10_thr), inc_med - 8.4, 102.0 - p10_thr,
        facecolor=C["terracotta_light"], edgecolor="none", zorder=1,
    ))
    axB.axvline(inc_med, color=C["slate"], ls="--", lw=0.95, zorder=2)
    axB.axhline(p10_thr, color=C["teal"], ls="--", lw=0.95, zorder=2)

    axB.scatter(xB[bench], yB[bench], s=sizes[bench], color=C["teal"], edgecolors=C["ink"], linewidths=0.35, alpha=0.85, zorder=3,
                label=f"Benchmark (<= {p10_thr:.1f}%, n={bench.sum()})")
    axB.scatter(xB[tier2], yB[tier2], s=sizes[tier2], color=C["navy"], edgecolors=C["ink"], linewidths=0.35, alpha=0.78, zorder=4,
                label=f"Tier 2: Urban Retrofit (n={tier2.sum()})")
    axB.scatter(xB[tier1], yB[tier1], s=sizes[tier1], color=C["terracotta"], edgecolors=C["ink"], linewidths=0.40, alpha=0.88, zorder=5,
                label=f"Tier 1: Equity Priority (n={tier1.sum()})")

    m299_idx = m299.set_index("municipality")
    callouts_B = [
        ("Cinfães", (8.6, 86.5), C["terracotta"], "Cinfaes"),
        ("Paços de Ferreira", (14.5, 56.5), C["terracotta"], "Pacos de Ferreira"),
        ("Bragança", (14.6, 41.5), C["teal"], "Braganca"),
        ("Lisboa", (16.4, 92.5), C["navy"], "Lisboa"),
    ]
    for name, (tx, ty), col, lbl in callouts_B:
        if name in m299_idx.index:
            rx = float(m299_idx.loc[name, "median_income_2024_eur"]) / 1000.0
            ry = float(m299_idx.loc[name, "pct_ineficiente_ou_nenhum"])
            axB.scatter([rx], [ry], s=66, facecolors="none", edgecolors=col, linewidths=1.6, zorder=6)
            axB.annotate(
                lbl, xy=(rx, ry), xytext=(tx, ty),
                fontsize=7.3, fontweight="bold", color=col,
                bbox=dict(boxstyle="round,pad=0.16", fc="white", ec=col, lw=0.7, alpha=0.94),
                arrowprops=dict(arrowstyle="->", color=col, lw=0.8, shrinkA=1, shrinkB=3),
                zorder=8,
            )

    axB.set_xlim(8.4, 19.6)
    axB.set_ylim(24.0, 102.0)
    axB.set_xlabel("Median Household Income (thousand EUR/yr, 2024)")
    axB.set_ylabel("% Dwellings Without Efficient Heating (2021)")
    axB.set_title("B   Municipal Retrofit Targeting Matrix (N = 299)", loc="left", pad=8)
    axB.legend(loc="lower right", fontsize=7.0, frameon=True, facecolor="white", edgecolor="#CBD5E1")
    axB.grid(color=C["grid"], lw=0.6)

    save_fig(fig, "fig4_indoor_pathway_and_targeting_matrix")


# =============================================================================
# SUPPLEMENTARY FIGURE S1: 41 NHS ULS ADMINISTRATIVE ROLL-UP
# =============================================================================
def build_figS1(df_uls: pd.DataFrame, gdf_uls: gpd.GeoDataFrame, res: Dict) -> None:
    g = gdf_uls.merge(df_uls[["uls", "asmr_cardioresp_100k"]], on="uls", how="left")
    ratio = float(res["rq3_national_counterfactuals"]["cancer_adjusted_specificity_ratio"])

    fig = plt.figure(figsize=(10.4, 4.9), facecolor="white")
    gs = GridSpec(1, 2, width_ratios=[0.82, 1.18], top=0.91, bottom=0.14, left=0.06, right=0.97, wspace=0.38)

    # Panel A: 41-ULS Observed ASMR map
    axA = fig.add_subplot(gs[0, 0])
    main = g[g["macro_region"] != "Açores e Madeira"]
    ac = g[g["uls"].str.contains("Açores|Acores", case=False, na=False)]
    md = g[g["uls"].str.contains("Madeira", case=False, na=False)]
    main.plot(column="asmr_cardioresp_100k", ax=axA, cmap="OrRd", vmin=260.0, vmax=480.0, edgecolor="#334155", linewidth=0.5)
    axA.set_xlim(-9.65, -6.10)
    axA.set_ylim(36.85, 42.22)
    axA.set_xticks([])
    axA.set_yticks([])
    for sp in axA.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor("#CBD5E1")
    axA.set_title("A   Observed ASMR Across 41 NHS ULS", loc="left", fontsize=9.4, fontweight="bold", pad=6)

    ax_ac = inset_axes(axA, width="41%", height="16%", loc="upper left", borderpad=0.30)
    ac.plot(column="asmr_cardioresp_100k", ax=ax_ac, cmap="OrRd", vmin=260.0, vmax=480.0, edgecolor="#334155", linewidth=0.45)
    ax_ac.set_xlim(-31.4, -24.9)
    ax_ac.set_ylim(36.85, 39.85)
    ax_ac.set_xticks([])
    ax_ac.set_yticks([])
    ax_ac.text(0.05, 0.88, "Acores", transform=ax_ac.transAxes, fontsize=6.4, fontweight="bold", va="top")

    ax_md = inset_axes(axA, width="31%", height="14%", loc="lower left", borderpad=0.30)
    md.plot(column="asmr_cardioresp_100k", ax=ax_md, cmap="OrRd", vmin=260.0, vmax=480.0, edgecolor="#334155", linewidth=0.45)
    ax_md.set_xlim(-17.35, -16.25)
    ax_md.set_ylim(32.58, 33.16)
    ax_md.set_xticks([])
    ax_md.set_yticks([])
    ax_md.text(0.06, 0.88, "Madeira", transform=ax_md.transAxes, fontsize=6.4, fontweight="bold", va="top")

    posA = axA.get_position()
    cax = fig.add_axes([posA.x0 + 0.015, 0.065, posA.width - 0.030, 0.025])
    cb = plt.colorbar(plt.cm.ScalarMappable(norm=mcolors.Normalize(260.0, 480.0), cmap="OrRd"), cax=cax, orientation="horizontal")
    cb.set_label("ASMR (per 100,000 ESP-2013)", fontsize=7.6)

    # Panel B: Top 15 NHS ULS by avoidable deaths under National P10 benchmark
    axB = fig.add_subplot(gs[0, 1])
    top15 = df_uls.sort_values("cf3a_avoidable_deaths_yr", ascending=False).head(15).iloc[::-1]
    yB = np.arange(len(top15))
    axB.barh(yB, top15["cf3a_avoidable_deaths_yr"], height=0.66, color=C["navy_light"], edgecolor=C["navy"], lw=0.75,
             label="Ecological P10 Bound (8,356/yr total)")
    axB.barh(yB, top15["cf3a_avoidable_deaths_yr"] * ratio, height=0.66, color=C["terracotta"], edgecolor=C["ink"], lw=0.45,
             label="Cancer-Calibrated Thermal Bound (2,170/yr)")
    for i, (_, r) in enumerate(top15.iterrows()):
        v_tot = r["cf3a_avoidable_deaths_yr"]
        v_cal = v_tot * ratio
        axB.text(v_tot + 10, i, f"{v_cal:.0f} - {v_tot:.0f}", va="center", ha="left", fontsize=7.0, fontweight="bold", color=C["ink"])

    axB.set_yticks(yB)
    axB.set_yticklabels([f"#{int(r['uls_rank'])} {r['uls_short']}" for _, r in top15.iterrows()], fontsize=7.6, fontweight="bold")
    axB.set_xlim(0, top15["cf3a_avoidable_deaths_yr"].max() * 1.24)
    axB.set_xlabel("Avoidable Cardiorespiratory Deaths/yr (P10 <= 48.8% Heating)")
    axB.set_title("B   Administrative Roll-Up: Top 15 NHS ULS", loc="left", fontsize=9.4, fontweight="bold", pad=6)
    axB.legend(loc="lower right", fontsize=7.1, frameon=True, facecolor="white", edgecolor="#CBD5E1")
    axB.grid(axis="x", color=C["grid"], lw=0.6)

    save_fig(fig, "figS1_uls41_administrative_translation")


# =============================================================================
# SUPPLEMENTARY FIGURE S2: METHODOLOGICAL VALIDATIONS (3 PANELS)
# =============================================================================
def build_figS2(df_mun: pd.DataFrame, df_uls: pd.DataFrame, res: Dict) -> None:
    fig = plt.figure(figsize=(10.5, 3.85), facecolor="white")
    gs = GridSpec(1, 3, top=0.88, bottom=0.17, left=0.068, right=0.98, wspace=0.33)

    # Panel A: Hospital Referral Bias
    axA = fig.add_subplot(gs[0, 0])
    s_uls = df_uls.sort_values("cert_to_residence_ratio")
    y_u = np.arange(len(s_uls))
    cols = [C["terracotta"] if v > 1.15 else (C["navy"] if v < 0.85 else C["muted"]) for v in s_uls["cert_to_residence_ratio"]]
    axA.axvline(1.0, color=C["ink"], ls="--", lw=0.9)
    axA.scatter(s_uls["cert_to_residence_ratio"], y_u, c=cols, s=18, zorder=4)
    axA.hlines(y_u, 1.0, s_uls["cert_to_residence_ratio"], color=cols, lw=1.0, alpha=0.8)
    axA.annotate(f"Sao Jose ({s_uls['cert_to_residence_ratio'].iloc[-1]:.2f}x)", xy=(s_uls["cert_to_residence_ratio"].iloc[-1], 40),
                 xytext=(1.10, 34), fontsize=7.0, fontweight="bold", color=C["terracotta"],
                 arrowprops=dict(arrowstyle="->", color=C["terracotta"], lw=0.7))
    axA.annotate(f"Leiria ({s_uls['cert_to_residence_ratio'].iloc[0]:.2f}x)", xy=(s_uls["cert_to_residence_ratio"].iloc[0], 0),
                 xytext=(1.08, 3), fontsize=7.0, fontweight="bold", color=C["navy"],
                 arrowprops=dict(arrowstyle="->", color=C["navy"], lw=0.7))
    axA.set_yticks([0, 20, 40])
    axA.set_yticklabels(["Min", "Med", "Max"], fontsize=7.6)
    axA.set_xlabel("Certified / Residence Ratio")
    axA.set_title("A   Hospital Referral Bias", loc="left", fontsize=9.0, pad=6)
    axA.grid(axis="x", color=C["grid"], lw=0.6)

    # Panel B: 2018 - 2024 Gini Paradox Trajectory
    axB = fig.add_subplot(gs[0, 1])
    by_yr = res["rq1_gini_paradox"]["municipalities_308_by_year"]
    yrs = [int(y) for y in sorted(by_yr.keys())]
    r_m = [by_yr[str(y)]["pearson_r"] for y in yrs]
    lo_m = [by_yr[str(y)]["r_ci_lo"] for y in yrs]
    hi_m = [by_yr[str(y)]["r_ci_hi"] for y in yrs]
    axB.fill_between(yrs, lo_m, hi_m, color=C["navy"], alpha=0.15)
    axB.plot(yrs, r_m, "-o", color=C["navy"], lw=1.8, markersize=4.8)
    axB.axhline(0, color=C["ink"], ls="--", lw=0.85)
    for y_v, r_v in zip(yrs, r_m):
        axB.text(y_v, r_v + 0.04, f"{r_v:+.2f}", ha="center", fontsize=6.8, fontweight="bold", color=C["navy"])
    axB.set_ylim(-0.08, 0.58)
    axB.set_xticks([2018, 2020, 2022, 2024])
    axB.set_xlabel("Fiscal Year (INE 2018 - 2024)")
    axB.set_ylabel("Pearson r (Gini vs Income)")
    axB.set_title("B   Longitudinal Gini Paradox", loc="left", fontsize=9.0, pad=6)
    axB.grid(color=C["grid"], lw=0.6)

    # Panel C: ADENE EPC D - F vs Pre-1980 Stock
    axC = fig.add_subplot(gs[0, 2])
    m_epc = df_mun[df_mun["pct_epc_d_f"].notna() & df_mun["pct_pre1980"].notna()].copy()
    xC = m_epc["pct_pre1980"].to_numpy()
    yC = m_epc["pct_epc_d_f"].to_numpy()
    axC.scatter(xC, yC, s=16, color=C["teal"], alpha=0.72, edgecolors=C["ink"], linewidths=0.3)
    sl, ic = np.polyfit(xC, yC, 1)
    xs = np.linspace(xC.min(), xC.max(), 100)
    axC.plot(xs, sl * xs + ic, color=C["ink"], ls="--", lw=1.2)
    epc_r = res["rq1_gini_paradox"]["municipalities_299"]["epc_df_vs_pre1980"]
    axC.text(0.05, 0.93, f"N = {epc_r['n']} Concelhos\n2.42M EPCs\nr = {epc_r['pearson_r']:+.3f} (p < 0.0001)",
             transform=axC.transAxes, ha="left", va="top", fontsize=7.0, fontweight="bold", color=C["ink"],
             bbox=dict(boxstyle="round,pad=0.20", fc="white", ec="#CBD5E1", lw=0.75))
    axC.set_xlabel("% Built Before 1980 (Censos 2021)")
    axC.set_ylabel("% EPC Classes D - F (ADENE)")
    axC.set_title("C   ADENE/SCE EPC Validation", loc="left", fontsize=9.0, pad=6)
    axC.grid(color=C["grid"], lw=0.6)

    save_fig(fig, "figS2_methodological_validations")


# =============================================================================
# SUPPLEMENTARY FIGURE S3: 16-SPECIFICATION SENSITIVITY FOREST MATRIX
# =============================================================================
def build_figS3(res: Dict) -> None:
    pm = res["primary_municipal_299"]
    sens = pm["sensitivities"]
    uls = res["additional_uls_41"]

    rows = [
        ("Primary: Sqrt-Pop WLS-HC3 (N = 299)", pm["WLS_sqrt_asmr"]["coefs"]),
        ("Unweighted OLS-HC3 (N = 299)", pm["OLS_asmr"]["coefs"]),
        ("Population WLS-HC3 (N = 299)", pm["WLS_pop_asmr"]["coefs"]),
        ("Spatial Error SEM k=6 (N = 299)", pm["spatial"]["SEM_299_knn6"]["coefs"]),
        ("Spatial Lag SAR k=6 (N = 299)", pm["spatial"]["SAR_299_knn6"]["coefs"]),
        ("S1: Mainland Queen SEM (n = 273)", sens["S1_mainland273_queen_sem"]["coefs"]),
        ("S2: Full 308 Concelhos NUTS-3 Fill", sens["S2_full308_nuts3_fill_wls"]["coefs"]),
        ("S3: Circulatory-Only ASMR (N = 299)", sens["S3_circulatory_only_wls"]["coefs"]),
        ("S4: Full 8-Yr 2015 - 2022 incl. COVID", sens["S4_full8yr_incl_covid_wls"]["coefs"]),
        ("S5: 7-Yr Mean 2018 - 2024 Income/Gini", sens["S5_mean_2018_2024_irs_wls"]["coefs"]),
        ("S6: + ADENE/SCE EPC D - F (n = 277)", sens["S6_with_adene_sce_epc_df_wls"]["coefs"]),
        ("S7: Direct Cancer-Adjusted Specificity", sens["S7_cancer_adjusted_specificity_wls"]["coefs"]),
        ("S8: Age >= 75y Adjustment (N = 299)", sens["S8_age75p_adjustment_wls"]["coefs"]),
        ("Additional Scale: 41 NHS ULS (OLS)", uls["OLS_asmr"]["coefs"]),
        ("Additional Scale: 41 NHS ULS (SEM)", uls["SEM_41_knn4"]["coefs"]),
        ("Negative Control: Cancer ASMR", pm["WLS_sqrt_cancer_negctrl"]["coefs"]),
    ]

    fig = plt.figure(figsize=(10.2, 6.2), facecolor="white")
    gs = GridSpec(1, 2, top=0.93, bottom=0.10, left=0.31, right=0.975, wspace=0.14)
    y = np.arange(len(rows))[::-1]

    axA = fig.add_subplot(gs[0, 0])
    axA.axvline(0, color=C["ink"], ls="--", lw=0.9)
    for i, (lbl, cd) in enumerate(rows):
        c = cd["pct_inefficient_or_no_heating"]
        col = C["muted"] if "Negative Control" in lbl else (C["teal"] if "Additional Scale" in lbl else C["terracotta"])
        axA.errorbar(c["beta"], y[i], xerr=[[c["beta"] - c["ci_lo"]], [c["ci_hi"] - c["beta"]]],
                     fmt="o", color=col, ecolor=col, elinewidth=1.4, capsize=2.6, markersize=4.8)
    axA.set_yticks(y)
    axA.set_yticklabels([r[0] for r in rows], fontsize=7.6, fontweight="bold")
    axA.set_xlabel("Beta: ASMR per +1% Ineff. Heating (95% CI)")
    axA.set_title("A   Heating Deprivation Stability", loc="left", fontsize=9.4, pad=7)
    axA.grid(axis="x", color=C["grid"], lw=0.6)

    axB = fig.add_subplot(gs[0, 1])
    axB.axvline(0, color=C["ink"], ls="--", lw=0.9)
    for i, (lbl, cd) in enumerate(rows):
        k_inc = "median_income_mean18_24_kEUR" if "median_income_mean18_24_kEUR" in cd else "median_income_kEUR"
        c = cd[k_inc]
        col = C["muted"] if "Negative Control" in lbl else (C["teal"] if "Additional Scale" in lbl else C["navy"])
        axB.errorbar(c["beta"], y[i], xerr=[[c["beta"] - c["ci_lo"]], [c["ci_hi"] - c["beta"]]],
                     fmt="s", color=col, ecolor=col, elinewidth=1.4, capsize=2.6, markersize=4.8)
    axB.set_yticks(y)
    axB.set_yticklabels([])
    axB.set_xlabel("Beta: ASMR per +1,000 EUR Income (95% CI)")
    axB.set_title("B   Income Gradient & Cancer Null", loc="left", fontsize=9.4, pad=7)
    axB.grid(axis="x", color=C["grid"], lw=0.6)

    save_fig(fig, "figS3_sensitivity_forest_matrix")


def main() -> None:
    print("Cleaning previous figures and rendering 7 uniform publication figures (400 DPI PNG + vector PDF)...")
    clean_all_previous_figures()
    df_mun = pd.read_csv(RES_DIR / "table_municipal308_master_and_counterfactuals.csv")
    df_uls = pd.read_csv(RES_DIR / "table1_uls41_master_and_counterfactuals.csv")
    dlnm_df = pd.read_csv(RES_DIR / "stage1b_national_strata_dlnm.csv")
    res = json.loads((RES_DIR / "hearth_ecological_spatial_counterfactuals.json").read_text(encoding="utf-8"))
    gdf_mun = gpd.read_file(PROC_DIR / "municipalities_308_boundaries.geojson")
    gdf_uls = gpd.read_file(PROC_DIR / "uls_41_boundaries.geojson")

    build_fig1(df_mun, res)
    build_fig2(df_mun, gdf_mun, res)
    build_fig3(res)
    build_fig4(df_mun, dlnm_df, res)
    build_figS1(df_uls, gdf_uls, res)
    build_figS2(df_mun, df_uls, res)
    build_figS3(res)
    print("All 7 uniform publication figures generated cleanly.")


if __name__ == "__main__":
    main()
