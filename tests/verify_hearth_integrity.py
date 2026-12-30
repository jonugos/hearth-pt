"""End-to-End Integrity & Publication-Readiness Verification Suite for HEARTH."""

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
    print("Running HEARTH Integrity Verification...")

    m_df = pd.read_csv(PROC / "municipality_308_complete_panel.csv")
    u_df = pd.read_csv(PROC / "uls_41_complete_panel.csv")
    m_geo = gpd.read_file(PROC / "municipalities_308_boundaries.geojson")
    u_geo = gpd.read_file(PROC / "uls_41_boundaries.geojson")

    assert len(m_df) == 308 and len(m_geo) == 308
    assert len(u_df) == 41 and len(u_geo) == 41
    assert int(m_df["median_income_2024_eur"].notna().sum()) == 299
    assert int(m_df["asmr_cardioresp_100k"].isna().sum()) == 0
    assert int(u_df["asmr_cardioresp_100k"].isna().sum()) == 0
    print("  [PASS] 308 municipalities (299 native IRS) & 41 ULS panels + polygons verified.")

    res = json.loads((RES / "hearth_ecological_spatial_counterfactuals.json").read_text(encoding="utf-8"))
    wls_heat = res["primary_municipal_299"]["WLS_sqrt_asmr"]["coefs"]["pct_inefficient_or_no_heating"]
    sem_heat = res["primary_municipal_299"]["spatial"]["SEM_299_knn6"]["coefs"]["pct_inefficient_or_no_heating"]
    assert wls_heat["beta"] > 0 and wls_heat["p"] < 0.001
    assert sem_heat["beta"] > 0 and sem_heat["p"] < 0.05
    print(f"  [PASS] Primary municipal heating effect verified (WLS={wls_heat['beta']:+.2f}, SEM={sem_heat['beta']:+.2f}).")

    expected_figs = [
        "fig1_targeting_blindspots_age_and_gini",
        "fig2_municipal_geography_heating_and_asmr",
        "fig3_spatial_identification_and_dominance",
        "fig4_indoor_pathway_and_targeting_matrix",
        "figS1_uls41_administrative_translation",
        "figS2_methodological_validations",
        "figS3_sensitivity_forest_matrix",
    ]
    for stem in expected_figs:
        assert (FIGS / f"{stem}.png").exists(), f"Missing PNG: {stem}"
        assert (FIGS / f"{stem}.pdf").exists(), f"Missing PDF: {stem}"
    assert len(list(FIGS.glob("*.png"))) == 7, "Unexpected extra PNG files in figures/"
    print("  [PASS] Exactly 7 uniform publication figures verified (PNG + vector PDF).")

    ms_docx = MS / "Manuscript - Housing Heating Deprivation and Thermal Vulnerability Across Portugals 308 Municipalities.docx"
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
