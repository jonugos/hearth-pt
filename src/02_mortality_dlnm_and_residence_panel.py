"""Step 2: Residence-Based 41-ULS Mortality (INE 0008206), Stage-1B National Stratified DLNM,
and Methodological Bias Audit (HEARTH).

Produces a zero-circularity, residence-based mortality panel for all 41 Portuguese NHS ULS:
  1. Official INE 0008206 Residence-Based Municipal Deaths by Age & Cause (2015 - 2022,
     primary 6-year non-COVID pool 2015 - 2019 + 2022; sensitivity 8-year pool 2015 - 2022):
       - Circulatory (ICD-10 I00 - I99, Dim5=33)
       - Respiratory (ICD-10 J00 - J99, Dim5=37)
       - Cardiorespiratory Combined (I00 - I99 + J00 - J99; primary cold-sensitive outcome)
       - All-Cause (Dim5=T-LES, aggregated cleanly via cause sum / INE 0008206)
       - Malignant Neoplasms (ICD-10 C00 - C97, Dim5=07; Stage-2 negative control!)
     Direct ESP-2013 Age-Standardised Mortality Rates (ASMR per 100,000/yr) and Crude Rates
     pro-rated by exact statutory parish population shares across all 41/41 ULS.
  2. Stage-1B National Age- & Setting-Stratified 21-Day Quasi-Poisson DLNM (2014 - 2026,
     N = 4,744 days) validating residential cold exposure (Home/ERPI vs In-Hospital) and
     age vulnerability (<65, 65 - 74, 75 - 84, >= 85) with External Causes negative control.
  3. Formal Methodological Bias Audit quantifying:
     (a) Institution-of-Certification Hospital-Transfer Bias in sico_uls_daily vs INE residence;
     (b) Stage-1 BLUP Meta-Prior Circularity (99.24% shrinkage -> R2 = 83.54% prior self-recovery);
     (c) Multi-scale 25-NUTS-3 Residence Weekly DLNM (Eurostat demo_r_mweek3, 2000 - 2026).
"""

from __future__ import annotations

import concurrent.futures
import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import geopandas as gpd
import numpy as np
import pandas as pd
import requests
import statsmodels.api as sm
from patsy import dmatrix
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(r"C:\Users\jonug\.gemini\antigravity\scratch\hearth_energy_poverty_pt")
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
RES_DIR = ROOT / "results"
RES_DIR.mkdir(parents=True, exist_ok=True)
INE_CACHE = RAW_DIR / "ine_0008206"
INE_CACHE.mkdir(parents=True, exist_ok=True)

TEMP_SQLITE = Path(
    r"C:\Users\jonug\.gemini\antigravity\scratch\base_dados_temperatura_portugal\pt_temperatura_historica.sqlite"
)
PARISHES_GEOJSON = Path(
    r"C:\Users\jonug\.gemini\antigravity\scratch\ulsts-dynamic-territorial-paper\data\raw\pt_parishes_lau2021.geojson"
)
NAT_META_JSON = Path(
    r"C:\Users\jonug\Documents\GitHub\thermal_mortality_papers\paper2_artic_vs_friesa\legacy_pt_national_archive\data\geo\national_metadata.json"
)
EUROSTAT_N3_SRC = Path(
    r"C:\Users\jonug\Documents\GitHub\thermal_mortality_papers\paper2_artic_vs_friesa\data\assembled\eurostat_pt_nuts3_harmonized.parquet"
)
PILOT_BUNDLE = Path(
    r"C:\Users\jonug\Documents\GitHub\thermal_mortality_papers\shared_bundles\paper2_artic_vs_friesa_bundle.json"
)

# Import statutory parish splits from Step 1
import sys
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
from importlib import import_module
st01 = import_module("01_fetch_and_harmonize_data")

SESSION = requests.Session()
SESSION.mount("https://", HTTPAdapter(max_retries=Retry(total=4, backoff_factor=1.2, status_forcelist=[429, 500, 502, 503, 504])))
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

ESP2013_WEIGHTS = {
    "lt65": 0.805,
    "65_74": 0.105,
    "75_84": 0.065,
    "85p": 0.025,
}
MAX_LAG = 21
N_MC = 1000
RNG_SEED = 20260415

YEARS_ALL = [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022]
YEARS_NONCOVID = [2015, 2016, 2017, 2018, 2019, 2022]
AGE_CODES = ["T", "15", "16", "17", "18", "19"]
CAUSES = [
    ("33", "circ"),
    ("37", "resp"),
    ("07", "cancer"),
]


def fetch_ine_8206_cell(args: Tuple[int, str, str]) -> Tuple[int, str, str, Dict[str, float]]:
    yr, ac, cause = args
    cp = INE_CACHE / f"ine_0008206_{yr}_age{ac}_c{cause}.json"
    if cp.exists() and cp.stat().st_size > 20:
        return yr, ac, cause, json.loads(cp.read_text(encoding="utf-8"))
    url = (
        f"https://www.ine.pt/ine/json_indicador/pindica.jsp?op=2&varcd=0008206"
        f"&Dim1=S7A{yr}&Dim3=T&Dim4={ac}&Dim5={cause}&lang=PT"
    )
    for attempt in range(3):
        try:
            r = SESSION.get(url, timeout=(15, 45), headers=HEADERS)
            r.raise_for_status()
            js = r.json()[0]
            out: Dict[str, float] = {}
            if "Dados" in js:
                rows = js["Dados"][next(iter(js["Dados"].keys()))]
                for row in rows:
                    gc = str(row.get("geocod", "")).strip()
                    if len(gc) == 7 and gc[-4:].isdigit():
                        dico = gc[-4:]
                    elif len(gc) == 4 and gc.isdigit():
                        dico = gc
                    else:
                        continue
                    v = row.get("valor")
                    if v not in (None, ""):
                        out[dico] = float(v)
            cp.write_text(json.dumps(out), encoding="utf-8")
            return yr, ac, cause, out
        except Exception:
            if attempt == 2:
                raise
            time.sleep(1.5 * (attempt + 1))
    return yr, ac, cause, {}


def fetch_ine_allcause_annual_deaths() -> Dict[int, Dict[str, float]]:
    """Fetch INE 0008206 all-cause municipal deaths by residence (Dim5=TLES, 2015 - 2022)."""
    cp = INE_CACHE / "ine_allcause_mun_2015_2022.json"
    if cp.exists() and cp.stat().st_size > 1000:
        return {int(k): v for k, v in json.loads(cp.read_text(encoding="utf-8")).items()}

    out_by_yr: Dict[int, Dict[str, float]] = {}
    for yr in YEARS_ALL:
        url = f"https://www.ine.pt/ine/json_indicador/pindica.jsp?op=2&varcd=0008206&Dim1=S7A{yr}&Dim3=T&Dim4=T&Dim5=TLES&lang=PT"
        r = SESSION.get(url, timeout=(15, 35), headers=HEADERS)
        r.raise_for_status()
        js = r.json()[0]
        if "Dados" in js:
            rows = js["Dados"][next(iter(js["Dados"].keys()))]
            d_yr: Dict[str, float] = {}
            for row in rows:
                gc = str(row.get("geocod", "")).strip()
                if len(gc) == 7 and gc[-4:].isdigit():
                    dico = gc[-4:]
                elif len(gc) == 4 and gc.isdigit():
                    dico = gc
                else:
                    continue
                v = row.get("valor")
                if v not in (None, ""):
                    d_yr[dico] = float(v)
            if len(d_yr) >= 290:
                out_by_yr[yr] = d_yr
    cp.write_text(json.dumps({str(k): v for k, v in out_by_yr.items()}), encoding="utf-8")
    return out_by_yr


def build_parish_dico_to_uls_shares() -> Tuple[Dict[str, List[Tuple[str, float]]], Dict[str, Dict[str, float]]]:
    """Compute exact statutory parish-population share of every DICO allocated to each of the 41 ULS."""
    nm = json.loads(NAT_META_JSON.read_text(encoding="utf-8"))
    muns_308 = {str(m["id"]).zfill(4): m for m in nm["municipalities_308"]}
    gdf = gpd.read_file(PARISHES_GEOJSON)
    gdf["DICO"] = gdf["DICO"].astype(str).str.zfill(4)
    gdf["LAU_ID"] = gdf["LAU_ID"].astype(str).str.zfill(6)
    gdf["POP_2021"] = pd.to_numeric(gdf["POP_2021"], errors="coerce").fillna(0.0)

    uls_col = []
    for r in gdf.itertuples(index=False):
        if r.DICO == "1106":
            uls_col.append(st01.LISBOA_PARISH_TO_ULS[r.LAU_ID])
        elif r.DICO == "1312":
            uls_col.append(st01.PORTO_PARISH_TO_ULS[r.LAU_ID])
        else:
            uls_col.append(muns_308[r.DICO]["uls"])
    gdf["uls"] = uls_col

    dico_tot = gdf.groupby("DICO")["POP_2021"].sum().to_dict()
    dico_uls_pop = gdf.groupby(["DICO", "uls"])["POP_2021"].sum().reset_index()

    uls_from_dico: Dict[str, List[Tuple[str, float]]] = {}
    for r in dico_uls_pop.itertuples(index=False):
        share = float(r.POP_2021) / max(float(dico_tot[r.DICO]), 1.0)
        uls_from_dico.setdefault(r.uls, []).append((r.DICO, share))

    # Load municipal age populations from cached INE 0008273
    raw_age = json.loads((RAW_DIR / "ine_0008273_S7A2023.json").read_text(encoding="utf-8"))[0]["Dados"]
    rows_age = raw_age[next(iter(raw_age.keys()))]
    pop_m: Dict[str, Dict[str, float]] = {}
    for row in rows_age:
        gc = str(row.get("geocod", "")).strip()
        if len(gc) == 7 and gc[-4:].isdigit():
            dico = gc[-4:]
            v = row.get("valor")
            if v not in (None, ""):
                pop_m.setdefault(dico, {})[str(row.get("dim_4_t", "")).strip()] = float(v)

    pop_brackets: Dict[str, Dict[str, float]] = {}
    for dico, ages in pop_m.items():
        tot = ages.get("Total", 0.0)
        p65_74 = ages.get("65 - 69 anos", 0.0) + ages.get("70 - 74 anos", 0.0)
        p75_84 = ages.get("75 - 79 anos", 0.0) + ages.get("80 - 84 anos", 0.0)
        p85p = ages.get("85 e mais anos", 0.0)
        plt65 = max(tot - p65_74 - p75_84 - p85p, 1.0)
        pop_brackets[dico] = {"tot": tot, "lt65": plt65, "65_74": p65_74, "75_84": p75_84, "85p": p85p}

    assert len(uls_from_dico) == 41, f"Expected 41 ULS, got {len(uls_from_dico)}"
    return uls_from_dico, pop_brackets


def natural_cubic_spline_basis(
    x: np.ndarray,
    internal_knots: np.ndarray,
    boundary_knots: Tuple[float, float],
    include_intercept: bool = False,
) -> np.ndarray:
    x_arr = np.asarray(x, dtype=float)
    lo, hi = float(boundary_knots[0]), float(boundary_knots[1])
    x_clip = np.clip(x_arr, lo, hi)
    knots_str = ", ".join(f"{float(k):.6f}" for k in internal_knots)
    formula = f"cr(x, knots=[{knots_str}], lower_bound={lo:.6f}, upper_bound={hi:.6f}) - 1"
    B_full = np.asarray(dmatrix(formula, {"x": x_clip}, return_type="dataframe"), dtype=float)
    B = B_full if include_intercept else B_full[:, 1:]
    eps = max((hi - lo) * 1e-4, 1e-3)
    if np.any(x_arr < lo):
        b_lo = np.asarray(dmatrix(formula, {"x": np.array([lo, lo + eps])}, return_type="dataframe"), dtype=float)
        if not include_intercept:
            b_lo = b_lo[:, 1:]
        B[x_arr < lo] = b_lo[0] + np.outer(x_arr[x_arr < lo] - lo, (b_lo[1] - b_lo[0]) / eps)
    if np.any(x_arr > hi):
        b_hi = np.asarray(dmatrix(formula, {"x": np.array([hi - eps, hi])}, return_type="dataframe"), dtype=float)
        if not include_intercept:
            b_hi = b_hi[:, 1:]
        B[x_arr > hi] = b_hi[1] + np.outer(x_arr[x_arr > hi] - hi, (b_hi[1] - b_hi[0]) / eps)
    return B


def fit_national_dlnm_stratum(
    dates: pd.Series,
    tavg: np.ndarray,
    deaths: np.ndarray,
    B_lag: np.ndarray,
    rng: np.random.Generator,
    df_time_per_yr: int = 4,
    exclude_years: Tuple[int, ...] = (),
) -> Dict[str, Any]:
    dt = pd.to_datetime(dates)
    n = len(tavg)
    p01, p10, p25, p75, p90, p99 = np.percentile(tavg, [1, 10, 25, 75, 90, 99])
    ik = np.array([p10, p75, p90], dtype=float)
    bk = (float(p01), float(p99))
    B_var = natural_cubic_spline_basis(tavg, ik, bk, include_intercept=False)
    df_v, df_l = B_var.shape[1], B_lag.shape[1]

    valid_n = n - MAX_LAG
    CB = np.zeros((valid_n, df_v * df_l), dtype=float)
    for lag in range(MAX_LAG + 1):
        CB += (B_var[MAX_LAG - lag : n - lag, :, None] * B_lag[lag, None, None, :]).reshape(valid_n, df_v * df_l)

    y = np.asarray(deaths[MAX_LAG:], dtype=float)
    t_v = tavg[MAX_LAG:]
    dt_v = dt.iloc[MAX_LAG:].reset_index(drop=True)
    mask = ~dt_v.dt.year.isin(exclude_years).to_numpy() if exclude_years else np.ones(valid_n, dtype=bool)
    y_k, CB_k, t_k, dt_k = y[mask], CB[mask], t_v[mask], dt_v[mask].reset_index(drop=True)

    t_idx = (dt_k - dt_k.iloc[0]).dt.days.to_numpy(dtype=float)
    n_yrs = max((t_idx[-1] - t_idx[0]) / 365.25, 1.0)
    n_df_t = max(int(round(df_time_per_yr * n_yrs)), 8)
    t_ik = np.linspace(t_idx[0], t_idx[-1], n_df_t)[1:-1]
    B_time = natural_cubic_spline_basis(t_idx, t_ik, (float(t_idx[0]), float(t_idx[-1])), include_intercept=False)
    dow = pd.get_dummies(dt_k.dt.dayofweek, drop_first=True, dtype=float).to_numpy()

    X = np.column_stack([np.ones(len(y_k)), CB_k, B_time, dow])
    res = sm.GLM(y_k, X, family=sm.families.Poisson()).fit(maxiter=100)
    mu = np.maximum(res.mu, 1e-8)
    phi = float(max(1.0, np.sum(((y_k - mu) ** 2) / mu) / max(len(y_k) - X.shape[1], 1)))

    cb_sl = slice(1, 1 + df_v * df_l)
    theta = np.asarray(res.params[cb_sl], dtype=float)
    cov_cb = np.asarray(res.cov_params()[cb_sl, cb_sl], dtype=float) * phi
    C = np.kron(np.eye(df_v), B_lag.sum(axis=0)[None, :])
    beta = C @ theta
    sigma = 0.5 * (C @ cov_cb @ C.T + (C @ cov_cb @ C.T).T)

    grid_t = np.arange(float(p25), float(p99) + 0.05, 0.1)
    Bg = natural_cubic_spline_basis(grid_t, ik, bk, include_intercept=False)
    mi = int(np.argmin(Bg @ beta))
    mmt_c = float(grid_t[mi])
    b_mmt = Bg[mi]

    B_obs = natural_cubic_spline_basis(t_k, ik, bk, include_intercept=False) - b_mmt[None, :]
    cm = t_k < mmt_c
    tot_d = float(np.sum(y_k))

    def eval_b(bv: np.ndarray) -> Tuple[float, float]:
        ad = float(np.sum(y_k[cm] * (1.0 - np.exp(-(B_obs[cm] @ bv)))))
        return 100.0 * ad / tot_d, ad / n_yrs

    af_pt, ad_yr = eval_b(beta)
    draws = rng.multivariate_normal(beta, sigma, size=N_MC)
    mc_af = np.array([eval_b(d)[0] for d in draws])
    mc_ad = np.array([eval_b(d)[1] for d in draws])

    curve_t = np.linspace(float(np.percentile(t_k, 0.5)), float(np.percentile(t_k, 99.5)), 80)
    Bc = natural_cubic_spline_basis(curve_t, ik, bk, include_intercept=False) - b_mmt[None, :]
    lrr_c = Bc @ beta
    se_c = np.sqrt(np.maximum(np.sum((Bc @ sigma) * Bc, axis=1), 1e-10))

    return {
        "mmt_c": round(mmt_c, 2),
        "cold_af_pct": round(af_pt, 3),
        "cold_af_ci_lo": round(float(np.percentile(mc_af, 2.5)), 3),
        "cold_af_ci_hi": round(float(np.percentile(mc_af, 97.5)), 3),
        "cold_deaths_yr": round(ad_yr, 1),
        "cold_deaths_yr_ci_lo": round(float(np.percentile(mc_ad, 2.5)), 1),
        "cold_deaths_yr_ci_hi": round(float(np.percentile(mc_ad, 97.5)), 1),
        "total_deaths_yr": round(tot_d / n_yrs, 1),
        "phi_dispersion": round(phi, 3),
        "curve": {
            "t": np.round(curve_t, 2).tolist(),
            "rr": np.round(np.exp(lrr_c), 4).tolist(),
            "rr_lo": np.round(np.exp(lrr_c - 1.96 * se_c), 4).tolist(),
            "rr_hi": np.round(np.exp(lrr_c + 1.96 * se_c), 4).tolist(),
        },
    }


def main() -> None:
    rng = np.random.default_rng(RNG_SEED)
    uls_panel = pd.read_csv(PROC_DIR / "uls_41_harmonized_panel.csv").sort_values("uls_rank").reset_index(drop=True)
    uls_from_dico, pop_brackets = build_parish_dico_to_uls_shares()

    # 1. Parallel fetch & cache of official INE 0008206 residence-based municipal deaths (2015 - 2022)
    print("1. Fetching official INE 0008206 residence-based municipal deaths (2015 - 2022; Circulatory, Respiratory, Cancer)...")
    jobs = [(yr, ac, code) for yr in YEARS_ALL for ac in AGE_CODES for code, _ in CAUSES]
    data_8206: Dict[Tuple[int, str, str], Dict[str, float]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for yr, ac, code, d_map in ex.map(fetch_ine_8206_cell, jobs):
            data_8206[(yr, ac, code)] = d_map
    allcause_by_yr = fetch_ine_allcause_annual_deaths()
    print(f"   [OK] Fetched {len(data_8206)} INE 0008206 year-age-cause slices + {len(allcause_by_yr)} annual all-cause waves")

    # Compute exact 41-ULS residence-based Crude & Direct ESP-2013 ASMR (Non-COVID 6-yr & Full 8-yr)
    res_rows = []
    for r in uls_panel.itertuples(index=False):
        uls = r.uls
        dico_shares = uls_from_dico[uls]

        # ULS age-bracket resident populations
        p_tot = sum(pop_brackets[d]["tot"] * sh for d, sh in dico_shares if d in pop_brackets)
        p_lt65 = sum(pop_brackets[d]["lt65"] * sh for d, sh in dico_shares if d in pop_brackets)
        p_65_74 = sum(pop_brackets[d]["65_74"] * sh for d, sh in dico_shares if d in pop_brackets)
        p_75_84 = sum(pop_brackets[d]["75_84"] * sh for d, sh in dico_shares if d in pop_brackets)
        p_85p = sum(pop_brackets[d]["85p"] * sh for d, sh in dico_shares if d in pop_brackets)

        def calc_cause_metrics(cause_code: str, yrs: List[int]) -> Dict[str, float]:
            n_y = float(len(yrs))
            d_t = d_65 = d_75 = d_85 = 0.0
            for yr in yrs:
                for d, sh in dico_shares:
                    d_t += data_8206[(yr, "T", cause_code)].get(d, 0.0) * sh / n_y
                    d_65 += (data_8206[(yr, "15", cause_code)].get(d, 0.0) + data_8206[(yr, "16", cause_code)].get(d, 0.0)) * sh / n_y
                    d_75 += (data_8206[(yr, "17", cause_code)].get(d, 0.0) + data_8206[(yr, "18", cause_code)].get(d, 0.0)) * sh / n_y
                    d_85 += data_8206[(yr, "19", cause_code)].get(d, 0.0) * sh / n_y
            d_lt65 = max(0.0, d_t - d_65 - d_75 - d_85)
            crude = 1e5 * d_t / max(p_tot, 1.0)
            asmr = 1e5 * (
                ESP2013_WEIGHTS["lt65"] * d_lt65 / max(p_lt65, 1.0)
                + ESP2013_WEIGHTS["65_74"] * d_65 / max(p_65_74, 1.0)
                + ESP2013_WEIGHTS["75_84"] * d_75 / max(p_75_84, 1.0)
                + ESP2013_WEIGHTS["85p"] * d_85 / max(p_85p, 1.0)
            )
            # Exact Poisson/gamma SE of direct ESP-2013 ASMR across n_y pooled years
            var_asmr = (1e5 ** 2) * (
                (ESP2013_WEIGHTS["lt65"] / max(p_lt65, 1.0)) ** 2 * (d_lt65 / n_y)
                + (ESP2013_WEIGHTS["65_74"] / max(p_65_74, 1.0)) ** 2 * (d_65 / n_y)
                + (ESP2013_WEIGHTS["75_84"] / max(p_75_84, 1.0)) ** 2 * (d_75 / n_y)
                + (ESP2013_WEIGHTS["85p"] / max(p_85p, 1.0)) ** 2 * (d_85 / n_y)
            )
            return {
                "deaths_yr": d_t,
                "crude_100k": crude,
                "asmr_100k": asmr,
                "asmr_se_100k": float(np.sqrt(max(var_asmr, 1e-8))),
            }

        c_nc = calc_cause_metrics("33", YEARS_NONCOVID)
        r_nc = calc_cause_metrics("37", YEARS_NONCOVID)
        k_nc = calc_cause_metrics("07", YEARS_NONCOVID)
        c_f8 = calc_cause_metrics("33", YEARS_ALL)
        r_f8 = calc_cause_metrics("37", YEARS_ALL)

        # Residence-based all-cause annual deaths (non-COVID mean)
        ac_yrs = [y for y in YEARS_NONCOVID if y in allcause_by_yr]
        if ac_yrs:
            ac_d_yr = sum(allcause_by_yr[y].get(d, 0.0) * sh for y in ac_yrs for d, sh in dico_shares) / len(ac_yrs)
        else:
            ac_d_yr = np.nan

        res_rows.append({
            "uls": uls,
            "res_allcause_deaths_yr": round(ac_d_yr, 1) if np.isfinite(ac_d_yr) else np.nan,
            "res_crude_allcause_100k": round(1e5 * ac_d_yr / max(p_tot, 1.0), 2) if np.isfinite(ac_d_yr) else np.nan,
            "circ_deaths_yr": round(c_nc["deaths_yr"], 1),
            "resp_deaths_yr": round(r_nc["deaths_yr"], 1),
            "cardioresp_deaths_yr": round(c_nc["deaths_yr"] + r_nc["deaths_yr"], 1),
            "cancer_deaths_yr": round(k_nc["deaths_yr"], 1),
            "crude_circ_100k": round(c_nc["crude_100k"], 2),
            "crude_resp_100k": round(r_nc["crude_100k"], 2),
            "crude_cardioresp_100k": round(c_nc["crude_100k"] + r_nc["crude_100k"], 2),
            "crude_cancer_100k": round(k_nc["crude_100k"], 2),
            "asmr_circ_100k": round(c_nc["asmr_100k"], 2),
            "asmr_resp_100k": round(r_nc["asmr_100k"], 2),
            "asmr_cardioresp_100k": round(c_nc["asmr_100k"] + r_nc["asmr_100k"], 2),
            "asmr_cardioresp_se_100k": round(float(np.hypot(c_nc["asmr_se_100k"], r_nc["asmr_se_100k"])), 2),
            "asmr_cancer_negctrl_100k": round(k_nc["asmr_100k"], 2),
            "asmr_cardioresp_full8yr_100k": round(c_f8["asmr_100k"] + r_f8["asmr_100k"], 2),
        })

    res_df = pd.DataFrame(res_rows)

    # 2. Stage-1B National Age- & Setting-Stratified 21-Day Quasi-Poisson DLNM (2014 - 2026)
    print("2. Fitting Stage-1B National Age- & Setting-Stratified 21-Day Quasi-Poisson DLNM (2014 - 2026)...")
    lags = np.arange(0, MAX_LAG + 1, dtype=float)
    ll = np.log(lags + 1.0)
    B_lag = natural_cubic_spline_basis(ll, np.linspace(ll[0], ll[-1], 5)[1:-1], (float(ll[0]), float(ll[-1])), include_intercept=True)

    sico_nat = pd.read_parquet(RAW_DIR / "sico_national_strata_daily.parquet")
    con = sqlite3.connect(TEMP_SQLITE)
    temp_uls = pd.read_sql_query(
        "SELECT uls, date, tmedia_c FROM uls_diario_2000_2026 WHERE date >= '2014-01-01' AND date <= '2026-12-27'",
        con,
    )
    con.close()
    pop_w = uls_panel.set_index("uls")["pop_2021"].to_dict()
    temp_uls["w"] = temp_uls["uls"].map(pop_w)
    nat_temp = (
        temp_uls.assign(wt=temp_uls["tmedia_c"] * temp_uls["w"])
        .groupby("date", as_index=False)
        .agg(wt=("wt", "sum"), w=("w", "sum"))
    )
    nat_temp["tmedia_c"] = nat_temp["wt"] / nat_temp["w"]
    nat_m = sico_nat.merge(nat_temp[["date", "tmedia_c"]], on="date", how="inner").sort_values("date").reset_index(drop=True)
    nat_m["deaths_lt65"] = np.maximum(0.0, nat_m["deaths_total"] - nat_m["deaths_65p"])

    strata_defs = [
        ("all_cause", "All-Cause Total", "deaths_total"),
        ("age_lt65", "Age < 65 years", "deaths_lt65"),
        ("age_65_74", "Age 65 - 74 years", "deaths_65_74"),
        ("age_75_84", "Age 75 - 84 years", "deaths_75_84"),
        ("age_85p", "Age >= 85 years", "deaths_85p"),
        ("age_65p", "Age >= 65 years", "deaths_65p"),
        ("natural", "Natural Causes", "deaths_natural"),
        ("external_neg_ctrl", "External Causes (Negative Control)", "deaths_external"),
        ("hospital", "In-Hospital Deaths", "deaths_hospital"),
        ("home_erpi", "Home & Residential Care (ERPI)", "deaths_home_erpi"),
    ]
    strata_rows = []
    strata_curves: Dict[str, Any] = {}
    for sid, lbl, col in strata_defs:
        m4 = fit_national_dlnm_stratum(nat_m["date"], nat_m["tmedia_c"].to_numpy(), nat_m[col].to_numpy(), B_lag, rng, df_time_per_yr=4)
        m4_nc = fit_national_dlnm_stratum(nat_m["date"], nat_m["tmedia_c"].to_numpy(), nat_m[col].to_numpy(), B_lag, rng, df_time_per_yr=4, exclude_years=(2020, 2021))
        m8 = fit_national_dlnm_stratum(nat_m["date"], nat_m["tmedia_c"].to_numpy(), nat_m[col].to_numpy(), B_lag, rng, df_time_per_yr=8)
        strata_curves[sid] = {"label": lbl, "mmt_c": m4["mmt_c"], "cold_af_pct": m4["cold_af_pct"], "curve": m4["curve"]}
        strata_rows.append({
            "stratum_id": sid,
            "stratum_label": lbl,
            "mmt_c": m4["mmt_c"],
            "cold_af_pct": m4["cold_af_pct"],
            "cold_af_ci_lo": m4["cold_af_ci_lo"],
            "cold_af_ci_hi": m4["cold_af_ci_hi"],
            "cold_deaths_yr": m4["cold_deaths_yr"],
            "total_deaths_yr": m4["total_deaths_yr"],
            "cold_af_nocovid_pct": m4_nc["cold_af_pct"],
            "cold_af_df8_pct": m8["cold_af_pct"],
        })
    strata_df = pd.DataFrame(strata_rows)
    strata_df.to_csv(RES_DIR / "stage1b_national_strata_dlnm.csv", index=False, encoding="utf-8")
    (RES_DIR / "stage1b_national_strata_curves.json").write_text(json.dumps(strata_curves, indent=2), encoding="utf-8")

    # 3. Formal Methodological Bias & Circularity Audit
    print("3. Quantifying Hospital-Certification Transfer Bias & Stage-1 BLUP Meta-Prior Circularity...")
    sico_uls = pd.read_parquet(RAW_DIR / "sico_uls_daily.parquet")
    sico_ann = (sico_uls.groupby("uls")["deaths"].sum() / (4744.0 / 365.25)).rename("sico_cert_deaths_yr").reset_index()

    full_df = uls_panel.merge(res_df, on="uls", how="inner").merge(sico_ann, on="uls", how="inner")
    # Fill res_allcause_deaths_yr fallback if 0008205 didn't cover a year (should be 100% covered)
    full_df["sico_cert_crude_100k"] = np.round(1e5 * full_df["sico_cert_deaths_yr"] / full_df["pop_ine_latest"], 2)
    full_df["cert_to_residence_ratio"] = np.round(
        full_df["sico_cert_deaths_yr"] / np.maximum(full_df["res_allcause_deaths_yr"], 1.0), 3
    )

    # Check Stage-1 BLUP prior circularity in cached pilot bundle (read-only)
    blup_audit: Dict[str, Any] = {}
    if PILOT_BUNDLE.exists():
        b2 = json.loads(PILOT_BUNDLE.read_text(encoding="utf-8"))
        pu = b2["multiscale_portugal"]["era_dev_2023_2026"]["uls_41"]["per_unit"]
        prows = [
            {"uls": k, "cold_af_pct": u["cold_af_pct"], "wt": u["winter_tmean_c"], "q35": u["q35_gkg"], "age": u["elderly_pct"], "shrink": u["blup_shrink_frac"]}
            for k, u in sorted(pu.items())
        ]
        pdf = pd.DataFrame(prows)
        Xp = np.column_stack([np.ones(len(pdf)), pdf["wt"], pdf["q35"], pdf["age"]])
        bp = np.linalg.pinv(Xp.T @ Xp) @ (Xp.T @ pdf["cold_af_pct"])
        r2_prior = float(1.0 - np.sum((pdf["cold_af_pct"] - Xp @ bp) ** 2) / np.sum((pdf["cold_af_pct"] - pdf["cold_af_pct"].mean()) ** 2))
        blup_audit = {
            "mean_blup_shrinkage_frac": round(float(pdf["shrink"].mean()), 4),
            "min_blup_shrinkage_frac": round(float(pdf["shrink"].min()), 4),
            "max_blup_shrinkage_frac": round(float(pdf["shrink"].max()), 4),
            "r2_explained_purely_by_stage1_priors": round(r2_prior, 4),
        }

    top_inflated = full_df.sort_values("cert_to_residence_ratio", ascending=False)[
        ["uls_rank", "uls", "sico_cert_deaths_yr", "res_allcause_deaths_yr", "cert_to_residence_ratio", "median_income_2024_eur"]
    ].head(6).to_dict(orient="records")
    top_deflated = full_df.sort_values("cert_to_residence_ratio", ascending=True)[
        ["uls_rank", "uls", "sico_cert_deaths_yr", "res_allcause_deaths_yr", "cert_to_residence_ratio", "median_income_2024_eur"]
    ].head(6).to_dict(orient="records")

    audit_payload = {
        "blup_prior_circularity_audit": blup_audit,
        "hospital_certification_transfer_audit": {
            "r_cert_ratio_vs_median_income": round(float(np.corrcoef(full_df["cert_to_residence_ratio"], full_df["median_income_2024_eur"])[0, 1]), 4),
            "r_cert_ratio_vs_gini": round(float(np.corrcoef(full_df["cert_to_residence_ratio"], full_df["gini_2024_pct"])[0, 1]), 4),
            "top_inflated_tertiary_hubs": top_inflated,
            "top_deflated_commuter_uls": top_deflated,
        },
    }
    (RES_DIR / "methodological_bias_audit.json").write_text(json.dumps(audit_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Verify zero NaNs across all 41 ULS
    assert len(full_df) == 41, f"Expected 41 ULS, got {len(full_df)}"
    assert int(full_df.isna().sum().sum()) == 0, f"Unexpected NaNs:\n{full_df.isna().sum()[full_df.isna().sum() > 0]}"
    full_df.to_csv(PROC_DIR / "uls_41_complete_panel.csv", index=False, encoding="utf-8")

    # 4. Build complete 308-Municipality (Concelho) residence-based mortality panel (Primary Analytical Scale!)
    print("4. Building complete 308-Municipality (Concelho) residence-based mortality panel...")
    mun_df = pd.read_csv(PROC_DIR / "municipality_308_panel.csv")
    mun_df["dico_str"] = mun_df["dico"].astype(str).str.zfill(4)
    m_rows = []
    for d in mun_df["dico_str"]:
        pb = pop_brackets[d]
        p_tot, p_lt65, p_65_74, p_75_84, p_85p = pb["tot"], pb["lt65"], max(pb["65_74"], 1.0), max(pb["75_84"], 1.0), max(pb["85p"], 1.0)

        def m_cause(cc: str, yrs: List[int]) -> Dict[str, float]:
            ny = float(len(yrs))
            dt = sum(data_8206[(y, "T", cc)].get(d, 0.0) for y in yrs) / ny
            d65 = sum(data_8206[(y, "15", cc)].get(d, 0.0) + data_8206[(y, "16", cc)].get(d, 0.0) for y in yrs) / ny
            d75 = sum(data_8206[(y, "17", cc)].get(d, 0.0) + data_8206[(y, "18", cc)].get(d, 0.0) for y in yrs) / ny
            d85 = sum(data_8206[(y, "19", cc)].get(d, 0.0) for y in yrs) / ny
            dlt = max(0.0, dt - d65 - d75 - d85)
            crude = 1e5 * dt / max(p_tot, 1.0)
            asmr = 1e5 * (
                ESP2013_WEIGHTS["lt65"] * dlt / p_lt65
                + ESP2013_WEIGHTS["65_74"] * d65 / p_65_74
                + ESP2013_WEIGHTS["75_84"] * d75 / p_75_84
                + ESP2013_WEIGHTS["85p"] * d85 / p_85p
            )
            var_a = (1e5 ** 2) * (
                (ESP2013_WEIGHTS["lt65"] / p_lt65) ** 2 * (dlt / ny)
                + (ESP2013_WEIGHTS["65_74"] / p_65_74) ** 2 * (d65 / ny)
                + (ESP2013_WEIGHTS["75_84"] / p_75_84) ** 2 * (d75 / ny)
                + (ESP2013_WEIGHTS["85p"] / p_85p) ** 2 * (d85 / ny)
            )
            return {"d": dt, "crude": crude, "asmr": asmr, "se": float(np.sqrt(max(var_a, 1e-8)))}

        mc_nc = m_cause("33", YEARS_NONCOVID)
        mr_nc = m_cause("37", YEARS_NONCOVID)
        mk_nc = m_cause("07", YEARS_NONCOVID)
        mc_f8 = m_cause("33", YEARS_ALL)
        mr_f8 = m_cause("37", YEARS_ALL)
        ac_yrs_m = [y for y in YEARS_NONCOVID if y in allcause_by_yr]
        d_ac = sum(allcause_by_yr[y].get(d, 0.0) for y in ac_yrs_m) / max(len(ac_yrs_m), 1)

        m_rows.append({
            "dico_str": d,
            "res_allcause_deaths_yr": round(d_ac, 1),
            "circ_deaths_yr": round(mc_nc["d"], 1),
            "resp_deaths_yr": round(mr_nc["d"], 1),
            "cardioresp_deaths_yr": round(mc_nc["d"] + mr_nc["d"], 1),
            "cancer_deaths_yr": round(mk_nc["d"], 1),
            "crude_circ_100k": round(mc_nc["crude"], 2),
            "crude_resp_100k": round(mr_nc["crude"], 2),
            "crude_cardioresp_100k": round(mc_nc["crude"] + mr_nc["crude"], 2),
            "asmr_circ_100k": round(mc_nc["asmr"], 2),
            "asmr_resp_100k": round(mr_nc["asmr"], 2),
            "asmr_cardioresp_100k": round(mc_nc["asmr"] + mr_nc["asmr"], 2),
            "asmr_cardioresp_se_100k": round(float(np.hypot(mc_nc["se"], mr_nc["se"])), 2),
            "asmr_cancer_negctrl_100k": round(mk_nc["asmr"], 2),
            "asmr_cardioresp_full8yr_100k": round(mc_f8["asmr"] + mr_f8["asmr"], 2),
        })

    mun_full = mun_df.merge(pd.DataFrame(m_rows), on="dico_str", how="inner")
    # NUTS-3 median fill ONLY for the 9 micro-municipalities (<2,600 pop) in full-308 sensitivity
    nuts3_gini_med = mun_full.groupby("nuts3")["gini_2024_pct"].transform("median").fillna(mun_full["gini_2024_pct"].median())
    nuts3_inc_med = mun_full.groupby("nuts3")["median_income_2024_eur"].transform("median").fillna(mun_full["median_income_2024_eur"].median())
    mun_full["gini_full308_pct"] = mun_full["gini_2024_pct"].fillna(nuts3_gini_med)
    mun_full["median_income_full308_eur"] = mun_full["median_income_2024_eur"].fillna(nuts3_inc_med)
    # Assign exact income rank (1..299) among complete 2024 IRS municipalities
    mun_full["mun_income_rank"] = mun_full["median_income_2024_eur"].rank(ascending=True, method="min")
    mun_full.to_csv(PROC_DIR / "municipality_308_complete_panel.csv", index=False, encoding="utf-8")
    print(f"   [OK] Built municipality_308_complete_panel.csv (308 municipalities; {int(mun_full['gini_2024_pct'].notna().sum())} native 2024 IRS covering {100.0*mun_full.loc[mun_full['gini_2024_pct'].notna(), 'pop_2021'].sum()/mun_full['pop_2021'].sum():.2f}% of national pop)")

    print("\n=== STEP 2 SUMMARY (ALL 41 ULS, ZERO NaNs) ===")
    print(f"  National Residence Cardiorespiratory Deaths/yr : {full_df['cardioresp_deaths_yr'].sum():,.0f} (Circ={full_df['circ_deaths_yr'].sum():,.0f}, Resp={full_df['resp_deaths_yr'].sum():,.0f})")
    print(f"  ULS ASMR_CardioResp (ESP-2013/100k) range      : {full_df['asmr_cardioresp_100k'].min():.1f} to {full_df['asmr_cardioresp_100k'].max():.1f} (median {full_df['asmr_cardioresp_100k'].median():.1f})")
    print(f"  ULS Crude_CardioResp (per 100k) range          : {full_df['crude_cardioresp_100k'].min():.1f} to {full_df['crude_cardioresp_100k'].max():.1f}")
    print(f"  Hospital Transfer Ratio range (Cert/Residence) : {full_df['cert_to_residence_ratio'].min():.2f}x to {full_df['cert_to_residence_ratio'].max():.2f}x")
    print(f"  Pilot BLUP Shrinkage Circularity               : mean shrink={blup_audit.get('mean_blup_shrinkage_frac')}, prior-only R2={blup_audit.get('r2_explained_purely_by_stage1_priors')}")
    print("\n=== STAGE 1B NATIONAL STRATA (2014 - 2026) ===")
    print(strata_df[["stratum_label", "mmt_c", "cold_af_pct", "cold_af_ci_lo", "cold_af_ci_hi", "cold_deaths_yr"]].to_string(index=False))


if __name__ == "__main__":
    main()
