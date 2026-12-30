# HEARTH: Housing Energy, Affluence, Inequality, and Regional Thermal Health in Portugal (41 NHS ULS)

Reproducible open-science repository for the independent ecological and counterfactual public-health study:

> **Socioeconomic Deprivation, Housing Energy Poverty, the Gini Paradox, and Demographic Masking in Cold-Sensitive Cardiorespiratory Mortality Across Portugal's 41 NHS Local Health Units (HEARTH)**  
> Author: João Rocha-Gomes, MD, MSc (`RISE-Health, Faculty of Medicine, University of Porto`; ORCID `0000-0002-8306-4952`)

## Overview & Key Empirical Findings

1. **Exact 3,092-Parish Statutory Geography:** Harmonizes all 3,092 official CAOP/LAU parishes (10,562,178 residents across 308 municipalities) into 41 non-overlapping Portuguese NHS Local Health Units (`39` Mainland ULS under Decreto-Lei n.o 102/2023 + `SRS Acores` + `SESARAM Madeira`), assigning a unified `1 - 41` income-rank scheme anchored on Rank `#1 = ULS Tamega e Sousa` (`10,755 EUR/yr`) through Rank `#41 = ULS Lisboa Ocidental` (`16,769 EUR/yr`).
2. **The Portuguese Gini Paradox:** Within-territory income inequality (INE `0012753`) correlates strongly and positively with median household income (INE `0012749`) across all 41 ULS (`r = +0.788`, `p < 0.0001`) and across all 308 municipalities (`r = +0.381`, `p < 0.0001`, strengthening monotonically from `2018` [`+0.15`] to `2024` [`+0.38`]). Naive Gini screens misclassify 8 of the 10 poorest ULS - led by `#1 ULS Tamega e Sousa` (`35.9%` Gini, 11th lowest) - as low-risk.
3. **Housing Energy Poverty Drives Residence-Based Cardiorespiratory Mortality:** Using official residence-based vital statistics (INE `0008206`, 6 non-COVID years `2015 - 2019 & 2022`), `% Inefficient or No Heating` (INE Censos 2021 `0012533`, 3,084/3,092 parishes) is the #1 predictor of Direct `ESP-2013` Age-Standardised Cardiorespiratory Mortality (`32.6%` of explained R2; OLS-HC3 `beta = +2.61` deaths/100k per `+1%`, `p = 0.0052`; Spatial Error Model `beta = +2.87`, `p = 0.0001`; Mainland-only Queen SEM `n = 39`: `beta = +2.39`, `p = 0.0005`), more than 2.4x stronger than the malignant-neoplasm negative-control gradient (`+1.07`, `p = 0.0124`).
4. **Residential Cold-Mortality Pathway (Stage-1B National Stratified 21-Day DLNM, 2014 - 2026):** Cold temperatures account for `6.21%` of national mortality (`7,233` deaths/yr; `MMT = 21.4 C`), nearly doubling inside homes and residential care facilities (`ERPI`: `9.20%`, `95% eCI 6.67 - 11.66%`) compared with climate-controlled hospitals (`5.16%`), while negative-control external causes are null (`95% eCI -18.33% to +30.22%`).
5. **Demographic Masking & Policy Counterfactuals:** On crude mortality (`R2 = 81.7%`), elderly share absorbs `73.0%` of variance, masking `#1 ULS Tamega e Sousa`'s underlying thermal vulnerability until demographic standardisation (`+135/100k` at national mean age; `+292/100k` under INE 2040 aging). Upgrading inefficient heating to Portugal's best-performing national decile (`P10 <= 51.0%`) is associated with `7,633` avoidable cardiorespiratory deaths/year (`95% CI 2,573 - 12,613`; negative-control-calibrated thermal bound `~4,490/yr`).
6. **Methodological Bias Audit:** Documents and quantifies both Stage-1 Empirical Bayes BLUP meta-prior circularity (`99.2%` shrinkage -> `R2 = 83.5%` prior self-recovery) and hospital-certification referral bias in institutional daily SICO feeds (`0.67x` to `1.62x` certification-to-residence ratio).

## Repository Structure

```text
hearth_energy_poverty_pt/
  src/
    01_fetch_and_harmonize_data.py          # 3,092-parish -> 41-ULS boundaries + live INE & ADENE/SCE ingestion
    02_mortality_dlnm_and_residence_panel.py # INE 0008206 residence ASMR + Stage-1B stratified DLNM + bias audit
    03_ecological_spatial_counterfactuals.py # Gini Paradox, OLS-HC3, WLS, SEM/SAR, Shapley dominance & G-computation
    04_generate_publication_figures.py       # All 4 main + 3 supplementary figures (350 DPI PNG + vector PDF)
    05_build_manuscript_and_docx.py          # Reproducible manuscript/table export builder (manuscript/ gitignored)
  data/processed/                            # Derived 41-ULS GeoJSON, 41-ULS & 308-municipality open-data tables
  results/                                   # Master 41-ULS counterfactual CSV, spatial/regression JSON & DLNM strata
  figures/                                   # Publication figures (PNG + PDF)
  tests/
    verify_hearth_integrity.py               # Automated conservation, typography, and isolation verification suite
  requirements.txt
  LICENSE
```

## Reproduction

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe src\01_fetch_and_harmonize_data.py
.\.venv\Scripts\python.exe src\02_mortality_dlnm_and_residence_panel.py
.\.venv\Scripts\python.exe src\03_ecological_spatial_counterfactuals.py
.\.venv\Scripts\python.exe src\04_generate_publication_figures.py
.\.venv\Scripts\python.exe tests\verify_hearth_integrity.py
```

## Official Open Data Sources

- **INE Portugal (`www.ine.pt`):** `0012753` (Gini 2018 - 2024), `0012749` (Median Income 2018 - 2024), `0012533` (Censos 2021 Heating Systems), `0012578` (Censos 2021 Building Epoch & Repair Needs), `0008273` (Resident Population by Age), `0008206` (Residence-Based Deaths by Age & Cause 2015 - 2022), `0010036` (2040 Aging Projections).
- **ADENE / SCE (`www.sce.pt`):** Residential Energy Performance Certificates (`2020 - 2026Q3`; 2,422,601 certificates).
- **DGT / GISCO CAOP:** 3,092 Portuguese LAU parish boundaries.
- **DGS / SICO (`evm.min-saude.pt`) & Copernicus/ECMWF ERA5:** Daily mortality strata and population-weighted ULS temperatures (`2014 - 2026`).

## License

MIT License. See [LICENSE](LICENSE).
