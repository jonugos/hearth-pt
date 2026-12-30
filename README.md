# HEARTH: Housing Energy, Affluence, Inequality, and Regional Thermal Health in Portugal

**Official Reproducible Code and Harmonized Open-Data Repository**

**Author:** João Rocha-Gomes, MD, MSc (ORCID: [0000-0002-8306-4952](https://orcid.org/0000-0002-8306-4952))
**Affiliation:** RISE-Health, Faculty of Medicine, University of Porto, Porto, Portugal
**Contact:** jngomes@med.up.pt

---

## Study Overview

HEARTH is an independent, nationwide, multi-scale spatial-epidemiological and counterfactual study investigating how **absolute household income deprivation**, **residential heating inefficiency**, the **Portuguese Gini Paradox**, and **demographic masking** drive cardiorespiratory and cold-attributable mortality across Portugal.

To address the Modifiable Areal Unit Problem (MAUP) while aligning directly with Portugal's 2024 National Health Service (*Serviço Nacional de Saúde*, SNS) reform (Decreto-Lei n. 102/2023), HEARTH nests two official administrative scales:

1. **Primary Analytical Scale (308 Municipalities / *Concelhos*):** `N = 299` municipalities with complete official 2024 INE fiscal income and Gini statistics (covering `99.83%` of Portugal's population), plus a full `N = 308` sensitivity using NUTS-3 fiscal fill.
2. **Additional Health-System Governance & Policy Scale (41 Statutory NHS ULS):** All 39 Mainland *Unidades Locais de Saúde* plus *Região Autónoma dos Açores* and *Região Autónoma da Madeira*, dissolved cleanly from all 3,092 official parishes (CAOP/LAU 2021).

---

## Key Empirical Findings

- **The Portuguese Gini Paradox:** Within-territory income inequality correlates *positively* with median household income at both the municipal scale (`N = 299`: `r = +0.381`, `p < 0.0001`; rising monotonically from `2018` to `2024`) and the 41-ULS scale (`r = +0.788`, `p < 0.0001`). Using Gini alone misclassifies **41.3%** (`31/75`) of Portugal's poorest quartile of municipalities as low risk.
- **Housing Energy Poverty Drives Cardiorespiratory ASMR:** In primary `Sqrt-Pop WLS-HC3` models (`N = 299`, `R2 = 0.348`), `% Inefficient/No Heating` independently predicts higher residence-based cardiorespiratory ASMR (`+2.59` per `+1%`, `p < 0.0001`), surviving `k = 6` Spatial Error Models (`SEM: +2.07`, `p = 0.0090`), Mainland Queen-contiguity `SEM` (`n = 273: +1.67`, `p = 0.0307`), and direct adjustment for Malignant Neoplasms ASMR (`+0.67`, `p = 0.0499`).
- **Negative-Control Specificity:** Median household income (`-12.76` per `+1,000 EUR/yr`, `p = 0.0001`), Gini (`-6.19`, `p = 0.0007`), and mild winter temperature (`+6.73`, `p = 0.0087`) are all strictly **null** on the prespecified Malignant Neoplasms negative control (`p = 0.854`, `0.264`, and `0.364`).
- **Indoor Residential Pathway Validation (Stage-1B National SICO DLNM, 2014 - 2026):** Cold-attributable mortality is **1.78-fold higher** in Home and Residential Care (ERPI) settings (`9.20%`, 95% eCI `6.67 - 11.66%`; `MMT = 21.6 C`) than inside Hospitals (`5.16%`; `MMT = 15.1 C`), with External Causes null.
- **Demographic Masking:** Population aged `>= 65y` dominates `77.8%` of explained variance in crude mortality (`R2 = 0.784`), masking severe housing vulnerability in young low-income industrial municipalities (such as Lousada, Paços de Ferreira, Paredes, Felgueiras, and Penafiel in `#1 ULS Tâmega e Sousa`).

---

## Repository Structure

```text
src/
  01_fetch_and_harmonize_data.py          # Official INE, ADENE/SCE (2.42M EPCs), ERA5 & 3,092-parish -> 308-Concelho / 41-ULS dissolution
  02_mortality_dlnm_and_residence_panel.py # Residence-based INE 0008206 ESP-2013 ASMR, Stage-1B National SICO DLNM & bias audit
  03_ecological_spatial_counterfactuals.py # Primary N=299 WLS/OLS/SEM/SAR, Shapley dominance, S1-S8 sensitivities & G-computation
  04_generate_publication_figures.py       # 4 Main + 3 Supplementary publication figures (350 DPI PNG + vector PDF)
  05_build_manuscript_and_docx.py          # Manuscript, Supplementary Appendix & Cover Letter builder (local-only .docx)
data/processed/                            # Harmonized 308-municipality & 41-ULS open-data CSVs and GeoJSON boundaries
results/                                   # Complete statistical summaries, DLNM tables, and multi-scale counterfactuals
figures/                                   # Publication-ready 350 DPI PNG and vector PDF figures
tests/verify_hearth_integrity.py           # Automated end-to-end verification suite
```

---

## Reproducibility

```bash
python -m venv .venv
.venv/Scripts/activate   # or source .venv/bin/activate
pip install -r requirements.txt

python src/01_fetch_and_harmonize_data.py
python src/02_mortality_dlnm_and_residence_panel.py
python src/03_ecological_spatial_counterfactuals.py
python src/04_generate_publication_figures.py
python tests/verify_hearth_integrity.py
```

## License

Code is released under the MIT License (`LICENSE`). Underlying official public datasets remain subject to Statistics Portugal (INE), ADENE/SCE, and DGS/SICO open-data terms.
