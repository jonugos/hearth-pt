"""Step 4: Publication-Grade Figures for HEARTH (Social Science & Medicine).

Renders 4 main figures and 3 supplementary figures at 350 DPI PNG + vector PDF:
  - Fig 1: The Portuguese Gini Paradox (Panel A, 1 - 41 numbered) + Housing Energy Poverty
           vs Age-Standardised Cardiorespiratory Mortality Bubble Plot (Panel B, 1 - 41
           printed legibly inside every bubble) + Full 1 - 41 ULS Reference Key.
  - Fig 2: True 41-ULS Polygon Choropleth Maps (dissolved 3,092 parishes with Acores,
           Madeira, Greater Porto, and Greater Lisboa insets): Baseline ASMR vs Material
           ULSTS Counterfactual (shared colorbar) + Delta ASMR diverging map.
  - Fig 3: Mechanistic Synthesis: Standardized OLS/SEM vs Cancer Negative Control (A),
           Shapley/LMG Variance Decomposition (B), Moran's I Spatial Diagnostics (C),
           and ULSTS #1 Demographic Unmasking Counterfactuals (D).
  - Fig 4: Policy Counterfactual Avoidable Cardiorespiratory Deaths Across All 41 ULS (A)
           + Stage-1B National Stratified 21-Day SICO DLNM Pathway Validation (B).
  - Figs S1 - S3: 308-Municipality Longitudinal Gini & ADENE/SCE EPC Validation (S1),
           National Home/ERPI vs Hospital DLNM Curves & Hospital-Certification Referral
           Bias Audit (S2), and Sensitivity & Falsification Forest Matrix (S3).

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
    "font.size": 8.2,
    "axes.titlesize": 9.6,
    "axes.titleweight": "bold",
    "axes.labelsize": 8.3,
    "axes.edgecolor": "#CBD5E1",
    "axes.linewidth": 0.8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.labelsize": 7.4,
    "ytick.labelsize": 7.4,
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
    min_dist_norm: float = 0.042,
    n_iter: int = 220,
    anchor_pull: float = 0.045,
) -> Tuple[np.ndarray, np.ndarray]:
    """Deterministic force-directed label/bubble repulsion in normalized axes coordinates."""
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
            # Slight deterministic jitter if exact coincidence
            same = (dist <= 1e-9) & (np.arange(n) != i)
            if np.any(same):
                ang = (i * 2.39996) % (2.0 * np.pi)
                fx[i] += 0.008 * np.cos(ang)
                fy[i] += 0.008 * np.sin(ang)
            fx[i] += (rx[i] - px[i]) * anchor_pull
            fy[i] += (ry[i] - py[i]) * anchor_pull
        px = np.clip(px + fx, 0.03, 0.97)
        py = np.clip(py + fy, 0.04, 0.96)
    return xlim[0] + px * (xlim[1] - xlim[0]), ylim[0] + py * (ylim[1] - ylim[0])


def save_fig(fig: plt.Figure, stem: str) -> None:
    png_p = FIG_DIR / f"{stem}.png"
    pdf_p = FIG_DIR / f"{stem}.pdf"
    fig.savefig(png_p, dpi=350, bbox_inches="tight", facecolor="white")
    fig.savefig(pdf_p, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  [OK] Saved {png_p.name} and {pdf_p.name}")


# =============================================================================
# FIGURE 1: GINI PARADOX (A) + HOUSING ENERGY POVERTY BUBBLE PLOT (B) + 1-41 KEY
# =============================================================================
def build_fig1(df: pd.DataFrame, res: Dict) -> None:
    fig = plt.figure(figsize=(16.5, 9.6), facecolor="white")
    fig.suptitle(
        "The Portuguese Gini Paradox and Housing Energy Poverty Across All 41 NHS Local Health Units (ULS)",
        fontsize=12.4, fontweight="bold", color=PAL["navy"], y=0.985,
    )
    g41 = res["rq1_gini_paradox"]["uls_41"]["gini_vs_income_2024"]
    g308 = res["rq1_gini_paradox"]["municipalities_308_cross_validation"]["gini_vs_income_2024"]
    fig.text(
        0.5, 0.946,
        f"Unified 1 - 41 ULS income rank (1 = lowest median income [ULS Tamega e Sousa] to 41 = highest [ULS Lisboa Ocidental]) | Official INE 2024, Censos 2021 & INE 0008206",
        ha="center", va="top", fontsize=8.2, color=PAL["slate"],
    )

    gs = GridSpec(2, 2, height_ratios=[1.0, 0.34], top=0.89, bottom=0.04, left=0.055, right=0.96, wspace=0.28, hspace=0.26)

    # --- PANEL A: GINI vs MEDIAN INCOME (COLORED BY % INEFFICIENT HEATING, ALL 41 NUMBERED) ---
    axA = fig.add_subplot(gs[0, 0])
    xA = df["median_income_2024_eur"].to_numpy() / 1000.0
    yA = df["gini_2024_pct"].to_numpy()
    cA = df["pct_inefficient_or_no_heating"].to_numpy()
    ranks = df["uls_rank"].to_numpy()

    # OLS fit + 95% CI band
    m_sl, m_ic = np.polyfit(xA, yA, 1)
    xs_l = np.linspace(10.3, 17.2, 120)
    ys_l = m_sl * xs_l + m_ic
    se_y = np.sqrt(np.sum((yA - (m_sl * xA + m_ic)) ** 2) / (len(xA) - 2))
    ci_l = 1.96 * se_y * np.sqrt(1.0 / len(xA) + (xs_l - xA.mean()) ** 2 / np.sum((xA - xA.mean()) ** 2))
    axA.fill_between(xs_l, ys_l - ci_l, ys_l + ci_l, color="#CBD5E1", alpha=0.40, zorder=1)
    axA.plot(xs_l, ys_l, color=PAL["navy"], ls="--", lw=1.2, zorder=2)

    scA = axA.scatter(
        xA, yA, c=cA, cmap="YlOrRd", vmin=45.0, vmax=95.0,
        s=62, edgecolors=PAL["navy"], linewidths=0.7, alpha=0.92, zorder=4,
    )
    # Highlight ULSTS #1
    axA.scatter([xA[0]], [yA[0]], s=195, facecolors="none", edgecolors=PAL["purple"], linewidths=2.2, zorder=6)

    xlimA, ylimA = (10.2, 17.4), (32.8, 50.8)
    lxA, lyA = repel_positions(xA, yA, xlimA, ylimA, min_dist_norm=0.043, n_iter=260, anchor_pull=0.06)
    for i in range(len(df)):
        rk = int(ranks[i])
        dist_n = np.hypot((lxA[i] - xA[i]) / (xlimA[1] - xlimA[0]), (lyA[i] - yA[i]) / (ylimA[1] - ylimA[0]))
        if dist_n > 0.015:
            axA.plot([xA[i], lxA[i]], [yA[i], lyA[i]], color="#94A3B8", lw=0.55, zorder=3)
        col_t = PAL["purple"] if rk == 1 else PAL["navy"]
        axA.text(
            lxA[i], lyA[i], str(rk), fontsize=6.6, fontweight="bold", color=col_t,
            ha="center", va="center", zorder=7,
            bbox=dict(boxstyle="round,pad=0.10", fc="white", ec="none", alpha=0.75),
        )

    # Compact landmark callouts (placed in clear margins)
    axA.annotate(
        "#1 ULS Tamega e Sousa\nLowest income (10.8k EUR)\nLow Gini (35.9%) | 68.7% ineff.",
        xy=(xA[0], yA[0]), xytext=(10.45, 44.8),
        fontsize=6.8, fontweight="bold", color=PAL["purple"],
        bbox=dict(boxstyle="round,pad=0.25", fc="#FAF5FF", ec=PAL["purple"], lw=0.8),
        arrowprops=dict(arrowstyle="->", color=PAL["purple"], lw=0.9), zorder=8,
    )
    axA.annotate(
        "#40 Sao Jose (48.6% Gini)\n#41 Lisboa Ocidental (16.8k EUR)",
        xy=(xA[-1], yA[-1]), xytext=(13.6, 48.8),
        fontsize=6.6, fontweight="bold", color=PAL["navy"],
        bbox=dict(boxstyle="round,pad=0.22", fc="#F8FAFC", ec="#94A3B8", lw=0.7),
        arrowprops=dict(arrowstyle="->", color=PAL["slate"], lw=0.8), zorder=8,
    )
    axA.text(
        0.97, 0.05,
        f"41 ULS (2024): r = {g41['pearson_r']:+.3f} (p < 0.0001)\n308 Municipalities: r = {g308['pearson_r']:+.3f} (p < 0.0001)",
        transform=axA.transAxes, ha="right", va="bottom", fontsize=7.0, fontweight="bold", color=PAL["navy"],
        bbox=dict(boxstyle="round,pad=0.28", fc="#F8FAFC", ec="#CBD5E1", lw=0.8),
    )

    cbA = plt.colorbar(scA, ax=axA, pad=0.02, fraction=0.042)
    cbA.set_label("% Dwellings Without Efficient Heating (Censos 2021)", fontsize=7.4)
    axA.set_xlim(*xlimA)
    axA.set_ylim(*ylimA)
    axA.set_xlabel("Median Declared Household Income (thousand EUR/yr, INE 2024)")
    axA.set_ylabel("Income Gini Coefficient (%, INE 2024)")
    axA.set_title("A   The Portuguese Gini Paradox (Wealthier ULS Are More Unequal)", loc="left", pad=8)
    axA.grid(color=PAL["grid"], lw=0.6)

    # --- PANEL B: HOUSING ENERGY POVERTY vs ASMR_CARDIORESP (BUBBLE PLOT, 1 - 41 INSIDE BUBBLES) ---
    axB = fig.add_subplot(gs[0, 1])
    xB = df["pct_inefficient_or_no_heating"].to_numpy()
    yB = df["asmr_cardioresp_100k"].to_numpy()
    cB = df["winter_tmean_c"].to_numpy()
    popB = df["cardioresp_deaths_yr"].to_numpy()

    # Generous bubble sizing so every 2-digit rank number fits crisply inside
    s_norm = (popB - popB.min()) / max(popB.max() - popB.min(), 1.0)
    sizes = 175.0 + 340.0 * np.sqrt(s_norm)

    xlimB, ylimB = (44.0, 102.0), (220.0, 498.0)
    # Apply clean bubble-center repulsion so every internal number 1 - 41 is 100% legible
    bx, by = repel_positions(xB, yB, xlimB, ylimB, min_dist_norm=0.056, n_iter=240, anchor_pull=0.075)

    # Partial/bivariate trendline on raw unrepelled data
    b_m = res["rq2_models"]["M_asmr_5var_ols_hc3"]["coefs"]["pct_inefficient_or_no_heating"]
    sl_b, ic_b = np.polyfit(xB, yB, 1)
    xs_b = np.linspace(47.0, 98.0, 100)
    axB.plot(xs_b, sl_b * xs_b + ic_b, color=PAL["navy"], ls="--", lw=1.2, alpha=0.75, zorder=2)

    cmapB = plt.cm.RdYlBu_r
    normB = mcolors.Normalize(vmin=5.5, vmax=15.5)
    scB = axB.scatter(
        bx, by, s=sizes, c=cB, cmap=cmapB, norm=normB,
        edgecolors=PAL["navy"], linewidths=0.85, alpha=0.92, zorder=4,
    )
    # Purple highlight ring on ULSTS #1
    axB.scatter([bx[0]], [by[0]], s=sizes[0] + 90, facecolors="none", edgecolors=PAL["purple"], linewidths=2.2, zorder=6)

    for i in range(len(df)):
        rk = int(ranks[i])
        rgba = cmapB(normB(cB[i]))
        tcol = text_contrast_color(rgba)
        axB.text(
            bx[i], by[i], str(rk), fontsize=6.6 if rk >= 10 else 7.0,
            fontweight="bold", color=tcol, ha="center", va="center", zorder=7,
        )

    axB.text(
        0.97, 0.04,
        f"Adjusted multivariable slope (HC3, n = 41 ULS):\n"
        f"beta = {b_m['beta']:+.2f} deaths/100k per +1% ineff. heating (p = {b_m['p']:.4f})\n"
        f"Bubble size = annual cardiorespiratory deaths; number = ULS rank (1 - 41)",
        transform=axB.transAxes, ha="right", va="bottom", fontsize=6.8, fontweight="bold", color=PAL["navy"],
        bbox=dict(boxstyle="round,pad=0.28", fc="#F8FAFC", ec="#CBD5E1", lw=0.8),
    )

    cbB = plt.colorbar(scB, ax=axB, pad=0.02, fraction=0.042)
    cbB.set_label("Winter Mean Temperature (DJF, deg C)", fontsize=7.4)
    axB.set_xlim(*xlimB)
    axB.set_ylim(*ylimB)
    axB.set_xlabel("% Dwellings Without Efficient Heating (Censos 2021)")
    axB.set_ylabel("Age-Standardised Cardiorespiratory Mortality (ESP-2013 per 100k/yr)")
    axB.set_title("B   Housing Heating Deprivation vs Age-Standardised Mortality (1 - 41 Inside Bubbles)", loc="left", pad=8)
    axB.grid(color=PAL["grid"], lw=0.6)

    # --- BOTTOM STRIP: FULL 1 - 41 ULS RANK LOOKUP KEY ---
    axK = fig.add_subplot(gs[1, :])
    axK.axis("off")
    axK.set_title("Unified 1 - 41 ULS Income-Rank Key (1 = Lowest Median Income to 41 = Highest Median Income, INE 2024)", loc="left", fontsize=8.4, fontweight="bold", color=PAL["navy"], pad=4)

    n_cols = 5
    per_col = int(np.ceil(41 / n_cols))
    for idx, r in df.iterrows():
        col_i = idx // per_col
        row_i = idx % per_col
        x_pos = col_i * (1.0 / n_cols) + 0.005
        y_pos = 0.90 - row_i * 0.108
        rk = int(r["uls_rank"])
        inc_k = r["median_income_2024_eur"] / 1000.0
        txt = f"{rk:2d}. {r['uls_short']} ({inc_k:.1f}k)"
        axK.text(
            x_pos, y_pos, txt, fontsize=6.6,
            fontweight="bold" if rk in (1, 3, 7, 13, 26, 34, 39, 40, 41) else "normal",
            color=PAL["purple"] if rk == 1 else PAL["navy"],
            va="top", ha="left", transform=axK.transAxes,
        )

    save_fig(fig, "fig1_gini_paradox_and_energy_vulnerability")


# =============================================================================
# FIGURE 2: TRUE 41-ULS POLYGON CHOROPLETHS (BASELINE vs ULSTS COUNTERFACTUAL)
# =============================================================================
def plot_portugal_choropleth(
    ax: plt.Axes,
    gdf_3763: gpd.GeoDataFrame,
    gdf_wgs: gpd.GeoDataFrame,
    col: str,
    cmap: str,
    norm: mcolors.Normalize,
    title: str,
) -> None:
    ml = gdf_3763[gdf_3763["is_mainland"] == 1].copy()
    ml.plot(column=col, cmap=cmap, norm=norm, edgecolor="#334155", linewidth=0.45, ax=ax, zorder=2)

    # Label Mainland non-metro ULS cleanly with rank numbers 1 - 41
    metro_uls = {
        "ULS Lisboa Ocidental", "ULS Santa Maria", "ULS São José", "ULS Amadora / Sintra",
        "ULS Loures / Odivelas", "ULS Almada / Seixal", "ULS Arco Ribeirinho",
        "ULS Santo António", "ULS São João", "ULS Matosinhos", "ULS Gaia / Espinho",
    }
    cmap_obj = plt.get_cmap(cmap)
    for r in ml.itertuples(index=False):
        if r.uls in metro_uls:
            continue
        pt = r.geometry.representative_point()
        val = getattr(r, col)
        tcol = text_contrast_color(cmap_obj(norm(val)))
        ax.text(pt.x, pt.y, str(int(r.uls_rank)), fontsize=5.8, fontweight="bold", color=tcol, ha="center", va="center", zorder=4)

    # Mainland bounding box (ETRS89 / PT-TM06) with extra left Atlantic margin for clean framed insets
    ax.set_xlim(-180000, 172000)
    ax.set_ylim(-315000, 290000)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title(title, loc="left", fontsize=9.2, fontweight="bold", color=PAL["navy"], pad=6)

    # Helper for framed geographic insets
    def add_inset(bounds_ax: List[float], sub_gdf: gpd.GeoDataFrame, xlim: Tuple[float, float], ylim: Tuple[float, float], lbl: str, label_all: bool = True, fs: float = 5.6) -> None:
        iax = ax.inset_axes(bounds_ax)
        sub_gdf.plot(column=col, cmap=cmap, norm=norm, edgecolor="#334155", linewidth=0.45, ax=iax)
        iax.set_xlim(*xlim)
        iax.set_ylim(*ylim)
        iax.set_aspect("equal")
        iax.set_xticks([])
        iax.set_yticks([])
        iax.set_facecolor("#F8FAFC")
        for sp in iax.spines.values():
            sp.set_edgecolor("#475569")
            sp.set_linewidth(0.75)
        iax.text(0.04, 0.94, lbl, transform=iax.transAxes, fontsize=5.8, fontweight="bold", color=PAL["navy"], va="top", ha="left",
                 bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.82))
        if label_all:
            for r in sub_gdf.itertuples(index=False):
                pt = r.geometry.representative_point()
                if xlim[0] <= pt.x <= xlim[1] and ylim[0] <= pt.y <= ylim[1]:
                    val = getattr(r, col)
                    tcol = text_contrast_color(cmap_obj(norm(val)))
                    iax.text(pt.x, pt.y, str(int(r.uls_rank)), fontsize=fs, fontweight="bold", color=tcol, ha="center", va="center", zorder=5)

    # Inset 1: Acores (top-left)
    ac = gdf_wgs[gdf_wgs["uls"] == "SRS Açores"]
    add_inset([0.01, 0.77, 0.34, 0.17], ac, (-31.5, -24.7), (36.8, 39.9), f"Acores (#{int(ac['uls_rank'].iloc[0])})", label_all=False)
    # Inset 2: Madeira (below Acores)
    md = gdf_wgs[gdf_wgs["uls"] == "SESARAM Madeira"]
    add_inset([0.01, 0.59, 0.30, 0.14], md, (-17.4, -16.2), (32.55, 33.18), f"Madeira (#{int(md['uls_rank'].iloc[0])})", label_all=False)
    # Inset 3: Greater Porto Zoom (middle-left)
    porto_sub = ml[ml["uls"].isin(["ULS Santo António", "ULS São João", "ULS Matosinhos", "ULS Gaia / Espinho", "ULS Tâmega e Sousa", "ULS Póvoa Varzim / Vila do Conde"])]
    add_inset([0.01, 0.33, 0.33, 0.22], porto_sub, (-62000, -15000), (140000, 185000), "Porto Metro", label_all=True, fs=5.8)
    # Inset 4: Greater Lisboa Zoom (bottom-left)
    lx_sub = ml[ml["uls"].isin(["ULS Lisboa Ocidental", "ULS Santa Maria", "ULS São José", "ULS Amadora / Sintra", "ULS Loures / Odivelas", "ULS Almada / Seixal", "ULS Arco Ribeirinho"])]
    add_inset([0.01, 0.05, 0.35, 0.24], lx_sub, (-125000, -68000), (-125000, -78000), "Lisboa Metro", label_all=True, fs=5.6)


def build_fig2(df: pd.DataFrame, uls_gdf: gpd.GeoDataFrame) -> None:
    gdf = uls_gdf.merge(df, on="uls", how="inner")
    gdf_wgs = gdf.to_crs(epsg=4326)
    gdf_3763 = gdf.to_crs(epsg=3763)

    vmin_shared = float(min(df["asmr_cardioresp_100k"].min(), df["cf1a_mat_ulsts_asmr_100k"].min()))
    vmax_shared = float(max(df["asmr_cardioresp_100k"].max(), df["cf1a_mat_ulsts_asmr_100k"].max()))
    norm_ab = mcolors.Normalize(vmin=np.floor(vmin_shared / 10) * 10, vmax=np.ceil(vmax_shared / 10) * 10)

    dmax = float(np.ceil(np.max(np.abs(df["cf1a_mat_delta_asmr_100k"])) / 5.0) * 5.0)
    norm_c = mcolors.TwoSlopeNorm(vmin=-dmax, vcenter=0.0, vmax=dmax)

    fig = plt.figure(figsize=(16.8, 8.6), facecolor="white")
    fig.suptitle(
        "Spatial Burden of Age-Standardised Cardiorespiratory Mortality: Baseline vs ULSTS (#1) Material Counterfactual",
        fontsize=12.4, fontweight="bold", color=PAL["navy"], y=0.985,
    )
    fig.text(
        0.5, 0.946,
        "Exact dissolved 3,092-parish boundaries across all 41 Portuguese NHS ULS | Panels A and B share one sequential colorbar (per 100,000 ESP-2013/yr)",
        ha="center", va="top", fontsize=8.2, color=PAL["slate"],
    )

    gs = GridSpec(1, 3, top=0.90, bottom=0.12, left=0.02, right=0.98, wspace=0.06)
    axA = fig.add_subplot(gs[0, 0])
    axB = fig.add_subplot(gs[0, 1])
    axC = fig.add_subplot(gs[0, 2])

    plot_portugal_choropleth(axA, gdf_3763, gdf_wgs, "asmr_cardioresp_100k", "YlOrRd", norm_ab, "A   Observed Baseline ASMR (INE 0008206)")
    plot_portugal_choropleth(axB, gdf_3763, gdf_wgs, "cf1a_mat_ulsts_asmr_100k", "YlOrRd", norm_ab, "B   Counterfactual ASMR Shifted to ULSTS (#1) Profile")
    plot_portugal_choropleth(axC, gdf_3763, gdf_wgs, "cf1a_mat_delta_asmr_100k", "RdBu_r", norm_c, "C   Counterfactual Shift (Delta ASMR per 100k/yr)")

    # Shared colorbar under Panels A & B
    cax_ab = fig.add_axes([0.08, 0.065, 0.52, 0.022])
    sm_ab = plt.cm.ScalarMappable(cmap="YlOrRd", norm=norm_ab)
    cb_ab = fig.colorbar(sm_ab, cax=cax_ab, orientation="horizontal")
    cb_ab.set_label("Age-Standardised Cardiorespiratory Mortality Rate (per 100,000 ESP-2013/yr, shared scale for A and B)", fontsize=8.0, fontweight="bold")

    # Diverging colorbar under Panel C
    cax_c = fig.add_axes([0.69, 0.065, 0.26, 0.022])
    sm_c = plt.cm.ScalarMappable(cmap="RdBu_r", norm=norm_c)
    cb_c = fig.colorbar(sm_c, cax=cax_c, orientation="horizontal")
    cb_c.set_label("Delta ASMR (per 100,000/yr; red = higher risk)", fontsize=8.0, fontweight="bold")

    save_fig(fig, "fig2_choropleth_baseline_vs_ulsts_counterfactual")


# =============================================================================
# FIGURE 3: MECHANISMS, DOMINANCE, SPATIAL MORAN'S I & ULSTS UNMASKING
# =============================================================================
def build_fig3(df: pd.DataFrame, res: Dict) -> None:
    fig = plt.figure(figsize=(15.5, 10.6), facecolor="white")
    fig.suptitle(
        "Multivariable Mechanisms, Variance Decomposition, Spatial Autocorrelation, and Demographic Unmasking",
        fontsize=12.4, fontweight="bold", color=PAL["navy"], y=0.985,
    )
    gs = GridSpec(2, 2, top=0.91, bottom=0.07, left=0.08, right=0.97, wspace=0.40, hspace=0.34)

    # --- PANEL A: STANDARDIZED BETA FOREST (OLS-HC3 vs SEM vs NEG-CONTROL CANCER) ---
    axA = fig.add_subplot(gs[0, 0])
    preds = [
        ("pct_inefficient_or_no_heating", "Inefficient / No Heating"),
        ("elderly_65p_pct", "Elderly Share (>= 65y)"),
        ("winter_tmean_c", "Winter Mean Temp (DJF)"),
        ("median_income_kEUR", "Median Income (kEUR)"),
        ("gini_2024_pct", "Income Gini (%)"),
    ]
    ols_s = res["rq2_models"]["M_asmr_std_ols_hc3"]["coefs"]
    sem_s = res["rq2_spatial"]["SEM_asmr_std_41uls"]["coefs"]
    can_s = res["rq2_models"]["M_cancer_std_ols_hc3"]["coefs"]

    y_pos = np.arange(len(preds))
    offs = [-0.22, 0.0, 0.22]
    series = [
        (ols_s, "ASMR CardioResp (OLS-HC3)", PAL["red"], "o"),
        (sem_s, "ASMR CardioResp (Spatial SEM)", PAL["blue"], "s"),
        (can_s, "Negative Control: ASMR Cancer", PAL["muted"], "^"),
    ]
    axA.axvline(0.0, color=PAL["navy"], ls="--", lw=0.9, alpha=0.7)
    for (coef_d, lbl, col, mk), off in zip(series, offs):
        bs = [coef_d[k]["beta"] for k, _ in preds]
        lo = [coef_d[k]["beta"] - coef_d[k]["ci_lo"] for k, _ in preds]
        hi = [coef_d[k]["ci_hi"] - coef_d[k]["beta"] for k, _ in preds]
        axA.errorbar(bs, y_pos + off, xerr=[lo, hi], fmt=mk, color=col, markersize=5.8, elinewidth=1.4, capsize=3, label=lbl, zorder=4)

    axA.set_yticks(y_pos)
    axA.set_yticklabels([lbl for _, lbl in preds], fontsize=8.0, fontweight="bold")
    axA.invert_yaxis()
    axA.set_xlabel("Standardized Effect per 1-SD Predictor (deaths per 100,000 ESP-2013/yr)")
    axA.set_title("A   Standardized Multivariable Effects & Cancer Negative Control", loc="left", pad=8)
    axA.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=7.0)
    axA.grid(axis="x", color=PAL["grid"], lw=0.6)

    # --- PANEL B: EXACT SHAPLEY / LMG VARIANCE DECOMPOSITION ---
    axB = fig.add_subplot(gs[0, 1])
    dom_cr = res["rq2_dominance"]["crude_cardioresp_100k"]
    dom_as = res["rq2_dominance"]["asmr_cardioresp_100k"]
    keys_d = ["elderly_65p_pct", "pct_inefficient_or_no_heating", "gini_2024_pct", "winter_tmean_c", "median_income_kEUR"]
    lbls_d = ["Elderly (>= 65y)", "Ineff. Heating", "Income Gini", "Winter Climate", "Median Income"]
    x_d = np.arange(len(keys_d))
    w_d = 0.36
    v_cr = [dom_cr["predictors"][k]["pct_of_r2"] for k in keys_d]
    v_as = [dom_as["predictors"][k]["pct_of_r2"] for k in keys_d]

    b1 = axB.bar(x_d - w_d / 2, v_cr, width=w_d, color=PAL["slate"], edgecolor=PAL["navy"], lw=0.6, label=f"Crude Rate (R2 = {dom_cr['total_r2']*100:.1f}%)")
    b2 = axB.bar(x_d + w_d / 2, v_as, width=w_d, color=PAL["orange"], edgecolor=PAL["navy"], lw=0.6, label=f"Age-Standardised ASMR (R2 = {dom_as['total_r2']*100:.1f}%)")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            axB.text(bar.get_x() + bar.get_width() / 2, h + 1.2, f"{h:.1f}%", ha="center", va="bottom", fontsize=6.6, fontweight="bold", color=PAL["navy"])

    axB.set_xticks(x_d)
    axB.set_xticklabels(lbls_d, fontsize=7.6, fontweight="bold")
    axB.set_ylim(0, max(max(v_cr), max(v_as)) + 14)
    axB.set_ylabel("Share of Explained Variance (% of Model R2)")
    axB.set_title("B   Shapley / LMG Dominance: Demographic Masking vs Housing Share", loc="left", pad=8)
    axB.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=7.2)
    axB.grid(axis="y", color=PAL["grid"], lw=0.6)

    # --- PANEL C: MORAN'S I SPATIAL AUTOCORRELATION DIAGNOSTICS ---
    axC = fig.add_subplot(gs[1, 0])
    mi_raw = res["rq2_spatial"]["morans_i"]["raw_asmr_cardioresp_41"]
    mi_res = res["rq2_spatial"]["morans_i"]["resid_m5_asmr_41"]
    zr = np.array(mi_raw["z_centered"])
    lr = np.array(mi_raw["spatial_lag"])
    ze = np.array(mi_res["z_centered"])
    le = np.array(mi_res["spatial_lag"])

    # Standardize to z-score units for clean visual comparison
    zr_s, lr_s = zr / np.std(zr), lr / np.std(zr)
    ze_s, le_s = ze / np.std(ze), le / np.std(ze)

    axC.axhline(0, color=PAL["muted"], lw=0.7)
    axC.axvline(0, color=PAL["muted"], lw=0.7)
    axC.scatter(zr_s, lr_s, color=PAL["red"], alpha=0.78, s=42, edgecolors=PAL["navy"], lw=0.5, label=f"Raw ASMR (Moran's I = {mi_raw['moran_i']:+.3f}, p = {mi_raw['p_perm']:.4f})")
    axC.scatter(ze_s, le_s, color=PAL["teal"], alpha=0.78, s=42, marker="s", edgecolors=PAL["navy"], lw=0.5, label=f"M5 Residuals (Moran's I = {mi_res['moran_i']:+.3f}, p = {mi_res['p_perm']:.4f})")
    xs_m = np.linspace(-2.5, 2.5, 50)
    axC.plot(xs_m, mi_raw["moran_i"] * xs_m, color=PAL["red"], lw=1.3, ls="-")
    axC.plot(xs_m, mi_res["moran_i"] * xs_m, color=PAL["teal"], lw=1.3, ls="--")
    axC.set_xlim(-2.6, 2.6)
    axC.set_ylim(-1.6, 1.6)
    axC.set_xlabel("Standardized Value (z)")
    axC.set_ylabel("Spatial Lag (W * z, k = 4 Nearest Neighbors)")
    axC.set_title("C   Spatial Autocorrelation: Raw Clustering vs Residual De-Clustering", loc="left", pad=8)
    axC.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=7.1)
    axC.grid(color=PAL["grid"], lw=0.6)

    # --- PANEL D: ULSTS (#1) DEMOGRAPHIC UNMASKING COUNTERFACTUALS ---
    axD = fig.add_subplot(gs[1, 1])
    cf2 = res["rq3_cf2_ulsts_unmasking"]
    obs_r = cf2["ulsts_observed"]["crude_cardioresp_100k"]
    scens = [
        ("ULSTS + P10 Thermal Retrofit\n(51.0% ineff. heating)", cf2["p10_heating_retrofit"]["cf_crude_rate_100k"], cf2["p10_heating_retrofit"]["cf_rate_ci_lo"], cf2["p10_heating_retrofit"]["cf_rate_ci_hi"], PAL["green"]),
        ("ULSTS Observed Crude Rate\n(19.8% >= 65y | 68.7% ineff.)", obs_r, obs_r, obs_r, PAL["purple"]),
        (f"ULSTS at National Mean Age\n({cf2['national_mean_age']['target_elderly_pct']:.1f}% >= 65y)", cf2["national_mean_age"]["cf_crude_rate_100k"], cf2["national_mean_age"]["cf_rate_ci_lo"], cf2["national_mean_age"]["cf_rate_ci_hi"], PAL["amber"]),
        (f"ULSTS at INE 2040 Projection\n({cf2['projected_2040_age']['target_elderly_pct']:.1f}% >= 65y)", cf2["projected_2040_age"]["cf_crude_rate_100k"], cf2["projected_2040_age"]["cf_rate_ci_lo"], cf2["projected_2040_age"]["cf_rate_ci_hi"], PAL["orange"]),
        (f"ULSTS at Nordeste Age\n({cf2['nordeste_aged_benchmark']['target_elderly_pct']:.1f}% >= 65y)", cf2["nordeste_aged_benchmark"]["cf_crude_rate_100k"], cf2["nordeste_aged_benchmark"]["cf_rate_ci_lo"], cf2["nordeste_aged_benchmark"]["cf_rate_ci_hi"], PAL["red"]),
    ]
    yd = np.arange(len(scens))
    axD.axvline(obs_r, color=PAL["purple"], ls="--", lw=1.0, alpha=0.7)
    for i, (lbl, val, lo, hi, col) in enumerate(scens):
        axD.barh(i, val, height=0.56, color=col, alpha=0.88, edgecolor=PAL["navy"], lw=0.6)
        if hi > lo:
            axD.errorbar([val], [i], xerr=[[val - lo], [hi - val]], fmt="none", ecolor=PAL["navy"], elinewidth=1.2, capsize=3)
        delta = val - obs_r
        d_txt = "" if i == 1 else f" ({delta:+.0f})"
        axD.text(max(val, hi) + 12, i, f"{val:.0f}{d_txt}", va="center", ha="left", fontsize=7.2, fontweight="bold", color=PAL["navy"])

    axD.set_yticks(yd)
    axD.set_yticklabels([s[0] for s in scens], fontsize=7.4, fontweight="bold")
    axD.invert_yaxis()
    axD.set_xlim(0, max(s[3] for s in scens) + 185)
    axD.set_xlabel("Crude Cardiorespiratory Mortality Rate (deaths per 100,000/yr)")
    axD.set_title(f"D   Demographic Unmasking of #1 ULS Tamega e Sousa (R2 = {res['rq2_models']['M_crude_5var_ols_hc3']['r2']*100:.1f}%)", loc="left", pad=8)
    axD.grid(axis="x", color=PAL["grid"], lw=0.6)

    save_fig(fig, "fig3_mechanisms_dominance_spatial_unmasking")


# =============================================================================
# FIGURE 4: POLICY MITIGATION AVOIDABLE DEATHS (41 ULS) + STAGE-1B DLNM PATHWAY
# =============================================================================
def build_fig4(df: pd.DataFrame, res: Dict, strata_df: pd.DataFrame) -> None:
    fig = plt.figure(figsize=(16.2, 10.8), facecolor="white")
    fig.suptitle(
        "Policy Mitigation Counterfactuals Across All 41 ULS and National Residential Cold-Mortality Pathway",
        fontsize=12.4, fontweight="bold", color=PAL["navy"], y=0.985,
    )
    c3a = res["rq3_national_counterfactuals"]["cf3a_p10_avoidable_cardioresp_deaths_yr"]
    c3b = res["rq3_national_counterfactuals"]["cf3b_eu35_avoidable_cardioresp_deaths_yr"]
    fig.text(
        0.5, 0.946,
        f"National avoidable cardiorespiratory deaths/yr: P10 Benchmark = {c3a['point']:,.0f} (95% CI {c3a['ci_lo']:,.0f} - {c3a['ci_hi']:,.0f}) | EU 35% Benchmark = {c3b['point']:,.0f} (95% CI {c3b['ci_lo']:,.0f} - {c3b['ci_hi']:,.0f})",
        ha="center", va="top", fontsize=8.2, color=PAL["slate"],
    )

    gs = GridSpec(1, 2, width_ratios=[1.35, 1.0], top=0.90, bottom=0.07, left=0.14, right=0.97, wspace=0.34)

    # --- PANEL A: ALL 41 ULS AVOIDABLE DEATHS UNDER P10 & EU 35% ---
    axA = fig.add_subplot(gs[0, 0])
    sdf = df.sort_values("cf3b_avoidable_deaths_yr", ascending=True).reset_index(drop=True)
    y_u = np.arange(len(sdf))
    axA.barh(y_u, sdf["cf3b_avoidable_deaths_yr"], height=0.72, color="#BAE6FD", edgecolor=PAL["sky"], lw=0.5, label="EU 35% Heating Benchmark (CF-3B)")
    axA.barh(y_u, sdf["cf3a_avoidable_deaths_yr"], height=0.72, color=PAL["teal"], edgecolor=PAL["navy"], lw=0.5, label=f"National Best-Decile P10 (<= {res['rq3_national_counterfactuals']['p10_national_ineff_heating_pct']:.1f}%, CF-3A)")

    # Highlight ULSTS #1 row label
    lbls_u = [f"#{int(r['uls_rank']):2d} {r['uls_short']}" for _, r in sdf.iterrows()]
    axA.set_yticks(y_u)
    axA.set_yticklabels(lbls_u, fontsize=6.6)
    for tick, (_, r) in zip(axA.get_yticklabels(), sdf.iterrows()):
        if int(r["uls_rank"]) == 1:
            tick.set_fontweight("bold")
            tick.set_color(PAL["purple"])

    axA.set_xlabel("Estimated Avoidable Cardiorespiratory Deaths per Year")
    axA.set_title("A   Annual Avoidable Deaths by ULS Under Thermal Retrofits (41 ULS)", loc="left", pad=8)
    axA.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=7.4)
    axA.grid(axis="x", color=PAL["grid"], lw=0.55)

    # --- PANEL B: STAGE-1B NATIONAL STRATIFIED SICO 21-DAY DLNM (2014 - 2026) ---
    axB = fig.add_subplot(gs[0, 1])
    keep_ids = ["all_cause", "age_lt65", "age_65_74", "age_75_84", "age_85p", "hospital", "home_erpi", "external_neg_ctrl"]
    st = strata_df.set_index("stratum_id").loc[keep_ids].reset_index()
    y_s = np.arange(len(st))
    cols_s = [PAL["navy"], PAL["sky"], PAL["sky"], PAL["orange"], PAL["red"], PAL["slate"], PAL["purple"], PAL["muted"]]

    axB.axvline(0.0, color=PAL["navy"], ls="--", lw=0.8)
    for i, r in st.iterrows():
        val, lo, hi = float(r["cold_af_pct"]), float(r["cold_af_ci_lo"]), float(r["cold_af_ci_hi"])
        axB.errorbar([val], [i], xerr=[[max(0.0, val - lo)], [max(0.0, hi - val)]], fmt="o", color=cols_s[i], markersize=7.2, elinewidth=1.8, capsize=4, zorder=4)
        # Right-side annotation clipped neatly
        if r["stratum_id"] == "external_neg_ctrl":
            txt = f"{val:.1f}% (95% eCI {lo:.1f} to {hi:.1f}; null)"
            axB.text(10.5, i - 0.24, txt, va="bottom", ha="center", fontsize=6.7, color=PAL["slate"], style="italic",
                     bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.92), zorder=6)
        else:
            txt = f"{val:.2f}% ({lo:.2f} - {hi:.2f}) | {r['cold_deaths_yr']:,.0f}/yr"
            axB.text(hi + 0.45, i, txt, va="center", ha="left", fontsize=6.8, fontweight="bold" if r["stratum_id"] == "home_erpi" else "normal", color=cols_s[i])

    # Group separator lines
    axB.axhline(0.5, color=PAL["grid"], lw=1.0)
    axB.axhline(4.5, color=PAL["grid"], lw=1.0)
    axB.axhline(6.5, color=PAL["grid"], lw=1.0)

    axB.set_yticks(y_s)
    axB.set_yticklabels(st["stratum_label"], fontsize=8.0, fontweight="bold")
    axB.invert_yaxis()
    axB.set_xlim(-3.0, 23.5)
    axB.set_xlabel("Cold-Attributable Mortality Fraction (FA%, 21-Day DLNM, 2014 - 2026)")
    axB.set_title("B   National SICO DLNM Pathway: Age & Residential (Home/ERPI) Gradient", loc="left", pad=8)
    axB.grid(axis="x", color=PAL["grid"], lw=0.6)

    save_fig(fig, "fig4_policy_mitigation_and_dlnm_pathway")


# =============================================================================
# SUPPLEMENTARY FIGURES S1 - S3
# =============================================================================
def build_suppl_figs(df: pd.DataFrame, mun_df: pd.DataFrame, res: Dict, strata_curves: Dict, bias_audit: Dict) -> None:
    # --- FIG S1: 308-MUNICIPALITY LONGITUDINAL GINI PARADOX (2018 - 2024) & ADENE/SCE EPC ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.2), facecolor="white")
    fig.suptitle("Supplementary Figure S1: 308-Municipality Gini Paradox Stability (2018 - 2024) and ADENE/SCE EPC Validation", fontsize=11.0, fontweight="bold", color=PAL["navy"], y=0.99)

    yrs = list(range(2018, 2025))
    rs = [res["rq1_gini_paradox"]["municipalities_308_by_year"][str(y)]["pearson_r"] for y in yrs]
    lo = [res["rq1_gini_paradox"]["municipalities_308_by_year"][str(y)]["r_ci_lo"] for y in yrs]
    hi = [res["rq1_gini_paradox"]["municipalities_308_by_year"][str(y)]["r_ci_hi"] for y in yrs]
    ax1.fill_between(yrs, lo, hi, color="#BFDBFE", alpha=0.45)
    ax1.plot(yrs, rs, marker="o", color=PAL["blue"], lw=2.0, markersize=6.5)
    for y, rv in zip(yrs, rs):
        ax1.text(y, rv + 0.025, f"{rv:+.2f}", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color=PAL["navy"])
    ax1.set_ylim(0.0, 0.56)
    ax1.set_xlabel("Tax Year (INE 0012753 & 0012749, N = 308 Municipalities)")
    ax1.set_ylabel("Pearson r (Gini vs Median Income)")
    ax1.set_title("A   Monotonic Strengthening of Municipal Gini Paradox (2018 - 2024)", loc="left", pad=8)
    ax1.grid(color=PAL["grid"], lw=0.6)

    sub_m = mun_df.dropna(subset=["pct_epc_d_f", "pct_pre1980"])
    sc2 = ax2.scatter(sub_m["pct_pre1980"], sub_m["pct_epc_d_f"], c=sub_m["pct_ineficiente_ou_nenhum"], cmap="YlOrRd", s=26, alpha=0.82, edgecolors=PAL["navy"], lw=0.35)
    r_ep = res["rq1_gini_paradox"]["municipalities_308_cross_validation"]["epc_df_vs_pre1980"]
    ax2.text(0.04, 0.94, f"n = {r_ep['n']} municipalities | r = {r_ep['pearson_r']:+.3f} (p < 0.0001)\n2.42M ADENE/SCE residential certificates (2020 - 2026Q3)",
             transform=ax2.transAxes, ha="left", va="top", fontsize=7.2, fontweight="bold", color=PAL["navy"],
             bbox=dict(boxstyle="round,pad=0.24", fc="#F8FAFC", ec="#CBD5E1"))
    cb2 = plt.colorbar(sc2, ax=ax2, pad=0.02)
    cb2.set_label("% Inefficient/No Heating (Censos 2021)", fontsize=7.4)
    ax2.set_xlabel("% Pre-1980 Uninsulated Building Stock (INE 0012578)")
    ax2.set_ylabel("% Residential EPC Classes D - F (ADENE/SCE)")
    ax2.set_title("B   Cross-Validation of Pre-1980 Stock vs ADENE/SCE EPC D - F", loc="left", pad=8)
    ax2.grid(color=PAL["grid"], lw=0.6)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    save_fig(fig, "figS1_municipality308_gini_and_epc")

    # --- FIG S2: NATIONAL HOME/ERPI vs HOSPITAL DLNM CURVES & HOSPITAL REFERRAL BIAS AUDIT ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.2), facecolor="white")
    fig.suptitle("Supplementary Figure S2: Residential Cold-Risk Curve (Home/ERPI vs Hospital) & Certification Referral Bias", fontsize=11.0, fontweight="bold", color=PAL["navy"], y=0.99)

    for sid, col, lbl in [
        ("home_erpi", PAL["purple"], "Home & Residential Care (ERPI: FA = 9.20%)"),
        ("hospital", PAL["sky"], "In-Hospital Deaths (FA = 5.16%)"),
        ("all_cause", PAL["navy"], "National All-Cause (FA = 6.21%)"),
    ]:
        c = strata_curves[sid]["curve"]
        ax1.plot(c["t"], c["rr"], color=col, lw=2.0, label=lbl)
        ax1.fill_between(c["t"], c["rr_lo"], c["rr_hi"], color=col, alpha=0.14)
    ax1.axhline(1.0, color=PAL["muted"], ls="--", lw=0.8)
    ax1.set_ylim(0.92, 1.55)
    ax1.set_xlabel("Daily Population-Weighted Mean Temperature (deg C)")
    ax1.set_ylabel("Cumulative 21-Day Relative Risk (RR vs MMT)")
    ax1.set_title("A   National 21-Day DLNM Curves by Place of Death (2014 - 2026)", loc="left", pad=8)
    ax1.legend(loc="upper center", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=7.2)
    ax1.grid(color=PAL["grid"], lw=0.6)

    # Panel B: Institution-of-certification transfer inflation ratio vs Median Income
    ax2.axhline(1.0, color=PAL["navy"], ls="--", lw=0.9)
    sc_b = ax2.scatter(df["median_income_2024_eur"] / 1000.0, df["cert_to_residence_ratio"], c=df["gini_2024_pct"], cmap="viridis", s=55, edgecolors=PAL["navy"], lw=0.6)
    for _, r in df.iterrows():
        if r["cert_to_residence_ratio"] > 1.35 or r["cert_to_residence_ratio"] < 0.72 or int(r["uls_rank"]) == 1:
            is_right = r["median_income_2024_eur"] > 15000.0
            ax2.annotate(f"#{int(r['uls_rank'])} {r['uls_short']} ({r['cert_to_residence_ratio']:.2f}x)",
                         xy=(r["median_income_2024_eur"] / 1000.0, r["cert_to_residence_ratio"]),
                         xytext=(-8, -2) if is_right else (5, 4),
                         textcoords="offset points",
                         ha="right" if is_right else "left",
                         fontsize=6.6, fontweight="bold", color=PAL["navy"])
    cb_b = plt.colorbar(sc_b, ax=ax2, pad=0.02)
    cb_b.set_label("Gini Coefficient (%)", fontsize=7.4)
    ax2.set_xlabel("Median Household Income (thousand EUR/yr, INE 2024)")
    ax2.set_ylabel("Ratio: SICO Institution-Certified / INE Residence Deaths")
    ax2.set_title("B   Tertiary Hospital Certification Transfer Bias Across 41 ULS", loc="left", pad=8)
    ax2.grid(color=PAL["grid"], lw=0.6)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    save_fig(fig, "figS2_national_dlnm_curves_and_referral_bias")

    # --- FIG S3: SENSITIVITY & FALSIFICATION FOREST MATRIX ---
    fig, ax = plt.subplots(figsize=(10.6, 5.8), facecolor="white")
    sens = res["rq2_sensitivities"]
    rows_s = [
        ("Primary: ASMR CardioResp (OLS-HC3, n = 41)", res["rq2_models"]["M_asmr_5var_ols_hc3"]["coefs"]["pct_inefficient_or_no_heating"], PAL["red"]),
        ("Primary: ASMR CardioResp (4-Var Age-Std Only)", res["rq2_models"]["M_asmr_4var_ols_hc3"]["coefs"]["pct_inefficient_or_no_heating"], PAL["red"]),
        ("Precision-Weighted WLS-HC3 (n = 41)", res["rq2_models"]["M_asmr_5var_wls_hc3"]["coefs"]["pct_inefficient_or_no_heating"], PAL["orange"]),
        ("Spatial Error Model SEM (k = 4, n = 41)", res["rq2_spatial"]["SEM_asmr_41uls"]["coefs"]["pct_inefficient_or_no_heating"], PAL["blue"]),
        ("Spatial Lag Model SAR (k = 4, n = 41)", res["rq2_spatial"]["SAR_asmr_41uls"]["coefs"]["pct_inefficient_or_no_heating"], PAL["blue"]),
        ("S1: Mainland-Only OLS-HC3 (n = 39)", sens["S1_mainland_n39_ols"]["coefs"]["pct_inefficient_or_no_heating"], PAL["teal"]),
        ("S1: Mainland-Only Queen SEM (n = 39)", sens["S1_mainland_n39_sem"]["coefs"]["pct_inefficient_or_no_heating"], PAL["teal"]),
        ("S2: Circulatory ASMR Only (I00 - I99)", sens["S2_asmr_circulatory_only"]["coefs"]["pct_inefficient_or_no_heating"], PAL["sky"]),
        ("S3: Full 8-Yr 2015 - 2022 (Incl. COVID)", sens["S3_full8yr_2015_2022_incl_covid"]["coefs"]["pct_inefficient_or_no_heating"], PAL["amber"]),
        ("S4: 2018 - 2024 Mean Gini & Income", sens["S4_mean_2018_2024_irs"]["coefs"]["pct_inefficient_or_no_heating"], PAL["amber"]),
        ("S7: Adjusted for Age >= 75y Share", sens["S7_age75p_adjustment"]["coefs"]["pct_inefficient_or_no_heating"], PAL["sky"]),
        ("S6: Negative Control - Cancer ASMR (C00 - C97)", sens["S6_neg_control_cancer_asmr"]["coefs"]["pct_inefficient_or_no_heating"], PAL["muted"]),
    ]
    ys = np.arange(len(rows_s))
    ax.axvline(0.0, color=PAL["navy"], ls="--", lw=0.9)
    for i, (lbl, cd, col) in enumerate(rows_s):
        b, lo, hi, pv = cd["beta"], cd["ci_lo"], cd["ci_hi"], cd["p"]
        ax.errorbar([b], [i], xerr=[[b - lo], [hi - b]], fmt="o", color=col, markersize=6.5, elinewidth=1.6, capsize=3.5)
        ax.text(hi + 0.14, i, f"{b:+.2f} ({lo:+.2f} to {hi:+.2f}), p = {pv:.4f}", va="center", ha="left", fontsize=7.0, color=PAL["navy"])
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in rows_s], fontsize=7.8, fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlim(-2.2, 6.8)
    ax.set_xlabel("Effect of +1 Percentage Point Inefficient / No Heating (deaths per 100,000 ESP-2013/yr)")
    ax.set_title("Supplementary Figure S3: Sensitivity, Spatial Econometric, and Negative-Control Falsification Matrix", loc="left", fontsize=10.0, fontweight="bold", color=PAL["navy"], pad=8)
    ax.grid(axis="x", color=PAL["grid"], lw=0.6)
    plt.tight_layout()
    save_fig(fig, "figS3_sensitivity_matrix")


def main() -> None:
    df = pd.read_csv(RES_DIR / "table1_uls41_master_and_counterfactuals.csv").sort_values("uls_rank").reset_index(drop=True)
    # Add is_mainland flag
    df["is_mainland"] = (~df["uls"].str.contains("Madeira|Açores")).astype(int)
    mun_df = pd.read_csv(PROC_DIR / "municipality_308_panel.csv")
    uls_gdf = gpd.read_file(PROC_DIR / "uls_41_boundaries.geojson")
    res = json.loads((RES_DIR / "hearth_ecological_spatial_counterfactuals.json").read_text(encoding="utf-8"))
    strata_df = pd.read_csv(RES_DIR / "stage1b_national_strata_dlnm.csv")
    strata_curves = json.loads((RES_DIR / "stage1b_national_strata_curves.json").read_text(encoding="utf-8"))
    bias_audit = json.loads((RES_DIR / "methodological_bias_audit.json").read_text(encoding="utf-8"))

    print("Rendering publication-grade HEARTH figures (350 DPI PNG + Vector PDF)...")
    build_fig1(df, res)
    build_fig2(df, uls_gdf)
    build_fig3(df, res)
    build_fig4(df, res, strata_df)
    build_suppl_figs(df, mun_df, res, strata_curves, bias_audit)
    print("All 7 publication figures rendered successfully.")


if __name__ == "__main__":
    main()
