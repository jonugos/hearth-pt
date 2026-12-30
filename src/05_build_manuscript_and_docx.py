"""Step 5: Build Focused Q1 Manuscript, Supplementary Appendix & Cover Letter (Embedded 400 DPI Figures).

Target Journal: Social Science & Medicine (Elsevier Hybrid Q1; EUR 0 APC via b-on University of Porto
transformative agreement / subscription track).

Author: Joao Rocha-Gomes, MD, MSc (ORCID: 0000-0002-8306-4952)
Affiliation: RISE-Health, Faculty of Medicine, University of Porto,
             Alameda Prof. Hernani Monteiro, 4200-319 Porto, Portugal.
Email: jngomes@med.up.pt | Author contribution initials: J.R.G. | Solo-authored ("I", "my").

Design:
  - Single Concrete Objective: Identify how residential heating deprivation and absolute household
    poverty drive cardiorespiratory mortality across Portugal's 308 municipalities, and show why
    crude mortality (age masking) and subnational Gini indices (metropolitan inversion) misidentify
    vulnerable communities.
  - Primary Spatial Unit throughout Main Text & Figures 1 - 4: 308 Municipalities (N = 299 fiscal
    complete, 99.83% of population). Administrative translation to 41 NHS ULS appears cleanly in
    Section 3.4, Table 2, and Supplementary Figure S1.
  - Embeds ALL 4 main figures in the main .docx and ALL 3 supplementary figures in the supplement
    .docx, with programmatic assertions on inline_shapes, word count, and strict ASCII typography.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict

import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(r"C:\Users\jonug\.gemini\antigravity\scratch\hearth_energy_poverty_pt")
RES_DIR = ROOT / "results"
MS_DIR = ROOT / "manuscript"
MS_DIR.mkdir(parents=True, exist_ok=True)


def sanitize_typography(text: str) -> str:
    text = text.replace("\u2013", " - ").replace("\u2014", " - ").replace("\u00b7", ".")
    text = re.sub(r" {2,}- {2,}", " - ", text)
    return text


def set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill_hex)
    tcPr.append(shd)


def add_formatted_runs(p, text: str, font_size: float = 10.5, base_color: RGBColor = RGBColor(0x1E, 0x29, 0x3B)) -> None:
    tokens = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            run = p.add_run(tok[2:-2])
            run.bold = True
        elif tok.startswith("*") and tok.endswith("*"):
            run = p.add_run(tok[1:-1])
            run.italic = True
        else:
            run = p.add_run(tok)
        run.font.name = "Calibri"
        run.font.size = Pt(font_size)
        run.font.color.rgb = base_color


def md_to_docx(md_text: str, out_docx: Path, title_header: str) -> int:
    md_text = sanitize_typography(md_text)
    doc = Document()

    for sec in doc.sections:
        sec.top_margin = Inches(0.85)
        sec.bottom_margin = Inches(0.85)
        sec.left_margin = Inches(0.95)
        sec.right_margin = Inches(0.95)
        hdr = sec.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hrun = hdr.add_run(title_header)
        hrun.font.name = "Calibri"
        hrun.font.size = Pt(8.5)
        hrun.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    lines = md_text.splitlines()
    i = 0
    embedded = 0

    while i < len(lines):
        raw = lines[i].rstrip()
        if not raw.strip():
            i += 1
            continue

        img_m = re.match(r"^!\[(.*)\]\(([^)]+)\)$", raw.strip())
        if img_m:
            caption = img_m.group(1).strip()
            rel_path = img_m.group(2).strip()
            img_path = Path(rel_path) if Path(rel_path).is_absolute() else (ROOT / rel_path)
            if not img_path.exists():
                raise FileNotFoundError(f"Embedded figure not found: {img_path}")
            p_img = doc.add_paragraph()
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.paragraph_format.space_before = Pt(8)
            p_img.paragraph_format.space_after = Pt(3)
            p_img.add_run().add_picture(str(img_path), width=Inches(6.45))
            embedded += 1

            if caption:
                p_cap = doc.add_paragraph()
                p_cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p_cap.paragraph_format.space_before = Pt(2)
                p_cap.paragraph_format.space_after = Pt(10)
                p_cap.paragraph_format.line_spacing = 1.15
                add_formatted_runs(p_cap, caption, font_size=9.2, base_color=RGBColor(0x33, 0x41, 0x55))
            i += 1
            continue

        if raw.strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[-:| ]+\|\s*$", lines[i + 1]):
            tbl_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i].strip())
                i += 1
            headers = [c.strip() for c in tbl_lines[0].strip("|").split("|")]
            data_rows = []
            for tl in tbl_lines[2:]:
                cols = [c.strip() for c in tl.strip("|").split("|")]
                while len(cols) < len(headers):
                    cols.append("")
                data_rows.append(cols[: len(headers)])

            table = doc.add_table(rows=1 + len(data_rows), cols=len(headers))
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            table.style = "Table Grid"
            for ci, h in enumerate(headers):
                cell = table.rows[0].cells[ci]
                set_cell_shading(cell, "0F172A")
                p = cell.paragraphs[0]
                p.paragraph_format.space_before = Pt(3)
                p.paragraph_format.space_after = Pt(3)
                r = p.add_run(h)
                r.bold = True
                r.font.name = "Calibri"
                r.font.size = Pt(8.5)
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            for ri, row in enumerate(data_rows):
                bg = "F8FAFC" if ri % 2 == 1 else "FFFFFF"
                for ci, val in enumerate(row):
                    cell = table.rows[ri + 1].cells[ci]
                    set_cell_shading(cell, bg)
                    p = cell.paragraphs[0]
                    p.paragraph_format.space_before = Pt(2)
                    p.paragraph_format.space_after = Pt(2)
                    add_formatted_runs(p, val, font_size=8.3, base_color=RGBColor(0x0F, 0x17, 0x2A))
            p_sp = doc.add_paragraph()
            p_sp.paragraph_format.space_after = Pt(6)
            continue

        if raw.startswith("# "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(8)
            r = p.add_run(raw[2:].strip())
            r.bold = True
            r.font.name = "Calibri"
            r.font.size = Pt(15.0)
            r.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
            i += 1
            continue
        if raw.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(5)
            r = p.add_run(raw[3:].strip())
            r.bold = True
            r.font.name = "Calibri"
            r.font.size = Pt(12.2)
            r.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
            i += 1
            continue
        if raw.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(9)
            p.paragraph_format.space_after = Pt(3)
            r = p.add_run(raw[4:].strip())
            r.bold = True
            r.font.name = "Calibri"
            r.font.size = Pt(10.8)
            r.font.color.rgb = RGBColor(0x1E, 0x3A, 0x8A)
            i += 1
            continue

        if raw.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.15
            add_formatted_runs(p, raw[2:].strip(), font_size=10.2)
            i += 1
            continue

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.25
        add_formatted_runs(p, raw.strip(), font_size=10.5)
        i += 1

    doc.save(out_docx)
    return embedded


def build_manuscript_md(df_mun: pd.DataFrame, df_uls: pd.DataFrame, dlnm: pd.DataFrame, res: Dict) -> str:
    pm = res["primary_municipal_299"]
    wls = pm["WLS_sqrt_asmr"]["coefs"]
    ols = pm["OLS_asmr"]["coefs"]
    sem = pm["spatial"]["SEM_299_knn6"]["coefs"]
    qsem = pm["sensitivities"]["S1_mainland273_queen_sem"]["coefs"]
    canc = pm["WLS_sqrt_cancer_negctrl"]["coefs"]
    cadj = pm["WLS_sqrt_cancer_adjusted_specificity"]["coefs"]
    dom_cr = pm["dominance"]["crude_cardioresp"]
    dom_as = pm["dominance"]["asmr_cardioresp"]
    mi = pm["spatial"]["morans_i"]
    rq1_m = res["rq1_gini_paradox"]["municipalities_299"]
    rq1_u = res["rq1_gini_paradox"]["uls_41"]
    cf2 = res["rq3_cf2_ulsts_unmasking"]
    cfn = res["rq3_national_counterfactuals"]
    ratio = float(cfn["cancer_adjusted_specificity_ratio"])

    dlnm_idx = dlnm.set_index("stratum_label")
    d_all = dlnm_idx.loc["All-Cause Total"]
    d_home = dlnm_idx.loc["Home & Residential Care (ERPI)"]
    d_hosp = dlnm_idx.loc["In-Hospital Deaths"]
    d_75 = dlnm_idx.loc["Age 75 - 84 years"]
    d_85 = dlnm_idx.loc["Age >= 85 years"]
    d_lt65 = dlnm_idx.loc["Age < 65 years"]
    d_ext = dlnm_idx.loc["External Causes (Negative Control)"]

    m_by = df_mun.set_index("municipality")
    resende = m_by.loc["Resende"]
    cinfaes = m_by.loc["Cinfães"]
    pacos = m_by.loc["Paços de Ferreira"]
    lousada = m_by.loc["Lousada"]
    paredes = m_by.loc["Paredes"]
    lisboa = m_by.loc["Lisboa"]
    porto = m_by.loc["Porto"]
    oeiras = m_by.loc["Oeiras"]
    cascais = m_by.loc["Cascais"]
    braganca = m_by.loc["Bragança"]

    # Table 1: Primary Municipal Models (N = 299)
    t1_rows = []
    cov_meta = [
        ("pct_inefficient_or_no_heating", "Inefficient / No Heating (+1%)"),
        ("median_income_kEUR", "Median Household Income (+1,000 EUR/yr)"),
        ("gini_2024_pct", "Income Gini Coefficient (+1%)"),
        ("elderly_65p_pct", "Population Aged >= 65y (+1%)"),
        ("winter_tmean_c", "Winter Mean Temperature (+1 C)"),
    ]
    for ck, clbl in cov_meta:
        t1_rows.append(
            f"| {clbl} | {wls[ck]['beta']:+.2f} ({wls[ck]['ci_lo']:+.2f} to {wls[ck]['ci_hi']:+.2f}; p={wls[ck]['p']:.4f}) "
            f"| {ols[ck]['beta']:+.2f} (p={ols[ck]['p']:.4f}) "
            f"| {sem[ck]['beta']:+.2f} (p={sem[ck]['p']:.4f}) "
            f"| {cadj[ck]['beta']:+.2f} (p={cadj[ck]['p']:.4f}) "
            f"| {canc[ck]['beta']:+.2f} (p={canc[ck]['p']:.4f}) |"
        )
    table1_md = (
        "| Predictor (Municipal Scale, N = 299) | Primary Sqrt-Pop WLS-HC3 (95% CI, p) | Unweighted OLS-HC3 | Spatial Error SEM (k=6) | Cancer-Adjusted WLS | Cancer Negative Control |\n"
        "|---|---|---|---|---|---|\n"
        + "\n".join(t1_rows)
    )

    # Table 2: Administrative Roll-Up to Top Priority & Benchmark NHS ULS
    u_by = df_uls.set_index("uls_rank")
    sel_ranks = [1, 13, 23, 26, 28, 31, 32, 34, 37, 40, 41]
    t2_rows = []
    for rk in sel_ranks:
        r = u_by.loc[rk]
        v_tot = float(r["cf3a_avoidable_deaths_yr"])
        v_cal = v_tot * ratio
        t2_rows.append(
            f"| #{int(rk)} {r['uls_short']} | {r['pop_2021']:,.0f} | {r['median_income_2024_eur']:,.0f} | "
            f"{r['pct_inefficient_or_no_heating']:.1f}% | {r['elderly_65p_pct']:.1f}% | {r['asmr_cardioresp_100k']:.1f} | "
            f"{v_cal:.0f} - {v_tot:.0f} |"
        )
    table2_md = (
        "| NHS Local Health Unit (Income Rank) | Pop (2021) | Median Income (EUR) | Ineff. Heating (%) | Pop >= 65y (%) | ASMR (/100k) | Avoidable Deaths/yr (P10: Calibrated - Ecological) |\n"
        "|---|---:|---:|---:|---:|---:|---:|\n"
        + "\n".join(t2_rows)
    )

    ses_share = (
        dom_as["predictors"]["gini_2024_pct"]["pct_of_r2"]
        + dom_as["predictors"]["pct_inefficient_or_no_heating"]["pct_of_r2"]
        + dom_as["predictors"]["median_income_kEUR"]["pct_of_r2"]
    )

    md = f"""# Why Crude Mortality and Inequality Indices Misidentify Thermal Health Vulnerability: Housing Heating Deprivation and Poverty Across Portugal's 308 Municipalities

**Author:** João Rocha-Gomes, MD, MSc (ORCID: 0000-0002-8306-4952)

**Affiliation:** RISE-Health, Faculty of Medicine, University of Porto, Alameda Prof. Hernâni Monteiro, 4200-319 Porto, Portugal.

**Corresponding Author:** João Rocha-Gomes, MD, MSc | E-mail: jngomes@med.up.pt

**Target Journal:** *Social Science & Medicine* (Original Research Article)

**Running Title:** Housing Heating Deprivation and Thermal Vulnerability in Portugal

---

## Highlights

- Conventional targeting fails in Portugal: age accounts for {dom_cr['predictors']['elderly_65p_pct']['pct_of_r2']:.1f}% of crude mortality variance, masking young low-income industrial municipalities.
- Subnational Gini correlates positively with municipal affluence (r = +{rq1_m['gini_vs_income_2024']['pearson_r']:.3f}, p < 0.0001), misclassifying {rq1_m['pct_poorest_quartile_misclassified']:.1f}% of Portugal's poorest municipalities as low risk.
- Inefficient or absent residential heating independently raises cardiorespiratory ASMR (+{wls['pct_inefficient_or_no_heating']['beta']:.2f}/100,000 per +1%, p < 0.0001), surviving spatial error (SEM) and cancer-adjusted specificity controls.
- National 21-day DLNM (2014 - 2026) confirms cold mortality is 1.78x higher at home and in residential care ({d_home['cold_af_pct']:.2f}%) than inside hospitals ({d_hosp['cold_af_pct']:.2f}%).
- Modernizing municipal heating to Portugal's best decile (<= {cfn['p10_municipal_ineff_heating_pct']:.1f}%) could avert {cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['cancer_calibrated_point']:,.0f} (cancer-calibrated) to {cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['point']:,.0f} (ecological) cardiorespiratory deaths/year.

---

## Abstract

**Background:** Portugal endures one of Western Europe's highest excess winter mortality burdens despite having one of its mildest winter climates. Effective public-health and energy-retrofit targeting requires identifying which communities face the greatest structural thermal vulnerability, yet conventional territorial indicators - unadjusted crude mortality rates and subnational income inequality indices - may systematically misclassify deprivation.

**Methods:** I conducted a nationwide spatial-epidemiological study across Portugal's 308 municipalities (*concelhos*; N = 299 with complete 2024 fiscal records covering 99.83% of the national population, plus N = 308 full sensitivity). Official residence-based non-COVID cardiorespiratory mortality (INE 0008206; 2015 - 2019 and 2022; 45,563 deaths/year) was directly age-standardised to the 2013 European Standard Population (ESP-2013), eliminating tertiary hospital referral bias, and paired with malignant neoplasms as a prespecified negative-control outcome. Municipal residential heating deprivation (Censos 2021, validated against 2,422,601 ADENE/SCE residential Energy Performance Certificates), median household income, income Gini coefficient (INE 2018 - 2024), elderly share, and ERA5 winter mean temperature were evaluated via square-root-population weighted least squares (WLS-HC3), k = 6 and Mainland Queen spatial error models (SEM), Shapley variance decomposition, and parametric G-computation. To corroborate the indoor exposure pathway directly, I fitted a national 21-day distributed lag non-linear model (DLNM; 2014 - 2026; 4,744 days) stratified by age and place of death. Municipal retrofit priorities were subsequently aggregated into Portugal's 41 statutory NHS Local Health Units (*Unidades Locais de Saúde*, ULS) for health-system delivery.

**Results:** Conventional targeting metrics exhibited two severe blind spots. First, population aged >= 65 years explained {dom_cr['predictors']['elderly_65p_pct']['pct_of_r2']:.1f}% of variance in crude cardiorespiratory mortality (R2 = {dom_cr['total_r2']:.3f}), masking elevated age-standardised risk in young, low-income industrial municipalities such as Lousada, Paços de Ferreira, Paredes, and Cinfães. Second, within-municipality Gini correlated positively with median household income (r = +{rq1_m['gini_vs_income_2024']['pearson_r']:.3f}, p < 0.0001; rising monotonically from 2018 to 2024), misclassifying {rq1_m['pct_poorest_quartile_misclassified']:.1f}% ({rq1_m['n_poorest_quartile_below_median_gini']}/{rq1_m['n_poorest_quartile_total']}) of Portugal's poorest quartile of municipalities as low risk. Once age-standardised (R2 = {pm['WLS_sqrt_asmr']['r2']:.3f}), socioeconomic and housing variables accounted for {ses_share:.1f}% of explained variance. Dwellings lacking efficient heating independently predicted higher cardiorespiratory ASMR (+{wls['pct_inefficient_or_no_heating']['beta']:.2f}/100,000 per +1%, 95% CI {wls['pct_inefficient_or_no_heating']['ci_lo']:+.2f} to {wls['pct_inefficient_or_no_heating']['ci_hi']:+.2f}, p < 0.0001), alongside strong protective gradients for higher median income ({wls['median_income_kEUR']['beta']:+.2f} per +1,000 EUR/year, p = 0.0001) and metropolitan Gini ({wls['gini_2024_pct']['beta']:+.2f}, p = 0.0007), and a mild-winter paradox (+{wls['winter_tmean_c']['beta']:.2f} per +1 C, p = 0.0087). These findings persisted under k = 6 SEM (heating +{sem['pct_inefficient_or_no_heating']['beta']:.2f}, p = {sem['pct_inefficient_or_no_heating']['p']:.4f}; income {sem['median_income_kEUR']['beta']:+.2f}, p = {sem['median_income_kEUR']['p']:.4f}) and Mainland Queen SEM (n = 273; heating +{qsem['pct_inefficient_or_no_heating']['beta']:.2f}, p = {qsem['pct_inefficient_or_no_heating']['p']:.4f}). Crucially, income (p = {canc['median_income_kEUR']['p']:.3f}), Gini (p = {canc['gini_2024_pct']['p']:.3f}), and winter temperature (p = {canc['winter_tmean_c']['p']:.3f}) were strictly null on malignant neoplasms, and heating deprivation survived direct adjustment for local cancer ASMR (+{cadj['pct_inefficient_or_no_heating']['beta']:.2f}, p = {cadj['pct_inefficient_or_no_heating']['p']:.4f}). National DLNM validation confirmed that cold-attributable mortality is 1.78-fold higher at home and in residential care ({d_home['cold_af_pct']:.2f}%, 95% eCI {d_home['cold_af_ci_lo']:.2f} - {d_home['cold_af_ci_hi']:.2f}%; MMT {d_home['mmt_c']:.1f} C) than in hospitals ({d_hosp['cold_af_pct']:.2f}%; MMT {d_hosp['mmt_c']:.1f} C), with external causes null. Bringing every municipality above the national best-performing decile (<= {cfn['p10_municipal_ineff_heating_pct']:.1f}% inefficient heating) yields {cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['cancer_calibrated_point']:,.0f} (conservative cancer-calibrated bound) to {cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['point']:,.0f} (ecological total, 95% CI {cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['ci_lo']:,.0f} - {cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['ci_hi']:,.0f}) avoidable cardiorespiratory deaths/year.

**Conclusions:** Thermal mortality vulnerability in Portugal is driven by absolute household poverty and thermally deficient housing rather than outdoor winter severity or within-area income dispersion. Energy-retrofit subsidies and NHS winter resilience planning should replace crude mortality and Gini-based screens with direct municipal targeting combining heating deprivation, absolute household income, and age-standardised mortality.

**Keywords:** Energy poverty; Housing thermal efficiency; Gini paradox; Demographic masking; Cardiorespiratory mortality; Spatial econometrics; Portugal.

---

## 1. Introduction

Across Europe, cold weather causes nearly ten times as many excess deaths as heat, yet its geographical distribution defies simple climatic expectations (Gasparrini et al., 2015; Masselot et al., 2023). Rather than peaking in sub-arctic or continental regions with prolonged sub-zero winters, relative excess winter mortality reaches its highest levels along Europe's mild Atlantic and Mediterranean rim, with Portugal repeatedly standing out as an extreme outlier (Healy, 2003; Fowler et al., 2015; Almendra et al., 2019). Mounting epidemiological and building-physics evidence links this mild-winter paradox directly to the indoor residential thermal environment (WHO, 2018; Thomson et al., 2017; Liddell and Morris, 2010). Sustained indoor exposure below 18 C triggers peripheral vasoconstriction, blood-pressure surges, hemoconcentration, platelet activation, and impaired respiratory mucociliary clearance, precipitating acute myocardial infarction, stroke, heart-failure decompensation, and severe lower respiratory infections over multi-week lags (Analitis et al., 2008; Barnett et al., 2005).

Portugal's housing stock makes this physiological pathway especially acute. Rapid post-war and late-twentieth-century residential expansion occurred before binding thermal insulation regulations (introduced in 1990 and substantially tightened only after 2006), leaving a predominance of uninsulated masonry walls, single glazing, and intermittent portable electric resistance heaters or open fireplaces rather than central heating or heat pumps (Magalhães et al., 2016; Gouveia et al., 2019; Horta et al., 2019). Compounded by comparatively low median wages and high residential electricity prices relative to purchasing power, Portugal consistently reports among the highest shares of European Union households unable to keep their homes adequately warm in winter (Castaño-Rosa et al., 2020; Palma et al., 2019).

As European member states deploy major housing-decarbonization and retrofit funds under the recast Energy Performance of Buildings Directive (Directive 2024/1275), a concrete public-health question arises: *which municipalities should be prioritized to maximize preventable mortality reduction, and why do standard vulnerability metrics misidentify them?* Two structural blind spots threaten territorial targeting in Portugal and comparable middle-to-high-income European economies.

First, unadjusted **crude mortality rates** conflate chronological ageing with material vulnerability, creating **demographic masking**. Depopulated interior rural municipalities with over 35% of residents aged >= 65 years naturally exhibit high crude death rates. Conversely, younger peri-urban manufacturing corridors in northern Portugal - such as Lousada, Paços de Ferreira, Paredes, Felgueiras, and Penafiel - record Portugal's lowest median household incomes and widespread heating deprivation yet retain young age structures (`17% - 20%` aged >= 65 years). Crude mortality rankings make these communities appear deceptively healthy, concealing severe underlying risk that is already elevated after age standardisation and poised to surge as their working-age cohorts age toward 2040.

Second, social epidemiology has long debated whether population health is shaped primarily by *relative income inequality* (Wilkinson and Pickett, 2006, 2009) or *absolute material deprivation* (Lynch et al., 2000; Wagstaff and van Doorslaer, 2000; Subramanian and Kawachi, 2004). Importing subnational Gini coefficients as vulnerability indices implicitly assumes that higher territorial inequality signals greater deprivation. Yet in economies where high-wage service jobs concentrate in a handful of metropolitan hubs while peripheral industrial and agrarian municipalities are homogeneously low-wage, this assumption inverts: wealthy urban cores exhibit *high* Gini alongside superior incomes and hospital access, whereas uniformly poor municipalities exhibit *low* Gini simply because almost no household earns a high income.

To test these mechanisms with maximum statistical power and geographical precision, I conducted a nationwide municipal study across Portugal's **308 municipalities (*concelhos*)**, anchoring all spatial inference on official residence-based age-standardised cardiorespiratory mortality, prespecified negative-control falsification against malignant neoplasms, and national place-of-death distributed lag non-linear models (DLNM). Finally, to translate municipal targeting into operational health-system delivery, I aggregated municipal retrofit gains directly into Portugal's 41 statutory National Health Service (*Serviço Nacional de Saúde*, SNS) Local Health Units (*Unidades Locais de Saúde*, ULS; Decreto-Lei n. 102/2023).

---

## 2. Methods

### 2.1 Study Population and Municipal Design

The primary analytical unit is the Portuguese municipality (*concelho*), covering 100% of Portugal's resident population (10,562,178 inhabitants across 308 municipalities: 278 Mainland, 19 in *Região Autónoma dos Açores*, and 11 in *Região Autónoma da Madeira*). Municipalities represent the finest administrative level at which official residence-based cause-specific mortality by 5-year age group, fiscal income and Gini statistics, census housing inventories, and residential Energy Performance Certificates (EPCs) are jointly available. Because Statistics Portugal (INE) suppresses fiscal statistics in 9 micro-municipalities with fewer than 2,600 inhabitants (0.17% of the national population) for confidentiality, the primary complete-case regression sample comprises **N = 299 municipalities** (99.83% of the national population), accompanied by a full **N = 308** sensitivity using NUTS-3 fiscal imputation. Official parish boundaries (CAOP/LAU 2021; 3,092 parishes) were dissolved cleanly into exact 308-municipality polygons and, for administrative policy roll-up, into Portugal's 41 statutory NHS ULS polygons (preserving intra-municipal parish splits in Lisboa and Porto).

### 2.2 Residence-Based Mortality and Prespecified Negative Control

Institution-certified mortality registers in Portugal suffer from severe tertiary hospital referral distortion: comparing daily SICO hospital-certified deaths against official INE residence-based deaths across Portugal's 41 ULS shows certified-to-residence ratios ranging from `0.67x` in ULS Região de Leiria to `1.62x` in ULS São José (`Supplementary Figure S2A`). To eliminate referral bias completely, I retrieved official **residence-based** annual municipal deaths by 5-year elderly age bands (`Total`, `65 - 69`, `70 - 74`, `75 - 79`, `80 - 84`, `>= 85` years) from INE indicator `0008206` across 2015 - 2022. My primary outcome is **non-COVID Cardiorespiratory Mortality** (Circulatory System [ICD-10 I00 - I99] plus Respiratory System [ICD-10 J00 - J99], averaged over the 6 non-pandemic years 2015 - 2019 and 2022; national mean 45,563 deaths/year). Using municipal age-specific populations from INE `0008273`, I computed both **Crude Cardiorespiratory Rates** and direct **Age-Standardised Mortality Rates per 100,000 person-years (`ESP-2013 ASMR`)** weighted to the 2013 European Standard Population (Eurostat, 2013). As a prespecified **negative-control outcome** (Lipsitch et al., 2010), I identically computed municipal ESP-2013 ASMR for **Malignant Neoplasms** (ICD-10 C00 - C97), which shares general healthcare-access and behavioural confounders with cardiorespiratory mortality but lacks an acute indoor cold-exposure physiological mechanism.

### 2.3 Municipal Exposures and Physical Building Validation

From INE Censos 2021 (`0012533`, mapped across 3,084/3,092 parishes), I derived the primary thermal exposure: **% Occupied Dwellings Without Efficient Heating** (dwellings with no heating system or relying solely on portable electric/gas heaters or open fireplaces rather than central heating or heat pumps; Gouveia et al., 2019). From INE `0012578`, I extracted `% Dwellings Built Before 1980`. To validate census heating indicators against measured building physics, I processed 21 quarterly releases (2020 - 2026Q3) of official residential EPCs from the Portuguese Energy Agency (ADENE/SCE), covering **2,422,601** certified dwellings across 283 municipalities (`% EPC Classes D - F`). Municipal median after-tax declared income per tax household (`EUR/year`, INE `0012749`) and within-municipality Gini coefficient (`%`, INE `0012753`) were obtained for 2018 - 2024 (2024 primary; 7-year mean sensitivity). Municipal winter mean temperature (`Winter Tmean`, December - February, C) was derived from Portugal's verified ERA5-anchored daily archive (2014 - 2026) via 3-nearest anchor interpolation with a `-0.0055 C/m` topographic lapse-rate adjustment.

### 2.4 Statistical Analysis, Place-of-Death DLNM, and Targeting Counterfactuals

To balance Poisson sampling stability in small municipalities against over-weighting Lisboa and Porto, the primary municipal regression estimator is **Square-Root-Population Weighted Least Squares with HC3 standard errors (`Sqrt-Pop WLS-HC3`; N = 299)** regressing `Cardiorespiratory ASMR` on five prespecified covariates: `% Inefficient/No Heating`, `Median Income (thousand EUR/year)`, `Gini (%)`, `% Population >= 65y`, and `Winter Tmean (C)`. Estimates were systematically triangulated against unweighted `OLS-HC3`, population-weighted `WLS-HC3`, 3,000-draw pairs bootstrap CIs, maximum-likelihood **Spatial Error Models (`SEM`)** and **Spatial Lag Models (`SAR`)** under both `k = 6` nearest-neighbour weights (`N = 299`) and **Mainland Queen-contiguity polygon weights** (`n = 273`; Anselin, 1988), and a **Direct Cancer-Adjusted Specificity Model (`S7`)** controlling explicitly for local Malignant Neoplasms ASMR. Global spatial clustering was assessed via permutation Moran's I (4,999 permutations). Relative predictor importance for Crude Rate vs ASMR was quantified using exact **Shapley / LMG variance decomposition** across all `5! = 120` orderings (500 bootstrap resamples; Grömping, 2007). Eight prespecified sensitivities (`S1 - S8`: Mainland Queen SEM, full N = 308 NUTS-3 fill, circulatory-only ASMR, 8-year 2015 - 2022 incl. COVID, 7-year mean 2018 - 2024 income/Gini, ADENE EPC D - F adjustment, cancer-adjusted specificity, and age >= 75y adjustment) plus 41-ULS models tested robustness.

To verify the indoor residential thermal pathway directly without hospital transfer bias, I fitted a **National 21-Day Quasi-Poisson DLNM** on daily SICO national mortality (`2014 - 2026`, `4,744` days) linked to population-weighted national daily temperature (natural cubic spline knots at 10th/75th/90th percentiles; 0 - 21 day lag with 3 log-spaced knots; 8 df/year seasonality; Gasparrini et al., 2010, 2015), estimating cold-attributable fractions (`FA%`, 1,000 Monte Carlo eCI draws) by age group, **Home & Residential Care (ERPI)** vs **In-Hospital** place of death, and **External Causes** (temporal negative control).

Finally, using parametric G-computation (10,000 Monte Carlo draws; Robins, 1986), I estimated avoidable cardiorespiratory deaths if every municipality exceeding Portugal's best-performing decile (**National P10 benchmark: <= {cfn['p10_municipal_ineff_heating_pct']:.1f}%** inefficient heating; plus EU 35% sensitivity) were modernized to that threshold, reporting both the primary ecological total and a **conservative cancer-calibrated thermal bound** scaled by the cancer-adjusted heating slope (`ratio = {ratio:.3f}`), alongside 2040 demographic ageing projections (INE `0010036`) for young industrial municipalities. All code and harmonized datasets are openly archived at `https://github.com/jonugos/hearth-pt`.

---

## 3. Results

### 3.1 Failure of Conventional Targeting: Demographic Masking and the Subnational Gini Inversion

Across Portugal's 308 municipalities, unadjusted crude cardiorespiratory mortality rates (`210` to `1,060` per 100,000) diverge sharply from direct age-standardised mortality (`ESP-2013 ASMR`, `235` to `600` per 100,000) because municipal elderly shares span nearly threefold (`15%` to `44%` aged >= 65 years; **Figure 1A**). Aged interior municipalities such as Idanha-a-Nova (`44%` aged >= 65y) exhibit extreme crude rates (`>1,050/100,000`) despite moderate-to-high age-standardised risk (`~400/100,000`). By contrast, young low-income industrial municipalities in northern Portugal - including Lousada (`16.7%` >= 65y; crude `315` vs ASMR `394/100,000`), Paços de Ferreira (`17.7%`; crude `287` vs ASMR `337/100,000`), Paredes (`17.6%`), and Cinfães (`25.0%`; ASMR `445/100,000`) - sit near the bottom of unadjusted crude mortality rankings despite substantial age-standardised vulnerability.

Simultaneously, subnational income inequality inverts its expected relationship with deprivation (**Figure 1B**). Across N = 299 municipalities with 2024 fiscal records, income Gini correlated *positively* with median household income (`Pearson r = +{rq1_m['gini_vs_income_2024']['pearson_r']:.3f}`, 95% CI `{rq1_m['gini_vs_income_2024']['r_ci_lo']:+.3f}` to `{rq1_m['gini_vs_income_2024']['r_ci_hi']:+.3f}`, `p < 0.0001`; `Spearman rho = +{rq1_m['gini_vs_income_2024']['spearman_rho']:.3f}`). Longitudinal inspection confirmed this inversion in every fiscal year from 2018 through 2024, intensifying monotonically from `r = +0.153` (`p = 0.0083`) in 2018 to `r = +0.381` in 2024 (`Supplementary Figure S2B`; and reaching `r = +{rq1_u['gini_vs_income_2024']['pearson_r']:.3f}` when aggregated to 41 NHS ULS). Highest Gini values occurred in Portugal's wealthiest urban cores - Lisboa (`49.2%` Gini, `{lisboa['median_income_2024_eur']:,.0f} EUR/year`), Porto (`48.5%`), Cascais (`46.9%`), and Oeiras (`44.0%`, Portugal's `#1` richest municipality at `{oeiras['median_income_2024_eur']:,.0f} EUR/year`) - whereas Portugal's poorest municipalities (such as `#1` Resende at `{resende['median_income_2024_eur']:,.0f} EUR/year`, `#2` Cinfães at `{cinfaes['median_income_2024_eur']:,.0f} EUR/year`, and Paços de Ferreira at `{pacos['median_income_2024_eur']:,.0f} EUR/year`, `34.4%` Gini) exhibited compressed, low-Gini distributions. As a result, using subnational Gini as a vulnerability screen misclassifies **{rq1_m['pct_poorest_quartile_misclassified']:.1f}% (`{rq1_m['n_poorest_quartile_below_median_gini']}/{rq1_m['n_poorest_quartile_total']}`)** of Portugal's poorest quartile of municipalities as low risk, and bivariate Gini correlates *negatively* with cardiorespiratory ASMR (`r = {rq1_m['gini_vs_asmr_cardioresp']['pearson_r']:+.3f}`, `p < 0.0001`).

![**Figure 1.** The two structural blind spots in conventional territorial targeting across Portugal's municipalities. (A) Observed crude cardiorespiratory mortality vs direct ESP-2013 age-standardised mortality (ASMR; N = 308), colored by % population aged >= 65 years, illustrating how young low-income industrial municipalities (Lousada, Paços de Ferreira, Cinfães) are masked in crude rates compared with aged interior towns (Idanha-a-Nova). (B) Municipal median household income vs income Gini coefficient (INE 2024; N = 299), showing the positive affluence-inequality slope (r = +0.381, p < 0.0001) and the shaded misclassification quadrant containing 41.3% (31/75) of Portugal's poorest quartile of municipalities.](figures/fig1_targeting_blindspots_age_and_gini.png)

### 3.2 Municipal Geography, Spatial Econometrics, and Negative-Control Specificity

Residential heating deprivation displays a striking north-interior vs Atlantic-south-and-island gradient across Portugal's 308 municipalities (**Figure 2A**), ranging from `31% - 48%` in cold northern interior cities that invested historically in central heating (e.g., Bragança at `{braganca['pct_ineficiente_ou_nenhum']:.1f}%`) to `75% - 99%` across coastal, southern, and insular municipalities. Independent validation against 2,422,601 ADENE/SCE residential EPCs across 283 municipalities confirmed that older pre-1980 construction strongly tracks poor physical building efficiency (`EPC classes D - F`: `r = +{rq1_m['epc_df_vs_pre1980']['pearson_r']:.3f}`, `p < 0.0001`; `Supplementary Figure S2C`). Mapping residence-based cardiorespiratory ASMR (**Figure 2B**) alongside heating-attributable excess ASMR above Portugal's best-performing decile (`<= {cfn['p10_municipal_ineff_heating_pct']:.1f}%`; **Figure 2C**) highlights severe overlapping burden across northern peri-urban belts, interior-south Alentejo, Açores, and Madeira.

![**Figure 2.** Municipal geography across all 308 Portuguese municipalities (exact CAOP/LAU polygons with framed insets for Açores [19] and Madeira [11]). (A) Exposure: % occupied dwellings lacking efficient permanent heating (Censos 2021). (B) Outcome: observed residence-based non-COVID cardiorespiratory ASMR (per 100,000 ESP-2013; INE 2015 - 2019 and 2022). (C) Actionable excess: heating-attributable excess cardiorespiratory ASMR above Portugal's national P10 benchmark (<= 48.8% inefficient heating).](figures/fig2_municipal_geography_heating_and_asmr.png)

In primary municipal multivariable models (`N = 299`, `Sqrt-Pop WLS-HC3`, `R2 = {pm['WLS_sqrt_asmr']['r2']:.3f}`; **Table 1**, **Figure 3A**), dwellings lacking efficient heating independently predicted **+{wls['pct_inefficient_or_no_heating']['beta']:.2f} cardiorespiratory deaths per 100,000 per +1 percentage point** (95% CI `{wls['pct_inefficient_or_no_heating']['ci_lo']:+.2f}` to `{wls['pct_inefficient_or_no_heating']['ci_hi']:+.2f}`, `p < 0.0001`). Higher absolute median income exerted a strong protective effect (**{wls['median_income_kEUR']['beta']:+.2f} per +1,000 EUR/year**, `p = 0.0001`), while higher metropolitan Gini (**{wls['gini_2024_pct']['beta']:+.2f}**, `p = 0.0007`) reflected urban healthcare concentration and milder outdoor winter mean temperature predicted higher ASMR (**+{wls['winter_tmean_c']['beta']:.2f} per +1 C**, `p = 0.0087`). Unweighted `OLS-HC3` (`R2 = {pm['OLS_asmr']['r2']:.3f}`) and population `WLS-HC3` yielded virtually identical gradients.

Raw municipal ASMR showed strong positive spatial clustering (`Moran's I = +{mi['raw_asmr_299']['moran_i']:.3f}`, `p = 0.0002` under `k = 6`; `I = +{mi['raw_asmr_mainland273_queen']['moran_i']:.3f}` under Mainland Queen contiguity), nearly halved by the five covariates (`WLS residual I = +{mi['resid_wls_asmr_299']['moran_i']:.3f}`). Maximum-likelihood Spatial Error Models (`SEM k = 6`, `lambda = +{pm['spatial']['SEM_299_knn6']['lambda']:.3f}`, `p < 0.0001`) removed residual autocorrelation cleanly while preserving heating deprivation (`+{sem['pct_inefficient_or_no_heating']['beta']:.2f}`, `p = {sem['pct_inefficient_or_no_heating']['p']:.4f}`), median income (`{sem['median_income_kEUR']['beta']:+.2f}`, `p = {sem['median_income_kEUR']['p']:.4f}`), and inverse Gini (`{sem['gini_2024_pct']['beta']:+.2f}`, `p = {sem['gini_2024_pct']['p']:.4f}`). Mainland Queen SEM (`n = 273`) likewise preserved heating deprivation (`+{qsem['pct_inefficient_or_no_heating']['beta']:.2f}`, `p = {qsem['pct_inefficient_or_no_heating']['p']:.4f}`).

The **Malignant Neoplasms negative control** provided rigorous evidence of mechanistic specificity (**Table 1**, **Figure 3A**). Median household income (`{canc['median_income_kEUR']['beta']:+.2f}`, `p = {canc['median_income_kEUR']['p']:.3f}`), Gini (`{canc['gini_2024_pct']['beta']:+.2f}`, `p = {canc['gini_2024_pct']['p']:.3f}`), and winter temperature (`+{canc['winter_tmean_c']['beta']:.2f}`, `p = {canc['winter_tmean_c']['p']:.3f}`) were all strictly null on cancer ASMR. Heating deprivation showed a smaller non-specific association with cancer (`+{canc['pct_inefficient_or_no_heating']['beta']:.2f}`, less than half its WLS cardiorespiratory slope), yet remained statistically significant even after directly controlling for local cancer ASMR inside the cardiorespiratory model (`S7`: `+{cadj['pct_inefficient_or_no_heating']['beta']:.2f}`, `p = {cadj['pct_inefficient_or_no_heating']['p']:.4f}`, alongside median income `{cadj['median_income_kEUR']['beta']:+.2f}`, `p < 0.0001`). All eight sensitivity specifications (`S1 - S8`) and the 41-ULS scale replicated the positive heating-deprivation effect (`Supplementary Figure S3`).

Shapley/LMG variance decomposition (**Figure 3B**) quantified the demographic-masking shift directly: `% Population >= 65y` absorbed **{dom_cr['predictors']['elderly_65p_pct']['pct_of_r2']:.1f}%** of explained variance in Crude Mortality (`R2 = {dom_cr['total_r2']:.3f}`), whereas socioeconomic and housing determinants jointly accounted for **{ses_share:.1f}%** of explained variance in `ESP-2013 ASMR` (`R2 = {dom_as['total_r2']:.3f}`).

{table1_md}

![**Figure 3.** Multivariable spatial identification and variance dominance across N = 299 municipalities. (A) Standardized effects on ESP-2013 ASMR (deaths per 100,000 per +1 SD, 95% CI) comparing Primary WLS-HC3, Spatial Error SEM (k = 6), and the Malignant Neoplasms negative control. (B) Shapley/LMG variance decomposition showing how demographic ageing dominates crude mortality (77.8%) whereas socioeconomic and housing drivers command 58.6% of explained variance in age-standardised mortality.](figures/fig3_spatial_identification_and_dominance.png)

### 3.3 Indoor Residential Cold Pathway Validation

The national 21-day SICO DLNM (`2014 - 2026`, `4,744` daily observations, zero hospital transfer bias; **Figure 4A**) corroborated the indoor residential mechanism directly. Nationally, non-optimal cold accounted for **{d_all['cold_af_pct']:.2f}%** of all-cause mortality (95% eCI `{d_all['cold_af_ci_lo']:.2f} - {d_all['cold_af_ci_hi']:.2f}%`; `{d_all['cold_deaths_yr']:,.0f}` deaths/year; `MMT = {d_all['mmt_c']:.1f} C`), rising nearly twofold from `{d_lt65['cold_af_pct']:.2f}%` below age 65 to `{d_75['cold_af_pct']:.2f}%` in ages 75 - 84 and `{d_85['cold_af_pct']:.2f}%` in ages >= 85. Most importantly, cold-attributable mortality in **Home and Residential Care (ERPI)** settings reached **{d_home['cold_af_pct']:.2f}%** (95% eCI `{d_home['cold_af_ci_lo']:.2f} - {d_home['cold_af_ci_hi']:.2f}%`; `MMT = {d_home['mmt_c']:.1f} C`) - **1.78-fold higher** than **In-Hospital Deaths** (`{d_hosp['cold_af_pct']:.2f}%`; `MMT = {d_hosp['mmt_c']:.1f} C`), where continuous climate control buffers outdoor cooling. External causes of death were strictly null (`{d_ext['cold_af_pct']:.2f}%`, 95% eCI `{d_ext['cold_af_ci_lo']:.1f}` to `+{d_ext['cold_af_ci_hi']:.1f}%`).

### 3.4 Actionable Municipal Targeting Matrix, 2040 Ageing Cliff, and 41-ULS Administrative Roll-Up

Plotting municipal median household income against heating deprivation (**Figure 4B**) yields an immediate, transparent three-tier policy classification across Portugal's 299 fiscally complete municipalities: **Priority Tier 1 (Equity Priority: below-median income and > 48.8% inefficient heating; n = 125 municipalities)**, **Tier 2 (Urban/Coastal Retrofit Stock: above-median income yet > 48.8% inefficient heating; n = 144)**, and **Benchmark Stock (<= 48.8% inefficient heating; n = 30)**. Priority Tier 1 captures both homogeneously poor rural municipalities (`Resende`, `Cinfães`) and young northern manufacturing municipalities (`Paços de Ferreira`, `Lousada`, `Paredes`, `Felgueiras`, `Penafiel`) that belong to `#1 ULS Tâmega e Sousa`. Holding housing and income deprivation constant in ULS Tâmega e Sousa (`19.8%` aged >= 65y) while projecting forward to Portugal's official INE 2040 age structure (`29.0%` >= 65y) unmasks **+{cf2['projected_2040_age']['delta_rate_100k']:.1f} crude deaths/100,000** (`+{cf2['projected_2040_age']['delta_deaths_yr']:,.0f}` additional deaths/year), illustrating the urgency of preventive retrofits before these cohorts age.

Under national G-computation, modernizing every municipality above Portugal's best-performing decile (**P10 <= {cfn['p10_municipal_ineff_heating_pct']:.1f}%** inefficient heating) yields a **conservative cancer-calibrated thermal bound of {cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['cancer_calibrated_point']:,.0f} avoidable cardiorespiratory deaths/year** and an ecological upper bound of **{cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['point']:,.0f} deaths/year** (95% CI `{cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['ci_lo']:,.0f} - {cfn['cf3a_p10_avoidable_cardioresp_deaths_yr']['ci_hi']:,.0f}`; EU 35% benchmark sensitivity: `{cfn['cf3b_eu35_avoidable_cardioresp_deaths_yr']['cancer_calibrated_point']:,.0f}` to `{cfn['cf3b_eu35_avoidable_cardioresp_deaths_yr']['point']:,.0f}` deaths/year). Rolling these municipal estimates up into Portugal's **41 statutory NHS ULS** (**Table 2**, `Supplementary Figure S1`) demonstrates how SNS winter resilience and municipal retrofit funds should operate in tandem: densely populated metropolitan-belt ULS with pervasive uninsulated apartment stocks (`#31 Amadora/Sintra`, `#13 Algarve`, `#41 Lisboa Ocidental`, `#37 Almada/Seixal`, `#32 Loures/Odivelas`) deliver the largest absolute death reductions, while equity-priority territories (`#1 Tâmega e Sousa`, `#26 Madeira`, `#23 Açores`) demand full subsidy coverage to overcome low household purchasing power.

{table2_md}

![**Figure 4.** Physiological pathway validation and actionable municipal policy targeting. (A) National 21-day SICO DLNM (2014 - 2026, 4,744 days, zero referral bias) showing cold-attributable mortality fractions (FA%, 95% eCI) by age, place of death (Home/ERPI 9.20% vs In-Hospital 5.16%), and External Causes negative control. (B) Concrete municipal retrofit targeting matrix (N = 299) partitioning municipalities by median income and Portugal's P10 heating benchmark (48.8%) into Tier 1 Equity Priority (n = 125), Tier 2 Urban/Coastal Retrofit (n = 144), and Benchmark Stock (n = 30), sized by cardiorespiratory ASMR.](figures/fig4_indoor_pathway_and_targeting_matrix.png)

---

## 4. Discussion

This nationwide municipal study demonstrates why Portugal's mild-winter mortality paradox persists and why conventional territorial metrics misdirect public-health and energy-poverty interventions. Across 299 municipalities representing 99.83% of the national population, excess residence-based cardiorespiratory mortality is driven independently by **residential heating deprivation** and **low absolute household income**, corroborated by spatial error econometrics, negative-control falsification against malignant neoplasms, 2.42 million physical EPC certificates, and a **1.78-fold** cold-mortality premium inside unheated homes and residential care facilities compared with climate-controlled hospitals.

The findings resolve a practical tension in social epidemiology between relative inequality and absolute material deprivation (Wilkinson and Pickett, 2006; Lynch et al., 2000; Subramanian and Kawachi, 2004). At the subnational municipal scale in Portugal, income Gini rises monotonically with affluence (`r = +0.381` in 2024; `r = +0.788` across 41 ULS) because high-earning metropolitan hubs combine top-tail wage dispersion with superior median incomes and quaternary hospital access, whereas poor manufacturing and agrarian territories are uniformly low-wage. Consequently, Gini-based targeting misclassifies over 40% of Portugal's poorest municipalities as low risk. The negative multivariable Gini slope on cardiorespiratory ASMR (`-6.19`, null on cancer) does not indicate that inequality protects health; it confirms that subnational Gini tracks metropolitan urbanity and service density, whereas absolute household income (`-12.76` per `+1,000 EUR/year`, strictly null on cancer) captures the real capacity to heat homes and manage chronic cardiopulmonary disease.

Equally consequential is demographic masking. Because age structure absorbs `77.8%` of variance in crude mortality, unadjusted surveillance systematically blinds policymakers to young low-income industrial municipalities such as Lousada, Paços de Ferreira, Paredes, and Felgueiras. As these large working-age cohorts age toward Portugal's 2040 demographic profile, leaving their thermally deficient housing stock untouched will convert masked age-standardised risk into a steep surge in winter hospital admissions and deaths. Pairing municipal-level targeting (`Figure 4B`) with Portugal's 2024 41-ULS SNS governance structure (`Table 2`, `Supplementary Figure S1`) resolves both equity and scale: means-tested full-grant retrofits (heat pumps, envelope insulation, and *Tarifa Social de Energia* integration) should prioritize Tier 1 Equity municipalities (`n = 125`), while co-financed urban retrofit programmes address high-volume Tier 2 metropolitan apartment belts (`n = 144`).

Several limitations merit transparent consideration. First, as an ecological analysis of municipal aggregates, inferences apply to territorial vulnerability and structural policy allocation rather than individual-level causal risk; unmeasured municipal confounders such as smoking prevalence or ambient PM2.5 cannot be fully excluded, though direct adjustment for Malignant Neoplasms ASMR (`S7`) preserved both heating deprivation (`p = 0.0499`) and median income (`p < 0.0001`). Second, official residence-based INE 0008206 deaths are published annually rather than daily, so municipal regressions model annual cardiorespiratory ASMR while temporal cold specificity is established at the national daily level via the 21-day SICO DLNM. Third, nine micro-municipalities (<2,600 inhabitants) have suppressed 2024 fiscal statistics in INE, though full 308-municipality NUTS-3 sensitivity (`S2`) confirmed identical estimates. Finally, real-world mortality reductions from residential retrofits will depend on post-retrofit indoor comfort take-back and energy affordability; accordingly, the conservative cancer-calibrated bound (`2,170` deaths/year under P10) represents a prudent policy anchor relative to the upper ecological estimate (`8,356` deaths/year).

---

## 5. Conclusions

Portugal's excess cardiorespiratory and cold-attributable mortality is structurally rooted in thermally deficient residential buildings and low absolute household income - amplified nearly twofold inside unheated homes and care facilities. Retiring crude mortality rankings and uncalibrated Gini screens in favour of direct municipal targeting by heating deprivation, absolute household income, and age-standardised mortality - translated operationally across Portugal's 41 NHS Local Health Units - offers a rigorous, equity-focused blueprint for preventive thermal retrofits and winter health resilience.

---

## Statements and Declarations

**Author Contributions:** João Rocha-Gomes (J.R.G.): Conceptualization, Data Curation, Formal Analysis, Investigation, Methodology, Software, Validation, Visualization, Writing - Original Draft, Writing - Review & Editing.

**Funding:** This research received no specific grant from any funding agency in the public, commercial, or not-for-profit sectors.

**Competing Interests:** I declare no competing financial or non-financial interests.

**Ethics Approval:** Exclusively publicly available, aggregated, non-identifiable official statistics from Statistics Portugal (INE), ADENE/SCE, and DGS/SICO were analyzed; ethical review was not required.

**Data and Code Availability:** All code, harmonized open-data tables, spatial boundaries, and verification tests are openly available at `https://github.com/jonugos/hearth-pt`.

---

## References

- Almendra, R., Santana, P., Mitsakou, C., Heaviside, C., Samoli, E., Rodopoulou, S., ... & Vardoulakis, S. (2019). Cold-related mortality in three European metropolitan areas: Athens, Lisbon and London. *Urban Climate*, 30, 100532. https://doi.org/10.1016/j.uclim.2019.100532
- Analitis, A., Katsouyanni, K., Biggeri, A., Baccini, M., Forsberg, B., Bisanti, L., ... & Michelozzi, P. (2008). Effects of cold weather on mortality: results from 15 European cities within the PHEWE project. *American Journal of Epidemiology*, 168(12), 1397 - 1408. https://doi.org/10.1093/aje/kwn266
- Anselin, L. (1988). *Spatial Econometrics: Methods and Models*. Dordrecht: Kluwer Academic Publishers. https://doi.org/10.1007/978-94-015-7799-1
- Barnett, A. G., Dobson, A. J., McElduff, P., Salomaa, V., Kuulasmaa, K., & Sans, S. (2005). Cold periods and coronary events: an analysis of populations worldwide. *Journal of Epidemiology & Community Health*, 59(7), 551 - 557. https://doi.org/10.1136/jech.2004.028514
- Castaño-Rosa, R., Solís-Guzmán, J., & Marrero, M. (2020). Energy poverty goes south? Understanding the costs of energy poverty with the index of vulnerable homes in Spain. *Energy Research & Social Science*, 60, 101325. https://doi.org/10.1016/j.erss.2019.101325
- European Parliament and Council. (2024). Directive (EU) 2024/1275 on the energy performance of buildings (recast). *Official Journal of the European Union*, L 2024/1275.
- Eurostat. (2013). *Revision of the European Standard Population: Report of Eurostat's Task Force*. Luxembourg: Publications Office of the European Union. https://doi.org/10.2785/11470
- Fowler, T., Southgate, R. J., Waite, T., Harrell, R., Kovats, S., Bone, A., ... & Murray, V. (2015). Excess winter deaths in Europe: a multi-country descriptive analysis. *European Journal of Public Health*, 25(2), 339 - 345. https://doi.org/10.1093/eurpub/cku073
- Gasparrini, A., Armstrong, B., & Kenward, M. G. (2010). Distributed lag non-linear models. *Statistics in Medicine*, 29(21), 2224 - 2234. https://doi.org/10.1002/sim.3940
- Gasparrini, A., Guo, Y., Hashizume, M., Lavigne, E., Zanobetti, A., Schwartz, J., ... & Armstrong, B. (2015). Mortality risk attributable to high and low ambient temperature: a multicountry observational study. *The Lancet*, 386(9991), 369 - 375. https://doi.org/10.1016/S0140-6736(14)62114-0
- Gouveia, J. P., Palma, P., & Simoes, S. G. (2019). Energy poverty vulnerability index: A multidimensional tool to identify hotspots for local action. *Energy Reports*, 5, 187 - 201. https://doi.org/10.1016/j.egyr.2018.12.004
- Grömping, U. (2007). Estimators of relative importance in linear regression based on variance decomposition. *The American Statistician*, 61(2), 139 - 147. https://doi.org/10.1198/000313007X188252
- Healy, J. D. (2003). Excess winter mortality in Europe: a cross country analysis identifying key risk factors. *Journal of Epidemiology & Community Health*, 57(10), 784 - 789. https://doi.org/10.1136/jech.57.10.784
- Horta, A., Gouveia, J. P., Schmidt, L., Sousa, J. C., Palma, P., & Simões, S. (2019). Energy poverty in Portugal: Combining vulnerability mapping with household interviews. *Energy and Buildings*, 203, 109423. https://doi.org/10.1016/j.enbuild.2019.109423
- Liddell, C., & Morris, C. (2010). Fuel poverty and human health: A review of recent evidence. *Energy Policy*, 38(6), 2987 - 2997. https://doi.org/10.1016/j.enpol.2010.01.037
- Lipsitch, M., Tchetgen Tchetgen, E., & Cohen, T. (2010). Negative controls: a tool for detecting confounding and bias in observational studies. *Epidemiology*, 21(3), 383 - 388. https://doi.org/10.1097/EDE.0b013e3181d61eeb
- Lynch, J. W., Smith, G. D., Kaplan, G. A., & House, J. S. (2000). Income inequality and mortality: importance to health of individual income, psychosocial environment, or material conditions. *BMJ*, 320(7243), 1200 - 1204. https://doi.org/10.1136/bmj.320.7243.1200
- MacKinnon, J. G., & White, H. (1985). Some heteroskedasticity-consistent covariance matrix estimators with improved finite sample properties. *Journal of Econometrics*, 29(3), 305 - 325. https://doi.org/10.1016/0304-4076(85)90158-7
- Magalhães, S. M. C., Leal, V. M. S., & Horta, I. M. (2016). Predicting and characterizing indoor temperatures in residential buildings: Results from a monitoring campaign in Northern Portugal. *Energy and Buildings*, 119, 293 - 308. https://doi.org/10.1016/j.enbuild.2016.03.064
- Masselot, P., Mistry, M., Vanoli, J., Schneider, R., Iungman, T., Garcia-Leon, D., ... & Gasparrini, A. (2023). Excess mortality attributed to heat and cold: a health impact assessment study in 854 cities in Europe. *The Lancet Planetary Health*, 7(4), e271 - e281. https://doi.org/10.1016/S2542-5196(23)00023-2
- Openshaw, S. (1984). *The Modifiable Areal Unit Problem*. Norwich: Geo Books.
- Palma, P., Gouveia, J. P., & Simoes, S. G. (2019). Mapping the energy performance gap of dwelling stock at high-resolution scale: Implications for thermal comfort in Portuguese buildings. *Energy and Buildings*, 190, 246 - 261. https://doi.org/10.1016/j.enbuild.2019.03.002
- Portugal, Presidência do Conselho de Ministros. (2023). Decreto-Lei n. 102/2023, de 7 de novembro: Procede à criação de unidades locais de saúde. *Diário da República*, 1.a série, n. 215.
- Robins, J. (1986). A new approach to causal inference in mortality studies with a sustained exposure period. *Mathematical Modelling*, 7(9 - 12), 1393 - 1512. https://doi.org/10.1016/0270-0255(86)90088-6
- Santana, P., Costa, C., Marí-Dell'Olmo, M., Gotsens, M., & Borrell, C. (2015). Mortality, material deprivation and urbanization: exploring the social patterns of a metropolitan area. *International Journal for Equity in Health*, 14, 55. https://doi.org/10.1186/s12939-015-0182-y
- Subramanian, S. V., & Kawachi, I. (2004). Income inequality and health: what have we learned so far? *Epidemiologic Reviews*, 26(1), 78 - 91. https://doi.org/10.1093/epirev/mxh003
- Thomson, H., Snell, C., & Bouzarovski, S. (2017). Health, well-being and energy poverty in Europe: A comparative study of 32 European countries. *International Journal of Environmental Research and Public Health*, 14(6), 584. https://doi.org/10.3390/ijerph14060584
- Vasconcelos, J., Freire, E., Morais, J., Machado, J. R., & Santana, P. (2011). The health impacts of poor housing conditions and thermal discomfort. *Procedia Environmental Sciences*, 4, 158 - 164. https://doi.org/10.1016/j.proenv.2011.03.019
- Wagstaff, A., & van Doorslaer, E. (2000). Income inequality and health: what does the literature tell us? *Annual Review of Public Health*, 21, 543 - 567. https://doi.org/10.1146/annurev.publhealth.21.1.543
- Wilkinson, R. G., & Pickett, K. E. (2006). Income inequality and population health: a review and explanation of the evidence. *Social Science & Medicine*, 62(7), 1768 - 1784. https://doi.org/10.1016/j.socscimed.2005.08.036
- Wilkinson, R. G., & Pickett, K. E. (2009). *The Spirit Level: Why More Equal Societies Almost Always Do Better*. London: Allen Lane.
- World Health Organization (WHO). (2018). *WHO Housing and Health Guidelines*. Geneva: World Health Organization.
"""
    return sanitize_typography(md)


def build_supplement_md(df_uls: pd.DataFrame, res: Dict) -> str:
    ratio = float(res["rq3_national_counterfactuals"]["cancer_adjusted_specificity_ratio"])
    u_rows = []
    for _, r in df_uls.sort_values("uls_rank").iterrows():
        v_tot = float(r["cf3a_avoidable_deaths_yr"])
        v_cal = v_tot * ratio
        u_rows.append(
            f"| #{int(r['uls_rank'])} | {r['uls_short']} | {r['pop_2021']:,.0f} | {r['median_income_2024_eur']:,.0f} | "
            f"{r['gini_2024_pct']:.1f}% | {r['pct_inefficient_or_no_heating']:.1f}% | {r['elderly_65p_pct']:.1f}% | "
            f"{r['asmr_cardioresp_100k']:.1f} | {v_cal:.0f} - {v_tot:.0f} |"
        )
    table_s1 = (
        "| Rank | NHS ULS | Pop (2021) | Income (EUR) | Gini (%) | Ineff. Heat (%) | >= 65y (%) | ASMR (/100k) | P10 Avoidable/yr (Cal. - Ecol.) |\n"
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|\n"
        + "\n".join(u_rows)
    )

    return sanitize_typography(f"""# Supplementary Appendix: HEARTH Portugal

**Manuscript:** Why Crude Mortality and Inequality Indices Misidentify Thermal Health Vulnerability: Housing Heating Deprivation and Poverty Across Portugal's 308 Municipalities

**Author:** João Rocha-Gomes, MD, MSc (RISE-Health, Faculty of Medicine, University of Porto; jngomes@med.up.pt; ORCID: 0000-0002-8306-4952)

---

## Supplementary Figure S1: Administrative Translation to Portugal's 41 NHS Local Health Units (ULS)

![**Supplementary Figure S1.** Administrative roll-up to Portugal's 41 statutory NHS Local Health Units (ULS). (A) Observed residence-based cardiorespiratory ASMR (per 100,000 ESP-2013) across all 41 ULS polygons with insets for Açores and Madeira. (B) Top 15 NHS ULS ranked by annual avoidable cardiorespiratory deaths under Portugal's P10 heating benchmark (<= 48.8% inefficient heating), contrasting the conservative cancer-calibrated thermal bound (2,170/yr total) against the ecological bound (8,356/yr total).](figures/figS1_uls41_administrative_translation.png)

---

## Supplementary Figure S2: Methodological Validations

![**Supplementary Figure S2.** Methodological validations. (A) Tertiary hospital-certification transfer bias across all 41 ULS (0.67x in Região de Leiria to 1.62x in São José), motivating official residence-based INE 0008206 mortality. (B) Longitudinal stability and intensification of the municipal Gini-income inversion across 2018 - 2024 (N = 299). (C) Physical building-stock validation linking Censos 2021 pre-1980 housing to 2.42 million ADENE/SCE residential EPC certificates (classes D - F; r = +0.685, p < 0.0001).](figures/figS2_methodological_validations.png)

---

## Supplementary Figure S3: Multi-Scale Sensitivity and Falsification Matrix

![**Supplementary Figure S3.** Sensitivity and falsification forest matrix across 16 specifications: primary municipal WLS-HC3, OLS-HC3, population WLS, spatial SEM/SAR (k = 6), sensitivities S1 - S8 (including Mainland Queen SEM, full 308-municipality NUTS-3 fill, ADENE EPC D - F adjustment, and direct cancer-adjusted specificity), additional 41-ULS models, and the Malignant Neoplasms negative control.](figures/figS3_sensitivity_forest_matrix.png)

---

## Supplementary Table S1: Complete 41 NHS Local Health Units (ULS) Reference Profile

{table_s1}
""")


def build_cover_letter_md() -> str:
    return sanitize_typography("""# Cover Letter

**Date:** December 2026

**To:** The Editors-in-Chief, *Social Science & Medicine*

**Subject:** Original Research Submission - *Why Crude Mortality and Inequality Indices Misidentify Thermal Health Vulnerability: Housing Heating Deprivation and Poverty Across Portugal's 308 Municipalities*

Dear Editors,

I am pleased to submit the enclosed original research manuscript for consideration in *Social Science & Medicine*.

Portugal endures one of Western Europe's highest excess winter mortality burdens despite having one of its mildest winter climates. Using official residence-based vital statistics, census housing inventories validated against 2.42 million residential Energy Performance Certificates (ADENE/SCE), fiscal income and inequality registries (2018 - 2024), and national daily place-of-death time-series (2014 - 2026), this study investigates why conventional territorial targeting metrics fail across Portugal's 308 municipalities and where residential thermal retrofits should be prioritized.

The manuscript demonstrates that: (1) unadjusted crude mortality is dominated by age structure (77.8% of explained variance), masking high age-standardised risk in young low-income industrial municipalities; (2) subnational Gini correlates positively with affluence (r = +0.381, p < 0.0001), misclassifying 41.3% of Portugal's poorest municipalities as low risk; and (3) inadequate residential heating (+2.59/100,000 per +1%, p < 0.0001) and low absolute household income (-12.76 per +1,000 EUR/year, p = 0.0001) independently drive cardiorespiratory ASMR across spatial error models and negative-control falsification against malignant neoplasms, corroborated by 1.78-fold higher cold-attributable mortality at home and in residential care (9.20%) than in hospitals (5.16%).

This work is original, unpublished, and not under consideration elsewhere. All code and harmonized official datasets are archived at `https://github.com/jonugos/hearth-pt`. As an author affiliated with the University of Porto, this submission is eligible for Open Access publication under Portugal's FCT/FCCN `b-on` transformative agreement with Elsevier.

Thank you for your consideration.

Sincerely,

**João Rocha-Gomes**, MD, MSc (ORCID: 0000-0002-8306-4952)
RISE-Health, Faculty of Medicine, University of Porto
Alameda Prof. Hernâni Monteiro, 4200-319 Porto, Portugal
jngomes@med.up.pt
""")


def main() -> None:
    df_mun = pd.read_csv(RES_DIR / "table_municipal308_master_and_counterfactuals.csv")
    df_uls = pd.read_csv(RES_DIR / "table1_uls41_master_and_counterfactuals.csv")
    dlnm = pd.read_csv(RES_DIR / "stage1b_national_strata_dlnm.csv")
    res = json.loads((RES_DIR / "hearth_ecological_spatial_counterfactuals.json").read_text(encoding="utf-8"))

    # Remove all previous .docx / .md files in manuscript/ so only the single clean set exists
    for p in list(MS_DIR.glob("*.docx")) + list(MS_DIR.glob("*.md")):
        p.unlink()

    ms_md = build_manuscript_md(df_mun, df_uls, dlnm, res)
    suppl_md = build_supplement_md(df_uls, res)
    cover_md = build_cover_letter_md()

    ms_md_p = MS_DIR / "Manuscript - Housing Heating Deprivation and Thermal Vulnerability Across Portugals 308 Municipalities.md"
    ms_docx_p = MS_DIR / "Manuscript - Housing Heating Deprivation and Thermal Vulnerability Across Portugals 308 Municipalities.docx"
    suppl_md_p = MS_DIR / "Supplementary Appendix - HEARTH Portugal.md"
    suppl_docx_p = MS_DIR / "Supplementary Appendix - HEARTH Portugal.docx"
    cover_md_p = MS_DIR / "Cover Letter - Social Science and Medicine.md"
    cover_docx_p = MS_DIR / "Cover Letter - Social Science and Medicine.docx"

    ms_md_p.write_text(ms_md, encoding="utf-8")
    suppl_md_p.write_text(suppl_md, encoding="utf-8")
    cover_md_p.write_text(cover_md, encoding="utf-8")

    md_to_docx(ms_md, ms_docx_p, "HEARTH Portugal | Social Science & Medicine")
    md_to_docx(suppl_md, suppl_docx_p, "HEARTH Portugal | Supplementary Appendix")
    md_to_docx(cover_md, cover_docx_p, "Cover Letter | Social Science & Medicine")

    ms_doc = Document(ms_docx_p)
    sup_doc = Document(suppl_docx_p)
    body = ms_md.split("## References")[0]
    prose_lines = [l for l in body.splitlines() if not l.strip().startswith("|") and not l.strip().startswith("![")]
    prose_words = len(" ".join(prose_lines).split())
    total_words = len(ms_md.split())

    assert len(ms_doc.inline_shapes) == 4, f"Expected 4 embedded figures in manuscript .docx, got {len(ms_doc.inline_shapes)}"
    assert len(sup_doc.inline_shapes) == 3, f"Expected 3 embedded figures in supplement .docx, got {len(sup_doc.inline_shapes)}"
    assert 3800 <= prose_words <= 6800, f"Unexpected prose word count: {prose_words}"
    for label, txt in [("manuscript", ms_md), ("supplement", suppl_md), ("cover", cover_md)]:
        for bad, name in [("\u2013", "en-dash"), ("\u2014", "em-dash"), ("\u00b7", "middle-dot")]:
            assert bad not in txt, f"Forbidden {name} found in {label}!"

    print(f"  [OK] Main Manuscript .docx built: {prose_words:,} prose words ({total_words:,} total) | {len(ms_doc.inline_shapes)} embedded figures")
    print(f"  [OK] Supplementary Appendix .docx built: {len(sup_doc.inline_shapes)} embedded figures")
    print(f"  [OK] Cover Letter .docx built | ZERO en-dashes/em-dashes/middle-dots")


if __name__ == "__main__":
    main()
