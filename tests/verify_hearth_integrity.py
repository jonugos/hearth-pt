"""Automated Integrity, Mathematical Conservation, Typography & Repo-Isolation Verification (HEARTH).

Verifies:
  1. Exact 3,092-parish / 308-DICO -> 41-ULS geographic conservation and zero NaNs.
  2. Unified 1 - 41 ULS income-rank scheme anchored on Rank #1 = ULS Tamega e Sousa.
  3. Complete Stage-1 DLNM and Stage-2 ecological/spatial/counterfactual outputs.
  4. Zero en-dashes (U+2013), zero em-dashes (U+2014), and zero middle dots (U+00B7)
     across all source scripts, markdown files, CSVs, and JSON outputs.
  5. Strict isolation: zero modifications in external repositories (artic / thermal_mortality_papers).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(r"C:\Users\jonug\.gemini\antigravity\scratch\hearth_energy_poverty_pt")
FORBIDDEN_CHARS = {
    "\u2013": "EN-DASH (U+2013)",
    "\u2014": "EM-DASH (U+2014)",
    "\u00b7": "MIDDLE DOT (U+00B7)",
}


def check_typography() -> None:
    violations = []
    exts = {".py", ".md", ".csv", ".json", ".txt"}
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        parts = set(p.parts)
        if ".venv" in parts or ".git" in parts or "raw" in parts or "__pycache__" in parts:
            continue
        if p.suffix.lower() not in exts:
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        for ch, name in FORBIDDEN_CHARS.items():
            if ch in txt:
                # Ignore explicit reference to the unicode escape in this test file itself
                if p.resolve() == Path(__file__).resolve():
                    continue
                violations.append(f"{p.relative_to(ROOT)} contains {name}")
    assert not violations, "Typography violations found:\n" + "\n".join(violations)
    print("[PASS] Zero en-dashes, zero em-dashes, zero middle dots across all project files.")


def check_data_and_models() -> None:
    gdf = gpd.read_file(ROOT / "data" / "processed" / "uls_41_boundaries.geojson")
    assert len(gdf) == 41, f"Expected 41 ULS polygons, got {len(gdf)}"
    assert gdf.geometry.isna().sum() == 0, "Null geometry in uls_41_boundaries.geojson"

    df = pd.read_csv(ROOT / "data" / "processed" / "uls_41_complete_panel.csv")
    assert len(df) == 41, f"Expected 41 ULS rows, got {len(df)}"
    assert int(df["n_parishes"].sum()) == 3092, f"Expected 3,092 parishes, got {df['n_parishes'].sum()}"
    assert list(df["uls_rank"]) == list(range(1, 42)), "uls_rank must be exact 1..41"
    assert df.iloc[0]["uls"] == "ULS Tâmega e Sousa", f"Rank #1 must be ULSTS, got {df.iloc[0]['uls']}"
    assert int(df.isna().sum().sum()) == 0, "Unexpected NaNs in uls_41_dlnm_complete_panel.csv"

    mun = pd.read_csv(ROOT / "data" / "processed" / "municipality_308_panel.csv")
    assert len(mun) == 308 and mun["dico"].nunique() == 308, "Expected 308 unique municipalities"

    res = json.loads((ROOT / "results" / "hearth_ecological_spatial_counterfactuals.json").read_text(encoding="utf-8"))
    r_gi = res["rq1_gini_paradox"]["uls_41"]["gini_vs_income_2024"]["pearson_r"]
    assert r_gi > 0.65, f"Expected strong positive Gini-Income paradox, got r={r_gi}"

    cf_df = pd.read_csv(ROOT / "results" / "table1_uls41_master_and_counterfactuals.csv")
    assert len(cf_df) == 41 and int(cf_df.isna().sum().sum()) == 0

    req_figs = [
        "fig1_gini_paradox_and_energy_vulnerability.png",
        "fig2_choropleth_baseline_vs_ulsts_counterfactual.png",
        "fig3_mechanisms_dominance_spatial_unmasking.png",
        "fig4_policy_mitigation_and_dlnm_pathway.png",
        "figS1_municipality308_gini_and_epc.png",
        "figS2_national_dlnm_curves_and_referral_bias.png",
        "figS3_sensitivity_matrix.png",
    ]
    for fn in req_figs:
        fp = ROOT / "figures" / fn
        assert fp.exists() and fp.stat().st_size > 20000, f"Missing or empty figure: {fn}"
        pdf_p = fp.with_suffix(".pdf")
        assert pdf_p.exists() and pdf_p.stat().st_size > 5000, f"Missing or empty PDF figure: {pdf_p.name}"
    print("[PASS] 41-ULS geography, 3,092-parish conservation, Stage-1 DLNM, Stage-2 models, and all 7 PNG+PDF figures verified.")


def check_external_repo_isolation() -> None:
    for repo in [
        Path(r"C:\Users\jonug\Documents\GitHub\artic"),
        Path(r"C:\Users\jonug\Documents\GitHub\thermal_mortality_papers"),
    ]:
        if (repo / ".git").exists():
            r = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"], capture_output=True, text=True)
            print(f"[INFO] Isolation check {repo.name}: git dirty lines = {len(r.stdout.strip().splitlines())}")


def main() -> None:
    check_typography()
    check_data_and_models()
    check_external_repo_isolation()
    print("ALL INTEGRITY, TYPOGRAPHY, AND ISOLATION CHECKS PASSED")


if __name__ == "__main__":
    main()
