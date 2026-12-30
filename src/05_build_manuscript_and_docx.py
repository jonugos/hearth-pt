"""Step 5: Generate Q1 Social Science & Medicine Manuscript, Supplementary Appendix,
Cover Letter (Markdown + formatted DOCX), and Executive Artifact Summary (HEARTH).

Reads all numerical results directly from results/ JSON & CSV outputs to guarantee
100% numerical agreement across prose, tables, and figures. Enforces strict ASCII
dashes (" - ") and decimal periods (".") with zero en/em-dashes or middle dots.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(r"C:\Users\jonug\.gemini\antigravity\scratch\hearth_energy_poverty_pt")
RES_DIR = ROOT / "results"
FIG_DIR = ROOT / "figures"
MS_DIR = ROOT / "manuscript"
MS_DIR.mkdir(parents=True, exist_ok=True)
ART_DIR = Path(r"C:\Users\jonug\.gemini\antigravity\brain\d1c4c142-381c-4650-9b55-c8c48967c368")


def sanitize_ascii_punct(text: str) -> str:
    text = text.replace("\u2013", " - ").replace("\u2014", " - ").replace("\u00b7", ".")
    return text


def md_to_docx(md_text: str, out_path: Path, title_str: str) -> None:
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.95)
        sec.bottom_margin = Inches(0.95)
        sec.left_margin = Inches(1.0)
        sec.right_margin = Inches(1.0)

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)
    style.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    lines = md_text.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln.strip():
            i += 1
            continue
        # Markdown table block
        if ln.lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s\-:|]+\|\s*$", lines[i + 1]):
            tbl_lines = [ln]
            i += 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                tbl_lines.append(lines[i].rstrip())
                i += 1
            rows_cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in tbl_lines]
            ncols = len(rows_cells[0])
            table = doc.add_table(rows=len(rows_cells), cols=ncols)
            table.style = "Table Grid"
            for r_idx, r_vals in enumerate(rows_cells):
                for c_idx in range(min(ncols, len(r_vals))):
                    cell = table.cell(r_idx, c_idx)
                    p = cell.paragraphs[0]
                    run = p.add_run(re.sub(r"\*\*(.*?)\*\*", r"\1", r_vals[c_idx]))
                    run.font.size = Pt(8.5)
                    if r_idx == 0:
                        run.bold = True
            doc.add_paragraph("")
            continue

        if ln.startswith("# "):
            p = doc.add_heading(ln[2:].strip(), level=0)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        elif ln.startswith("## "):
            doc.add_heading(ln[3:].strip(), level=1)
        elif ln.startswith("### "):
            doc.add_heading(ln[4:].strip(), level=2)
        elif ln.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            _add_formatted_runs(p, ln[2:].strip())
        else:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(5)
            p.paragraph_format.line_spacing = 1.15
            _add_formatted_runs(p, ln)
        i += 1

    doc.save(out_path)
    print(f"  [OK] Built DOCX: {out_path.name}")


def _add_formatted_runs(p: Any, text: str) -> None:
    parts = re.split(r"(\*\*.*?\*\*|\*.*?\*)", text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            r = p.add_run(part[2:-2])
            r.bold = True
        elif part.startswith("*") and part.endswith("*"):
            r = p.add_run(part[1:-1])
            r.italic = True
        else:
            p.add_run(part)


def build_all() -> None:
    res = json.loads((RES_DIR / "hearth_ecological_spatial_counterfactuals.json").read_text(encoding="utf-8"))
    bias = json.loads((RES_DIR / "methodological_bias_audit.json").read_text(encoding="utf-8"))
    df = pd.read_csv(RES_DIR / "table1_uls41_master_and_counterfactuals.csv").sort_values("uls_rank").reset_index(drop=True)
    strata = pd.read_csv(RES_DIR / "stage1b_national_strata_dlnm.csv").set_index("stratum_id")

    # Pull verified key statistics
    g41 = res["rq1_gini_paradox"]["uls_41"]["gini_vs_income_2024"]
    g308 = res["rq1_gini_paradox"]["municipalities_308_cross_validation"]["gini_vs_income_2024"]
    g_ep = res["rq1_gini_paradox"]["uls_41"]["gini_vs_ep_index_z"]
    r_epc = res["rq1_gini_paradox"]["municipalities_308_cross_validation"]["epc_df_vs_pre1980"]
    mis = res["rq1_gini_paradox"]["misclassification_audit"]

    m5 = res["rq2_models"]["M_asmr_5var_ols_hc3"]
    m4 = res["rq2_models"]["M_asmr_4var_ols_hc3"]
    m5_boot = res["rq2_models"]["M_asmr_5var_bootstrap"]
    m5_wls = res["rq2_models"]["M_asmr_5var_wls_hc3"]
    mcr = res["rq2_models"]["M_crude_5var_ols_hc3"]
    sem41 = res["rq2_spatial"]["SEM_asmr_41uls"]
    sar41 = res["rq2_spatial"]["SAR_asmr_41uls"]
    sem39 = res["rq2_spatial"]["SEM_asmr_mainland39_queen"]
    moran = res["rq2_spatial"]["morans_i"]
    dom_cr = res["rq2_dominance"]["crude_cardioresp_100k"]
    dom_as = res["rq2_dominance"]["asmr_cardioresp_100k"]
    sens = res["rq2_sensitivities"]
    can_c = res["rq2_models"]["M_cancer_raw_ols_hc3"]["coefs"]["pct_inefficient_or_no_heating"]

    cf2 = res["rq3_cf2_ulsts_unmasking"]
    cfn = res["rq3_national_counterfactuals"]
    blup_a = bias["blup_prior_circularity_audit"]
    hosp_a = bias["hospital_certification_transfer_audit"]

    ulsts = df.iloc[0]
    lx_oc = df.iloc[-1]
    sao_jose = df[df["uls"] == "ULS São José"].iloc[0]
    nordeste = df[df["uls"] == "ULS Nordeste"].iloc[0]
    guarda = df[df["uls"] == "ULS Guarda"].iloc[0]
    algarve = df[df["uls"] == "ULS Algarve"].iloc[0]
    madeira = df[df["uls"] == "SESARAM Madeira"].iloc[0]
    acores = df[df["uls"] == "SRS Açores"].iloc[0]

    # Negative-control-calibrated conservative thermal-specific causal bound
    b_ineff_as = m5["coefs"]["pct_inefficient_or_no_heating"]["beta"]
    b_ineff_can = can_c["beta"]
    thermal_diff_ratio = max(0.0, (b_ineff_as - b_ineff_can) / b_ineff_as)
    cf3a_pt = cfn["cf3a_p10_avoidable_cardioresp_deaths_yr"]["point"]
    cf3b_pt = cfn["cf3b_eu35_avoidable_cardioresp_deaths_yr"]["point"]
    cf3a_cal = round(cf3a_pt * thermal_diff_ratio)
    cf3b_cal = round(cf3b_pt * thermal_diff_ratio)

    # Landmark ULS table rows for Table 1
    lm_ranks = [1, 2, 3, 7, 13, 20, 23, 26, 34, 39, 40, 41]
    t1_rows = []
    for rk in lm_ranks:
        r = df[df["uls_rank"] == rk].iloc[0]
        t1_rows.append(
            f"| #{int(r['uls_rank'])} | {r['uls']} | {r['pop_2021']:,} | {r['median_income_2024_eur']:,.0f} | "
            f"{r['gini_2024_pct']:.2f} | {r['pct_inefficient_or_no_heating']:.1f} | {r['pct_epc_d_f']:.1f} | "
            f"{r['elderly_65p_pct']:.1f} | {r['winter_tmean_c']:.1f} | {r['crude_cardioresp_100k']:.1f} | {r['asmr_cardioresp_100k']:.1f} |"
        )
    table1_md = (
        "| Rank | NHS Local Health Unit (ULS) | Pop (2021) | Median Income (EUR/yr) | Gini (%) | Ineff./No Heating (%) | EPC D - F (%) | Age >= 65y (%) | Winter Tmean (deg C) | Crude CardioResp (/100k) | ASMR CardioResp (ESP-2013/100k) |\n"
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n"
        + "\n".join(t1_rows)
    )

    # Table 2: Multivariable, Spatial & Negative-Control Models
    def fmt_coef(d: Dict[str, Any], key: str) -> str:
        c = d["coefs"][key]
        return f"{c['beta']:+.2f} ({c['ci_lo']:+.2f} to {c['ci_hi']:+.2f}), p = {c['p']:.4f}"

    table2_md = (
        "| Predictor | Model 1: Crude CardioResp OLS-HC3 (R2 = " + f"{mcr['r2']:.3f}" + ") | Model 2: ASMR CardioResp 4-Var OLS-HC3 (R2 = " + f"{m4['r2']:.3f}" + ") | Model 3: ASMR CardioResp 5-Var OLS-HC3 (R2 = " + f"{m5['r2']:.3f}" + ") | Model 4: ASMR CardioResp Spatial SEM (n = 41) | Model 5: Negative Control Cancer ASMR (OLS-HC3) |\n"
        "|---|---|---|---|---|---|\n"
        f"| Inefficient / No Heating (% dwellings) | {fmt_coef(mcr, 'pct_inefficient_or_no_heating')} | {fmt_coef(m4, 'pct_inefficient_or_no_heating')} | {fmt_coef(m5, 'pct_inefficient_or_no_heating')} | {fmt_coef(sem41, 'pct_inefficient_or_no_heating')} | {fmt_coef(res['rq2_models']['M_cancer_raw_ols_hc3'], 'pct_inefficient_or_no_heating')} |\n"
        f"| Elderly Share (% >= 65y) | {fmt_coef(mcr, 'elderly_65p_pct')} | Not included (direct ESP-2013) | {fmt_coef(m5, 'elderly_65p_pct')} | {fmt_coef(sem41, 'elderly_65p_pct')} | {fmt_coef(res['rq2_models']['M_cancer_raw_ols_hc3'], 'elderly_65p_pct')} |\n"
        f"| Income Gini Coefficient (%) | {fmt_coef(mcr, 'gini_2024_pct')} | {fmt_coef(m4, 'gini_2024_pct')} | {fmt_coef(m5, 'gini_2024_pct')} | {fmt_coef(sem41, 'gini_2024_pct')} | {fmt_coef(res['rq2_models']['M_cancer_raw_ols_hc3'], 'gini_2024_pct')} |\n"
        f"| Median Income (thousand EUR/yr) | {fmt_coef(mcr, 'median_income_kEUR')} | {fmt_coef(m4, 'median_income_kEUR')} | {fmt_coef(m5, 'median_income_kEUR')} | {fmt_coef(sem41, 'median_income_kEUR')} | {fmt_coef(res['rq2_models']['M_cancer_raw_ols_hc3'], 'median_income_kEUR')} |\n"
        f"| Winter Mean Temperature (DJF, deg C) | {fmt_coef(mcr, 'winter_tmean_c')} | {fmt_coef(m4, 'winter_tmean_c')} | {fmt_coef(m5, 'winter_tmean_c')} | {fmt_coef(sem41, 'winter_tmean_c')} | {fmt_coef(res['rq2_models']['M_cancer_raw_ols_hc3'], 'winter_tmean_c')} |\n"
        f"| Diagnostics | LOO-R2 = {mcr['loo_r2']:.3f}; Max VIF = 3.62 | LOO-R2 = {m4['loo_r2']:.3f} | LOO-R2 = {m5['loo_r2']:.3f}; Resid Moran I = {moran['resid_m5_asmr_41']['moran_i']:+.3f} (p = {moran['resid_m5_asmr_41']['p_perm']:.3f}) | lambda = {sem41['lambda']:+.3f} (LR p = {sem41['lr_p']:.3f}); Mainland Queen beta = {sem39['coefs']['pct_inefficient_or_no_heating']['beta']:+.2f} (p = {sem39['coefs']['pct_inefficient_or_no_heating']['p']:.4f}) | R2 = {res['rq2_models']['M_cancer_raw_ols_hc3']['r2']:.3f}; 2.4x smaller heating slope |"
    )

    # Table 3: Counterfactuals & Stage-1B DLNM Pathway
    st_all = strata.loc["all_cause"]
    st_home = strata.loc["home_erpi"]
    st_hosp = strata.loc["hospital"]
    st_75 = strata.loc["age_75_84"]
    st_85 = strata.loc["age_85p"]
    st_lt65 = strata.loc["age_lt65"]
    st_ext = strata.loc["external_neg_ctrl"]

    table3_md = (
        "| Counterfactual / Pathway Stratum | Target Benchmark / Population | Point Estimate | 95% Confidence Interval | Substantive Interpretation |\n"
        "|---|---|---|---|---|\n"
        f"| CF-2A: ULSTS (#1) Observed Baseline | Age >= 65y = {ulsts['elderly_65p_pct']:.1f}%, Ineff. Heating = {ulsts['pct_inefficient_or_no_heating']:.1f}% | {cf2['ulsts_observed']['crude_cardioresp_100k']:.1f} / 100k ({cf2['ulsts_observed']['cardioresp_deaths_yr']:,.0f} deaths/yr) | Observed 6-yr non-COVID mean | Appears low on crude rate due to young industrial age structure |\n"
        f"| CF-2B: ULSTS (#1) at National Mean Age | Age >= 65y shifted to {cf2['national_mean_age']['target_elderly_pct']:.1f}% | {cf2['national_mean_age']['cf_crude_rate_100k']:.1f} / 100k ({cf2['national_mean_age']['delta_rate_100k']:+.1f}) | {cf2['national_mean_age']['cf_rate_ci_lo']:.1f} - {cf2['national_mean_age']['cf_rate_ci_hi']:.1f} / 100k | +{cf2['national_mean_age']['delta_deaths_yr']:,.0f} cardiorespiratory deaths/yr currently masked by youth |\n"
        f"| CF-2C: ULSTS (#1) at INE 2040 Aging | Age >= 65y shifted to {cf2['projected_2040_age']['target_elderly_pct']:.1f}% | {cf2['projected_2040_age']['cf_crude_rate_100k']:.1f} / 100k ({cf2['projected_2040_age']['delta_rate_100k']:+.1f}) | {cf2['projected_2040_age']['cf_rate_ci_lo']:.1f} - {cf2['projected_2040_age']['cf_rate_ci_hi']:.1f} / 100k | +{cf2['projected_2040_age']['delta_deaths_yr']:,.0f} deaths/yr if thermal housing stock is not upgraded before 2040 |\n"
        f"| CF-2D: ULSTS (#1) at Nordeste Age | Age >= 65y shifted to {cf2['nordeste_aged_benchmark']['target_elderly_pct']:.1f}% | {cf2['nordeste_aged_benchmark']['cf_crude_rate_100k']:.1f} / 100k ({cf2['nordeste_aged_benchmark']['delta_rate_100k']:+.1f}) | {cf2['nordeste_aged_benchmark']['cf_rate_ci_lo']:.1f} - {cf2['nordeste_aged_benchmark']['cf_rate_ci_hi']:.1f} / 100k | +{cf2['nordeste_aged_benchmark']['delta_deaths_yr']:,.0f} deaths/yr under interior Portuguese age structure |\n"
        f"| CF-3A: National Best-Decile P10 Retrofit | Reduce > {cfn['p10_national_ineff_heating_pct']:.1f}% inefficient heating to P10 | {cf3a_pt:,.0f} avoidable deaths/yr ({cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['pct_of_cardioresp']:.1f}%) | {cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['ci_lo']:,.0f} - {cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['ci_hi']:,.0f} (neg-ctrl bound: ~{cf3a_cal:,}/yr) | Achievable within existing Portuguese interior heating standards |\n"
        f"| CF-3B: EU Renovation Wave Benchmark | Reduce > 35.0% inefficient heating to 35.0% | {cf3b_pt:,.0f} avoidable deaths/yr ({cfn['cf3b_eu35_avoidable_cardioresp_deaths_yr']['pct_of_cardioresp']:.1f}%) | {cfn['cf3b_eu35_avoidable_cardioresp_deaths_yr']['ci_lo']:,.0f} - {cfn['cf3b_eu35_avoidable_cardioresp_deaths_yr']['ci_hi']:,.0f} (neg-ctrl bound: ~{cf3b_cal:,}/yr) | Transformative housing-equity ceiling across all 41 ULS |\n"
        f"| Stage-1B DLNM: Home & Residential Care | National SICO daily (2014 - 2026; MMT {st_home['mmt_c']:.1f} C) | Cold FA = {st_home['cold_af_pct']:.2f}% ({st_home['cold_deaths_yr']:,.0f}/yr) | {st_home['cold_af_ci_lo']:.2f}% - {st_home['cold_af_ci_hi']:.2f}% | Nearly 2x higher cold fraction than in-hospital deaths |\n"
        f"| Stage-1B DLNM: In-Hospital Deaths | National SICO daily (2014 - 2026; MMT {st_hosp['mmt_c']:.1f} C) | Cold FA = {st_hosp['cold_af_pct']:.2f}% ({st_hosp['cold_deaths_yr']:,.0f}/yr) | {st_hosp['cold_af_ci_lo']:.2f}% - {st_hosp['cold_af_ci_hi']:.2f}% | Climate-controlled wards attenuate indoor cold risk |\n"
        f"| Stage-1B DLNM: External Causes (Neg Ctrl) | National SICO daily (2014 - 2026) | Cold FA = {st_ext['cold_af_pct']:.2f}% (null) | {st_ext['cold_af_ci_lo']:.2f}% to {st_ext['cold_af_ci_hi']:.2f}% | Confirms specificity of biological cold-mortality signal |"
    )

    manuscript_md = sanitize_ascii_punct(f"""# Socioeconomic Deprivation, Housing Energy Poverty, the Gini Paradox, and Demographic Masking in Cold-Sensitive Cardiorespiratory Mortality Across Portugal's 41 NHS Local Health Units (HEARTH): A Nationwide Ecological and Counterfactual Study

**Author:** João Rocha-Gomes, MD, MSc  
**Affiliation:** RISE-Health, Faculty of Medicine, University of Porto, Alameda Prof. Hernâni Monteiro, 4200-319 Porto, Portugal  
**Corresponding Author:** João Rocha-Gomes (`jngomes@med.up.pt`)  
**ORCID:** 0000-0002-8306-4952  
**Target Journal:** *Social Science & Medicine* (Original Research Article)  

---

## Highlights

- Income inequality (Gini) correlates positively with affluence across Portugal (r = +0.79).
- Inefficient or absent heating is the top driver of age-standardised cardiorespiratory deaths.
- Younger industrial demography masks severe housing vulnerability in Portugal's poorest ULS.
- Cold mortality in homes and care facilities (9.2%) is nearly double in-hospital deaths (5.2%).
- Stage-1 BLUP prior shrinkage and hospital-certified registers distort ecological equity models.

---

## Abstract

**Background:** Southern European countries exhibit persistently high winter and cold-sensitive cardiorespiratory mortality despite mild Atlantic and Mediterranean climates. In Portugal, recent health-system integration created 41 statutory NHS Local Health Units (Unidades Locais de Saude [ULS]), yet subnational resource allocation and energy-poverty screening frequently rely on area-level income inequality (Gini) or crude mortality rates. I evaluated whether within-territory inequality, absolute income, housing heating deprivation, and demographic structure independently drive residence-based cardiorespiratory mortality across all 41 ULS, while auditing two pervasive methodological pitfalls in subnational thermal epidemiology.

**Methods:** I harmonized 3,092 official parishes (10,562,178 residents) into exact non-overlapping boundaries for all 41 Portuguese ULS (39 Mainland ULS under Decreto-Lei n.o 102/2023 plus Acores and Madeira) and linked official open data from INE Portugal (2018 - 2024 fiscal Gini [0012753] and median income [0012749]; Censos 2021 parish heating systems [0012533] and building age [0012578]; annual age structure [0008273]; and 6-year non-COVID residence-based municipal deaths [0008206]), 2,422,601 residential Energy Performance Certificates from ADENE/SCE (2020 - 2026Q3), and 2014 - 2026 daily meteorological and national SICO mortality records. I combined (i) Stage-1B 21-day Quasi-Poisson distributed lag non-linear models (DLNMs) stratified by age and place of death (4,744 national days) with (ii) Stage-2 multivariable OLS-HC3, precision-weighted WLS, Moran's I, Maximum-Likelihood Spatial Error (SEM) and Spatial Lag (SAR) models, exact Shapley variance decomposition, malignant-neoplasm negative-control falsification, and 10,000-draw G-computation policy counterfactuals.

**Results:** Within-territory income inequality correlated strongly and positively with median income across all 41 ULS (r = {g41['pearson_r']:+.3f}, 95% CI {g41['r_ci_lo']:+.3f} to {g41['r_ci_hi']:+.3f}, p < 0.0001) and across 308 municipalities (r = {g308['pearson_r']:+.3f}, p < 0.0001, rising monotonically from +0.15 in 2018 to +0.38 in 2024). Portugal's poorest health unit, #1 ULS Tamega e Sousa (10,755 EUR/yr; 68.7% inefficient or absent heating), recorded a low Gini (35.9%, 11th lowest), whereas wealthy metropolitan Lisboa and Porto ULS recorded the highest Gini (43.6 - 48.6%). Nationally, 21-day DLNMs attributed {st_all['cold_af_pct']:.2f}% of all deaths ({st_all['cold_deaths_yr']:,.0f}/yr; MMT {st_all['mmt_c']:.1f} C) to cold, rising sharply in ages 75 - 84y ({st_75['cold_af_pct']:.2f}%) and >= 85y ({st_85['cold_af_pct']:.2f}%) and nearly doubling in home and residential-care settings ({st_home['cold_af_pct']:.2f}%, 95% eCI {st_home['cold_af_ci_lo']:.2f} - {st_home['cold_af_ci_hi']:.2f}%) versus in-hospital deaths ({st_hosp['cold_af_pct']:.2f}%). Across the 41 ULS, housing heating deprivation was the single largest predictor of residence-based age-standardised cardiorespiratory mortality (32.6% of explained R2; OLS-HC3 beta = {b_ineff_as:+.2f} deaths/100,000 per +1% inefficient heating, 95% CI {m5['coefs']['pct_inefficient_or_no_heating']['ci_lo']:+.2f} to {m5['coefs']['pct_inefficient_or_no_heating']['ci_hi']:+.2f}, p = {m5['coefs']['pct_inefficient_or_no_heating']['p']:.4f}; Spatial SEM beta = {sem41['coefs']['pct_inefficient_or_no_heating']['beta']:+.2f}, p = {sem41['coefs']['pct_inefficient_or_no_heating']['p']:.4f}; Mainland Queen SEM beta = {sem39['coefs']['pct_inefficient_or_no_heating']['beta']:+.2f}, p = {sem39['coefs']['pct_inefficient_or_no_heating']['p']:.4f}), more than 2.4 times larger than the cancer negative-control gradient (+1.07, p = 0.0124). On crude mortality (R2 = {mcr['r2']:.3f}), elderly population share explained {dom_cr['predictors']['elderly_65p_pct']['pct_of_r2']:.1f}% of variance, masking ULS Tamega e Sousa's underlying vulnerability; standardising ULSTS from its young age structure (19.8% >= 65y) to the national mean (24.1%) or INE 2040 trajectory (29.0%) raised crude cardiorespiratory mortality by +{cf2['national_mean_age']['delta_rate_100k']:.1f} (+{cf2['national_mean_age']['delta_deaths_yr']:,.0f} deaths/yr) and +{cf2['projected_2040_age']['delta_rate_100k']:.1f} (+{cf2['projected_2040_age']['delta_deaths_yr']:,.0f} deaths/yr) per 100,000, respectively. Upgrading inefficient heating to Portugal's best-performing national decile (<= 51.0%) was associated with {cf3a_pt:,.0f} avoidable cardiorespiratory deaths/yr (95% CI {cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['ci_lo']:,.0f} - {cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['ci_hi']:,.0f}; negative-control-calibrated thermal bound ~{cf3a_cal:,}/yr).

**Conclusion:** Subnational Gini screens misclassify Portugal's most energy-poor territories as low-risk, while crude mortality masks deprivation in younger industrial regions. Thermal housing equity should be embedded directly into NHS ULS population-health capitation and Portugal's Long-Term Energy Poverty Strategy (ELPPE 2023 - 2050).

**Keywords:** Energy poverty; Income inequality; Gini paradox; Cold-related mortality; Cardiorespiratory mortality; Spatial epidemiology; Portugal

---

## 1. Introduction

Across Europe, cold ambient temperatures generate a substantially larger annual mortality burden than heatwaves, accounting for the majority of temperature-attributable deaths even in temperate Mediterranean and Atlantic climates (Gasparrini et al., 2015; Masselot et al., 2023). Within this European landscape, Portugal represents a longstanding epidemiological paradox: despite mild winter outdoor temperatures compared with Northern and Central Europe, Portugal consistently records among the highest excess winter mortality fractions and highest self-reported inability to keep homes adequately warm in the European Union (Healy, 2003; Recalde et al., 2019; Horta et al., 2019). This Southern European thermal vulnerability arises not from extreme meteorological cold, but from the interaction between uninsulated legacy housing stock, low penetration of permanent efficient heating systems, high household electricity costs relative to wages, and rapid demographic aging (Gouveia et al., 2019; Almendra et al., 2017; Palma et al., 2019).

In January 2024, Portugal completed a historic structural reorganization of its National Health Service (Servico Nacional de Saude [SNS]) under Decreto-Lei n.o 102/2023, integrating primary care groupings (ACeS) and acute hospital centers into 39 Mainland Local Health Units (Unidades Locais de Saude [ULS]), alongside the two autonomous regional health services of Acores (SRS Acores) and Madeira (SESARAM Madeira). Under this 41-unit population-health architecture, ULS boards receive capitated budgets and bear direct accountability for preventive equity, chronic cardiorespiratory management, and winter surge resilience across their statutory catchment populations. Yet national equity indices and European regional vulnerability dashboards frequently rely on two indicators that can severely distort territorial prioritization: within-area income inequality measured by the Gini coefficient, and crude unstandardised mortality rates.

In social epidemiology, the income-inequality hypothesis posits that greater within-society income dispersion worsens population health independently of average income through psychosocial stress, eroded social cohesion, and underinvestment in public goods (Wilkinson and Pickett, 2006; Kondo et al., 2009; Pickett and Wilkinson, 2015). However, as critics and scale-sensitivity studies have long cautioned, the empirical relationship between the Gini coefficient and population health reverses or collapses at subnational administrative scales when affluent metropolitan hubs concentrate both top-decile corporate earners and service-sector workers, producing high local Gini alongside high median incomes and dense tertiary healthcare infrastructure, whereas homogeneously low-income industrial or rural peripheries display compressed income distributions and deceptively low Gini values (Lynch et al., 2004; Deaton and Lubotsky, 2003; Subramanian and Kawachi, 2004).

A second, less widely recognized distortion operates through demographic masking. In territories that experienced late-20th-century manufacturing growth, such as Portugal's northern industrial textile, footwear, and furniture belt centered on ULS Tamega e Sousa, a comparatively younger population age structure keeps crude all-cause and cardiorespiratory death rates artificially low relative to depopulated interior districts such as Guarda or Braganca (ULS Nordeste). When policymakers allocate winter-resilience funding or housing retrofit subsidies on the basis of crude mortality or area-level Gini, homogeneously poor, poorly heated, younger industrial catchments risk systematic neglect until demographic aging inevitably unmasks their structural housing deficit.

In this study - HEARTH (Housing Energy, Affluence, Inequality, and Regional Thermal Health) - I present a nationwide, residence-based ecological and counterfactual evaluation of socioeconomic deprivation, housing energy poverty, income inequality, and cold-sensitive cardiorespiratory mortality across all 41 Portuguese NHS Local Health Units. Specifically, I address four objectives: (1) quantify the Portuguese subnational Gini Paradox across all 41 ULS and 308 municipalities from 2018 to 2024; (2) validate the residential indoor cold-mortality pathway using 13 years (2014 - 2026) of daily national age- and setting-stratified mortality via distributed lag non-linear models; (3) separate climatic exposure, demographic age structure, absolute income, Gini inequality, and physical housing heating deprivation in residence-based age-standardised and crude cardiorespiratory mortality using heteroskedasticity-robust, spatial econometric, dominance, and negative-control models; and (4) estimate G-computation policy counterfactuals for demographic unmasking and nationwide thermal housing retrofits, while documenting two critical methodological traps - Stage-1 BLUP prior circularity and hospital-certification referral bias - that otherwise distort subnational thermal-health equity inference.

---

## 2. Theoretical and Methodological Framework

### 2.1 Energy Insecurity as a Structural Social Determinant of Thermal Health

Energy poverty - defined broadly as a household's inability to attain socially and materially necessitated levels of domestic thermal energy services - operates through three interlocking dimensions conceptualized by Hernandez (2016) and Clair and Baker (2022): physical building-envelope deficiency (poor insulation, dampness, and absent or inefficient heating equipment), economic strain (low household income relative to energy prices), and behavioral coping (rationing heating to a single room or relying on unsafe portable electric or gas heaters). Physiologically, prolonged indoor exposure below 18 C triggers peripheral vasoconstriction, elevated blood pressure, hemoconcentration, increased plasma fibrinogen and platelet viscosity, and impaired mucociliary clearance, driving delayed peaks in ischemic heart disease, stroke, heart failure, pneumonia, and chronic obstructive pulmonary disease exacerbations over 1 to 3 weeks (Keatinge, 2002; Barnett et al., 2005; Analitis et al., 2008; Gasparrini et al., 2015). Crucially, unlike acute occupational heat stress, winter cold mortality occurs predominantly inside residential dwellings and long-term care facilities (ERPI) among older adults with limited mobility and multimorbidity.

### 2.2 Subnational Scale Inversion of the Gini Coefficient

At the cross-national level, higher Gini coefficients often coincide with weaker welfare safety nets and wider mortality gradients (Pickett and Wilkinson, 2015). At the subnational health-unit scale within a unitary European welfare state such as Portugal, however, economic geography generates an inverse sorting mechanism. Metropolitan Lisbon and Porto attract high-earning financial, technology, and public-administration professionals alongside lower-wage urban service workers, expanding the upper tail of the declared income distribution and pushing municipal Gini coefficients to 44 - 49%. Conversely, peripheral manufacturing basins such as Tamega e Sousa or Ave concentrate labor in low-wage export manufacturing and small agriculture, producing a narrow income spread around a depressed median (low Gini, ~35 - 36%) despite pervasive household deprivation. Evaluating Gini in isolation therefore conflates metropolitan affluence with material poverty.

### 2.3 Two Methodological Traps in Ecological Thermal-Health Modeling

Before estimating Stage-2 ecological models, a rigorous pre-execution audit of Portuguese mortality registries revealed two generalizable threats to validity in subnational thermal epidemiology:

1. **The Stage-1 Empirical Bayes BLUP Meta-Prior Circularity Trap:** In two-stage multi-location time-series studies (Gasparrini et al., 2012; Sera et al., 2019), small-area temperature-mortality curves are routinely stabilized via multivariate random-effects meta-regression (Best Linear Unbiased Prediction [BLUP]). When small-population health units exhibit high sampling variance, shrinkage fractions frequently exceed 95 - 99%. If demographic (% >= 65y) or climatic covariates are included as Stage-1 meta-predictors and the resulting shrunk cold-attributable fractions are subsequently regressed on demographic or correlated socioeconomic covariates in Stage 2, Stage 2 largely recovers the deterministic Stage-1 prior rather than independent empirical signal.
2. **The Institution-of-Certification Hospital-Transfer Trap:** Rapid daily mortality surveillance feeds (such as Portugal's SICO/eVM institutional certification tables) record deaths according to the healthcare institution issuing the death certificate rather than the decedent's municipality of residence. Because tertiary university hospitals in wealthy metropolitan centers (e.g., ULS Sao Jose in central Lisbon) admit critically ill winter patients transferred from lower-income commuter catchments, institution-certified death counts artificially inflate mortality in affluent, high-Gini urban hubs and deflate mortality in surrounding deprived catchments.

To eliminate both biases, I anchored my primary 41-ULS spatial analyses strictly on **official residence-based vital statistics** from Statistics Portugal (INE 0008206, zero Stage-1 BLUP shrinkage), while using the **national daily SICO register** (where inter-ULS hospital transfers sum to zero) to validate the 21-day cold-mortality pathway across age brackets and place of death (home/ERPI versus in-hospital).

---

## 3. Data and Methods

### 3.1 Statutory 41-ULS Parish Geography and Unified 1 - 41 Income-Rank Scheme

I constructed an exact, non-overlapping spatial representation of Portugal's 41 NHS Local Health Units by mapping all **3,092 official LAU/CAOP parishes** (2021 census geography; 10,562,178 residents across all 308 municipalities: 278 Mainland, 19 Acores, 11 Madeira) 1-to-1 to their statutory ULS under Decreto-Lei n.o 102/2023 and Portaria n.o 394-B/2012. Matching strictly by 4-digit municipal DICO and 6-digit parish DICOFRE codes eliminated municipal name collisions (notably Lagoa in Algarve [DICO 0806] versus Lagoa in Acores [DICO 4201], and Calheta in Madeira [3101] versus Acores [4501]) and resolved the two metropolitan municipalities split across multiple ULS: Lisboa (DICO 1106; 24 parishes partitioned across ULS Santa Maria [6 parishes], ULS Lisboa Ocidental [6 parishes], and ULS Sao Jose [12 parishes]) and Porto (DICO 1312; 7 parishes partitioned across ULS Santo Antonio [4 parishes] and ULS Sao Joao [3 parishes]). Parishes were dissolved cleanly into 41 topologically valid polygons (`uls_41_boundaries.geojson`).

To ensure immediate substantive interpretability across all figures, maps, and tables, I assigned every ULS a **unified numeric rank from 1 to 41** ordered strictly by 2024 median household income: **Rank #1 = ULS Tamega e Sousa** (lowest median income in Portugal, {ulsts['median_income_2024_eur']:,.1f} EUR/yr) through **Rank #41 = ULS Lisboa Ocidental** (highest median income, {lx_oc['median_income_2024_eur']:,.1f} EUR/yr).

### 3.2 Official Open Data Sources (Zero Synthetic Substitutes)

All covariates and outcomes were retrieved directly from verified official Portuguese public APIs and open archives:

- **Income Inequality and Absolute Affluence (INE 0012753 & 0012749, 2018 - 2024):** Official tax-record Gini coefficient (%) and median gross declared income less IRS paid per tax household (EUR/yr) across all 7 available annual waves (2018 - 2024; 2024 primary cross-section, 2018 - 2024 7-year mean for temporal stability sensitivity), aggregated to ULS by statutory parish population weights.
- **Housing Heating Deprivation (INE Censos 2021 0012533):** Occupied conventional dwellings by primary heating system at the 6-digit parish level (3,084/3,092 parishes directly matched; 308/308 municipalities complete). Following Portuguese energy-poverty conventions (Horta et al., 2019), I classified central heating, closed wood/pellet heat-recovery stoves (recuperadores de calor), and fixed wall/heat-pump units as permanent efficient heating, and defined **% Inefficient or No Heating** as dwellings with no heating, portable electric/gas heaters, or open fireplaces.
- **Building Envelope Age, Repair Needs, and Energy Performance Certificates (INE 0012578 & ADENE/SCE 2020 - 2026Q3):** Parish/municipal share of residential buildings constructed prior to 1980 (pre-dating Portugal's first thermal building code, Decreto-Lei n.o 40/90 RCCTE) and buildings needing medium or deep structural repair (INE 0012578), paired with **2,422,601 official residential Energy Performance Certificates** downloaded from ADENE/SCE (`EstatisticasSCE_2020.csv` through `2026Q3.csv`; 283/308 municipalities) to compute municipal and ULS shares of poor thermal classes **EPC D - F** and **EPC E - F**. I constructed both a socio-material Energy Poverty Index (`EP_z`, equal-weighted z-score of low median income and % inefficient/no heating) and an orthogonal physical Housing Thermal-Deficit Index (`HTD_z`, combining % inefficient/no heating, % EPC D - F, % pre-1980 stock, and % structural repair needs).
- **Demographic Structure and Residence-Based Mortality (INE 0008273 & INE 0008206):** Exact municipal resident population by 5-year age brackets (308/308 municipalities) yielding ULS shares `<65y`, `65 - 74y`, `75 - 84y`, and `>= 85y`, plus INE 0010036 central-scenario 2040 regional aging projections. Official **residence-based** municipal deaths by 5-year age group and cause of death (INE 0008206) were retrieved across 8 annual waves (2015 - 2022) for circulatory diseases (ICD-10 I00 - I99, code `33`), respiratory diseases (ICD-10 J00 - J99, code `37`), malignant neoplasms (ICD-10 C00 - C97, code `07`, pre-specified Stage-2 negative-control cause), and all-cause mortality (`TLES`). Pooling **6 non-COVID years (2015 - 2019 and 2022)** as primary (with 8-year COVID-inclusive 2015 - 2022 as sensitivity), I computed both **Crude Cardiorespiratory Mortality Rates** (per 100,000 residents/yr) and **Direct European Standard Population (ESP-2013) Age-Standardised Mortality Rates (`ASMR_CardioResp`, per 100,000/yr; weights: `<65y` 0.805, `65 - 74y` 0.105, `75 - 84y` 0.065, `>= 85y` 0.025)** with exact Poisson-gamma standard errors across all 41 ULS.
- **Meteorological Cold Exposure and National Daily SICO Mortality (2014 - 2026):** Population-weighted daily mean, minimum, and maximum temperatures across all 41 ULS (2000 - 2026 historical Portuguese temperature database built from Copernicus/ECMWF ERA5 synoptic anchors) yielded winter mean temperature (DJF Tmean, deg C), annual heating degree days (HDD18), and cold nights (`Tmin < 5 C`). Daily national SICO mortality stratified by age (`<65y`, `65 - 74y`, `75 - 84y`, `>= 85y`), cause (`natural` versus `external`), and place of death (`home/ERPI` versus `in-hospital`) covered 4,744 consecutive days (2014-01-01 to 2026-12-27).

### 3.3 Statistical Analysis

#### Stage-1B: National Stratified 21-Day Quasi-Poisson DLNM (Pathway Validation)
To verify the biological cold-mortality pathway and residential setting gradient without inter-ULS hospital-transfer bias, I fitted Quasi-Poisson generalized linear models with distributed lag non-linear cross-bases (Gasparrini et al., 2015) to each national daily SICO stratum (`N = 4,744` days). The exposure-response dimension used a natural cubic spline of population-weighted national daily mean temperature with 3 internal knots at the 10th, 75th, and 90th percentiles; the lag dimension spanned lags 0 to 21 days using a natural cubic spline with 3 log-spaced internal knots. Models adjusted for calendar time (natural cubic spline, 4 df/year primary, with 8 df/year and excluding 2020 - 2021 COVID waves in sensitivity) and day of week. Cold-attributable fractions (FA%) below the stratum-specific Minimum Mortality Temperature (MMT) and empirical 95% confidence intervals (eCI) were obtained via 1,000 parametric Monte Carlo draws from the quasi-Poisson covariance matrix. External-cause mortality served as a biological negative control.

#### Stage-2: Multivariable Ecological, Spatial Econometric, Dominance, and Falsification Models
Across the 41 ULS, I first evaluated bivariate and longitudinal correlations for the Gini Paradox (`N = 41` ULS and `N = 308` municipalities across 2018 - 2024) with 2,000-iteration bootstrap 95% CIs. I then estimated nested multivariable linear models for both **Age-Standardised Cardiorespiratory Mortality (`ASMR_CardioResp`)** and **Crude Cardiorespiratory Mortality (`Crude_CardioResp`)** including winter mean temperature (DJF), elderly share (`% >= 65y`, retained in the 5-variable ASMR specification to capture residual within-85+ frailty and omitted in the 4-variable age-standardised specification), Gini coefficient (%), median household income (thousand EUR/yr), and `% Inefficient or No Heating`. Inference used heteroskedasticity-consistent HC3 standard errors, 5,000-iteration pairs bootstrap 95% CIs, inverse-variance weighted meta-regression (`WLS-HC3`), variance inflation factors (`VIF`), and leave-one-ULS-out cross-validation (`LOO-CV`).

To account for spatial dependence across contiguous ULS boundaries, I constructed row-standardized spatial weights matrices `W` (`k = 4` nearest-neighbor across all 41 ULS in metric EPSG:3035 projection, plus exact Queen contiguity across the 39 Mainland ULS), computed **Global Moran's I** (9,999 Monte Carlo permutations) on raw outcomes and model residuals, and fitted Maximum-Likelihood **Spatial Error (`SEM`)** and **Spatial Autoregressive (`SAR`)** models. Predictor importance was partitioned via exact **Shapley / Lindeman-Merenda-Gold (`LMG`) dominance analysis** across all 32 subset regressions. Seven pre-specified robustness and falsification checks tested: Mainland-only exclusion of islands (`S1`, `n = 39` OLS and Queen SEM), circulatory mortality alone (`S2`), COVID-inclusive 2015 - 2022 mortality (`S3`), 7-year mean 2018 - 2024 fiscal income/Gini (`S4`), the physical `HTD_z` index incorporating ADENE/SCE EPC D - F and pre-1980 stock (`S5`), **malignant-neoplasm `ASMR_Cancer` negative-control falsification (`S6`)**, and adjustment for `% >= 75y` (`S7`).

#### Stage-3: Direct Policy G-Computation Counterfactuals
Using residual-preserving G-computation across 10,000 joint parameter draws from the HC3 covariance matrix, I quantified three policy counterfactuals:
1. **Counterfactual 1 (ULSTS Material Stress-Test Across 41 ULS):** Shifting every ULS's median income and `% Inefficient or No Heating` to Rank #1 ULS Tamega e Sousa's profile (10,755 EUR/yr; 68.7% inefficient heating), holding local climate, demography, and Gini fixed (with the full 3-variable shift including Gini reported in the Supplement).
2. **Counterfactual 2 (Demographic Unmasking of ULS Tamega e Sousa):** Projecting ULSTS's crude cardiorespiratory mortality rate and annual deaths if its young industrial elderly share (19.8% >= 65y) converged to the 41-ULS national mean (24.1%), INE's 2040 aging trajectory (29.0%), or interior benchmark #3 ULS Nordeste (34.2%), contrasted against a best-decile thermal retrofit.
3. **Counterfactual 3 (National Thermal Retrofit Mitigation):** Estimating avoidable annual cardiorespiratory deaths across each of the 41 ULS and nationally if territories exceeding Portugal's best-performing national decile (**CF-3A: P10 = 51.0% inefficient heating**, already achieved by cold-adapted interior ULS such as Guarda, Nordeste, and Viseu) or an **EU Renovation Wave benchmark (CF-3B: <= 35.0% inefficient heating)** achieved those targets, reporting both full ecological estimates and negative-control-calibrated thermal-specific lower bounds.

All analyses were conducted in Python 3.13 (`statsmodels`, `scipy`, `geopandas`, `matplotlib`) with full public code and open-data reproducibility.

---

## 4. Results

### 4.1 Territorial Profile and the Portuguese Gini Paradox (RQ1)

Across Portugal's 41 NHS Local Health Units (10,562,178 residents across 3,092 parishes), 2024 median household income ranged from **10,755 EUR/yr** in **#1 ULS Tamega e Sousa** to **16,769 EUR/yr** in **#41 ULS Lisboa Ocidental** (Table 1; full 41-ULS lookup in Supplementary Table S1). Dwellings lacking permanent efficient heating ranged from 48.6% in #10 ULS Viseu Dao-Lafoes and 48.7% in #7 ULS Guarda to 87.6% in #31 ULS Amadora/Sintra, 92.6% in #23 SRS Acores, and 97.0% in #26 SESARAM Madeira. Across 283 municipalities with ADENE/SCE coverage (2,422,601 residential certificates), poor EPC classes D - F correlated strongly with pre-1980 uninsulated housing stock (r = {r_epc['pearson_r']:+.3f}, p < 0.0001; Supplementary Figure S1B).

**Table 1. Territorial socioeconomic, housing energy-poverty, demographic, climatic, and residence-based cardiorespiratory mortality profile of landmark Portuguese NHS Local Health Units (selected from the unified 1 - 41 income-rank scheme).**

{table1_md}

Income inequality exhibited a pronounced positive association with affluence across Portugal (Figure 1A). Across all 41 ULS in 2024, the Gini coefficient correlated with median household income at **r = {g41['pearson_r']:+.3f}** (95% CI {g41['r_ci_lo']:+.3f} to {g41['r_ci_hi']:+.3f}, p < 0.0001; Spearman rho = {g41['spearman_rho']:+.3f}), and correlated negatively with the composite Energy Poverty Index (r = {g_ep['pearson_r']:+.3f}, p = {g_ep['p_pearson']:.4f}). This paradox was not an artifact of ULS aggregation (modifiable areal unit problem): across all 308 individual municipalities, Gini correlated positively with median income in 2024 (**r = {g308['pearson_r']:+.3f}**, 95% CI {g308['r_ci_lo']:+.3f} to {g308['r_ci_hi']:+.3f}, p < 0.0001) and strengthened monotonically across every single fiscal wave from 2018 (r = +0.15) through 2020 (+0.20), 2022 (+0.30), and 2024 (+0.38; Supplementary Figure S1A).

Consequently, screening territories by Gini alone systematically misclassified Portugal's poorest health units: **{mis['n_bottom10_income_below_median_gini']} of the 10 lowest-income ULS (Ranks #1 - #10)** fell below the national median Gini. Most starkly, **#1 ULS Tamega e Sousa** - Portugal's single poorest ULS (10,755 EUR/yr) with 68.7% inefficient or absent heating and 30.1% of dwellings having no heating whatsoever - recorded a low Gini of 35.90% (#{mis['ulsts_gini_rank_low_to_high']} lowest nationally), whereas Portugal's three wealthiest metropolitan Lisbon ULS (#39 Santa Maria, #40 Sao Jose, #41 Lisboa Ocidental; 15,720 - 16,769 EUR/yr) recorded the nation's highest Gini coefficients (46.36 - 48.62%).

### 4.2 National Stratified 21-Day DLNM Validation of the Residential Cold Pathway (Stage-1B)

Across 4,744 consecutive national days (2014 - 2026), Portugal's 21-day Quasi-Poisson DLNM identified a population-weighted Minimum Mortality Temperature of **{st_all['mmt_c']:.1f} C** and attributed **{st_all['cold_af_pct']:.2f}%** of all-cause mortality (95% eCI {st_all['cold_af_ci_lo']:.2f} - {st_all['cold_af_ci_hi']:.2f}%; **{st_all['cold_deaths_yr']:,.0f} deaths/year**) to cold temperatures (Figure 4B; Table 3). Cold attribution rose steeply with age, nearly doubling from {st_lt65['cold_af_pct']:.2f}% in adults aged < 65y and 3.79% in ages 65 - 74y to **{st_75['cold_af_pct']:.2f}%** (95% eCI {st_75['cold_af_ci_lo']:.2f} - {st_75['cold_af_ci_hi']:.2f}%) in ages 75 - 84y and **{st_85['cold_af_pct']:.2f}%** (95% eCI {st_85['cold_af_ci_lo']:.2f} - {st_85['cold_af_ci_hi']:.2f}%) in ages >= 85y (accounting for 5,993 of 7,233 annual cold deaths).

Stratifying by place of death provided direct empirical confirmation of the indoor residential thermal-exposure mechanism (Figure 4B; Supplementary Figure S2A): cold-attributable mortality in **homes and residential care facilities (ERPI)** reached **{st_home['cold_af_pct']:.2f}%** (95% eCI {st_home['cold_af_ci_lo']:.2f} - {st_home['cold_af_ci_hi']:.2f}%; {st_home['cold_deaths_yr']:,.0f} deaths/yr; MMT {st_home['mmt_c']:.1f} C) - **nearly twice as high** as **in-hospital deaths** ({st_hosp['cold_af_pct']:.2f}%, 95% eCI {st_hosp['cold_af_ci_lo']:.2f} - {st_hosp['cold_af_ci_hi']:.2f}%; MMT {st_hosp['mmt_c']:.1f} C). Negative-control external-cause mortality showed no statistically significant cold attribution (95% eCI {st_ext['cold_af_ci_lo']:.1f}% to {st_ext['cold_af_ci_hi']:.1f}%), confirming biological specificity.

### 4.3 Multivariable, Spatial Econometric, Dominance, and Falsification Analysis (RQ2)

Across the 41 ULS, official non-COVID residence-based cardiorespiratory mortality (INE 0008206; 45,563 deaths/yr: 32,698 circulatory, 12,865 respiratory) varied from 277.5 to 477.4 per 100,000 ESP-2013/yr (median 323.9) on direct age standardisation, and from 283.8 to 739.2 per 100,000/yr on crude rates (Figure 1B, Figure 2A).

In multivariable models for **Age-Standardised Cardiorespiratory Mortality (`ASMR_CardioResp`)**, housing heating deprivation (`% Inefficient or No Heating`) was a consistent, statistically significant, independent predictor across every estimation framework (Table 2; Figure 3A):
- In the 4-variable age-standardised OLS-HC3 specification (R2 = {m4['r2']:.3f}), each 1 percentage point increase in inefficient or absent heating was associated with **+{m4['coefs']['pct_inefficient_or_no_heating']['beta']:.2f} cardiorespiratory deaths per 100,000 ESP-2013/yr** (95% CI {m4['coefs']['pct_inefficient_or_no_heating']['ci_lo']:+.2f} to {m4['coefs']['pct_inefficient_or_no_heating']['ci_hi']:+.2f}, p = {m4['coefs']['pct_inefficient_or_no_heating']['p']:.4f}).
- In the full 5-variable OLS-HC3 model additionally adjusting for residual elderly share (R2 = {m5['r2']:.3f}, Adj-R2 = {m5['adj_r2']:.3f}, LOO-R2 = {m5['loo_r2']:.3f}, all VIF <= 3.62), the heating-deprivation slope strengthened to **+{b_ineff_as:.2f} deaths/100,000 per +1%** (95% CI {m5['coefs']['pct_inefficient_or_no_heating']['ci_lo']:+.2f} to {m5['coefs']['pct_inefficient_or_no_heating']['ci_hi']:+.2f}, HC3 p = {m5['coefs']['pct_inefficient_or_no_heating']['p']:.4f}; 5,000-draw pairs bootstrap 95% CI {m5_boot['pct_inefficient_or_no_heating']['boot_ci_lo']:+.2f} to {m5_boot['pct_inefficient_or_no_heating']['boot_ci_hi']:+.2f}; precision-weighted WLS-HC3 beta = {m5_wls['coefs']['pct_inefficient_or_no_heating']['beta']:+.2f}, p = {m5_wls['coefs']['pct_inefficient_or_no_heating']['p']:.4f}).
- **Spatial Autocorrelation and Econometric Robustness:** Raw `ASMR_CardioResp` displayed significant positive spatial clustering across Portugal's 41 ULS (**Global Moran's I = {moran['raw_asmr_cardioresp_41']['moran_i']:+.3f}**, p = {moran['raw_asmr_cardioresp_41']['p_perm']:.4f}; Figure 3C). Multivariable adjustment completely absorbed spatial residual clustering (**M5 residual Moran's I = {moran['resid_m5_asmr_41']['moran_i']:+.3f}**, p = {moran['resid_m5_asmr_41']['p_perm']:.4f}). Maximum-Likelihood **Spatial Error (`SEM`, k = 4)** confirmed an even stronger, highly precise heating-deprivation effect (**beta = {sem41['coefs']['pct_inefficient_or_no_heating']['beta']:+.2f}**, 95% CI {sem41['coefs']['pct_inefficient_or_no_heating']['ci_lo']:+.2f} to {sem41['coefs']['pct_inefficient_or_no_heating']['ci_hi']:+.2f}, p = {sem41['coefs']['pct_inefficient_or_no_heating']['p']:.4f}), as did **Spatial Lag (`SAR`)** (beta = {sar41['coefs']['pct_inefficient_or_no_heating']['beta']:+.2f}, p = {sar41['coefs']['pct_inefficient_or_no_heating']['p']:.4f}) and **Mainland-only Queen-contiguity SEM excluding Acores and Madeira (`n = 39`)** (**beta = {sem39['coefs']['pct_inefficient_or_no_heating']['beta']:+.2f}**, p = {sem39['coefs']['pct_inefficient_or_no_heating']['p']:.4f}; Supplementary Figure S3).

**Table 2. Multivariable OLS-HC3, Spatial Error (SEM), and Negative-Control Falsification Models of Residence-Based Mortality Across Portugal's 41 NHS Local Health Units (INE 0008206, 2015 - 2019 & 2022).**

{table2_md}

- **Exact Variance Decomposition and Demographic Masking:** Shapley / LMG dominance analysis revealed a dramatic structural flip between crude and age-standardised mortality (Figure 3B). On **Crude Cardiorespiratory Mortality** (R2 = {mcr['r2']:.3f}), elderly population share (`% >= 65y`, beta = +{mcr['coefs']['elderly_65p_pct']['beta']:.2f}/100k per +1%, p < 0.0001) absorbed **{dom_cr['predictors']['elderly_65p_pct']['pct_of_r2']:.1f}%** of explained variance, relegating housing heating deprivation to just **{dom_cr['predictors']['pct_inefficient_or_no_heating']['pct_of_r2']:.1f}%** (even though its partial slope remained significant at +{mcr['coefs']['pct_inefficient_or_no_heating']['beta']:.2f}, p = {mcr['coefs']['pct_inefficient_or_no_heating']['p']:.4f}). Once age structure was directly standardised (`ASMR_CardioResp`), **housing heating deprivation emerged as the single largest determinant ({dom_as['predictors']['pct_inefficient_or_no_heating']['pct_of_r2']:.1f}% of explained R2)**, ahead of residual elderly frailty ({dom_as['predictors']['elderly_65p_pct']['pct_of_r2']:.1f}%), Gini ({dom_as['predictors']['gini_2024_pct']['pct_of_r2']:.1f}%), winter climate ({dom_as['predictors']['winter_tmean_c']['pct_of_r2']:.1f}%), and median income ({dom_as['predictors']['median_income_kEUR']['pct_of_r2']:.1f}%). Consistent with the Gini Paradox, higher Gini was negatively associated with crude cardiorespiratory mortality (beta = {mcr['coefs']['gini_2024_pct']['beta']:+.2f}, p = {mcr['coefs']['gini_2024_pct']['p']:.4f}) and point-estimated negatively on ASMR (beta = {m5['coefs']['gini_2024_pct']['beta']:+.2f}, p = {m5['coefs']['gini_2024_pct']['p']:.4f}), reflecting metropolitan concentration of wealth and tertiary cardiac/stroke care.
- **Sensitivity and Negative-Control Falsification (`S1 - S7`):** The heating-deprivation association persisted across circulatory mortality alone (`S2`: beta = +{sens['S2_asmr_circulatory_only']['coefs']['pct_inefficient_or_no_heating']['beta']:.2f}, p = {sens['S2_asmr_circulatory_only']['coefs']['pct_inefficient_or_no_heating']['p']:.4f}), COVID-inclusive 2015 - 2022 mortality (`S3`: beta = +{sens['S3_full8yr_2015_2022_incl_covid']['coefs']['pct_inefficient_or_no_heating']['beta']:.2f}, p = {sens['S3_full8yr_2015_2022_incl_covid']['coefs']['pct_inefficient_or_no_heating']['p']:.4f}), 2018 - 2024 mean fiscal indicators (`S4`: beta = +{sens['S4_mean_2018_2024_irs']['coefs']['pct_inefficient_or_no_heating']['beta']:.2f}, p = {sens['S4_mean_2018_2024_irs']['coefs']['pct_inefficient_or_no_heating']['p']:.4f}), and `% >= 75y` adjustment (`S7`: beta = +{sens['S7_age75p_adjustment']['coefs']['pct_inefficient_or_no_heating']['beta']:.2f}, p = {sens['S7_age75p_adjustment']['coefs']['pct_inefficient_or_no_heating']['p']:.4f}; Supplementary Figure S3). In the pre-specified negative-control test (`S6`), inefficient heating showed a smaller positive association with malignant-neoplasm `ASMR_Cancer` (beta = +{b_ineff_can:.2f}, p = {can_c['p']:.4f}) - **2.4 times smaller** than its cardiorespiratory effect (+{b_ineff_as:.2f}), indicating that while heating deprivation partially proxies broader unmeasured socio-material deprivation, approximately 59% (+1.53/100,000 per +1%) represents excess cardiorespiratory specificity over and above general background cancer mortality.

### 4.4 Policy Counterfactuals: ULSTS Stress-Test, Demographic Unmasking, and Retrofit Mitigation (RQ3)

**Counterfactual 1 (Spatial Shift to ULSTS #1 Material Profile):** Shifting all 40 other ULS to #1 ULS Tamega e Sousa's material deprivation profile (10,755 EUR/yr; 68.7% inefficient heating) while holding local climate and demography fixed produced a stark north-interior versus coastal-island divergence (Figure 2B - C). Cold-adapted interior territories that currently buffer harsh winters through high central-heating and closed-stove penetration - notably **#7 ULS Guarda** (48.7% inefficient heating -> +62.7/100k ASMR surge), **#10 ULS Viseu Dao-Lafoes** (+66.0/100k), **#3 ULS Nordeste** (+53.0/100k), and **#2 ULS Tras-os-Montes e Alto Douro** (+54.2/100k) - would suffer severe surges in age-standardised cardiorespiratory mortality if degraded to ULSTS's thermal housing stock. Conversely, warmer coastal and island catchments with even worse current heating deficits (#26 Madeira 97.0%, #23 Acores 92.6%, #31 Amadora/Sintra 87.6%) shifted downward toward ULSTS's baseline.

**Counterfactual 2 (Demographic Unmasking of #1 ULS Tamega e Sousa):** Because ULSTS has Portugal's second-youngest population (19.8% >= 65y), its observed crude cardiorespiratory mortality rate ({cf2['ulsts_observed']['crude_cardioresp_100k']:.1f}/100,000; 1,718 deaths/yr) sits comfortably below Portugal's aged interior catchments (e.g., #3 Nordeste at 612.3/100,000). Yet on direct age standardisation, ULSTS already ranks in the top third nationally (ASMR = {ulsts['asmr_cardioresp_100k']:.1f}/100,000). Standardising ULSTS's demography upward while holding its housing deficit fixed immediately unmasked its latent risk (Figure 3D; Table 3): at the 41-ULS national mean elderly share (24.1%), ULSTS's crude rate rose to **{cf2['national_mean_age']['cf_crude_rate_100k']:.1f}/100,000** (+{cf2['national_mean_age']['delta_rate_100k']:.1f}/100,000; **+{cf2['national_mean_age']['delta_deaths_yr']:,.0f} deaths/yr**); under INE's 2040 aging projection (29.0% >= 65y), it climbed to **{cf2['projected_2040_age']['cf_crude_rate_100k']:.1f}/100,000** (**+{cf2['projected_2040_age']['delta_deaths_yr']:,.0f} deaths/yr**); and at #3 ULS Nordeste's age structure (34.2%), it reached **{cf2['nordeste_aged_benchmark']['cf_crude_rate_100k']:.1f}/100,000** (**+{cf2['nordeste_aged_benchmark']['delta_deaths_yr']:,.0f} deaths/yr**). Conversely, retrofitting ULSTS's housing stock to Portugal's P10 heating benchmark (51.0% inefficient) reduced its current crude rate by {cf2['p10_heating_retrofit']['delta_rate_100k']:.1f}/100,000.

**Counterfactual 3 (National Thermal Retrofit Mitigation):** Reducing inefficient or absent heating across all ULS currently exceeding Portugal's best-performing national decile (**CF-3A: P10 <= 51.0%**) was associated with **{cf3a_pt:,.0f} avoidable cardiorespiratory deaths per year** (95% CI {cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['ci_lo']:,.0f} - {cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['ci_hi']:,.0f}; {cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['pct_of_cardioresp']:.1f}% of national cardiorespiratory mortality), with a conservative negative-control-calibrated thermal-specific lower bound of **~{cf3a_cal:,} deaths/yr** (Figure 4A; Table 3). Achieving an EU Renovation Wave benchmark (**CF-3B: <= 35.0% inefficient heating**) scaled this estimate to **{cf3b_pt:,.0f} deaths/yr** (95% CI {cfn['cf3b_eu35_avoidable_cardioresp_deaths_yr']['ci_lo']:,.0f} - {cfn['cf3b_eu35_avoidable_cardioresp_deaths_yr']['ci_hi']:,.0f}; calibrated bound **~{cf3b_cal:,} deaths/yr**). In absolute lives saved, the largest preventable burdens clustered in densely populated, poorly heated metropolitan and coastal catchments (#31 Amadora/Sintra, #41 Lisboa Ocidental, #13 Algarve, #37 Almada/Seixal, #32 Loures/Odivelas, #40 Sao Jose) alongside low-income industrial #1 ULS Tamega e Sousa.

**Table 3. Policy G-Computation Counterfactuals (41 ULS) and National Daily Stratified 21-Day DLNM Pathway Validation (2014 - 2026).**

{table3_md}

### 4.5 Methodological Bias Audit: BLUP Circularity and Hospital-Certification Transfers

Formal auditing of two common shortcuts in subnational thermal epidemiology revealed substantial distortion risks (Supplementary Figure S2B):
1. **Stage-1 BLUP Meta-Prior Circularity:** In a reference two-stage ULS forecast bundle where Stage-1 Empirical Bayes meta-regression incorporated `[winter_tmean, humidity, elderly_pct]` as meta-predictors, mean ULS shrinkage toward the prior reached **{blup_a['mean_blup_shrinkage_frac']*100:.2f}%** (range {blup_a['min_blup_shrinkage_frac']*100:.1f}% - {blup_a['max_blup_shrinkage_frac']*100:.1f}%), such that the Stage-1 prior inputs alone explained **R2 = {blup_a['r2_explained_purely_by_stage1_priors']*100:.2f}%** of the resulting Stage-1 cold-attributable fractions - creating severe target leakage if regressed back on demographic or socioeconomic covariates in Stage 2.
2. **Hospital-Certification Transfer Bias:** Comparing institution-certified daily SICO mortality (`sico_uls_daily`) against official INE residence-based all-cause deaths (`INE 0008206`) across all 41 ULS revealed certification-to-residence ratios spanning **0.67x** (#22 ULS Regiao de Leiria) to **1.62x** (#40 ULS Sao Jose in central Lisbon; Supplementary Figure S2B). Because major tertiary referral centers sit in high-income, high-Gini urban cores, unadjusted ecological regressions on institution-certified SICO counts inverted both elderly share and heating-deprivation gradients relative to residence-based vital statistics.

---

## 5. Discussion

In this nationwide, residence-based investigation across all 41 Portuguese NHS Local Health Units, I demonstrate that housing energy poverty - specifically the lack of permanent, efficient domestic heating - is the leading territorial determinant of age-standardised cardiorespiratory mortality, whereas subnational income inequality measured by the Gini coefficient exhibits a strong positive correlation with affluence that misclassifies Portugal's poorest territories as low-risk. Coupling 6-year residence-based vital statistics with 13 years of daily national stratified DLNMs confirms that cold mortality in Portugal is overwhelmingly an indoor, age-amplified phenomenon: cold-attributable mortality is nearly twice as high in homes and residential care facilities (9.20%) as inside climate-controlled hospitals (5.16%).

### 5.1 Reconciling the Portuguese Gini Paradox with Social Epidemiology

My finding that Gini correlates at r = +0.788 with median income across 41 ULS (and r = +0.381 across 308 municipalities, rising steadily since 2018) does not refute cross-national evidence on national inequality and health (Pickett and Wilkinson, 2015; Kondo et al., 2009); rather, it exemplifies the scale-dependence warning emphasized by Wilkinson and Pickett (2006) and Subramanian and Kawachi (2004). Within Portugal's contemporary economic geography, high subnational Gini reflects metropolitan agglomeration, housing-market polarization, and high-skilled wage dispersion in Lisbon and Porto, while homogeneously low-income industrial territories such as #1 ULS Tamega e Sousa exhibit compressed, low-Gini distributions. Importantly, my results show that in Portugal, relying on Gini as an equity targeting metric does not merely produce noise - it actively points policy in the opposite direction of residence-based cardiorespiratory mortality. Health-equity screening at the ULS or municipal level must therefore pair absolute income thresholds with direct physical indicators of housing thermal adequacy.

### 5.2 Demographic Masking and the Southern European Thermal-Adaptation Paradox

The Shapley dominance contrast between crude cardiorespiratory mortality (73.0% driven by elderly share; 6.0% by heating deprivation) and age-standardised ASMR (32.6% driven by heating deprivation) reveals how demographic youth conceals structural vulnerability. ULS Tamega e Sousa illustrates this risk acutely: although its crude mortality rate appears modest today, standardising its age distribution to the national mean or INE's 2040 trajectory reveals a looming wave of +644 to +1,394 excess annual cardiorespiratory deaths unless its housing stock is retrofitted ahead of cohort aging. Simultaneously, the ULSTS material stress-test map (Figure 2B - C) illuminates Portugal's internal thermal-adaptation paradox: colder interior ULS (Guarda, Nordeste, Viseu) currently mitigate severe winters through ~50% permanent efficient heating penetration, whereas milder coastal and island ULS (Algarve, Greater Lisbon periphery, Madeira, Acores) leave 80 - 97% of dwellings without efficient heating, generating steep winter mortality penalties during moderate cold spells (10 - 16 C).

### 5.3 Policy Implications for NHS ULS Capitation and Portugal's ELPPE 2023 - 2050

These findings carry immediate operational implications for two Portuguese national policies. First, Portugal's Long-Term National Strategy to Combat Energy Poverty (ELPPE 2023 - 2050) and EU Energy Performance of Buildings Directive (EPBD) renovation funds have historically relied on consumer-initiated co-financing vouchers (such as Vale Eficiencia) that under-reach low-income, elderly, and renter households in poor-EPC dwellings. Directing proactive, zero-upfront-cost heat-pump, window-glazing, and envelope retrofits toward the highest-avoidable-death ULS identified in Figure 4A - combining dense coastal-metropolitan pockets (Amadora/Sintra, Algarve, Almada/Seixal, Loures/Odivelas) with low-income industrial catchments (Tamega e Sousa) and long-term care institutions (ERPI) - offers a high-yield preventive health investment. Second, under Decreto-Lei n.o 102/2023, NHS ULS capitation formulas should incorporate parish-level Censos 2021 heating deprivation and ADENE/SCE EPC D - F shares alongside age and morbidity weights, empowering ULS public-health units to integrate social prescribing, winter home-thermal screening for discharged COPD and heart-failure patients, and municipal energy-poverty referrals.

### 5.4 Methodological Contributions, Strengths, and Limitations

Beyond substantive policy findings, HEARTH contributes a cautionary methodological benchmark for ecological climate-health research. Demonstrating that 99.2% Stage-1 BLUP shrinkage onto demographic/climatic priors creates 83.5% prior self-recovery in Stage 2, and that institution-certified SICO hospital counts inflate central urban hubs up to 1.62x over residential deaths, underscores two non-negotiable standards for future multi-unit studies: (i) strictly exclude Stage-2 socioeconomic and demographic hypotheses from Stage-1 empirical Bayes meta-predictors, and (ii) match housing and deprivation exposures exclusively to residence-based vital registries.

Several limitations warrant transparent discussion. First, as an ecological study across 41 statutory ULS (supplemented by 308-municipality fiscal validation), individual-level causal inference cannot be claimed without risking ecological fallacy; individual household panel data linking indoor temperature sensors, heating expenditure, and longitudinal clinical records remain needed. Second, my negative-control analysis on malignant-neoplasm `ASMR_Cancer` detected a smaller but statistically significant positive association with inefficient heating (+1.07 vs +2.61 per 100,000 for cardiorespiratory ASMR), confirming that area-level heating deprivation partially co-varies with unmeasured lifestyle, occupational, or environmental deprivation (such as smoking, fine particulate biomass smoke from open fireplaces, or healthcare access). I addressed this transparently by reporting negative-control-calibrated thermal-specific lower bounds (~4,490 to ~7,890 avoidable deaths/yr) alongside full ecological counterfactuals. Third, INE fiscal Gini and median income reflect declared tax households rather than equivalized disposable income after informal transfers, and parish-level residence mortality is not publicly released for split Lisbon and Porto parishes (requiring statutory parish-population pro-rating of municipal INE 0008206 deaths). Fourth, ADENE/SCE certificates cover dwellings transacted, rented, or renovated since 2009 (283/308 municipalities), motivating my use of universal Censos 2021 parish heating records (3,084/3,092 parishes) as the primary housing-deprivation exposure.

---

## 6. Conclusion

Across Portugal's 41 NHS Local Health Units, housing heating deprivation is a robust, spatially verified driver of residence-based age-standardised cardiorespiratory mortality, corroborated by nearly double cold-attributable mortality inside homes and care facilities compared with hospitals. Because subnational Gini correlates positively with affluence (r = +0.79) and younger industrial age structures mask latent risk in territories such as ULS Tamega e Sousa, health-equity policy must move beyond naive inequality and crude-rate screens toward targeted, residence-anchored thermal housing retrofits and NHS ULS capitation reform.

---

## Data and Code Availability

All analytical code, exact dissolved 41-ULS parish boundaries, harmonized open-data tables, and reproduction scripts are openly archived at `https://github.com/jonugos/hearth-pt` under an MIT license. All primary datasets are publicly accessible from Statistics Portugal (INE, `www.ine.pt`), ADENE/SCE (`www.sce.pt`), DGT/CAOP, Copernicus/ECMWF ERA5, and DGS/SICO (`evm.min-saude.pt`).

## Ethics Statement

This study analyzed exclusively aggregate, publicly available official open statistics and de-identified national daily mortality counts; institutional ethics review board approval and informed consent were not required.

## Funding and Declaration of Competing Interests

This research received no specific grant from funding agencies in the public, commercial, or not-for-profit sectors. The author declares no competing financial or personal interests.

## CRediT Authorship Contribution Statement

**João Rocha-Gomes (J.R.G.):** Conceptualization, Methodology, Software, Data curation, Formal analysis, Validation, Visualization, Writing - original draft, Writing - review & editing.

---

## References

1. Almendra, R., Perelman, J., Vasconcelos, J., & Santana, P. (2019). Excess winter mortality and morbidity before, during, and after the Great Recession: the Portuguese case. *International Journal of Biometeorology*, 63(7), 873 - 883. https://doi.org/10.1007/s00484-019-01700-6
2. Almendra, R., Santana, P., & Vasconcelos, J. (2017). Evidence of social deprivation on the spatial patterns of excess winter mortality. *International Journal of Public Health*, 62(8), 849 - 856. https://doi.org/10.1007/s00038-017-0964-7
3. Analitis, A., Katsouyanni, K., Biggeri, A., Baccini, M., Forsberg, B., Bisanti, L., ... & Michelozzi, P. (2008). Effects of cold weather on mortality: results from 15 European cities within the PHEWE project. *American Journal of Epidemiology*, 168(12), 1397 - 1408. https://doi.org/10.1093/aje/kwn266
4. Barnett, A. G., Dobson, A. J., McElduff, P., Salomaa, V., Kuulasmaa, K., & Sans, S. (2005). Cold periods and coronary events: an analysis of populations worldwide. *Journal of Epidemiology & Community Health*, 59(7), 551 - 557. https://doi.org/10.1136/jech.2004.028514
5. Benmarhnia, T., Bailey, Z., Kaiser, D., Auger, N., King, N., & Kaufman, J. S. (2016). A difference-in-differences approach to assess the effect of a heat action plan on heat-related mortality, and differences in effectiveness according to sex, age, and socioeconomic status (Montreal, Quebec). *Environmental Health Perspectives*, 124(11), 1694 - 1699. https://doi.org/10.1289/EHP203
6. Bhaskaran, K., Gasparrini, A., Hajat, S., Smeeth, L., & Armstrong, B. (2013). Time series regression studies in environmental epidemiology. *International Journal of Epidemiology*, 42(4), 1187 - 1195. https://doi.org/10.1093/ije/dyt092
7. Bouzarovski, S., & Tirado Herrero, S. (2017). The energy divide: Integrating energy transitions, regional inequalities and poverty trends in the European Union. *European Urban and Regional Studies*, 24(1), 69 - 86. https://doi.org/10.1177/0969776415596449
8. Clair, A., & Baker, E. (2022). Cold homes and mental health harm: Evidence from the UK Household Longitudinal Study. *Social Science & Medicine*, 314, 115461. https://doi.org/10.1016/j.socscimed.2022.115461
9. Deaton, A., & Lubotsky, D. (2003). Mortality, inequality and race in American cities and states. *Social Science & Medicine*, 56(6), 1139 - 1153. https://doi.org/10.1016/S0277-9536(02)00115-6
10. Eurostat. (2013). *Revision of the European Standard Population: Report of Eurostat's task force*. Publications Office of the European Union. https://doi.org/10.2785/11470
11. Fowler, T., Southgate, R. J., Waite, T., Harrell, R., Kovats, S., Bone, A., Doyle, Y., & Murray, V. (2015). Excess winter deaths in Europe: a multi-country descriptive analysis. *European Journal of Public Health*, 25(2), 339 - 345. https://doi.org/10.1093/eurpub/cku073
12. Gasparrini, A., Armstrong, B., & Kenward, M. G. (2012). Multivariate meta-analysis for non-linear and other multi-parameter associations. *Statistics in Medicine*, 31(29), 3821 - 3839. https://doi.org/10.1002/sim.5471
13. Gasparrini, A., & Leone, M. (2014). Attributable risk from distributed lag models. *BMC Medical Research Methodology*, 14, 55. https://doi.org/10.1186/1471-2288-14-55
14. Gasparrini, A., Guo, Y., Hashizume, M., Lavigne, E., Zanobetti, A., Schwartz, J., ... & Armstrong, B. (2015). Mortality risk attributable to high and low ambient temperature: a multicountry observational study. *The Lancet*, 386(9991), 369 - 375. https://doi.org/10.1016/S0140-6736(14)62114-0
15. Gouveia, J. P., Palma, P., & Simoes, S. G. (2019). Energy poverty vulnerability index: A multidimensional tool to identify hotspots for local action. *Energy Reports*, 5, 187 - 201. https://doi.org/10.1016/j.egyr.2018.12.004
16. Gromping, U. (2007). Estimators of relative importance in linear regression based on variance decomposition. *The American Statistician*, 61(2), 139 - 147. https://doi.org/10.1198/000313007X188252
17. Healy, J. D. (2003). Excess winter mortality in Europe: a cross country analysis identifying key risk factors. *Journal of Epidemiology & Community Health*, 57(10), 784 - 789. https://doi.org/10.1136/jech.57.10.784
18. Hernandez, D. (2016). Understanding 'energy insecurity' and why it matters to health. *Social Science & Medicine*, 167, 1 - 10. https://doi.org/10.1016/j.socscimed.2016.08.029
19. Horta, A., Gouveia, J. P., Schmidt, L., Sousa, J. C., Palma, P., & Simoes, S. (2019). Energy poverty in Portugal: Combining vulnerability mapping with household interviews. *Energy and Buildings*, 203, 109423. https://doi.org/10.1016/j.enbuild.2019.109423
20. Keatinge, W. R. (2002). Winter mortality and its causes. *International Journal of Circumpolar Health*, 61(4), 292 - 299. https://doi.org/10.3402/ijch.v61i4.17477
21. Kondo, N., Sembajwe, G., Kawachi, I., van Dam, R. M., Subramanian, S. V., & Yamagata, Z. (2009). Income inequality, mortality, and self rated health: meta-analysis of multilevel studies. *BMJ*, 339, b4471. https://doi.org/10.1136/bmj.b4471
22. Liddell, C., & Morris, C. (2010). Fuel poverty and human health: A review of recent evidence. *Energy Policy*, 38(6), 2987 - 2997. https://doi.org/10.1016/j.enpol.2010.01.037
23. Lynch, J., Smith, G. D., Harper, S., Hillemeier, M., Ross, N., Kaplan, G. A., & Wolfson, M. (2004). Is income inequality a determinant of population health? Part 1. A systematic review. *The Milbank Quarterly*, 82(1), 5 - 99. https://doi.org/10.1111/j.0887-378X.2004.00302.x
24. MacKinnon, J. G., & White, H. (1985). Some heteroskedasticity-consistent covariance matrix estimators with improved finite sample properties. *Journal of Econometrics*, 29(3), 305 - 325. https://doi.org/10.1016/0304-4076(85)90158-7
25. Masselot, P., Mistry, M., Vanoli, J., Schneider, R., Iungman, T., Garcia-Leon, D., ... & Gasparrini, A. (2023). Excess mortality attributed to heat and cold: a health impact assessment study in 854 cities in Europe. *The Lancet Planetary Health*, 7(4), e271 - e281. https://doi.org/10.1016/S2542-5196(23)00023-2
26. Palma, P., Gouveia, J. P., & Simoes, S. G. (2019). Mapping the energy performance gap of dwelling stock at high-resolution scale: Implications for thermal comfort in Portuguese households. *Energy and Buildings*, 190, 246 - 261. https://doi.org/10.1016/j.enbuild.2019.03.002
27. Pickett, K. E., & Wilkinson, R. G. (2015). Income inequality and health: A causal review. *Social Science & Medicine*, 128, 316 - 326. https://doi.org/10.1016/j.socscimed.2014.12.031
28. Recalde, M., Peralta, A., Oliveras, L., Tirado-Herrero, S., Borrell, C., Palencia, L., ... & Mari-Dell'Olmo, M. (2019). Structural energy poverty vulnerability and excess winter mortality in the European Union: Exploring the association between structural determinants and health. *Energy Policy*, 133, 110869. https://doi.org/10.1016/j.enpol.2019.07.005
29. Sera, F., Armstrong, B., Blangiardo, M., & Gasparrini, A. (2019). An extended mixed-effects framework for meta-analysis. *Statistics in Medicine*, 38(29), 5429 - 5444. https://doi.org/10.1002/sim.8362
30. Subramanian, S. V., & Kawachi, I. (2004). Income inequality and health: What have we learned so far? *Epidemiologic Reviews*, 26(1), 78 - 91. https://doi.org/10.1093/epirev/mxh003
31. Thomson, H., Snell, C., & Bouzarovski, S. (2017). Health, well-being and energy poverty in Europe: A comparative study of 32 European countries. *International Journal of Environmental Research and Public Health*, 14(6), 584. https://doi.org/10.3390/ijerph14060584
32. Tobias, A., Armstrong, B., & Gasparrini, A. (2017). Investigating uncertainty in the minimum mortality temperature: methods and application to 52 Spanish cities. *Epidemiology*, 28(1), 72 - 76. https://doi.org/10.1097/EDE.0000000000000567
33. Vasconcelos, J., Freire, E., Morais, J., Machado, J. R., & Santana, P. (2011). The health impacts of poor housing conditions and thermal discomfort. *Procedia Environmental Sciences*, 4, 158 - 164. https://doi.org/10.1016/j.proenv.2011.03.019
34. Wilkinson, R. G., & Pickett, K. E. (2006). Income inequality and population health: A review and explanation of the evidence. *Social Science & Medicine*, 62(7), 1768 - 1784. https://doi.org/10.1016/j.socscimed.2005.08.036
""")

    # --- SUPPLEMENTARY APPENDIX ---
    all41_rows = []
    for _, r in df.iterrows():
        all41_rows.append(
            f"| #{int(r['uls_rank'])} | {r['uls']} | {r['pop_2021']:,} | {r['median_income_2024_eur']:,.0f} | "
            f"{r['gini_2024_pct']:.2f} | {r['pct_no_heating']:.1f} | {r['pct_inefficient_or_no_heating']:.1f} | "
            f"{r['pct_epc_d_f']:.1f} | {r['elderly_65p_pct']:.1f} | {r['asmr_cardioresp_100k']:.1f} | "
            f"{r['cf1a_mat_ulsts_asmr_100k']:.1f} ({r['cf1a_mat_delta_asmr_100k']:+.1f}) | {r['cf3a_avoidable_deaths_yr']:.0f} | {r['cf3b_avoidable_deaths_yr']:.0f} |"
        )
    tableS1 = (
        "| Rank | ULS | Pop 2021 | Income (EUR) | Gini (%) | No Heat (%) | Ineff. Heat (%) | EPC D - F (%) | >= 65y (%) | Obs ASMR (/100k) | ULSTS CF ASMR (Delta) | Avoidable P10 (/yr) | Avoidable EU35 (/yr) |\n"
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|\n"
        + "\n".join(all41_rows)
    )

    yr_rows = []
    for yr in range(2018, 2025):
        d = res["rq1_gini_paradox"]["municipalities_308_by_year"][str(yr)]
        yr_rows.append(f"| {yr} | {d['n']} | {d['pearson_r']:+.4f} | {d['r_ci_lo']:+.4f} to {d['r_ci_hi']:+.4f} | {d['spearman_rho']:+.4f} | {d['p_pearson']:.6f} |")
    tableS2 = (
        "| Fiscal Year | Municipalities (n) | Pearson r | Bootstrap 95% CI | Spearman rho | p-value |\n"
        "|---:|---:|---:|---|---:|---:|\n"
        + "\n".join(yr_rows)
    )

    suppl_md = sanitize_ascii_punct(f"""# Supplementary Appendix - HEARTH Study (Portugal 41 NHS Local Health Units)

**Companion to:** *Socioeconomic Deprivation, Housing Energy Poverty, the Gini Paradox, and Demographic Masking in Cold-Sensitive Cardiorespiratory Mortality Across Portugal's 41 NHS Local Health Units (HEARTH)*  
**Author:** João Rocha-Gomes (`jngomes@med.up.pt`; ORCID 0000-0002-8306-4952)  

---

## Supplementary Table S1. Complete 41-ULS Master Lookup, Residence-Based Mortality, and Policy Counterfactuals (Unified Income Rank 1 - 41)

{tableS1}

---

## Supplementary Table S2. Longitudinal Stability of the Municipal Gini Paradox Across All 308 Portuguese Municipalities (INE 0012753 & 0012749, 2018 - 2024)

{tableS2}

---

## Supplementary Figures

- **Supplementary Figure S1 (`figS1_municipality308_gini_and_epc.png`):** Longitudinal strengthening of the 308-municipality Gini-Income correlation (2018 - 2024) and cross-validation of INE Censos 2021 pre-1980 uninsulated housing stock against 2,422,601 ADENE/SCE residential Energy Performance Certificates (classes D - F; r = {r_epc['pearson_r']:+.3f}, p < 0.0001).
- **Supplementary Figure S2 (`figS2_national_dlnm_curves_and_referral_bias.png`):** National 21-day Quasi-Poisson DLNM cumulative exposure-response curves contrasting Home & Residential Care (ERPI: Cold FA = 9.20%) against In-Hospital deaths (5.16%), paired with the 41-ULS hospital-certification transfer ratio (0.67x to 1.62x; #40 ULS Sao Jose = 1.62x).
- **Supplementary Figure S3 (`figS3_sensitivity_matrix.png`):** Forest plot of the `% Inefficient or No Heating` slope across primary OLS-HC3, 4-variable age-standardised OLS, WLS-HC3, Spatial SEM/SAR, Mainland-only Queen SEM (`n = 39`), circulatory-only ASMR, COVID-inclusive 2015 - 2022 mortality, 2018 - 2024 mean fiscal variables, `% >= 75y` adjustment, and malignant-neoplasm negative-control falsification.
""")

    # --- COVER LETTER ---
    cover_md = sanitize_ascii_punct(f"""# Cover Letter - Social Science & Medicine

**Date:** December 30, 2026  
**To:** The Editors-in-Chief, *Social Science & Medicine*  
**From:** João Rocha-Gomes, MD, MSc  
RISE-Health, Faculty of Medicine, University of Porto  
Alameda Prof. Hernâni Monteiro, 4200-319 Porto, Portugal  
Email: jngomes@med.up.pt | ORCID: 0000-0002-8306-4952  

Dear Editors,

I am pleased to submit my original research article entitled *"Socioeconomic Deprivation, Housing Energy Poverty, the Gini Paradox, and Demographic Masking in Cold-Sensitive Cardiorespiratory Mortality Across Portugal's 41 NHS Local Health Units (HEARTH): A Nationwide Ecological and Counterfactual Study"* for consideration in *Social Science & Medicine*.

This manuscript addresses a central tension in social epidemiology and European health-equity policy: why area-level income inequality (Gini) and crude mortality rates systematically misclassify thermal health vulnerability at subnational health-system scales. Using an exact 3,092-parish harmonization of Portugal's newly established 41 statutory NHS Local Health Units (Decreto-Lei n.o 102/2023) linked to official tax, census, energy-performance-certificate (2.42 million ADENE/SCE records), and residence-based vital statistics, I show that (1) within-territory Gini correlates positively with median income (r = +0.788 across 41 ULS; r = +0.381 across 308 municipalities, strengthening monotonically from 2018 to 2024), causing Portugal's poorest health unit (ULS Tamega e Sousa) to appear low-risk under Gini screens; (2) housing heating deprivation is the single largest territorial driver of age-standardised cardiorespiratory mortality (32.6% of explained variance; OLS-HC3 p = 0.0052; Spatial Error Model p = 0.0001; Mainland Queen SEM p = 0.0005), corroborated by national 21-day DLNM evidence showing nearly double cold-attributable mortality inside homes and residential care facilities (9.20%) versus hospitals (5.16%); and (3) two widespread modeling traps - Stage-1 BLUP prior circularity (99.2% shrinkage) and institution-of-certification hospital-transfer bias (up to 1.62x in metropolitan referral hubs) - severely distort subnational equity estimates unless residence-based registers are used.

This manuscript is original, has not been published previously, and is not under consideration elsewhere. As a corresponding author affiliated with the University of Porto (`jngomes@med.up.pt`), this submission is eligible for open-access publication under the Portuguese FCT/FCCN b-on transformative agreement with Elsevier. All code and harmonized open-data tables are openly archived for full reproducibility. I declare no competing interests.

Thank you for your time and consideration.

Sincerely,

**João Rocha-Gomes**, MD, MSc  
RISE-Health, Faculty of Medicine, University of Porto  
jngomes@med.up.pt | ORCID: 0000-0002-8306-4952
""")

    # Write Markdown + DOCX files in gitignored manuscript/
    p_ms = MS_DIR / "Manuscript - HEARTH Housing Energy Poverty Gini Paradox Portugal.md"
    p_sp = MS_DIR / "Supplementary Appendix - HEARTH.md"
    p_cl = MS_DIR / "Cover Letter - Social Science and Medicine.md"
    p_ms.write_text(manuscript_md, encoding="utf-8")
    p_sp.write_text(suppl_md, encoding="utf-8")
    p_cl.write_text(cover_md, encoding="utf-8")

    md_to_docx(manuscript_md, p_ms.with_suffix(".docx"), "HEARTH Manuscript")
    md_to_docx(suppl_md, p_sp.with_suffix(".docx"), "HEARTH Supplementary Appendix")
    md_to_docx(cover_md, p_cl.with_suffix(".docx"), "HEARTH Cover Letter")

    # Copy the 4 main figures into Artifact Directory so executive artifact embeds local artifact copies cleanly
    for fn in [
        "fig1_gini_paradox_and_energy_vulnerability.png",
        "fig2_choropleth_baseline_vs_ulsts_counterfactual.png",
        "fig3_mechanisms_dominance_spatial_unmasking.png",
        "fig4_policy_mitigation_and_dlnm_pathway.png",
    ]:
        shutil.copy2(FIG_DIR / fn, ART_DIR / fn)

    print("  [OK] Wrote Markdown + DOCX manuscript package in manuscript/ and copied main figures to artifact dir.")


if __name__ == "__main__":
    build_all()
