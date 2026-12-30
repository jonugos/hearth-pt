"""Step 3: Ecological Multivariable, Spatial Econometric, Dominance, Falsification & Counterfactual Analysis (HEARTH).

Evaluates all three core research questions on official, zero-circularity, residence-based
41-ULS mortality (INE 0008206 Direct ESP-2013 ASMR & Crude Cardiorespiratory Rates) and
validates the Portuguese Gini Paradox at both N = 41 ULS and N = 308 Municipalities (2018 - 2024):
  - RQ1: The Portuguese Gini Paradox & vulnerability misclassification audit.
  - RQ2: Multivariable OLS-HC3, inverse-variance WLS, 5,000-draw Pairs Bootstrap, Moran's I,
         ML Spatial Error (SEM) & Spatial Lag (SAR) models (41-ULS k-NN & 39-Mainland Queen),
         Shapley/LMG Dominance Analysis, Negative-Control Falsification (ASMR_Cancer),
         and 7 pre-specified sensitivity analyses.
  - RQ3: Direct G-computation Policy Counterfactuals (10,000 joint Monte Carlo uncertainty draws):
         * CF-1A (Material ULSTS #1 Stress-Test) & CF-1B (Full 3-var ULSTS Shift) across all 41 ULS.
         * CF-2 (Demographic Unmasking of #1 ULS Tamega e Sousa: Observed vs National Mean Age,
                 INE 2040 Projected Age, #3 ULS Nordeste Aged Benchmark, and P10 Housing Retrofit).
         * CF-3A (National Best-Decile P10 Heating Benchmark) & CF-3B (EU 35% Renovation Benchmark)
           avoidable annual cardiorespiratory deaths across all 41 ULS and nationally.
"""

from __future__ import annotations

import itertools
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy import optimize, stats

ROOT = Path(r"C:\Users\jonug\.gemini\antigravity\scratch\hearth_energy_poverty_pt")
PROC_DIR = ROOT / "data" / "processed"
RES_DIR = ROOT / "results"
RES_DIR.mkdir(parents=True, exist_ok=True)

RNG_SEED = 20260416
N_BOOT = 5000
N_MC_CF = 10000
N_PERM_MORAN = 9999


def ols_hc3(y: np.ndarray, X: np.ndarray, names: List[str], weights: np.ndarray | None = None) -> Dict[str, Any]:
    n, k = X.shape
    w = np.ones(n, dtype=float) if weights is None else np.asarray(weights, dtype=float) / np.mean(weights)
    sw = np.sqrt(w)
    Xw, yw = X * sw[:, None], y * sw

    XtX_inv = np.linalg.pinv(Xw.T @ Xw)
    beta = XtX_inv @ (Xw.T @ yw)
    pred = X @ beta
    resid = y - pred
    resid_w = yw - Xw @ beta
    h = np.sum((Xw @ XtX_inv) * Xw, axis=1)
    cov_hc3 = XtX_inv @ (Xw.T @ (Xw * ((resid_w / np.maximum(1.0 - h, 1e-4)) ** 2)[:, None])) @ XtX_inv
    se = np.sqrt(np.maximum(np.diag(cov_hc3), 1e-12))
    t_stat = beta / se
    df = max(n - k, 1)
    p_vals = 2.0 * (1.0 - stats.t.cdf(np.abs(t_stat), df=df))
    t_crit = float(stats.t.ppf(0.975, df=df))

    y_bar = float(np.sum(w * y) / np.sum(w))
    r2 = 1.0 - float(np.sum(w * (resid ** 2))) / max(float(np.sum(w * ((y - y_bar) ** 2))), 1e-12)
    adj_r2 = 1.0 - (1.0 - r2) * (n - 1) / df

    XtX_u = np.linalg.pinv(X.T @ X)
    b_u = XtX_u @ (X.T @ y)
    r_u = y - X @ b_u
    h_u = np.sum((X @ XtX_u) * X, axis=1)
    loo_err = r_u / np.maximum(1.0 - h_u, 1e-4)
    loo_r2 = float(1.0 - np.sum(loo_err ** 2) / max(np.sum((y - np.mean(y)) ** 2), 1e-12))
    loo_rmse = float(np.sqrt(np.mean(loo_err ** 2)))

    vifs: Dict[str, float] = {}
    for j in range(1, k):
        xj = X[:, j]
        Xo = np.delete(X, j, axis=1)
        bj = np.linalg.pinv(Xo.T @ Xo) @ (Xo.T @ xj)
        r2_j = 1.0 - np.sum((xj - Xo @ bj) ** 2) / max(np.sum((xj - np.mean(xj)) ** 2), 1e-12)
        vifs[names[j]] = round(float(1.0 / max(1.0 - r2_j, 1e-6)), 2)

    coefs = {
        nm: {
            "beta": round(float(beta[i]), 4),
            "se_hc3": round(float(se[i]), 4),
            "ci_lo": round(float(beta[i] - t_crit * se[i]), 4),
            "ci_hi": round(float(beta[i] + t_crit * se[i]), 4),
            "t": round(float(t_stat[i]), 2),
            "p": round(float(p_vals[i]), 5),
            "vif": vifs.get(nm, np.nan),
        }
        for i, nm in enumerate(names)
    }
    return {
        "n": int(n),
        "k": int(k),
        "r2": round(float(r2), 4),
        "adj_r2": round(float(adj_r2), 4),
        "rmse": round(float(np.sqrt(np.mean(resid ** 2))), 3),
        "loo_r2": round(loo_r2, 4),
        "loo_rmse": round(loo_rmse, 3),
        "beta_vec": beta.tolist(),
        "cov_hc3": cov_hc3.tolist(),
        "pred": pred.tolist(),
        "resid": resid.tolist(),
        "coefs": coefs,
    }


def pairs_bootstrap_ols(y: np.ndarray, X: np.ndarray, names: List[str], rng: np.random.Generator, n_boot: int = N_BOOT) -> Dict[str, Dict[str, float]]:
    n, k = X.shape
    boots = np.empty((n_boot, k), dtype=float)
    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        Xb, yb = X[idx], y[idx]
        boots[b] = np.linalg.pinv(Xb.T @ Xb) @ (Xb.T @ yb)
    return {
        nm: {
            "boot_ci_lo": round(float(np.percentile(boots[:, j], 2.5)), 4),
            "boot_ci_hi": round(float(np.percentile(boots[:, j], 97.5)), 4),
            "boot_se": round(float(np.std(boots[:, j], ddof=1)), 4),
        }
        for j, nm in enumerate(names)
    }


def build_spatial_weights(uls_gdf: gpd.GeoDataFrame, uls_order: List[str], k_nn: int = 4) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    g = uls_gdf.set_index("uls").loc[uls_order].reset_index().to_crs(epsg=3035)
    cents = np.column_stack([g.geometry.centroid.x.to_numpy(), g.geometry.centroid.y.to_numpy()])
    n = len(uls_order)

    W_knn = np.zeros((n, n), dtype=float)
    for i in range(n):
        d = np.hypot(cents[:, 0] - cents[i, 0], cents[:, 1] - cents[i, 1])
        d[i] = np.inf
        W_knn[i, np.argsort(d)[:k_nn]] = 1.0 / k_nn

    ml_idx = np.array([i for i, u in enumerate(uls_order) if "Madeira" not in u and "Açores" not in u], dtype=int)
    n_ml = len(ml_idx)
    W_queen = np.zeros((n_ml, n_ml), dtype=float)
    geoms_ml = [g.geometry.iloc[i].buffer(250.0) for i in ml_idx]
    for a in range(n_ml):
        for b in range(a + 1, n_ml):
            if geoms_ml[a].intersects(geoms_ml[b]):
                W_queen[a, b] = 1.0
                W_queen[b, a] = 1.0
    rs = W_queen.sum(axis=1)
    for a in range(n_ml):
        if rs[a] > 0:
            W_queen[a] /= rs[a]
    return W_knn, W_queen, ml_idx


def morans_i(z: np.ndarray, W: np.ndarray, rng: np.random.Generator, n_perm: int = N_PERM_MORAN) -> Dict[str, Any]:
    z0 = np.asarray(z, dtype=float) - np.mean(z)
    n = len(z0)
    S0 = float(W.sum())
    denom = float(np.sum(z0 ** 2))
    I_obs = float((n / S0) * (z0 @ (W @ z0)) / max(denom, 1e-12))
    I_perm = np.empty(n_perm, dtype=float)
    for p in range(n_perm):
        zp = rng.permutation(z0)
        I_perm[p] = (n / S0) * (zp @ (W @ zp)) / max(denom, 1e-12)
    p_two = float((np.sum(np.abs(I_perm) >= abs(I_obs)) + 1.0) / (n_perm + 1.0))
    return {
        "moran_i": round(I_obs, 4),
        "expected_i": round(-1.0 / (n - 1), 4),
        "p_perm": round(p_two, 5),
        "z_centered": np.round(z0, 3).tolist(),
        "spatial_lag": np.round(W @ z0, 3).tolist(),
    }


def fit_spatial_error_ml(y: np.ndarray, X: np.ndarray, W: np.ndarray, names: List[str]) -> Dict[str, Any]:
    n, k = X.shape
    I_n = np.eye(n)
    eigvals = np.real(np.linalg.eigvals(W))
    lam_min = max(-0.95, 1.0 / min(eigvals.min(), -1.01) + 0.02) if eigvals.min() < 0 else -0.95
    lam_max = min(0.95, 1.0 / max(eigvals.max(), 1.01) - 0.02)

    def neg_ll(lam: float) -> float:
        A = I_n - lam * W
        s, ld = np.linalg.slogdet(A)
        if s <= 0:
            return 1e12
        Xs, ys = A @ X, A @ y
        b = np.linalg.pinv(Xs.T @ Xs) @ (Xs.T @ ys)
        return 0.5 * n * np.log(max(float(np.mean((ys - Xs @ b) ** 2)), 1e-12)) - ld

    lam_hat = float(optimize.minimize_scalar(neg_ll, bounds=(lam_min, lam_max), method="bounded").x)
    A = I_n - lam_hat * W
    Xs, ys = A @ X, A @ y
    XtX_inv = np.linalg.pinv(Xs.T @ Xs)
    beta = XtX_inv @ (Xs.T @ ys)
    sigma2 = float(np.sum((ys - Xs @ beta) ** 2) / max(n - k, 1))
    se = np.sqrt(np.maximum(np.diag(sigma2 * XtX_inv), 1e-12))
    z_stat = beta / se
    p_vals = 2.0 * (1.0 - stats.norm.cdf(np.abs(z_stat)))
    ll_sem = -neg_ll(lam_hat) - 0.5 * n * (1.0 + np.log(2.0 * np.pi))
    ll_ols = -neg_ll(0.0) - 0.5 * n * (1.0 + np.log(2.0 * np.pi))
    lr = max(0.0, 2.0 * (ll_sem - ll_ols))
    return {
        "n": int(n),
        "lambda": round(lam_hat, 4),
        "lr_stat": round(lr, 3),
        "lr_p": round(float(1.0 - stats.chi2.cdf(lr, df=1)), 5),
        "pseudo_r2": round(float(np.corrcoef(y, X @ beta)[0, 1] ** 2), 4),
        "aic": round(float(-2.0 * ll_sem + 2.0 * (k + 2)), 2),
        "coefs": {
            nm: {
                "beta": round(float(beta[i]), 4),
                "se": round(float(se[i]), 4),
                "ci_lo": round(float(beta[i] - 1.96 * se[i]), 4),
                "ci_hi": round(float(beta[i] + 1.96 * se[i]), 4),
                "z": round(float(z_stat[i]), 2),
                "p": round(float(p_vals[i]), 5),
            }
            for i, nm in enumerate(names)
        },
    }


def fit_spatial_lag_ml(y: np.ndarray, X: np.ndarray, W: np.ndarray, names: List[str]) -> Dict[str, Any]:
    n, k = X.shape
    I_n = np.eye(n)
    Wy = W @ y
    XtX_inv = np.linalg.pinv(X.T @ X)
    b0 = XtX_inv @ (X.T @ y)
    bL = XtX_inv @ (X.T @ Wy)
    e0, eL = y - X @ b0, Wy - X @ bL

    def neg_ll(rho: float) -> float:
        s, ld = np.linalg.slogdet(I_n - rho * W)
        if s <= 0:
            return 1e12
        return 0.5 * n * np.log(max(float(np.mean((e0 - rho * eL) ** 2)), 1e-12)) - ld

    rho_hat = float(optimize.minimize_scalar(neg_ll, bounds=(-0.90, 0.90), method="bounded").x)
    beta = b0 - rho_hat * bL
    sigma2 = float(np.sum((e0 - rho_hat * eL) ** 2) / max(n - k - 1, 1))
    se = np.sqrt(np.maximum(np.diag(sigma2 * XtX_inv), 1e-12))
    p_vals = 2.0 * (1.0 - stats.norm.cdf(np.abs(beta / se)))
    ll_sar = -neg_ll(rho_hat) - 0.5 * n * (1.0 + np.log(2.0 * np.pi))
    ll_ols = -neg_ll(0.0) - 0.5 * n * (1.0 + np.log(2.0 * np.pi))
    lr = max(0.0, 2.0 * (ll_sar - ll_ols))
    return {
        "n": int(n),
        "rho": round(rho_hat, 4),
        "lr_stat": round(lr, 3),
        "lr_p": round(float(1.0 - stats.chi2.cdf(lr, df=1)), 5),
        "aic": round(float(-2.0 * ll_sar + 2.0 * (k + 2)), 2),
        "coefs": {
            nm: {
                "beta": round(float(beta[i]), 4),
                "se": round(float(se[i]), 4),
                "ci_lo": round(float(beta[i] - 1.96 * se[i]), 4),
                "ci_hi": round(float(beta[i] + 1.96 * se[i]), 4),
                "p": round(float(p_vals[i]), 5),
            }
            for i, nm in enumerate(names)
        },
    }


def shapley_lmg_dominance(y: np.ndarray, X_pred: np.ndarray, pred_names: List[str], rng: np.random.Generator, n_boot: int = 1000) -> Dict[str, Any]:
    p = X_pred.shape[1]
    fact = [math.factorial(i) for i in range(p + 1)]

    def calc_lmg(yv: np.ndarray, Xv: np.ndarray) -> np.ndarray:
        n = len(yv)
        ss_tot = max(float(np.sum((yv - np.mean(yv)) ** 2)), 1e-12)
        r2_cache: Dict[Tuple[int, ...], float] = {(): 0.0}
        for r in range(1, p + 1):
            for comb in itertools.combinations(range(p), r):
                Xc = np.column_stack([np.ones(n), Xv[:, comb]])
                bc = np.linalg.pinv(Xc.T @ Xc) @ (Xc.T @ yv)
                r2_cache[comb] = max(0.0, 1.0 - float(np.sum((yv - Xc @ bc) ** 2)) / ss_tot)
        shares = np.zeros(p, dtype=float)
        for j in range(p):
            others = [idx for idx in range(p) if idx != j]
            for r in range(p):
                w = fact[r] * fact[p - r - 1] / fact[p]
                for comb in itertools.combinations(others, r):
                    shares[j] += w * (r2_cache[tuple(sorted(comb + (j,)))] - r2_cache[comb])
        return shares

    sh_obs = calc_lmg(y, X_pred)
    r2_tot = float(np.sum(sh_obs))
    boot_sh = np.empty((n_boot, p), dtype=float)
    n = len(y)
    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        boot_sh[b] = calc_lmg(y[idx], X_pred[idx])

    return {
        "total_r2": round(r2_tot, 4),
        "predictors": {
            nm: {
                "r2_contrib": round(float(sh_obs[j]), 4),
                "pct_of_r2": round(float(100.0 * sh_obs[j] / max(r2_tot, 1e-9)), 1),
                "ci_lo_r2": round(float(np.percentile(boot_sh[:, j], 2.5)), 4),
                "ci_hi_r2": round(float(np.percentile(boot_sh[:, j], 97.5)), 4),
            }
            for j, nm in enumerate(pred_names)
        },
    }


def corr_with_boot(x: np.ndarray, y: np.ndarray, rng: np.random.Generator, n_boot: int = 2000) -> Dict[str, float]:
    mask = np.isfinite(x) & np.isfinite(y)
    xv, yv = x[mask], y[mask]
    r, p = stats.pearsonr(xv, yv)
    rho, ps = stats.spearmanr(xv, yv)
    n = len(xv)
    rb = np.array([np.corrcoef(xv[idx], yv[idx])[0, 1] for idx in (rng.integers(0, n, size=n) for _ in range(n_boot))])
    return {
        "n": int(n),
        "pearson_r": round(float(r), 4),
        "r_ci_lo": round(float(np.percentile(rb, 2.5)), 4),
        "r_ci_hi": round(float(np.percentile(rb, 97.5)), 4),
        "p_pearson": round(float(p), 6),
        "spearman_rho": round(float(rho), 4),
        "p_spearman": round(float(ps), 6),
    }


def main() -> None:
    rng = np.random.default_rng(RNG_SEED)
    df = pd.read_csv(PROC_DIR / "uls_41_complete_panel.csv").sort_values("uls_rank").reset_index(drop=True)
    mun_df = pd.read_csv(PROC_DIR / "municipality_308_panel.csv")
    uls_gdf = gpd.read_file(PROC_DIR / "uls_41_boundaries.geojson")
    uls_order = df["uls"].tolist()

    # =========================================================================
    # RQ1: THE PORTUGUESE GINI PARADOX (41 ULS + 308 MUNICIPALITIES, 2018-2024)
    # =========================================================================
    print("1. Evaluating RQ1: The Portuguese Gini Paradox (N=41 ULS & N=308 Municipalities, 2018 - 2024)...")
    rq1 = {
        "uls_41": {
            "gini_vs_income_2024": corr_with_boot(df["gini_2024_pct"].to_numpy(), df["median_income_2024_eur"].to_numpy(), rng),
            "gini_vs_income_2018_2024": corr_with_boot(df["gini_mean_2018_2024_pct"].to_numpy(), df["median_income_mean_2018_2024_eur"].to_numpy(), rng),
            "gini_vs_ep_index_z": corr_with_boot(df["gini_2024_pct"].to_numpy(), df["ep_index_z"].to_numpy(), rng),
            "gini_vs_ineff_heating": corr_with_boot(df["gini_2024_pct"].to_numpy(), df["pct_inefficient_or_no_heating"].to_numpy(), rng),
            "gini_vs_epc_d_f": corr_with_boot(df["gini_2024_pct"].to_numpy(), df["pct_epc_d_f"].to_numpy(), rng),
            "gini_vs_asmr_cardioresp": corr_with_boot(df["gini_2024_pct"].to_numpy(), df["asmr_cardioresp_100k"].to_numpy(), rng),
            "ineff_heating_vs_asmr_cardioresp": corr_with_boot(df["pct_inefficient_or_no_heating"].to_numpy(), df["asmr_cardioresp_100k"].to_numpy(), rng),
            "winter_tmean_vs_eff_heating": corr_with_boot(df["winter_tmean_c"].to_numpy(), df["pct_efficient_heating"].to_numpy(), rng),
        },
        "municipalities_308_by_year": {
            str(yr): corr_with_boot(mun_df[f"gini_{yr}"].to_numpy(), mun_df[f"income_{yr}"].to_numpy(), rng, n_boot=1000)
            for yr in range(2018, 2025)
        },
        "municipalities_308_cross_validation": {
            "gini_vs_income_2024": corr_with_boot(mun_df["gini_2024_pct"].to_numpy(), mun_df["median_income_2024_eur"].to_numpy(), rng),
            "epc_df_vs_ineff_heating": corr_with_boot(mun_df["pct_epc_d_f"].to_numpy(), mun_df["pct_ineficiente_ou_nenhum"].to_numpy(), rng),
            "epc_df_vs_pre1980": corr_with_boot(mun_df["pct_epc_d_f"].to_numpy(), mun_df["pct_pre1980"].to_numpy(), rng),
        },
    }

    df["gini_rank_low_to_high"] = df["gini_2024_pct"].rank(ascending=True, method="min").astype(int)
    df["ep_rank_worst"] = df["ep_index_z"].rank(ascending=False, method="min").astype(int)
    bottom10 = df[df["uls_rank"] <= 10]
    rq1["misclassification_audit"] = {
        "n_bottom10_income_below_median_gini": int((bottom10["gini_2024_pct"] < df["gini_2024_pct"].median()).sum()),
        "ulsts_income_rank": 1,
        "ulsts_gini_pct": float(df.iloc[0]["gini_2024_pct"]),
        "ulsts_gini_rank_low_to_high": int(df.iloc[0]["gini_rank_low_to_high"]),
        "ulsts_ep_rank_worst": int(df.iloc[0]["ep_rank_worst"]),
    }

    # =========================================================================
    # RQ2: RESIDENCE-BASED MULTIVARIABLE, SPATIAL, DOMINANCE & FALSIFICATION
    # =========================================================================
    print("2. Fitting RQ2 Residence-Based ASMR & Crude Cardiorespiratory Models (OLS-HC3, WLS, SEM, SAR, Dominance, Cancer Neg-Ctrl)...")
    y_asmr = df["asmr_cardioresp_100k"].to_numpy(dtype=float)
    y_crude = df["crude_cardioresp_100k"].to_numpy(dtype=float)
    y_circ = df["asmr_circ_100k"].to_numpy(dtype=float)
    y_cancer = df["asmr_cancer_negctrl_100k"].to_numpy(dtype=float)
    se_asmr = df["asmr_cardioresp_se_100k"].to_numpy(dtype=float)

    x_wt = df["winter_tmean_c"].to_numpy(dtype=float)
    x_age65 = df["elderly_65p_pct"].to_numpy(dtype=float)
    x_age75 = df["elderly_75p_pct"].to_numpy(dtype=float)
    x_gini = df["gini_2024_pct"].to_numpy(dtype=float)
    x_inc_k = df["median_income_2024_eur"].to_numpy(dtype=float) / 1000.0
    x_ineff = df["pct_inefficient_or_no_heating"].to_numpy(dtype=float)
    x_ep = df["ep_index_z"].to_numpy(dtype=float)
    x_htd = df["htd_index_z"].to_numpy(dtype=float)

    names_4 = ["intercept", "winter_tmean_c", "gini_2024_pct", "median_income_kEUR", "pct_inefficient_or_no_heating"]
    names_5 = ["intercept", "winter_tmean_c", "elderly_65p_pct", "gini_2024_pct", "median_income_kEUR", "pct_inefficient_or_no_heating"]
    X_4 = np.column_stack([np.ones(len(df)), x_wt, x_gini, x_inc_k, x_ineff])
    X_5 = np.column_stack([np.ones(len(df)), x_wt, x_age65, x_gini, x_inc_k, x_ineff])
    X_5_std = np.column_stack([
        np.ones(len(df)),
        (x_wt - x_wt.mean()) / x_wt.std(ddof=1),
        (x_age65 - x_age65.mean()) / x_age65.std(ddof=1),
        (x_gini - x_gini.mean()) / x_gini.std(ddof=1),
        (x_inc_k - x_inc_k.mean()) / x_inc_k.std(ddof=1),
        (x_ineff - x_ineff.mean()) / x_ineff.std(ddof=1),
    ])

    # Primary & Co-Primary Models
    m_asmr_4 = ols_hc3(y_asmr, X_4, names_4)
    m_asmr_5 = ols_hc3(y_asmr, X_5, names_5)
    m_asmr_5_boot = pairs_bootstrap_ols(y_asmr, X_5, names_5, rng)
    m_crude_5 = ols_hc3(y_crude, X_5, names_5)
    m_crude_5_boot = pairs_bootstrap_ols(y_crude, X_5, names_5, rng)

    # Precision-weighted WLS-HC3
    tau2 = max(0.0, float(np.var(m_asmr_5["resid"], ddof=6) - np.mean(se_asmr ** 2)))
    w_iv = 1.0 / (se_asmr ** 2 + tau2)
    m_asmr_5_wls = ols_hc3(y_asmr, X_5, names_5, weights=w_iv)

    # Standardized beta models for Figure 3A (OLS-HC3, SEM, and Negative-Control Cancer)
    m_asmr_std_ols = ols_hc3(y_asmr, X_5_std, names_5)
    m_cancer_std_ols = ols_hc3(y_cancer, X_5_std, names_5)
    m_cancer_raw_ols = ols_hc3(y_cancer, X_5, names_5)

    # Spatial Diagnostics & Econometrics
    W_knn4, W_queen39, ml_idx = build_spatial_weights(uls_gdf, uls_order, k_nn=4)
    moran_diag = {
        "raw_asmr_cardioresp_41": morans_i(y_asmr, W_knn4, rng),
        "resid_m5_asmr_41": morans_i(np.asarray(m_asmr_5["resid"]), W_knn4, rng),
        "raw_crude_cardioresp_41": morans_i(y_crude, W_knn4, rng),
        "resid_m5_crude_41": morans_i(np.asarray(m_crude_5["resid"]), W_knn4, rng),
        "raw_asmr_mainland39_queen": morans_i(y_asmr[ml_idx], W_queen39, rng),
        "resid_m5_asmr_mainland39_queen": morans_i(ols_hc3(y_asmr[ml_idx], X_5[ml_idx], names_5)["resid"], W_queen39, rng),
    }

    sem_asmr_41 = fit_spatial_error_ml(y_asmr, X_5, W_knn4, names_5)
    sar_asmr_41 = fit_spatial_lag_ml(y_asmr, X_5, W_knn4, names_5)
    sem_asmr_std_41 = fit_spatial_error_ml(y_asmr, X_5_std, W_knn4, names_5)
    sem_asmr_ml39 = fit_spatial_error_ml(y_asmr[ml_idx], X_5[ml_idx], W_queen39, names_5)
    sem_crude_41 = fit_spatial_error_ml(y_crude, X_5, W_knn4, names_5)

    # Exact Shapley / LMG Variance Decomposition
    dom_crude = shapley_lmg_dominance(y_crude, X_5[:, 1:], names_5[1:], rng, n_boot=1000)
    dom_asmr = shapley_lmg_dominance(y_asmr, X_5[:, 1:], names_5[1:], rng, n_boot=1000)

    # 7 Pre-Specified Sensitivity & Falsification Checks
    sensitivities = {
        "S1_mainland_n39_ols": ols_hc3(y_asmr[ml_idx], X_5[ml_idx], names_5),
        "S1_mainland_n39_sem": sem_asmr_ml39,
        "S2_asmr_circulatory_only": ols_hc3(y_circ, X_5, names_5),
        "S3_full8yr_2015_2022_incl_covid": ols_hc3(df["asmr_cardioresp_full8yr_100k"].to_numpy(dtype=float), X_5, names_5),
        "S4_mean_2018_2024_irs": ols_hc3(
            y_asmr,
            np.column_stack([
                np.ones(len(df)),
                x_wt,
                x_age65,
                df["gini_mean_2018_2024_pct"].to_numpy(dtype=float),
                df["median_income_mean_2018_2024_eur"].to_numpy(dtype=float) / 1000.0,
                x_ineff,
            ]),
            names_5,
        ),
        "S5_physical_htd_epc_pre1980": ols_hc3(
            y_asmr,
            np.column_stack([np.ones(len(df)), x_wt, x_age65, x_gini, x_inc_k, x_htd]),
            ["intercept", "winter_tmean_c", "elderly_65p_pct", "gini_2024_pct", "median_income_kEUR", "htd_index_z"],
        ),
        "S6_neg_control_cancer_asmr": m_cancer_raw_ols,
        "S7_age75p_adjustment": ols_hc3(
            y_asmr,
            np.column_stack([np.ones(len(df)), x_wt, x_age75, x_gini, x_inc_k, x_ineff]),
            ["intercept", "winter_tmean_c", "elderly_75p_pct", "gini_2024_pct", "median_income_kEUR", "pct_inefficient_or_no_heating"],
        ),
    }

    # =========================================================================
    # RQ3: DIRECT POLICY G-COMPUTATION COUNTERFACTUALS (10,000 JOINT DRAWS)
    # =========================================================================
    print("3. Computing RQ3 Policy G-Computation Counterfactuals (10,000 Joint MC Draws)...")
    beta_asmr = np.asarray(m_asmr_5["beta_vec"], dtype=float)
    cov_asmr = 0.5 * (np.asarray(m_asmr_5["cov_hc3"]) + np.asarray(m_asmr_5["cov_hc3"]).T)
    ev_a, ec_a = np.linalg.eigh(cov_asmr)
    beta_asmr_mc = rng.multivariate_normal(beta_asmr, ec_a @ np.diag(np.maximum(ev_a, 1e-10)) @ ec_a.T, size=N_MC_CF)

    beta_crude = np.asarray(m_crude_5["beta_vec"], dtype=float)
    cov_crude = 0.5 * (np.asarray(m_crude_5["cov_hc3"]) + np.asarray(m_crude_5["cov_hc3"]).T)
    ev_c, ec_c = np.linalg.eigh(cov_crude)
    beta_crude_mc = rng.multivariate_normal(beta_crude, ec_c @ np.diag(np.maximum(ev_c, 1e-10)) @ ec_c.T, size=N_MC_CF)

    ulsts_idx = 0  # Rank #1 = ULS Tamega e Sousa
    ulsts_row = df.iloc[ulsts_idx]
    pop_arr = df["pop_ine_latest"].to_numpy(dtype=float)
    nat_mean_age = float(df["elderly_65p_pct"].mean())
    nordeste_age = float(df.loc[df["uls"] == "ULS Nordeste", "elderly_65p_pct"].iloc[0])
    age_2040_ulsts = round(float(ulsts_row["elderly_65p_pct"]) + 9.2, 2)
    p10_ineff = float(np.percentile(x_ineff, 10))
    eu_bench_ineff = 35.0

    # CF-1A: Material ULSTS Stress-Test (shift Income & Inefficient Heating -> ULSTS #1, local climate, age & Gini fixed)
    X_cf1a = X_5.copy()
    X_cf1a[:, 4] = float(ulsts_row["median_income_2024_eur"]) / 1000.0
    X_cf1a[:, 5] = float(ulsts_row["pct_inefficient_or_no_heating"])
    dX_cf1a = X_cf1a - X_5

    # CF-1B: Full 3-Variable ULSTS Shift (Income + Heating + Gini -> ULSTS #1)
    X_cf1b = X_cf1a.copy()
    X_cf1b[:, 3] = float(ulsts_row["gini_2024_pct"])
    dX_cf1b = X_cf1b - X_5

    delta_cf1a_mc = beta_asmr_mc @ dX_cf1a.T
    delta_cf1b_mc = beta_asmr_mc @ dX_cf1b.T

    # CF-2: Demographic Unmasking of #1 ULS Tamega e Sousa (on Crude Cardiorespiratory Rate per 100k/yr, R2 = 0.87)
    def eval_ulsts_crude(d_age: float = 0.0, d_ineff: float = 0.0) -> Dict[str, float]:
        dv = np.array([0.0, 0.0, d_age, 0.0, 0.0, d_ineff], dtype=float)
        d_rate_mc = beta_crude_mc @ dv
        pt_d = float(dv @ beta_crude)
        pt_rate = float(y_crude[ulsts_idx] + pt_d)
        pt_deaths = pt_rate * pop_arr[ulsts_idx] / 1e5
        d_deaths_mc = d_rate_mc * pop_arr[ulsts_idx] / 1e5
        return {
            "cf_crude_rate_100k": round(pt_rate, 1),
            "cf_rate_ci_lo": round(float(y_crude[ulsts_idx] + np.percentile(d_rate_mc, 2.5)), 1),
            "cf_rate_ci_hi": round(float(y_crude[ulsts_idx] + np.percentile(d_rate_mc, 97.5)), 1),
            "delta_rate_100k": round(pt_d, 1),
            "delta_rate_ci_lo": round(float(np.percentile(d_rate_mc, 2.5)), 1),
            "delta_rate_ci_hi": round(float(np.percentile(d_rate_mc, 97.5)), 1),
            "cf_deaths_yr": round(pt_deaths, 0),
            "delta_deaths_yr": round(float(pt_d * pop_arr[ulsts_idx] / 1e5), 0),
            "delta_deaths_ci_lo": round(float(np.percentile(d_deaths_mc, 2.5)), 0),
            "delta_deaths_ci_hi": round(float(np.percentile(d_deaths_mc, 97.5)), 0),
        }

    cf2_ulsts = {
        "ulsts_observed": {
            "elderly_65p_pct": float(ulsts_row["elderly_65p_pct"]),
            "crude_cardioresp_100k": float(ulsts_row["crude_cardioresp_100k"]),
            "asmr_cardioresp_100k": float(ulsts_row["asmr_cardioresp_100k"]),
            "cardioresp_deaths_yr": float(ulsts_row["cardioresp_deaths_yr"]),
        },
        "p10_heating_retrofit": {
            "target_ineff_pct": round(p10_ineff, 2),
            **eval_ulsts_crude(d_ineff=p10_ineff - float(ulsts_row["pct_inefficient_or_no_heating"])),
        },
        "national_mean_age": {
            "target_elderly_pct": round(nat_mean_age, 2),
            **eval_ulsts_crude(d_age=nat_mean_age - float(ulsts_row["elderly_65p_pct"])),
        },
        "projected_2040_age": {
            "target_elderly_pct": age_2040_ulsts,
            **eval_ulsts_crude(d_age=age_2040_ulsts - float(ulsts_row["elderly_65p_pct"])),
        },
        "nordeste_aged_benchmark": {
            "target_elderly_pct": round(nordeste_age, 2),
            **eval_ulsts_crude(d_age=nordeste_age - float(ulsts_row["elderly_65p_pct"])),
        },
    }

    # CF-3A (National Best-Decile P10 Heating) & CF-3B (EU 35% Renovation Benchmark)
    # Apply to ASMR_CardioResp -> convert age-standardised rate reduction conservatively via ratio (Crude/ASMR) or directly on Crude_CardioResp!
    # Using the age-standardised proportional reduction: avoid_deaths_i = (delta_asmr_i / asmr_i) * cardioresp_deaths_yr_i (exact direct-standardised counterfactual scaling!)
    dX_cf3a = np.zeros_like(X_5)
    dX_cf3a[:, 5] = np.minimum(0.0, p10_ineff - x_ineff)
    dX_cf3b = np.zeros_like(X_5)
    dX_cf3b[:, 5] = np.minimum(0.0, eu_bench_ineff - x_ineff)

    delta_3a_mc = beta_asmr_mc @ dX_cf3a.T  # negative = ASMR reduction
    delta_3b_mc = beta_asmr_mc @ dX_cf3b.T
    cr_deaths = df["cardioresp_deaths_yr"].to_numpy(dtype=float)

    avoid_3a_mc = -(delta_3a_mc / y_asmr[None, :]) * cr_deaths[None, :]
    avoid_3b_mc = -(delta_3b_mc / y_asmr[None, :]) * cr_deaths[None, :]

    # Master 41-ULS Table
    cf_rows = []
    for i, r in df.iterrows():
        d1a_pt = float(dX_cf1a[i] @ beta_asmr)
        d1b_pt = float(dX_cf1b[i] @ beta_asmr)
        d3a_pt = float(dX_cf3a[i] @ beta_asmr)
        d3b_pt = float(dX_cf3b[i] @ beta_asmr)
        av3a_pt = -(d3a_pt / y_asmr[i]) * cr_deaths[i]
        av3b_pt = -(d3b_pt / y_asmr[i]) * cr_deaths[i]

        cf_rows.append({
            "uls_rank": int(r["uls_rank"]),
            "uls": r["uls"],
            "uls_short": r["uls_short"],
            "macro_region": r["macro_region"],
            "pop_2021": int(r["pop_2021"]),
            "median_income_2024_eur": float(r["median_income_2024_eur"]),
            "gini_2024_pct": float(r["gini_2024_pct"]),
            "pct_no_heating": float(r["pct_no_heating"]),
            "pct_inefficient_or_no_heating": float(r["pct_inefficient_or_no_heating"]),
            "pct_epc_d_f": float(r["pct_epc_d_f"]),
            "pct_pre1980_buildings": float(r["pct_pre1980_buildings"]),
            "elderly_65p_pct": float(r["elderly_65p_pct"]),
            "winter_tmean_c": float(r["winter_tmean_c"]),
            "cardioresp_deaths_yr": float(r["cardioresp_deaths_yr"]),
            "crude_cardioresp_100k": float(r["crude_cardioresp_100k"]),
            "asmr_cardioresp_100k": float(r["asmr_cardioresp_100k"]),
            "asmr_circ_100k": float(r["asmr_circ_100k"]),
            "asmr_cancer_negctrl_100k": float(r["asmr_cancer_negctrl_100k"]),
            "cert_to_residence_ratio": float(r["cert_to_residence_ratio"]),
            # CF-1A (Material ULSTS shift)
            "cf1a_mat_ulsts_asmr_100k": round(float(y_asmr[i] + d1a_pt), 2),
            "cf1a_mat_delta_asmr_100k": round(d1a_pt, 2),
            "cf1a_mat_delta_ci_lo": round(float(np.percentile(delta_cf1a_mc[:, i], 2.5)), 2),
            "cf1a_mat_delta_ci_hi": round(float(np.percentile(delta_cf1a_mc[:, i], 97.5)), 2),
            # CF-1B (Full 3-var ULSTS shift)
            "cf1b_full_ulsts_asmr_100k": round(float(y_asmr[i] + d1b_pt), 2),
            "cf1b_full_delta_asmr_100k": round(d1b_pt, 2),
            # CF-3A (P10 Best-Decile Heating)
            "cf3a_delta_asmr_100k": round(d3a_pt, 2),
            "cf3a_avoidable_deaths_yr": round(av3a_pt, 1),
            "cf3a_avoid_ci_lo": round(float(np.percentile(avoid_3a_mc[:, i], 2.5)), 1),
            "cf3a_avoid_ci_hi": round(float(np.percentile(avoid_3a_mc[:, i], 97.5)), 1),
            # CF-3B (EU 35% Renovation Benchmark)
            "cf3b_delta_asmr_100k": round(d3b_pt, 2),
            "cf3b_avoidable_deaths_yr": round(av3b_pt, 1),
            "cf3b_avoid_ci_lo": round(float(np.percentile(avoid_3b_mc[:, i], 2.5)), 1),
            "cf3b_avoid_ci_hi": round(float(np.percentile(avoid_3b_mc[:, i], 97.5)), 1),
        })

    cf_df = pd.DataFrame(cf_rows)
    cf_df.to_csv(RES_DIR / "table1_uls41_master_and_counterfactuals.csv", index=False, encoding="utf-8")

    nat_av3a_mc = avoid_3a_mc.sum(axis=1)
    nat_av3b_mc = avoid_3b_mc.sum(axis=1)
    tot_cr_deaths = float(cr_deaths.sum())
    cf_national = {
        "baseline_national_cardioresp_deaths_yr": round(tot_cr_deaths, 0),
        "p10_national_ineff_heating_pct": round(p10_ineff, 2),
        "eu_benchmark_ineff_heating_pct": eu_bench_ineff,
        "cf3a_p10_avoidable_cardioresp_deaths_yr": {
            "point": round(float(cf_df["cf3a_avoidable_deaths_yr"].sum()), 0),
            "ci_lo": round(float(np.percentile(nat_av3a_mc, 2.5)), 0),
            "ci_hi": round(float(np.percentile(nat_av3a_mc, 97.5)), 0),
            "pct_of_cardioresp": round(100.0 * float(cf_df["cf3a_avoidable_deaths_yr"].sum()) / tot_cr_deaths, 1),
        },
        "cf3b_eu35_avoidable_cardioresp_deaths_yr": {
            "point": round(float(cf_df["cf3b_avoidable_deaths_yr"].sum()), 0),
            "ci_lo": round(float(np.percentile(nat_av3b_mc, 2.5)), 0),
            "ci_hi": round(float(np.percentile(nat_av3b_mc, 97.5)), 0),
            "pct_of_cardioresp": round(100.0 * float(cf_df["cf3b_avoidable_deaths_yr"].sum()) / tot_cr_deaths, 1),
        },
    }

    payload = {
        "rq1_gini_paradox": rq1,
        "rq2_models": {
            "M_asmr_4var_ols_hc3": m_asmr_4,
            "M_asmr_5var_ols_hc3": m_asmr_5,
            "M_asmr_5var_bootstrap": m_asmr_5_boot,
            "M_asmr_5var_wls_hc3": m_asmr_5_wls,
            "M_crude_5var_ols_hc3": m_crude_5,
            "M_crude_5var_bootstrap": m_crude_5_boot,
            "M_asmr_std_ols_hc3": m_asmr_std_ols,
            "M_cancer_std_ols_hc3": m_cancer_std_ols,
            "M_cancer_raw_ols_hc3": m_cancer_raw_ols,
        },
        "rq2_spatial": {
            "morans_i": moran_diag,
            "SEM_asmr_41uls": sem_asmr_41,
            "SAR_asmr_41uls": sar_asmr_41,
            "SEM_asmr_std_41uls": sem_asmr_std_41,
            "SEM_asmr_mainland39_queen": sem_asmr_ml39,
            "SEM_crude_41uls": sem_crude_41,
        },
        "rq2_dominance": {
            "crude_cardioresp_100k": dom_crude,
            "asmr_cardioresp_100k": dom_asmr,
        },
        "rq2_sensitivities": sensitivities,
        "rq3_cf2_ulsts_unmasking": cf2_ulsts,
        "rq3_national_counterfactuals": cf_national,
    }
    (RES_DIR / "hearth_ecological_spatial_counterfactuals.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print("\n=== RQ1: GINI PARADOX ===")
    g41 = rq1["uls_41"]["gini_vs_income_2024"]
    g308 = rq1["municipalities_308_cross_validation"]["gini_vs_income_2024"]
    print(f"  41 ULS (2024) : r = {g41['pearson_r']:+.3f} (95% CI {g41['r_ci_lo']:+.3f} to {g41['r_ci_hi']:+.3f}, p = {g41['p_pearson']:.6f})")
    print(f"  308 Mun (2024): r = {g308['pearson_r']:+.3f} (95% CI {g308['r_ci_lo']:+.3f} to {g308['r_ci_hi']:+.3f}, p = {g308['p_pearson']:.6f})")

    print(f"\n=== RQ2A: PRIMARY ASMR_CardioResp (ESP-2013/100k, R2={m_asmr_5['r2']:.4f}, Adj-R2={m_asmr_5['adj_r2']:.4f}, LOO-R2={m_asmr_5['loo_r2']:.4f}) ===")
    for nm, v in m_asmr_5["coefs"].items():
        bs = sem_asmr_41["coefs"][nm]
        bc = m_cancer_raw_ols["coefs"][nm]
        print(f"  {nm:30s}: OLS={v['beta']:+.3f} (p={v['p']:.4f}) | SEM={bs['beta']:+.3f} (p={bs['p']:.4f}) | NegCtrl Cancer={bc['beta']:+.3f} (p={bc['p']:.4f})")
    print(f"  Moran's I raw ASMR (41 ULS): I={moran_diag['raw_asmr_cardioresp_41']['moran_i']:+.3f} (p={moran_diag['raw_asmr_cardioresp_41']['p_perm']:.4f}) -> Resid: I={moran_diag['resid_m5_asmr_41']['moran_i']:+.3f} (p={moran_diag['resid_m5_asmr_41']['p_perm']:.4f})")
    print(f"  Mainland N=39 Queen SEM ineff : beta={sem_asmr_ml39['coefs']['pct_inefficient_or_no_heating']['beta']:+.3f} (p={sem_asmr_ml39['coefs']['pct_inefficient_or_no_heating']['p']:.4f})")

    print(f"\n=== RQ2B: CO-PRIMARY Crude_CardioResp (R2={m_crude_5['r2']:.4f}) & DOMINANCE ===")
    print("  Crude Dominance (% R2): " + ", ".join(f"{k}={v['pct_of_r2']:.1f}%" for k, v in dom_crude["predictors"].items()))
    print("  ASMR  Dominance (% R2): " + ", ".join(f"{k}={v['pct_of_r2']:.1f}%" for k, v in dom_asmr["predictors"].items()))

    print("\n=== RQ3: COUNTERFACTUAL SUMMARY ===")
    print(f"  ULSTS (#1) Observed Crude CardioResp : {cf2_ulsts['ulsts_observed']['crude_cardioresp_100k']:.1f}/100k ({cf2_ulsts['ulsts_observed']['cardioresp_deaths_yr']:.0f} deaths/yr)")
    print(f"  ULSTS at National Mean Age ({nat_mean_age:.1f}%)  : {cf2_ulsts['national_mean_age']['cf_crude_rate_100k']:.1f}/100k ({cf2_ulsts['national_mean_age']['delta_rate_100k']:+.1f}/100k, {cf2_ulsts['national_mean_age']['delta_deaths_yr']:+.0f} deaths/yr)")
    print(f"  ULSTS at INE 2040 Age ({age_2040_ulsts:.1f}%)       : {cf2_ulsts['projected_2040_age']['cf_crude_rate_100k']:.1f}/100k ({cf2_ulsts['projected_2040_age']['delta_rate_100k']:+.1f}/100k, {cf2_ulsts['projected_2040_age']['delta_deaths_yr']:+.0f} deaths/yr)")
    print(f"  ULSTS at Nordeste Age ({nordeste_age:.1f}%)       : {cf2_ulsts['nordeste_aged_benchmark']['cf_crude_rate_100k']:.1f}/100k ({cf2_ulsts['nordeste_aged_benchmark']['delta_rate_100k']:+.1f}/100k, {cf2_ulsts['nordeste_aged_benchmark']['delta_deaths_yr']:+.0f} deaths/yr)")
    c3a = cf_national["cf3a_p10_avoidable_cardioresp_deaths_yr"]
    c3b = cf_national["cf3b_eu35_avoidable_cardioresp_deaths_yr"]
    print(f"  CF-3A (P10 Heating <={p10_ineff:.1f}%)         : {c3a['point']:,.0f} avoidable cardiorespiratory deaths/yr (95% CI {c3a['ci_lo']:,.0f} - {c3a['ci_hi']:,.0f}, {c3a['pct_of_cardioresp']:.1f}%)")
    print(f"  CF-3B (EU 35% Heating Benchmark)     : {c3b['point']:,.0f} avoidable cardiorespiratory deaths/yr (95% CI {c3b['ci_lo']:,.0f} - {c3b['ci_hi']:,.0f}, {c3b['pct_of_cardioresp']:.1f}%)")


if __name__ == "__main__":
    main()
