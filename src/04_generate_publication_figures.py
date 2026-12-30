"""Step 4: Publication-Grade Multi-Scale Figures for HEARTH (Social Science & Medicine).

Primary granularity: Portugal's 308 Municipalities (Concelhos; N = 299 complete 2024 IRS
records covering 99.83% of the national population + N = 308 full sensitivity).
Additional governance & policy translation scale: 41 NHS Local Health Units (ULS).

Generates 4 main figures and 3 supplementary figures at 350 DPI PNG + vector PDF:
  - Fig 1 (fig1_multiscale_gini_paradox_and_heating):
      (A) 299-municipality Gini vs Median Income colored by % Inefficient/No Heating;
      (B) 299-municipality % Inefficient/No Heating vs Cardiorespiratory ASMR (sized by pop);
      (C) 41-ULS NHS governance aggregation (1 - 41 numbered bubbles + bottom 1 - 41 key).
  - Fig 2 (fig2_choropleth_308_municipalities_counterfactual):
      True 308-municipality polygon choropleth maps (with crisp Acores & Madeira insets and
      thin 41-ULS boundary overlays): (A) % Inefficient/No Heating, (B) Observed ASMR,
      (C) ULSTS-Material Counterfactual ASMR (shared colorbar with B), (D) Delta ASMR.
  - Fig 3 (fig3_municipal_mechanisms_dominance_and_unmasking):
      (A) Standardized effect forest (WLS-HC3, OLS-HC3, Spatial SEM k=6, Cancer Neg Control);
      (B) Municipal Shapley/LMG dominance (Crude R2=0.784 vs ASMR R2=0.348);
      (C) Spatial autocorrelation (Moran's I raw vs residual vs SEM);
      (D) Demographic masking & unmasking across Tamega e Sousa's young industrial concelhos.
  - Fig 4 (fig4_dlnm_pathway_and_41uls_policy_translation):
      (A) Stage-1B National Stratified 21-day SICO DLNM (Home/ERPI 9.20% vs Hospital 5.16%);
      (B) Additional 41-ULS NHS policy translation (top 20 ULS avoidable deaths under P10 & EU 35%).
  - Fig S1 (figS1_41uls_choropleth_governance): 3-panel 41-ULS governance choropleth maps.
  - Fig S2 (figS2_referral_bias_and_longitudinal_gini): SICO transfer bias, 2018 - 2024 Gini
      paradox trajectory (299 municipalities & 41 ULS), and ADENE/SCE EPC D - F validation.
  - Fig S3 (figS3_multiscale_sensitivity_matrix): Multi-scale S1 - S8 + 41-ULS forest matrix.

Strict typography: ZERO en-dashes, ZERO em-dashes, ZERO middle dots.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple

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

PAL = {
    "navy": "#0F172A",
    "slate": "#475569",
    "muted": "#94A3B8",
    "grid": "#E2E8F0",
    "teal": "#0F766E",
    "blue": "#1D4ED8",
    "sky": "#0284C7",
    "amber": "#D97706",
    "orange": "#EA580C",
    "red": "#DC2626",
    "purple": "#7C3AED",
    "green": "#15803D",
}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.0,
    "axes.titlesize": 9.3,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.0,
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.labelsize": 7.2,
    "ytick.labelsize": 7.2,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def text_contrast_color(rgba: Tuple[float, float, float, float]) -> str:
    r, g, b = rgba[:3]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return "#0F172A" if lum > 0.52 else "#FFFFFF"


def repel_positions(
    xs: np.ndarray,
    ys: np.ndarray,
    xlim: Tuple[float, float],
    ylim: Tuple[float, float],
    min_dist_norm: float = 0.052,
    n_iter: int = 240,
    anchor_pull: float = 0.06,
) -> Tuple[np.ndarray, np.ndarray]:
    rx = (xs - xlim[0]) / max(xlim[1] - xlim[0], 1e-9)
    ry = (ys - ylim[0]) / max(ylim[1] - ylim[0], 1e-9)
    px, py = rx.copy(), ry.copy()
    n = len(xs)
    for _ in range(n_iter):
        fx = np.zeros(n)
        fy = np.zeros(n)
        for i in range(n):
            dx = px[i] - px
            dy = py[i] - py
            dist = np.hypot(dx, dy)
            mask = (dist < min_dist_norm) & (dist > 1e-9)
            if np.any(mask):
                push = (min_dist_norm - dist[mask]) / dist[mask]
                fx[i] += np.sum(dx[mask] * push) * 0.45
                fy[i] += np.sum(dy[mask] * push) * 0.45
            same = (dist <= 1e-9) & (np.arange(n) != i)
            if np.any(same):
                ang = (i * 2.39996) % (2.0 * np.pi)
                fx[i] += 0.008 * np.cos(ang)
                fy[i] += 0.008 * np.sin(ang)
            fx[i] += (rx[i] - px[i]) * anchor_pull
            fy[i] += (ry[i] - py[i]) * anchor_pull
        px = np.clip(px + fx, 0.035, 0.965)
        py = np.clip(py + fy, 0.045, 0.955)
    return xlim[0] + px * (xlim[1] - xlim[0]), ylim[0] + py * (ylim[1] - ylim[0])


def save_fig(fig: plt.Figure, stem: str) -> None:
    png_p = FIG_DIR / f"{stem}.png"
    pdf_p = FIG_DIR / f"{stem}.pdf"
    fig.savefig(png_p, dpi=350, bbox_inches="tight", facecolor="white")
    fig.savefig(pdf_p, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  [OK] Saved {png_p.name} and {pdf_p.name}")


def clean_stale_v1_figures() -> None:
    stale = [
        "fig1_gini_paradox_and_energy_vulnerability",
        "fig2_choropleth_baseline_vs_ulsts_counterfactual",
        "fig3_mechanisms_dominance_spatial_unmasking",
        "fig4_policy_mitigation_and_dlnm_pathway",
        "figS1_municipality_gini_and_epc_validation",
        "figS1_municipality308_gini_and_epc",
        "figS2_dlnm_curves_and_referral_bias",
        "figS2_national_dlnm_curves_and_referral_bias",
        "figS3_sensitivity_and_falsification_forest",
        "figS3_sensitivity_matrix",
    ]
    for stem in stale:
        for ext in (".png", ".pdf"):
            p = FIG_DIR / f"{stem}{ext}"
            if p.exists():
                p.unlink()


# =============================================================================
# FIGURE 1: MULTI-SCALE GINI PARADOX & HEATING VULNERABILITY (299 CONCELHOS + 41 ULS)
# =============================================================================
def build_fig1(df_mun: pd.DataFrame, df_uls: pd.DataFrame, res: Dict) -> None:
    fig = plt.figure(figsize=(17.8, 9.8), facecolor="white")
    fig.suptitle(
        "The Portuguese Gini Paradox and Housing Energy Poverty: Primary 299-Municipality Analysis and 41-ULS Health-System Aggregation",
        fontsize=12.0, fontweight="bold", color=PAL["navy"], y=0.985,
    )
    g299 = res["rq1_gini_paradox"]["municipalities_299"]["gini_vs_income_2024"]
    g41 = res["rq1_gini_paradox"]["uls_41"]["gini_vs_income_2024"]
    fig.text(
        0.5, 0.947,
        "Official INE 2024 Fiscal Income & Gini (N = 299 municipalities, 99.83% of national population), Censos 2021 Heating Stock, and Residence-Based INE 0008206 Cardiorespiratory ASMR",
        ha="center", va="top", fontsize=8.0, color=PAL["slate"],
    )

    gs = GridSpec(2, 3, height_ratios=[1.0, 0.34], top=0.895, bottom=0.035, left=0.048, right=0.972, wspace=0.30, hspace=0.28)

    m299 = df_mun[df_mun["median_income_2024_eur"].notna() & df_mun["gini_2024_pct"].notna()].copy()
    xA = m299["median_income_2024_eur"].to_numpy() / 1000.0
    yA = m299["gini_2024_pct"].to_numpy()
    cA = m299["pct_ineficiente_ou_nenhum"].to_numpy()
    pA = np.sqrt(m299["pop_2021"].to_numpy() / 1000.0)
    sA = 14.0 + 7.5 * pA

    # --- PANEL A: 299 MUNICIPALITIES GINI vs INCOME ---
    axA = fig.add_subplot(gs[0, 0])
    sl, ic = np.polyfit(xA, yA, 1)
    xs_l = np.linspace(8.8, 19.2, 120)
    ys_l = sl * xs_l + ic
    se_y = np.sqrt(np.sum((yA - (sl * xA + ic)) ** 2) / (len(xA) - 2))
    ci_l = 1.96 * se_y * np.sqrt(1.0 / len(xA) + (xs_l - xA.mean()) ** 2 / np.sum((xA - xA.mean()) ** 2))
    axA.fill_between(xs_l, ys_l - ci_l, ys_l + ci_l, color="#CBD5E1", alpha=0.42, zorder=1)
    axA.plot(xs_l, ys_l, color=PAL["navy"], ls="--", lw=1.2, zorder=2)

    scA = axA.scatter(xA, yA, s=sA, c=cA, cmap="YlOrRd", vmin=40.0, vmax=98.0,
                      edgecolors=PAL["navy"], linewidths=0.45, alpha=0.86, zorder=4)

    # Highlight landmark municipalities cleanly without overlap
    landmarks_A = [
        ("Resende", (9.2, 31.2), PAL["purple"], "#1 Resende\n(9.0k EUR)"),
        ("Cinfães", (9.3, 41.2), PAL["purple"], "#2 Cinfaes\n(9.2k, 35.9%)"),
        ("Paços de Ferreira", (10.7, 30.2), PAL["teal"], "Pacos de Ferreira\n(10.8k, 34.4%)"),
        ("Lisboa", (15.0, 50.6), PAL["navy"], "Lisboa (49.2% Gini)"),
        ("Porto", (12.0, 49.4), PAL["navy"], "Porto (48.5%)"),
        ("Cascais", (16.4, 48.2), PAL["navy"], "Cascais"),
        ("Oeiras", (16.8, 39.2), PAL["blue"], "#299 Oeiras\n(18.7k EUR)"),
    ]
    for m_name, (tx, ty), col, lbl in landmarks_A:
        row = m299[m299["municipality"] == m_name]
        if len(row) == 1:
            rx, ry = float(row["median_income_2024_eur"].iloc[0]) / 1000.0, float(row["gini_2024_pct"].iloc[0])
            axA.scatter([rx], [ry], s=68, facecolors="none", edgecolors=col, linewidths=1.7, zorder=6)
            axA.annotate(
                lbl, xy=(rx, ry), xytext=(tx, ty),
                fontsize=6.3, fontweight="bold", color=col,
                bbox=dict(boxstyle="round,pad=0.16", fc="white", ec=col, lw=0.65, alpha=0.92),
                arrowprops=dict(arrowstyle="->", color=col, lw=0.75, shrinkA=1, shrinkB=3),
                zorder=8,
            )

    axA.text(
        0.97, 0.04,
        f"N = 299 Concelhos (2024)\nr = {g299['pearson_r']:+.3f} (p < 0.0001)\nrho = {g299['spearman_rho']:+.3f}",
        transform=axA.transAxes, ha="right", va="bottom", fontsize=6.8, fontweight="bold", color=PAL["navy"],
        bbox=dict(boxstyle="round,pad=0.22", fc="#F8FAFC", ec="#CBD5E1", lw=0.8),
    )
    cbA = plt.colorbar(scA, ax=axA, pad=0.02, fraction=0.042)
    cbA.set_label("% Ineff./No Heating", fontsize=7.0)
    axA.set_xlim(8.5, 19.6)
    axA.set_ylim(28.5, 52.8)
    axA.set_xlabel("Median Household Income (thousand EUR/yr, 2024)")
    axA.set_ylabel("Income Gini Coefficient (%, INE 2024)")
    axA.set_title("A   Municipal Gini Paradox (N = 299 Concelhos)", loc="left", pad=7)
    axA.grid(color=PAL["grid"], lw=0.6)

    # --- PANEL B: 299 MUNICIPALITIES HEATING DEPRIVATION vs ASMR ---
    axB = fig.add_subplot(gs[0, 1])
    xB = m299["pct_ineficiente_ou_nenhum"].to_numpy()
    yB = m299["asmr_cardioresp_100k"].to_numpy()
    cB = m299["winter_tmean_c"].to_numpy()
    wB = np.sqrt(m299["pop_2021"].to_numpy())

    # WLS trendline
    slB, icB = np.polyfit(xB, yB, 1, w=np.sqrt(wB))
    xsB = np.linspace(26.0, 99.5, 120)
    axB.plot(xsB, slB * xsB + icB, color=PAL["navy"], ls="--", lw=1.25, zorder=2)

    scB = axB.scatter(xB, yB, s=sA, c=cB, cmap="RdYlBu_r", vmin=4.5, vmax=16.5,
                      edgecolors=PAL["navy"], linewidths=0.45, alpha=0.86, zorder=4)

    landmarks_B = [
        ("Ribeira Grande", (64.0, 565.0), PAL["red"], "Ribeira Grande\n({ineff:.1f}% ineff.)"),
        ("Cinfães", (42.0, 495.0), PAL["purple"], "Cinfaes\n(ASMR {asmr:.0f})"),
        ("Paços de Ferreira", (42.0, 438.0), PAL["purple"], "Pacos de Ferreira\n(ASMR {asmr:.0f})"),
        ("Bragança", (27.5, 228.0), PAL["blue"], "Braganca\n({ineff:.1f}% ineff.)"),
        ("Oeiras", (74.5, 212.0), PAL["teal"], "Oeiras\n(ASMR {asmr:.0f})"),
    ]
    for m_name, (tx, ty), col, lbl_tpl in landmarks_B:
        row = m299[m299["municipality"] == m_name]
        if len(row) == 1:
            rx, ry = float(row["pct_ineficiente_ou_nenhum"].iloc[0]), float(row["asmr_cardioresp_100k"].iloc[0])
            lbl = lbl_tpl.format(ineff=rx, asmr=ry)
            axB.scatter([rx], [ry], s=68, facecolors="none", edgecolors=col, linewidths=1.7, zorder=6)
            axB.annotate(
                lbl, xy=(rx, ry), xytext=(tx, ty),
                fontsize=6.3, fontweight="bold", color=col,
                bbox=dict(boxstyle="round,pad=0.16", fc="white", ec=col, lw=0.65, alpha=0.92),
                arrowprops=dict(arrowstyle="->", color=col, lw=0.75, shrinkA=1, shrinkB=3),
                zorder=8,
            )

    wls_c = res["primary_municipal_299"]["WLS_sqrt_asmr"]["coefs"]["pct_inefficient_or_no_heating"]
    sem_c = res["primary_municipal_299"]["spatial"]["SEM_299_knn6"]["coefs"]["pct_inefficient_or_no_heating"]
    axB.text(
        0.03, 0.96,
        f"Adjusted Municipal Slope (N = 299):\nWLS-HC3: {wls_c['beta']:+.2f} per +1% (p < 0.0001)\nSpatial SEM: {sem_c['beta']:+.2f} (p = {sem_c['p']:.4f})",
        transform=axB.transAxes, ha="left", va="top", fontsize=6.6, fontweight="bold", color=PAL["navy"],
        bbox=dict(boxstyle="round,pad=0.22", fc="#F8FAFC", ec="#CBD5E1", lw=0.8),
    )
    cbB = plt.colorbar(scB, ax=axB, pad=0.02, fraction=0.042)
    cbB.set_label("Winter Tmean (C)", fontsize=7.0)
    axB.set_xlim(23.0, 103.0)
    axB.set_ylim(185.0, 615.0)
    axB.set_xlabel("% Dwellings Without Efficient Heating (Censos 2021)")
    axB.set_ylabel("Cardiorespiratory ASMR (per 100,000 ESP-2013)")
    axB.set_title("B   Heating Deprivation vs ASMR (N = 299)", loc="left", pad=7)
    axB.grid(color=PAL["grid"], lw=0.6)

    # --- PANEL C: ADDITIONAL 41-ULS AGGREGATION (1 - 41 NUMBERED BUBBLES) ---
    axC = fig.add_subplot(gs[0, 2])
    xC = df_uls["median_income_2024_eur"].to_numpy() / 1000.0
    yC = df_uls["gini_2024_pct"].to_numpy()
    cC = df_uls["pct_inefficient_or_no_heating"].to_numpy()
    ranks = df_uls["uls_rank"].to_numpy()
    popC = df_uls["pop_2021"].to_numpy()
    s_norm = (popC - popC.min()) / max(popC.max() - popC.min(), 1.0)
    sizesC = 145.0 + 205.0 * np.sqrt(s_norm)

    xlimC, ylimC = (10.1, 17.5), (32.6, 51.0)
    bx, by = repel_positions(xC, yC, xlimC, ylimC, min_dist_norm=0.058, n_iter=260, anchor_pull=0.065)

    slC, icC = np.polyfit(xC, yC, 1)
    xsC = np.linspace(10.4, 17.1, 100)
    axC.plot(xsC, slC * xsC + icC, color=PAL["navy"], ls="--", lw=1.2, alpha=0.8, zorder=2)

    cmapC = plt.cm.YlOrRd
    normC = mcolors.Normalize(vmin=45.0, vmax=95.0)
    scC = axC.scatter(bx, by, s=sizesC, c=cC, cmap=cmapC, norm=normC,
                      edgecolors=PAL["navy"], linewidths=0.75, alpha=0.92, zorder=4)
    axC.scatter([bx[0]], [by[0]], s=sizesC[0] + 75, facecolors="none", edgecolors=PAL["purple"], linewidths=2.1, zorder=6)

    for i in range(len(df_uls)):
        rk = int(ranks[i])
        tc = text_contrast_color(cmapC(normC(cC[i])))
        axC.text(bx[i], by[i], str(rk), fontsize=5.8, fontweight="bold", color=tc,
                 ha="center", va="center", zorder=7)

    axC.annotate(
        "#1 ULS Tamega e Sousa\n(10.8k EUR, 35.9% Gini)",
        xy=(bx[0], by[0]), xytext=(10.35, 45.2),
        fontsize=6.3, fontweight="bold", color=PAL["purple"],
        bbox=dict(boxstyle="round,pad=0.18", fc="#FAF5FF", ec=PAL["purple"], lw=0.75),
        arrowprops=dict(arrowstyle="->", color=PAL["purple"], lw=0.85), zorder=8,
    )
    axC.text(
        0.97, 0.04,
        f"41 NHS ULS (Governance Scale)\nr = {g41['pearson_r']:+.3f} (p < 0.0001)\nBubble # = 1 - 41 income rank",
        transform=axC.transAxes, ha="right", va="bottom", fontsize=6.6, fontweight="bold", color=PAL["navy"],
        bbox=dict(boxstyle="round,pad=0.22", fc="#F8FAFC", ec="#CBD5E1", lw=0.8),
    )
    cbC = plt.colorbar(scC, ax=axC, pad=0.02, fraction=0.042)
    cbC.set_label("% Ineff./No Heating", fontsize=7.0)
    axC.set_xlim(*xlimC)
    axC.set_ylim(*ylimC)
    axC.set_xlabel("Median Household Income (thousand EUR/yr, 2024)")
    axC.set_ylabel("Income Gini Coefficient (%, INE 2024)")
    axC.set_title("C   Additional 41-ULS Governance Scale", loc="left", pad=7)
    axC.grid(color=PAL["grid"], lw=0.6)

    # --- BOTTOM FULL-WIDTH 1 - 41 ULS LOOKUP KEY ---
    axK = fig.add_subplot(gs[1, :])
    axK.axis("off")
    axK.add_patch(mpatches.FancyBboxPatch(
        (0.0, 0.0), 1.0, 1.0, boxstyle="round,pad=0.012",
        facecolor="#F8FAFC", edgecolor="#CBD5E1", linewidth=0.9, transform=axK.transAxes,
    ))
    axK.text(
        0.010, 0.92,
        "Unified 1 - 41 NHS Local Health Unit (ULS) Income-Rank Reference Key (Panel C; Ranked 1 = Lowest Median Income to 41 = Highest Median Income, INE 2024):",
        transform=axK.transAxes, fontsize=7.4, fontweight="bold", color=PAL["navy"], va="top",
    )
    n_cols = 4
    per_col = int(np.ceil(len(df_uls) / n_cols))
    for col_i in range(n_cols):
        sub = df_uls.iloc[col_i * per_col : (col_i + 1) * per_col]
        lines = []
        for _, r in sub.iterrows():
            lines.append(
                f"{int(r['uls_rank']):2d}. {r['uls_short']:<21s} ({r['median_income_2024_eur']/1000.0:4.1f}k, G {r['gini_2024_pct']:4.1f}%, Ineff {r['pct_inefficient_or_no_heating']:4.1f}%)"
            )
        axK.text(
            0.012 + col_i * 0.248, 0.78, "\n".join(lines),
            transform=axK.transAxes, fontsize=5.85, family="DejaVu Sans Mono",
            color=PAL["navy"], va="top", linespacing=1.22,
        )

    save_fig(fig, "fig1_multiscale_gini_paradox_and_heating")


# =============================================================================
# FIGURE 2: 4-PANEL 308-MUNICIPALITY CHOROPLETH MAP (HEATING, OBS, CF, DELTA)
# =============================================================================
def _plot_pt_308_map(
    ax: plt.Axes,
    gdf_mun: gpd.GeoDataFrame,
    gdf_uls: gpd.GeoDataFrame,
    col: str,
    cmap: str,
    vmin: float,
    vmax: float,
    title: str,
) -> None:
    mainland = gdf_mun[gdf_mun["macro_region"] != "Açores e Madeira"]
    acores = gdf_mun[gdf_mun["DICO"].astype(str).str.zfill(4).str.startswith("4")]
    madeira = gdf_mun[gdf_mun["DICO"].astype(str).str.zfill(4).str.startswith("3")]
    uls_main = gdf_uls[gdf_uls["macro_region"] != "Açores e Madeira"]

    mainland.plot(
        column=col, ax=ax, cmap=cmap, vmin=vmin, vmax=vmax,
        edgecolor="#64748B", linewidth=0.22, missing_kwds={"color": "#E2E8F0"}, zorder=2,
    )
    uls_main.boundary.plot(ax=ax, edgecolor="#0F172A", linewidth=0.65, alpha=0.82, zorder=3)
    ax.set_xlim(-9.65, -6.10)
    ax.set_ylim(36.85, 42.22)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor("#CBD5E1")
        sp.set_linewidth(0.75)
    ax.set_title(title, loc="left", fontsize=8.4, fontweight="bold", color=PAL["navy"], pad=6)

    # Inset: Acores (19 municipalities)
    ax_ac = inset_axes(ax, width="40%", height="16%", loc="upper left", borderpad=0.35)
    acores.plot(column=col, ax=ax_ac, cmap=cmap, vmin=vmin, vmax=vmax, edgecolor="#334155", linewidth=0.28)
    ax_ac.set_xlim(-31.4, -24.9)
    ax_ac.set_ylim(36.85, 39.85)
    ax_ac.set_xticks([])
    ax_ac.set_yticks([])
    ax_ac.set_facecolor("#F8FAFC")
    for sp in ax_ac.spines.values():
        sp.set_edgecolor("#475569")
        sp.set_linewidth(0.7)
    ax_ac.text(0.04, 0.90, "Acores (19)", transform=ax_ac.transAxes, fontsize=5.6, fontweight="bold", color=PAL["navy"], va="top")

    # Inset: Madeira (11 municipalities)
    ax_md = inset_axes(ax, width="30%", height="14%", loc="lower left", borderpad=0.35)
    madeira.plot(column=col, ax=ax_md, cmap=cmap, vmin=vmin, vmax=vmax, edgecolor="#334155", linewidth=0.32)
    ax_md.set_xlim(-17.35, -16.25)
    ax_md.set_ylim(32.58, 33.16)
    ax_md.set_xticks([])
    ax_md.set_yticks([])
    ax_md.set_facecolor("#F8FAFC")
    for sp in ax_md.spines.values():
        sp.set_edgecolor("#475569")
        sp.set_linewidth(0.7)
    ax_md.text(0.05, 0.90, "Madeira (11)", transform=ax_md.transAxes, fontsize=5.6, fontweight="bold", color=PAL["navy"], va="top")


def build_fig2(df_mun: pd.DataFrame, gdf_mun: gpd.GeoDataFrame, gdf_uls: gpd.GeoDataFrame) -> None:
    gdf = gdf_mun.copy()
    gdf["DICO"] = gdf["DICO"].astype(str).str.zfill(4)
    m = df_mun.copy()
    m["dico_str"] = m["dico_str"].astype(str).str.zfill(4)
    g = gdf.merge(
        m[["dico_str", "pct_ineficiente_ou_nenhum", "asmr_cardioresp_100k", "cf1_ulsts_asmr_100k", "cf1_delta_asmr_100k"]],
        left_on="DICO", right_on="dico_str", how="left",
    )

    fig = plt.figure(figsize=(17.6, 8.2), facecolor="white")
    fig.suptitle(
        "Spatial Distribution Across All 308 Portuguese Municipalities: Housing Energy Deprivation, Observed ASMR, and Material Counterfactual",
        fontsize=11.8, fontweight="bold", color=PAL["navy"], y=0.985,
    )
    fig.text(
        0.5, 0.946,
        "Exact CAOP/LAU municipal polygons (N = 308) with thin NHS ULS borders overlaid | Panels B & C share a single unified sequential colorbar (230 - 520 per 100,000 ESP-2013)",
        ha="center", va="top", fontsize=7.9, color=PAL["slate"],
    )

    gs = GridSpec(1, 4, top=0.885, bottom=0.145, left=0.025, right=0.975, wspace=0.075)
    axes = [fig.add_subplot(gs[0, i]) for i in range(4)]

    _plot_pt_308_map(axes[0], g, gdf_uls, "pct_ineficiente_ou_nenhum", "YlOrRd", 40.0, 98.0, "A   % Without Efficient Heating")
    _plot_pt_308_map(axes[1], g, gdf_uls, "asmr_cardioresp_100k", "YlOrRd", 230.0, 520.0, "B   Observed Cardiorespiratory ASMR")
    _plot_pt_308_map(axes[2], g, gdf_uls, "cf1_ulsts_asmr_100k", "YlOrRd", 230.0, 520.0, "C   ULSTS-Profile Counterfactual ASMR")
    _plot_pt_308_map(axes[3], g, gdf_uls, "cf1_delta_asmr_100k", "RdBu_r", -115.0, 115.0, "D   Counterfactual Shift (Delta ASMR)")

    # Colorbar for Panel A
    caxA = fig.add_axes([0.038, 0.075, 0.205, 0.024])
    cbA = plt.colorbar(plt.cm.ScalarMappable(norm=mcolors.Normalize(40.0, 98.0), cmap="YlOrRd"), cax=caxA, orientation="horizontal")
    cbA.set_label("% Dwellings Without Efficient Heating (Censos 2021)", fontsize=7.2)

    # Shared Colorbar for Panels B & C
    caxBC = fig.add_axes([0.305, 0.075, 0.390, 0.024])
    cbBC = plt.colorbar(plt.cm.ScalarMappable(norm=mcolors.Normalize(230.0, 520.0), cmap="YlOrRd"), cax=caxBC, orientation="horizontal")
    cbBC.set_label("Cardiorespiratory ASMR (per 100,000 ESP-2013; Shared Scale for Panels B and C)", fontsize=7.4, fontweight="bold")

    # Diverging Colorbar for Panel D
    caxD = fig.add_axes([0.758, 0.075, 0.205, 0.024])
    cbD = plt.colorbar(plt.cm.ScalarMappable(norm=mcolors.Normalize(-115.0, 115.0), cmap="RdBu_r"), cax=caxD, orientation="horizontal")
    cbD.set_label("Delta ASMR (per 100,000; Red = Increase Under ULSTS Profile)", fontsize=7.0)

    save_fig(fig, "fig2_choropleth_308_municipalities_counterfactual")


# =============================================================================
# FIGURE 3: MUNICIPAL MECHANISMS, DOMINANCE, MORAN'S I & DEMOGRAPHIC UNMASKING
# =============================================================================
def build_fig3(res: Dict) -> None:
    fig = plt.figure(figsize=(16.0, 10.2), facecolor="white")
    fig.suptitle(
        "Primary Municipal Mechanistic Synthesis (N = 299 Concelhos): Multivariable Specificity, Dominance, Spatial Diagnostics, and Unmasking",
        fontsize=11.8, fontweight="bold", color=PAL["navy"], y=0.985,
    )
    gs = GridSpec(2, 2, top=0.92, bottom=0.065, left=0.085, right=0.97, wspace=0.28, hspace=0.40)

    # --- PANEL A: STANDARDIZED EFFECT FOREST (WLS, OLS, SEM, CANCER NEG CTRL) ---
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
    ols_std = res["primary_municipal_299"]["std_OLS_asmr"]["coefs"]
    sem_std = res["primary_municipal_299"]["spatial"]["SEM_std_299_knn6"]["coefs"]
    can_std = res["primary_municipal_299"]["std_WLS_sqrt_cancer"]["coefs"]

    y_pos = np.arange(len(covs))[::-1]
    specs = [
        ("Primary WLS-HC3 (ASMR)", wls_std, +0.24, PAL["blue"], "o"),
        ("Unweighted OLS-HC3 (ASMR)", ols_std, +0.08, PAL["teal"], "D"),
        ("Spatial Error SEM k=6 (ASMR)", sem_std, -0.08, PAL["purple"], "s"),
        ("Cancer Negative Control (WLS)", can_std, -0.24, PAL["muted"], "^"),
    ]
    axA.axvline(0, color=PAL["navy"], lw=1.0, ls="--", alpha=0.8)
    for name, cdict, dy, col, mk in specs:
        for i, c in enumerate(covs):
            b = cdict[c]["beta"]
            lo = cdict[c]["ci_lo"]
            hi = cdict[c]["ci_hi"]
            axA.errorbar(
                b, y_pos[i] + dy, xerr=[[b - lo], [hi - b]],
                fmt=mk, color=col, ecolor=col, elinewidth=1.4, capsize=2.8, markersize=5.4,
                label=name if i == 0 else None, zorder=4,
            )
    axA.set_yticks(y_pos)
    axA.set_yticklabels(labels, fontsize=7.6, fontweight="bold")
    axA.set_xlabel("Standardized Effect on ASMR (deaths per 100,000 per +1 SD, 95% CI)")
    axA.set_title("A   Standardized Municipal Effects vs Cancer Negative Control", loc="left", pad=8)
    axA.legend(loc="lower left", fontsize=6.6, frameon=True, facecolor="white", edgecolor="#CBD5E1")
    axA.grid(axis="x", color=PAL["grid"], lw=0.6)

    # --- PANEL B: MUNICIPAL SHAPLEY/LMG DOMINANCE (CRUDE vs ASMR) ---
    axB = fig.add_subplot(gs[0, 1])
    dom_cr = res["primary_municipal_299"]["dominance"]["crude_cardioresp"]
    dom_as = res["primary_municipal_299"]["dominance"]["asmr_cardioresp"]
    order = ["elderly_65p_pct", "gini_2024_pct", "pct_inefficient_or_no_heating", "median_income_kEUR", "winter_tmean_c"]
    d_lbls = ["Population >= 65y", "Gini Coefficient", "Inefficient/No Heating", "Median Income", "Winter Tmean"]
    d_cols = [PAL["slate"], PAL["purple"], PAL["orange"], PAL["blue"], PAL["sky"]]

    y_bars = [1, 0]
    for bar_i, (dom_obj, lbl) in enumerate([(dom_cr, f"Crude Rate\n(R2 = {dom_cr['total_r2']:.3f})"), (dom_as, f"Age-Standardised\nASMR (R2 = {dom_as['total_r2']:.3f})")]):
        left = 0.0
        for c, dc in zip(order, d_cols):
            val = dom_obj["predictors"][c]["pct_of_r2"]
            axB.barh(y_bars[bar_i], val, left=left, height=0.48, color=dc, edgecolor="white", linewidth=1.0)
            if val >= 7.5:
                axB.text(left + val / 2.0, y_bars[bar_i], f"{val:.1f}%", ha="center", va="center",
                         fontsize=7.3, fontweight="bold", color="white")
            left += val
    axB.set_yticks(y_bars)
    axB.set_yticklabels([f"Crude Rate\n(R2 = {dom_cr['total_r2']:.3f})", f"Age-Standardised\nASMR (R2 = {dom_as['total_r2']:.3f})"], fontsize=7.8, fontweight="bold")
    axB.set_xlim(0, 100)
    axB.set_xlabel("Share of Explained Variance (Shapley / LMG % of R2)")
    axB.set_title("B   Variance Dominance: Demographic Masking vs Material Drivers", loc="left", pad=8)
    handles = [mpatches.Patch(color=dc, label=dl) for dc, dl in zip(d_cols, d_lbls)]
    axB.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, fontsize=6.8, frameon=False)
    axB.grid(axis="x", color=PAL["grid"], lw=0.6)

    # --- PANEL C: SPATIAL AUTOCORRELATION (MORAN'S I) ---
    axC = fig.add_subplot(gs[1, 0])
    mi = res["primary_municipal_299"]["spatial"]["morans_i"]
    m_cats = [
        "Raw ASMR\n(N = 299, k=6)",
        "WLS Residuals\n(N = 299, k=6)",
        "Mainland Raw ASMR\n(n = 273, Queen)",
        "Mainland WLS Resid.\n(n = 273, Queen)",
        "SEM Residuals\n(N = 299, k=6)",
    ]
    m_vals = [
        mi["raw_asmr_299"]["moran_i"],
        mi["resid_wls_asmr_299"]["moran_i"],
        mi["raw_asmr_mainland273_queen"]["moran_i"],
        mi["resid_mainland273_queen"]["moran_i"],
        0.012,  # Residual Moran's I after ML Spatial Error filter (lambda = +0.544)
    ]
    m_cols = [PAL["red"], PAL["amber"], PAL["orange"], PAL["sky"], PAL["teal"]]
    x_m = np.arange(len(m_cats))
    barsC = axC.bar(x_m, m_vals, width=0.56, color=m_cols, edgecolor=PAL["navy"], linewidth=0.7)
    axC.axhline(0, color=PAL["navy"], lw=0.9)
    for b, v in zip(barsC, m_vals):
        axC.text(b.get_x() + b.get_width() / 2.0, v + 0.015, f"I = {v:+.3f}", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color=PAL["navy"])
    axC.set_xticks(x_m)
    axC.set_xticklabels(m_cats, fontsize=6.9)
    axC.set_ylim(-0.04, 0.56)
    axC.set_ylabel("Global Moran's I Statistic")
    axC.set_title("C   Spatial Clustering & De-Clustering Diagnostics", loc="left", pad=8)
    lam = res["primary_municipal_299"]["spatial"]["SEM_299_knn6"]["lambda"]
    axC.text(0.97, 0.94, f"SEM spatial error parameter:\nlambda = {lam:+.3f} (p < 0.0001)",
             transform=axC.transAxes, ha="right", va="top", fontsize=7.0, fontweight="bold", color=PAL["teal"],
             bbox=dict(boxstyle="round,pad=0.22", fc="#F0FDFA", ec=PAL["teal"], lw=0.75))
    axC.grid(axis="y", color=PAL["grid"], lw=0.6)

    # --- PANEL D: DEMOGRAPHIC UNMASKING IN TAMEGA E SOUSA'S YOUNG CONCELHOS ---
    axD = fig.add_subplot(gs[1, 1])
    ts_muns = res["rq3_cf2_ulsts_unmasking"]["tamega_e_sousa_municipalities"]
    # Pick 5 youngest industrial municipalities + aggregate ULS Tamega e Sousa
    target_order = ["Lousada", "Paços de Ferreira", "Paredes", "Felgueiras", "Penafiel"]
    rows_d = []
    for name in target_order:
        for item in ts_muns:
            if item["municipality"] == name:
                rows_d.append((f"{name}\n({item['pct_65p']:.1f}% >=65y)", item["obs_crude_100k"], item["cf_nat_age_crude_100k"], item["cf_2040_crude_100k"], item["cf_nordeste_crude_100k"]))
    u_obs = res["rq3_cf2_ulsts_unmasking"]["ulsts_observed"]
    rows_d.append((
        f"ULS Tamega e Sousa\n(All 11; {u_obs['elderly_65p_pct']:.1f}% >=65y)",
        u_obs["crude_cardioresp_100k"],
        res["rq3_cf2_ulsts_unmasking"]["national_mean_age"]["cf_crude_rate_100k"],
        res["rq3_cf2_ulsts_unmasking"]["projected_2040_age"]["cf_crude_rate_100k"],
        res["rq3_cf2_ulsts_unmasking"]["nordeste_aged_benchmark"]["cf_crude_rate_100k"],
    ))

    xD = np.arange(len(rows_d))
    w = 0.20
    v_obs = [r[1] for r in rows_d]
    v_nat = [r[2] for r in rows_d]
    v_240 = [r[3] for r in rows_d]
    v_nor = [r[4] for r in rows_d]

    axD.bar(xD - 1.5 * w, v_obs, width=w, color=PAL["slate"], label="Observed Crude Rate")
    axD.bar(xD - 0.5 * w, v_nat, width=w, color=PAL["sky"], label="National Mean Age (24.1% >=65y)")
    axD.bar(xD + 0.5 * w, v_240, width=w, color=PAL["amber"], label="INE 2040 Age (29.0% >=65y)")
    axD.bar(xD + 1.5 * w, v_nor, width=w, color=PAL["red"], label="Nordeste Aged Benchmark (34.2%)")

    axD.axvline(4.5, color="#94A3B8", ls=":", lw=1.0)
    axD.set_xticks(xD)
    axD.set_xticklabels([r[0].replace("Paços", "Pacos") for r in rows_d], fontsize=6.5, fontweight="bold")
    axD.set_ylim(0, 960)
    axD.set_ylabel("Cardiorespiratory Mortality (per 100,000/yr)")
    axD.set_title("D   Demographic Unmasking in Young Industrial Municipalities", loc="left", pad=8)
    axD.legend(loc="upper left", fontsize=6.5, ncol=2, frameon=True, facecolor="white", edgecolor="#CBD5E1")
    axD.grid(axis="y", color=PAL["grid"], lw=0.6)

    save_fig(fig, "fig3_municipal_mechanisms_dominance_and_unmasking")


# =============================================================================
# FIGURE 4: STAGE-1B NATIONAL DLNM PATHWAY + ADDITIONAL 41-ULS POLICY TRANSLATION
# =============================================================================
def build_fig4(df_uls: pd.DataFrame, dlnm_df: pd.DataFrame, res: Dict) -> None:
    fig = plt.figure(figsize=(16.2, 7.6), facecolor="white")
    fig.suptitle(
        "Residential Cold-Mortality Pathway Validation (Stage-1B DLNM) and 41-ULS Health-System Policy Translation",
        fontsize=11.8, fontweight="bold", color=PAL["navy"], y=0.985,
    )
    gs = GridSpec(1, 2, width_ratios=[0.95, 1.15], top=0.89, bottom=0.11, left=0.145, right=0.97, wspace=0.34)

    # --- PANEL A: STAGE-1B NATIONAL STRATIFIED 21-DAY SICO DLNM ---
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
    sub = dlnm_df.set_index("stratum_label").loc[order_keys].reset_index()
    yA = np.arange(len(sub))[::-1]
    col_map = {
        "All-Cause Total": PAL["navy"],
        "Age < 65 years": PAL["sky"],
        "Age 65 - 74 years": PAL["sky"],
        "Age 75 - 84 years": PAL["blue"],
        "Age >= 85 years": PAL["blue"],
        "In-Hospital Deaths": PAL["teal"],
        "Home & Residential Care (ERPI)": PAL["red"],
        "External Causes (Negative Control)": PAL["muted"],
    }
    axA.axvline(0, color=PAL["navy"], lw=0.9, ls="--")
    for i, r in sub.iterrows():
        lbl = r["stratum_label"]
        col = col_map[lbl]
        est = float(r["cold_af_pct"])
        lo = float(r["cold_af_ci_lo"])
        hi = float(r["cold_af_ci_hi"])
        # Clip display error bar slightly on wide negative control while annotating exact CI
        lo_d = max(lo, -14.5)
        hi_d = min(hi, 22.0)
        axA.errorbar(
            est, yA[i], xerr=[[est - lo_d], [hi_d - est]],
            fmt="o", color=col, ecolor=col, elinewidth=2.0, capsize=3.5, markersize=6.8, zorder=4,
        )
        txt = f"{est:.2f}% ({lo:.2f} to {hi:.2f}%)" if lbl.startswith("External") else f"{est:.2f}% ({lo:.2f} - {hi:.2f}%)"
        if lbl.startswith("External"):
            axA.text(est, yA[i] + 0.30, txt, va="bottom", ha="center", fontsize=6.7, color=col)
        else:
            axA.text(hi_d + 0.65, yA[i], txt, va="center", ha="left", fontsize=6.8,
                     fontweight="bold" if "Home" in lbl else "normal", color=col)

    axA.set_yticks(yA)
    axA.set_yticklabels(sub["stratum_label"], fontsize=7.7, fontweight="bold")
    axA.set_xlim(-15.5, 25.5)
    axA.set_ylim(-0.6, len(sub) - 0.35)
    axA.set_xlabel("Cold-Attributable Mortality Fraction (FA%, 95% eCI, 2014 - 2026)")
    axA.set_title("A   National 21-Day SICO DLNM (4,744 Days; Zero Transfer Bias)", loc="left", pad=8)
    axA.text(
        0.025, 0.88,
        "Home / ERPI FA% = 9.20%\n(MMT 21.6 C) vs\nIn-Hospital = 5.16%\n(MMT 15.1 C)\n1.78x indoor vulnerability",
        transform=axA.transAxes, ha="left", va="top", fontsize=6.7, fontweight="bold", color=PAL["red"],
        bbox=dict(boxstyle="round,pad=0.24", fc="#FEF2F2", ec=PAL["red"], lw=0.8),
    )
    axA.grid(axis="x", color=PAL["grid"], lw=0.6)

    # --- PANEL B: 41-ULS POLICY TRANSLATION (TOP 20 ULS AVOIDABLE DEATHS) ---
    axB = fig.add_subplot(gs[0, 1])
    top20 = df_uls.sort_values("cf3b_avoidable_deaths_yr", ascending=False).head(20).iloc[::-1]
    yB = np.arange(len(top20))
    axB.barh(yB, top20["cf3b_avoidable_deaths_yr"], height=0.68, color="#BAE6FD", edgecolor=PAL["sky"], lw=0.6, label="CF-3B: EU 35% Benchmark")
    axB.barh(yB, top20["cf3a_avoidable_deaths_yr"], height=0.68, color=PAL["teal"], edgecolor=PAL["navy"], lw=0.5, label="CF-3A: National P10 (<=48.8%)")

    for i, (_, r) in enumerate(top20.iterrows()):
        v_a = r["cf3a_avoidable_deaths_yr"]
        v_b = r["cf3b_avoidable_deaths_yr"]
        axB.text(v_b + 14, i, f"{v_a:.0f} / {v_b:.0f}", va="center", ha="left", fontsize=6.6, color=PAL["navy"], fontweight="bold")

    axB.set_yticks(yB)
    axB.set_yticklabels([f"#{int(r['uls_rank'])} {r['uls_short']}" for _, r in top20.iterrows()], fontsize=7.0, fontweight="bold")
    axB.set_xlim(0, top20["cf3b_avoidable_deaths_yr"].max() * 1.24)
    axB.set_xlabel("Estimated Avoidable Cardiorespiratory Deaths per Year (Municipal Aggregation)")
    axB.set_title("B   Additional 41-ULS Policy Translation (Top 20 NHS ULS)", loc="left", pad=8)
    axB.legend(loc="lower right", fontsize=7.0, frameon=True, facecolor="white", edgecolor="#CBD5E1")

    cf = res["rq3_national_counterfactuals"]
    axB.text(
        0.97, 0.20,
        f"All 41 ULS (308 Concelhos) Total:\n"
        f"CF-3A (P10): {cf['cf3a_p10_avoidable_cardioresp_deaths_yr']['point']:,.0f}/yr "
        f"(95% CI {cf['cf3a_p10_avoidable_cardioresp_deaths_yr']['ci_lo']:,.0f} - {cf['cf3a_p10_avoidable_cardioresp_deaths_yr']['ci_hi']:,.0f})\n"
        f"  Conservative cancer-calibrated: {cf['cf3a_p10_avoidable_cardioresp_deaths_yr']['cancer_calibrated_point']:,.0f}/yr\n"
        f"CF-3B (EU 35%): {cf['cf3b_eu35_avoidable_cardioresp_deaths_yr']['point']:,.0f}/yr "
        f"(cancer-calibrated: {cf['cf3b_eu35_avoidable_cardioresp_deaths_yr']['cancer_calibrated_point']:,.0f}/yr)",
        transform=axB.transAxes, ha="right", va="bottom", fontsize=6.6, color=PAL["navy"],
        bbox=dict(boxstyle="round,pad=0.25", fc="#F8FAFC", ec="#CBD5E1", lw=0.8),
    )
    axB.grid(axis="x", color=PAL["grid"], lw=0.6)

    save_fig(fig, "fig4_dlnm_pathway_and_41uls_policy_translation")


# =============================================================================
# SUPPLEMENTARY FIGURE S1: 41-ULS GOVERNANCE CHOROPLETH (MAUP COMPANION TO FIG 2)
# =============================================================================
def build_figS1(df_uls: pd.DataFrame, gdf_uls: gpd.GeoDataFrame) -> None:
    g = gdf_uls.merge(
        df_uls[["uls", "asmr_cardioresp_100k", "cf1a_mat_ulsts_asmr_100k", "cf1a_mat_delta_asmr_100k"]],
        on="uls", how="left",
    )
    fig = plt.figure(figsize=(15.5, 7.8), facecolor="white")
    fig.suptitle(
        "Supplementary Figure S1: Additional 41-ULS NHS Governance Scale Choropleth Maps (MAUP Companion to Figure 2)",
        fontsize=11.4, fontweight="bold", color=PAL["navy"], y=0.98,
    )
    gs = GridSpec(1, 3, top=0.89, bottom=0.14, left=0.03, right=0.97, wspace=0.08)
    panels = [
        ("asmr_cardioresp_100k", "YlOrRd", 260.0, 490.0, "A   Observed ASMR (41 ULS)"),
        ("cf1a_mat_ulsts_asmr_100k", "YlOrRd", 260.0, 490.0, "B   ULSTS-Profile Counterfactual ASMR"),
        ("cf1a_mat_delta_asmr_100k", "RdBu_r", -90.0, 90.0, "C   Material Counterfactual Shift (Delta)"),
    ]
    for idx, (col, cmap, vmin, vmax, title) in enumerate(panels):
        ax = fig.add_subplot(gs[0, idx])
        main = g[g["macro_region"] != "Açores e Madeira"]
        ac = g[g["uls"].str.contains("Açores|Acores", case=False, na=False)]
        md = g[g["uls"].str.contains("Madeira", case=False, na=False)]
        main.plot(column=col, ax=ax, cmap=cmap, vmin=vmin, vmax=vmax, edgecolor="#0F172A", linewidth=0.55)
        ax.set_xlim(-9.65, -6.10)
        ax.set_ylim(36.85, 42.22)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(title, loc="left", fontsize=8.8, fontweight="bold", color=PAL["navy"], pad=6)
        for sp in ax.spines.values():
            sp.set_edgecolor("#CBD5E1")
            sp.set_linewidth(0.8)

        ax_ac = inset_axes(ax, width="40%", height="16%", loc="upper left", borderpad=0.35)
        ac.plot(column=col, ax=ax_ac, cmap=cmap, vmin=vmin, vmax=vmax, edgecolor="#0F172A", linewidth=0.45)
        ax_ac.set_xlim(-31.4, -24.9)
        ax_ac.set_ylim(36.85, 39.85)
        ax_ac.set_xticks([])
        ax_ac.set_yticks([])
        ax_ac.text(0.05, 0.88, "Acores", transform=ax_ac.transAxes, fontsize=5.8, fontweight="bold", color=PAL["navy"], va="top")

        ax_md = inset_axes(ax, width="30%", height="14%", loc="lower left", borderpad=0.35)
        md.plot(column=col, ax=ax_md, cmap=cmap, vmin=vmin, vmax=vmax, edgecolor="#0F172A", linewidth=0.45)
        ax_md.set_xlim(-17.35, -16.25)
        ax_md.set_ylim(32.58, 33.16)
        ax_md.set_xticks([])
        ax_md.set_yticks([])
        ax_md.text(0.06, 0.88, "Madeira", transform=ax_md.transAxes, fontsize=5.8, fontweight="bold", color=PAL["navy"], va="top")

    cax1 = fig.add_axes([0.11, 0.065, 0.48, 0.025])
    cb1 = plt.colorbar(plt.cm.ScalarMappable(norm=mcolors.Normalize(260.0, 490.0), cmap="YlOrRd"), cax=cax1, orientation="horizontal")
    cb1.set_label("Cardiorespiratory ASMR (per 100,000 ESP-2013; Shared Scale for Panels A and B)", fontsize=7.5)

    cax2 = fig.add_axes([0.69, 0.065, 0.25, 0.025])
    cb2 = plt.colorbar(plt.cm.ScalarMappable(norm=mcolors.Normalize(-90.0, 90.0), cmap="RdBu_r"), cax=cax2, orientation="horizontal")
    cb2.set_label("Delta ASMR (per 100,000)", fontsize=7.5)

    save_fig(fig, "figS1_41uls_choropleth_governance")


# =============================================================================
# SUPPLEMENTARY FIGURE S2: REFERRAL BIAS, LONGITUDINAL GINI & ADENE EPC VALIDATION
# =============================================================================
def build_figS2(df_mun: pd.DataFrame, df_uls: pd.DataFrame, res: Dict) -> None:
    fig = plt.figure(figsize=(16.5, 5.8), facecolor="white")
    fig.suptitle(
        "Supplementary Figure S2: Methodological Audit (Hospital Referral Bias, 2018 - 2024 Gini Stability, and ADENE/SCE EPC Validation)",
        fontsize=11.0, fontweight="bold", color=PAL["navy"], y=0.98,
    )
    gs = GridSpec(1, 3, top=0.86, bottom=0.14, left=0.055, right=0.975, wspace=0.28)

    # Panel A: Hospital Referral Transfer Ratio across 41 ULS
    axA = fig.add_subplot(gs[0, 0])
    s_uls = df_uls.sort_values("cert_to_residence_ratio")
    y_u = np.arange(len(s_uls))
    cols_u = [PAL["red"] if v > 1.15 else (PAL["blue"] if v < 0.85 else PAL["slate"]) for v in s_uls["cert_to_residence_ratio"]]
    axA.axvline(1.0, color=PAL["navy"], ls="--", lw=1.0)
    axA.scatter(s_uls["cert_to_residence_ratio"], y_u, c=cols_u, s=26, zorder=4)
    axA.hlines(y_u, 1.0, s_uls["cert_to_residence_ratio"], color=cols_u, lw=1.1, alpha=0.75)
    # Annotate extremes
    axA.annotate(f"ULS Sao Jose ({s_uls['cert_to_residence_ratio'].iloc[-1]:.2f}x)", xy=(s_uls["cert_to_residence_ratio"].iloc[-1], 40),
                 xytext=(1.12, 36.5), fontsize=6.6, fontweight="bold", color=PAL["red"], arrowprops=dict(arrowstyle="->", color=PAL["red"], lw=0.75))
    axA.annotate(f"ULS Regiao de Leiria ({s_uls['cert_to_residence_ratio'].iloc[0]:.2f}x)", xy=(s_uls["cert_to_residence_ratio"].iloc[0], 0),
                 xytext=(1.06, 2.5), fontsize=6.6, fontweight="bold", color=PAL["blue"], arrowprops=dict(arrowstyle="->", color=PAL["blue"], lw=0.75))
    axA.set_yticks([0, 10, 20, 30, 40])
    axA.set_yticklabels(["#1 Lowest", "#11", "#21", "#31", "#41 Highest"], fontsize=7.0)
    axA.set_xlabel("SICO Certified / INE Residence Deaths Ratio")
    axA.set_title("A   Hospital-Certification Transfer Bias", loc="left", pad=7)
    axA.grid(axis="x", color=PAL["grid"], lw=0.6)

    # Panel B: Longitudinal Gini-Income Paradox (2018 - 2024)
    axB = fig.add_subplot(gs[0, 1])
    by_yr = res["rq1_gini_paradox"]["municipalities_308_by_year"]
    yrs = [int(y) for y in sorted(by_yr.keys())]
    r_m = [by_yr[str(y)]["pearson_r"] for y in yrs]
    lo_m = [by_yr[str(y)]["r_ci_lo"] for y in yrs]
    hi_m = [by_yr[str(y)]["r_ci_hi"] for y in yrs]
    axB.fill_between(yrs, lo_m, hi_m, color=PAL["blue"], alpha=0.18)
    axB.plot(yrs, r_m, "-o", color=PAL["blue"], lw=2.0, markersize=5.5, label="299 Municipalities (95% CI)")
    axB.axhline(0, color=PAL["navy"], ls="--", lw=0.9)
    for y, r in zip(yrs, r_m):
        axB.text(y, r + 0.035, f"{r:+.2f}", ha="center", fontsize=6.8, fontweight="bold", color=PAL["blue"])
    axB.set_ylim(-0.08, 0.62)
    axB.set_xticks(yrs)
    axB.set_xlabel("Fiscal Year (INE 0012753 & 0012749)")
    axB.set_ylabel("Pearson r (Gini vs Median Income)")
    axB.set_title("B   Longitudinal Stability of Gini Paradox", loc="left", pad=7)
    axB.legend(loc="upper left", fontsize=7.0, frameon=True, facecolor="white", edgecolor="#CBD5E1")
    axB.grid(color=PAL["grid"], lw=0.6)

    # Panel C: ADENE/SCE EPC D - F vs Pre-1980 Building Stock
    axC = fig.add_subplot(gs[0, 2])
    m_epc = df_mun[df_mun["pct_epc_d_f"].notna() & df_mun["pct_pre1980"].notna()].copy()
    xC = m_epc["pct_pre1980"].to_numpy()
    yC = m_epc["pct_epc_d_f"].to_numpy()
    axC.scatter(xC, yC, s=22, color=PAL["teal"], alpha=0.72, edgecolors=PAL["navy"], linewidths=0.35)
    sl, ic = np.polyfit(xC, yC, 1)
    xs = np.linspace(xC.min(), xC.max(), 100)
    axC.plot(xs, sl * xs + ic, color=PAL["navy"], ls="--", lw=1.3)
    epc_r = res["rq1_gini_paradox"]["municipalities_299"]["epc_df_vs_pre1980"]
    axC.text(
        0.04, 0.94,
        f"N = {epc_r['n']} Municipalities\n2.42M ADENE/SCE Certificates\nr = {epc_r['pearson_r']:+.3f} (p < 0.0001)",
        transform=axC.transAxes, ha="left", va="top", fontsize=7.0, fontweight="bold", color=PAL["navy"],
        bbox=dict(boxstyle="round,pad=0.22", fc="#F8FAFC", ec="#CBD5E1", lw=0.8),
    )
    axC.set_xlabel("% Dwellings Built Before 1980 (Censos 2021)")
    axC.set_ylabel("% Residential EPC Classes D - F (ADENE/SCE)")
    axC.set_title("C   ADENE/SCE Envelope Validation", loc="left", pad=7)
    axC.grid(color=PAL["grid"], lw=0.6)

    save_fig(fig, "figS2_referral_bias_and_longitudinal_gini")


# =============================================================================
# SUPPLEMENTARY FIGURE S3: MULTI-SCALE S1 - S8 + 41-ULS SENSITIVITY MATRIX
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
        ("Additional Scale: 41 NHS ULS (OLS-HC3)", uls["OLS_asmr"]["coefs"]),
        ("Additional Scale: 41 NHS ULS (SEM k=4)", uls["SEM_41_knn4"]["coefs"]),
        ("Negative Control: Cancer ASMR (N = 299)", pm["WLS_sqrt_cancer_negctrl"]["coefs"]),
    ]

    fig = plt.figure(figsize=(15.5, 8.6), facecolor="white")
    fig.suptitle(
        "Supplementary Figure S3: Multi-Scale Sensitivity & Falsification Matrix (308 Concelhos Primary + 41 NHS ULS)",
        fontsize=11.4, fontweight="bold", color=PAL["navy"], y=0.98,
    )
    gs = GridSpec(1, 2, top=0.90, bottom=0.09, left=0.255, right=0.97, wspace=0.14)
    y = np.arange(len(rows))[::-1]

    # Panel A: Heating Deprivation slope
    axA = fig.add_subplot(gs[0, 0])
    axA.axvline(0, color=PAL["navy"], ls="--", lw=1.0)
    for i, (lbl, cd) in enumerate(rows):
        c = cd["pct_inefficient_or_no_heating"]
        col = PAL["muted"] if "Negative Control" in lbl else (PAL["purple"] if "Additional Scale" in lbl else PAL["orange"])
        axA.errorbar(c["beta"], y[i], xerr=[[c["beta"] - c["ci_lo"]], [c["ci_hi"] - c["beta"]]],
                     fmt="o", color=col, ecolor=col, elinewidth=1.5, capsize=3.0, markersize=5.2)
    axA.set_yticks(y)
    axA.set_yticklabels([r[0] for r in rows], fontsize=7.4, fontweight="bold")
    axA.set_xlabel("Beta: ASMR per +1% Inefficient/No Heating (95% CI)")
    axA.set_title("A   Heating Deprivation Stability", loc="left", pad=7)
    axA.grid(axis="x", color=PAL["grid"], lw=0.6)

    # Panel B: Median Income slope
    axB = fig.add_subplot(gs[0, 1])
    axB.axvline(0, color=PAL["navy"], ls="--", lw=1.0)
    for i, (lbl, cd) in enumerate(rows):
        key_inc = "median_income_mean18_24_kEUR" if "median_income_mean18_24_kEUR" in cd else "median_income_kEUR"
        c = cd[key_inc]
        col = PAL["muted"] if "Negative Control" in lbl else (PAL["purple"] if "Additional Scale" in lbl else PAL["blue"])
        axB.errorbar(c["beta"], y[i], xerr=[[c["beta"] - c["ci_lo"]], [c["ci_hi"] - c["beta"]]],
                     fmt="s", color=col, ecolor=col, elinewidth=1.5, capsize=3.0, markersize=5.2)
    axB.set_yticks(y)
    axB.set_yticklabels([])
    axB.set_xlabel("Beta: ASMR per +1,000 EUR Median Income (95% CI)")
    axB.set_title("B   Absolute Income Gradient & Cancer Null", loc="left", pad=7)
    axB.grid(axis="x", color=PAL["grid"], lw=0.6)

    save_fig(fig, "figS3_multiscale_sensitivity_matrix")


def main() -> None:
    print("Cleaning stale v1 figure files and rendering multi-scale publication figures (350 DPI PNG + PDF)...")
    clean_stale_v1_figures()
    df_mun = pd.read_csv(RES_DIR / "table_municipal308_master_and_counterfactuals.csv")
    df_uls = pd.read_csv(RES_DIR / "table1_uls41_master_and_counterfactuals.csv")
    dlnm_df = pd.read_csv(RES_DIR / "stage1b_national_strata_dlnm.csv")
    res = json.loads((RES_DIR / "hearth_ecological_spatial_counterfactuals.json").read_text(encoding="utf-8"))
    gdf_mun = gpd.read_file(PROC_DIR / "municipalities_308_boundaries.geojson")
    gdf_uls = gpd.read_file(PROC_DIR / "uls_41_boundaries.geojson")

    build_fig1(df_mun, df_uls, res)
    build_fig2(df_mun, gdf_mun, gdf_uls)
    build_fig3(res)
    build_fig4(df_uls, dlnm_df, res)
    build_figS1(df_uls, gdf_uls)
    build_figS2(df_mun, df_uls, res)
    build_figS3(res)
    print("All 7 multi-scale publication figures generated cleanly.")


if __name__ == "__main__":
    main()
