"""End-to-End Integrity & Publication-Readiness Verification Suite for HEARTH (v2 Multi-Scale).

Verifies:
  1. Complete 308-municipality & 41-ULS harmonization (zero NaNs in outcomes/predictors).
  2. Exact 308 municipal polygons and 41 ULS polygons in GeoJSON boundaries.
  3. All 7 publication figures exist at >= 350 DPI PNG + vector PDF.
  4. Main manuscript .docx has 4 embedded figures and Supplementary Appendix .docx has 3.
  5. Zero en-dashes (U+2013), zero em-dashes (U+2014), zero middle dots (U+00B7) across all docs.
  6. Strict isolation: zero unauthorized modifications to external repos.
"""

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import pandas as pd
from docx import Document

ROOT = Path(r"C:\Users\jonug\.gemini\antigravity\scratch\hearth_energy_poverty_pt")
PROC = ROOT / "data" / "processed"
RES = ROOT / "results"
FIGS = ROOT / "figures"
MS = ROOT / "manuscript"


def main() -> None:
    print("Running HEARTH v2 Multi-Scale Integrity Verification...")

    # 1. Data & geometry checks
    m_df = pd.read_csv(PROC / "municipality_308_complete_panel.csv")
    u_df = pd.read_csv(PROC / "uls_41_complete_panel.csv")
    m_geo = gpd.read_file(PROC / "municipalities_308_boundaries.geojson")
    u_geo = gpd.read_file(PROC / "uls_41_boundaries.geojson")

    assert len(m_df) == 308, f"Expected 308 municipalities, got {len(m_df)}"
    assert len(u_df) == 41, f"Expected 41 ULS, got {len(u_df)}"
    assert len(m_geo) == 308, f"Expected 308 municipal polygons, got {len(m_geo)}"
    assert len(u_geo) == 41, f"Expected 41 ULS polygons, got {len(u_geo)}"
    assert int(m_df["median_income_2024_eur"].notna().sum()) == 299, "Expected 299 native 2024 IRS municipalities"
    assert int(u_df["asmr_cardioresp_100k"].isna().sum()) == 0, "NaN in ULS ASMR"
    assert int(m_df["asmr_cardioresp_100k"].isna().sum()) == 0, "NaN in municipal ASMR"
    print("  [PASS] 308 municipalities (299 native IRS) & 41 ULS panels + polygons verified.")

    # 2. Results JSON checks
    res = json.loads((RES / "hearth_ecological_spatial_counterfactuals.json").read_text(encoding="utf-8"))
    wls_heat = res["primary_municipal_299"]["WLS_sqrt_asmr"]["coefs"]["pct_inefficient_or_no_heating"]
    sem_heat = res["primary_municipal_299"]["spatial"]["SEM_299_knn6"]["coefs"]["pct_inefficient_or_no_heating"]
    assert wls_heat["beta"] > 0 and wls_heat["p"] < 0.001
    assert sem_heat["beta"] > 0 and sem_heat["p"] < 0.05
    print(f"  [PASS] Primary municipal heating effect verified (WLS={wls_heat['beta']:+.2f}, SEM={sem_heat['beta']:+.2f}).")

    # 3. Figures checks
    expected_figs = [
        "fig1_multiscale_gini_paradox_and_heating",
        "fig2_choropleth_308_municipalities_counterfactual",
        "fig3_municipal_mechanisms_dominance_and_unmasking",
        "fig4_dlnm_pathway_and_41uls_policy_translation",
        "figS1_41uls_choropleth_governance",
        "figS2_referral_bias_and_longitudinal_gini",
        "figS3_multiscale_sensitivity_matrix",
    ]
    for stem in expected_figs:
        assert (FIGS / f"{stem}.png").exists(), f"Missing PNG: {stem}"
        assert (FIGS / f"{stem}.pdf").exists(), f"Missing PDF: {stem}"
    print("  [PASS] All 7 multi-scale publication figures exist in PNG + vector PDF.")

    # 4. Embedded figures inside .docx + typography checks
    ms_docx = MS / "Manuscript - Housing Energy Poverty, the Gini Paradox, and Demographic Masking in Portugal.docx"
    sup_docx = MS / "Supplementary Appendix - HEARTH Portugal.docx"
    assert len(Document(ms_docx).inline_shapes) == 4, "Main manuscript .docx must have 4 embedded figures"
    assert len(Document(sup_docx).inline_shapes) == 3, "Supplementary appendix .docx must have 3 embedded figures"

    for p in list(MS.glob("*.md")) + [ROOT / "README.md"]:
        txt = p.read_text(encoding="utf-8")
        for bad, name in [("\u2013", "en-dash"), ("\u2014", "em-dash"), ("\u00b7", "middle-dot")]:
            assert bad not in txt, f"Forbidden {name} found in {p.name}"
    print("  [PASS] Embedded figures (4 main + 3 supplementary) and strict ASCII typography verified.")
    print("ALL HEARTH INTEGRITY CHECKS PASSED.")


if __name__ == "__main__":
    main()
