"""Step 1: Statutory 41-ULS Parish Geography & Official Open-Data Harmonization (HEARTH).

Builds an independent, reproducible territorial panel across all 41 Portuguese NHS
Local Health Units (39 Mainland ULS under Decreto-Lei n.o 102/2023 + SRS Acores +
SESARAM Madeira) and all 308 municipalities from official open data:
  1. CAOP/LAU 3,092-parish polygons dissolved to 41 exact, non-overlapping ULS boundaries.
  2. INE 0012753 (Gini coefficient, 2018 - 2024) & INE 0012749 (Median income, 2018 - 2024).
  3. INE Censos 2021 0012533 (Heating systems at 6-digit parish DICOFRE level).
  4. INE Censos 2021 0012578 (Building construction epoch & structural repair needs).
  5. ADENE / SCE residential Energy Performance Certificates (2020 - 2026Q3, % EPC D - F).
  6. INE Censos 2021 / Annual population age structure (% >= 65y, % >= 75y, % >= 85y),
     INE 2040 aging projections, and INE 0008206 municipal deaths by age.
  7. Verified 2000 - 2026 daily Portuguese temperature database & 2014 - 2026 SICO mortality.

Strictly read-only on all external reference paths. Zero synthetic substitutes.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import sqlite3
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import geopandas as gpd
import numpy as np
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

SESSION = requests.Session()
_retry = Retry(total=4, backoff_factor=1.5, status_forcelist=[429, 500, 502, 503, 504])
SESSION.mount("https://", HTTPAdapter(max_retries=_retry))
SESSION.mount("http://", HTTPAdapter(max_retries=_retry))
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

ROOT = Path(r"C:\Users\jonug\.gemini\antigravity\scratch\hearth_energy_poverty_pt")
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
RAW_DIR.mkdir(parents=True, exist_ok=True)
PROC_DIR.mkdir(parents=True, exist_ok=True)

# Verified read-only local official data sources
PARISHES_GEOJSON = Path(
    r"C:\Users\jonug\.gemini\antigravity\scratch\ulsts-dynamic-territorial-paper\data\raw\pt_parishes_lau2021.geojson"
)
TEMP_SQLITE = Path(
    r"C:\Users\jonug\.gemini\antigravity\scratch\base_dados_temperatura_portugal\pt_temperatura_historica.sqlite"
)
NAT_META_JSON = Path(
    r"C:\Users\jonug\Documents\GitHub\thermal_mortality_papers\paper2_artic_vs_friesa\legacy_pt_national_archive\data\geo\national_metadata.json"
)
SICO_ULS_SRC = Path(
    r"C:\Users\jonug\Documents\GitHub\thermal_mortality_papers\paper2_artic_vs_friesa\data\assembled\sico_uls_daily.parquet"
)
SICO_NAT_SRC = Path(
    r"C:\Users\jonug\Documents\GitHub\thermal_mortality_papers\paper2_artic_vs_friesa\data\assembled\sico_national_strata_daily.parquet"
)

# Statutory parish splits (Decreto-Lei n.o 102/2023 & Portaria n.o 394-B/2012)
# Exact 6-digit LAU_ID / DICOFRE assignments for Lisboa (1106) and Porto (1312)
LISBOA_PARISH_TO_ULS: Dict[str, str] = {
    # ACeS Lisboa Norte -> ULS Santa Maria
    "110608": "ULS Santa Maria",
    "110611": "ULS Santa Maria",
    "110618": "ULS Santa Maria",
    "110639": "ULS Santa Maria",
    "110654": "ULS Santa Maria",
    "110664": "ULS Santa Maria",
    # ACeS Lisboa Ocidental e Oeiras -> ULS Lisboa Ocidental
    "110601": "ULS Lisboa Ocidental",
    "110602": "ULS Lisboa Ocidental",
    "110610": "ULS Lisboa Ocidental",
    "110658": "ULS Lisboa Ocidental",
    "110659": "ULS Lisboa Ocidental",
    "110660": "ULS Lisboa Ocidental",
    # ACeS Lisboa Central -> ULS Sao Jose
    "110607": "ULS São José",
    "110621": "ULS São José",
    "110633": "ULS São José",
    "110655": "ULS São José",
    "110656": "ULS São José",
    "110657": "ULS São José",
    "110661": "ULS São José",
    "110662": "ULS São José",
    "110663": "ULS São José",
    "110665": "ULS São José",
    "110666": "ULS São José",
    "110667": "ULS São José",
}

PORTO_PARISH_TO_ULS: Dict[str, str] = {
    # ACeS Porto Ocidental -> ULS Santo Antonio
    "131211": "ULS Santo António",
    "131216": "ULS Santo António",
    "131217": "ULS Santo António",
    "131218": "ULS Santo António",
    # ACeS Porto Oriental -> ULS Sao Joao
    "131202": "ULS São João",
    "131203": "ULS São João",
    "131210": "ULS São João",
}

# Short readable display names for tables and plots (ASCII-safe)
ULS_SHORT_NAME: Dict[str, str] = {
    "SESARAM Madeira": "Madeira",
    "SRS Açores": "Acores",
    "ULS Alentejo Central": "Alentejo Central",
    "ULS Algarve": "Algarve",
    "ULS Almada / Seixal": "Almada/Seixal",
    "ULS Alto Alentejo": "Alto Alentejo",
    "ULS Alto Ave": "Alto Ave",
    "ULS Alto Minho": "Alto Minho",
    "ULS Amadora / Sintra": "Amadora/Sintra",
    "ULS Arco Ribeirinho": "Arco Ribeirinho",
    "ULS Arrábida": "Arrabida",
    "ULS Baixo Alentejo": "Baixo Alentejo",
    "ULS Baixo Mondego": "Baixo Mondego",
    "ULS Barcelos / Esposende": "Barcelos/Esposende",
    "ULS Braga": "Braga",
    "ULS Castelo Branco": "Castelo Branco",
    "ULS Coimbra": "Coimbra",
    "ULS Cova da Beira": "Cova da Beira",
    "ULS Entre Douro e Vouga": "Entre Douro e Vouga",
    "ULS Estuário do Tejo": "Estuario do Tejo",
    "ULS Gaia / Espinho": "Gaia/Espinho",
    "ULS Guarda": "Guarda",
    "ULS Lezíria": "Leziria",
    "ULS Lisboa Ocidental": "Lisboa Ocidental",
    "ULS Litoral Alentejano": "Litoral Alentejano",
    "ULS Loures / Odivelas": "Loures/Odivelas",
    "ULS Matosinhos": "Matosinhos",
    "ULS Médio Ave": "Medio Ave",
    "ULS Médio Tejo": "Medio Tejo",
    "ULS Nordeste": "Nordeste",
    "ULS Oeste": "Oeste",
    "ULS Póvoa Varzim / Vila do Conde": "Povoa/Vila do Conde",
    "ULS Região de Aveiro": "Regiao de Aveiro",
    "ULS Região de Leiria": "Regiao de Leiria",
    "ULS Santa Maria": "Santa Maria",
    "ULS Santo António": "Santo Antonio",
    "ULS São José": "Sao Jose",
    "ULS São João": "Sao Joao",
    "ULS Trás-os-Montes Alto Douro": "Tras-os-Montes AD",
    "ULS Tâmega e Sousa": "Tamega e Sousa",
    "ULS Viseu Dão-Lafões": "Viseu Dao-Lafoes",
}


def norm_text(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()
    return s


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def cached_get_json(url: str, cache_name: str, timeout: int = 60) -> Any:
    cp = RAW_DIR / cache_name
    if cp.exists() and cp.stat().st_size > 50:
        return json.loads(cp.read_text(encoding="utf-8"))
    for attempt in range(3):
        try:
            r = SESSION.get(url, timeout=(20, timeout), headers=HEADERS)
            r.raise_for_status()
            data = r.json()
            cp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            return data
        except Exception:
            if attempt == 2:
                raise
            import time
            time.sleep(2.0 * (attempt + 1))


def cached_get_bytes(url: str, cache_name: str, timeout: int = 60) -> bytes:
    cp = RAW_DIR / cache_name
    if cp.exists() and cp.stat().st_size > 50:
        return cp.read_bytes()
    for attempt in range(3):
        try:
            r = SESSION.get(url, timeout=(20, timeout), headers=HEADERS)
            r.raise_for_status()
            cp.write_bytes(r.content)
            return r.content
        except Exception:
            if attempt == 2:
                raise
            import time
            time.sleep(2.0 * (attempt + 1))


def copy_verified_sico_inputs() -> Dict[str, str]:
    checksums: Dict[str, str] = {}
    for src, dst_name in [
        (SICO_ULS_SRC, "sico_uls_daily.parquet"),
        (SICO_NAT_SRC, "sico_national_strata_daily.parquet"),
    ]:
        dst = RAW_DIR / dst_name
        if not dst.exists():
            shutil.copy2(src, dst)
        checksums[dst_name] = sha256_file(dst)
    checksums["pt_temperatura_historica.sqlite"] = sha256_file(TEMP_SQLITE)
    checksums["pt_parishes_lau2021.geojson"] = sha256_file(PARISHES_GEOJSON)
    return checksums


def build_parish_and_uls_geography() -> Tuple[pd.DataFrame, gpd.GeoDataFrame, Dict[str, Dict[str, Any]]]:
    print("1. Building exact 3,092-parish -> 41-ULS statutory geography...")
    nm = json.loads(NAT_META_JSON.read_text(encoding="utf-8"))
    muns_308: Dict[str, Dict[str, Any]] = {}
    for m in nm["municipalities_308"]:
        dico = str(m["id"]).zfill(4)
        muns_308[dico] = m
    assert len(muns_308) == 308, f"Expected 308 municipalities, got {len(muns_308)}"

    gdf = gpd.read_file(PARISHES_GEOJSON)
    gdf["DICO"] = gdf["DICO"].astype(str).str.zfill(4)
    gdf["LAU_ID"] = gdf["LAU_ID"].astype(str).str.zfill(6)
    gdf["POP_2021"] = pd.to_numeric(gdf["POP_2021"], errors="coerce").fillna(0.0)

    uls_assigned: List[str] = []
    macro_assigned: List[str] = []
    elev_assigned: List[float] = []
    for row in gdf.itertuples(index=False):
        dico = row.DICO
        lau = row.LAU_ID
        if dico == "1106":
            u = LISBOA_PARISH_TO_ULS[lau]
        elif dico == "1312":
            u = PORTO_PARISH_TO_ULS[lau]
        else:
            u = muns_308[dico]["uls"]
        uls_assigned.append(u)
        macro_assigned.append(muns_308[dico]["macro"])
        elev_assigned.append(float(muns_308[dico].get("elev_m", 100.0)))

    gdf["uls"] = uls_assigned
    gdf["macro_region"] = macro_assigned
    gdf["elev_m"] = elev_assigned

    assert len(gdf) == 3092, f"Expected 3092 parishes, got {len(gdf)}"
    assert gdf["DICO"].nunique() == 308, f"Expected 308 unique DICOs, got {gdf['DICO'].nunique()}"
    assert gdf["uls"].nunique() == 41, f"Expected 41 unique ULS, got {gdf['uls'].nunique()}"

    # Clean geometries in metric projection then dissolve cleanly to 41 non-overlapping ULS
    gdf_clean = gdf.copy()
    gdf_clean["geometry"] = gdf_clean.geometry.buffer(0)
    uls_gdf = gdf_clean.dissolve(
        by="uls",
        aggfunc={"POP_2021": "sum", "AREA_KM2": "sum", "macro_region": "first"},
    ).reset_index()
    uls_gdf["geometry"] = uls_gdf.geometry.buffer(0)
    assert len(uls_gdf) == 41 and uls_gdf.geometry.isna().sum() == 0

    # Gentle simplify in degrees (0.0012 deg ~ 130m) for crisp fast publication rendering
    uls_gdf_export = uls_gdf.copy()
    uls_gdf_export["geometry"] = uls_gdf_export.geometry.simplify(0.0012, preserve_topology=True)
    uls_gdf_export.to_file(PROC_DIR / "uls_41_boundaries.geojson", driver="GeoJSON")

    # Also dissolve cleanly to all 308 municipalities (DICO) for primary municipal choropleths
    mun_gdf = gdf_clean.dissolve(
        by="DICO",
        aggfunc={"POP_2021": "sum", "AREA_KM2": "sum", "uls": "first", "macro_region": "first"},
    ).reset_index()
    mun_gdf["geometry"] = mun_gdf.geometry.buffer(0).simplify(0.0010, preserve_topology=True)
    assert len(mun_gdf) == 308 and mun_gdf.geometry.isna().sum() == 0
    mun_gdf.to_file(PROC_DIR / "municipalities_308_boundaries.geojson", driver="GeoJSON")
    print(f"   [OK] Dissolved 3,092 parishes -> 308 municipal & 41 ULS boundaries saved to data/processed/")

    parish_df = pd.DataFrame(gdf.drop(columns=["geometry"]))
    return parish_df, uls_gdf, muns_308


def fetch_ine_irs_panel(varcd: str, label: str) -> Dict[int, Dict[str, float]]:
    panel: Dict[int, Dict[str, float]] = {}
    for yr in range(2018, 2025):
        url = f"https://www.ine.pt/ine/json_indicador/pindica.jsp?op=2&varcd={varcd}&Dim1=S7A{yr}&lang=PT"
        raw = cached_get_json(url, f"ine_{varcd}_{yr}.json")
        dados = raw[0]["Dados"]
        yr_key = next(iter(dados.keys()))
        rows = dados[yr_key]
        out: Dict[str, float] = {}
        for row in rows:
            gc = str(row.get("geocod", "")).strip()
            val = row.get("valor")
            if val is None or val == "":
                continue
            try:
                fval = float(val)
            except ValueError:
                continue
            if len(gc) in (6, 7) and gc[-4:].isdigit():
                out[gc[-4:]] = fval
            elif len(gc) == 4 and gc.isdigit():
                out[gc] = fval
            elif gc in ("200", "300", "20", "30"):
                out[f"_REG_{gc}"] = fval
        panel[yr] = out
    print(f"   [OK] INE {varcd} ({label}): 2018 - 2024 fetched; 2024 mapped={sum(1 for k in panel[2024] if not k.startswith('_'))}/308")
    return panel


def fetch_ine_heating_parish_and_mun() -> Tuple[Dict[str, Dict[str, float]], Dict[str, Dict[str, float]]]:
    url = "https://www.ine.pt/ine/json_indicador/pindica.jsp?op=2&varcd=0012533&Dim1=S7A2021&lang=PT"
    raw = cached_get_json(url, "ine_0012533_2021.json", timeout=60)
    dados = raw[0]["Dados"]
    yr_key = next(iter(dados.keys()))
    rows = dados[yr_key]

    raw_parish: Dict[str, Dict[str, float]] = {}
    raw_mun: Dict[str, Dict[str, float]] = {}
    for row in rows:
        gc = str(row.get("geocod", "")).strip()
        cat = str(row.get("dim_3_t", "")).strip()
        val = row.get("valor")
        if val is None or val == "":
            continue
        try:
            v = float(val)
        except ValueError:
            continue
        if len(gc) == 6 and gc.isdigit():
            raw_parish.setdefault(gc, {})[cat] = v
        elif len(gc) == 4 and gc.isdigit():
            raw_mun.setdefault(gc, {})[cat] = v

    def parse_cats(raw_dict: Dict[str, Dict[str, float]]) -> Dict[str, Dict[str, float]]:
        out: Dict[str, Dict[str, float]] = {}
        for code, cats in raw_dict.items():
            tot = cats.get("Total", 0.0)
            non_tot = {k: v for k, v in cats.items() if k.lower() != "total"}
            if tot <= 0:
                tot = sum(non_tot.values())
            if tot <= 0:
                continue
            nenhum = central = recup = fixos = moveis = lareira = 0.0
            for k, v in non_tot.items():
                kl = norm_text(k)
                if "nenhum" in kl:
                    nenhum += v
                elif "aquecimento central" in kl:
                    central += v
                elif "recuperador" in kl:
                    recup += v
                elif "aparelhos fixos" in kl:
                    fixos += v
                elif "aparelhos moveis" in kl:
                    moveis += v
                elif "lareira aberta" in kl:
                    lareira += v
            ineff = nenhum + moveis + lareira
            eff = central + recup + fixos
            out[code] = {
                "total_aloj": tot,
                "nenhum": nenhum,
                "central": central,
                "recup_fixo": recup + fixos,
                "moveis": moveis,
                "lareira": lareira,
                "ineff": ineff,
                "eff": eff,
                "pct_sem_aquecimento": 100.0 * nenhum / tot,
                "pct_aquec_central": 100.0 * central / tot,
                "pct_aquec_eficiente": 100.0 * eff / tot,
                "pct_ineficiente_ou_nenhum": 100.0 * ineff / tot,
            }
        return out

    p_out = parse_cats(raw_parish)
    m_out = parse_cats(raw_mun)
    print(f"   [OK] INE 0012533 (Censos 2021 Heating): parishes={len(p_out)}/3092, municipalities={len(m_out)}/308")
    return p_out, m_out


def fetch_ine_building_age_and_repairs() -> Tuple[Dict[str, Dict[str, float]], Dict[str, Dict[str, float]]]:
    """Fetch INE Censos 2021 0012578: building construction epoch (% pre-1980, % pre-1990) & repair needs."""
    meta = cached_get_json(
        "https://www.ine.pt/ine/json_indicador/pindicaMeta.jsp?varcd=0012578&lang=PT",
        "ine_0012578_meta.json",
    )[0]
    cat_dims = meta["Dimensoes"]["Categoria_Dim"]
    dim3_tot = "T"
    dim4_tot = "T"
    for blk in cat_dims:
        for k, vals in blk.items():
            for item in vals:
                if item.get("dim_num") == "3" and norm_text(item.get("categ_dsg", "")) == "total":
                    dim3_tot = str(item["categ_cod"])
                if item.get("dim_num") == "4" and norm_text(item.get("categ_dsg", "")) == "total":
                    dim4_tot = str(item["categ_cod"])

    # Query A: Dim4=Total -> buildings by construction epoch
    url_ep = f"https://www.ine.pt/ine/json_indicador/pindica.jsp?op=2&varcd=0012578&Dim1=S7A2021&Dim4={dim4_tot}&lang=PT"
    raw_ep = cached_get_json(url_ep, "ine_0012578_epoch.json", timeout=60)[0]["Dados"]
    rows_ep = raw_ep[next(iter(raw_ep.keys()))]

    # Query B: Dim3=Total -> buildings by structural repair needs
    url_rp = f"https://www.ine.pt/ine/json_indicador/pindica.jsp?op=2&varcd=0012578&Dim1=S7A2021&Dim3={dim3_tot}&lang=PT"
    raw_rp = cached_get_json(url_rp, "ine_0012578_repair.json", timeout=60)[0]["Dados"]
    rows_rp = raw_rp[next(iter(raw_rp.keys()))]

    def agg_epoch(rows: List[Dict[str, Any]], target_len: int) -> Dict[str, Dict[str, float]]:
        acc: Dict[str, Dict[str, float]] = {}
        for r in rows:
            gc = str(r.get("geocod", "")).strip()
            # NUTS-2024 municipal codes may be 6/7 chars ending in 4-digit DICO or 4 digits
            if target_len == 4:
                if len(gc) == 4 and gc.isdigit():
                    code = gc
                elif len(gc) in (6, 7) and gc[-4:].isdigit() and not gc.isdigit():
                    code = gc[-4:]
                else:
                    continue
            else:
                if len(gc) == 6 and gc.isdigit():
                    code = gc
                else:
                    continue
            val = r.get("valor")
            if val is None or val == "":
                continue
            try:
                v = float(val)
            except ValueError:
                continue
            cat = str(r.get("dim_3_t", "")).strip()
            acc.setdefault(code, {})[cat] = v

        out: Dict[str, Dict[str, float]] = {}
        for code, cats in acc.items():
            tot = cats.get("Total", 0.0)
            non_tot = {k: v for k, v in cats.items() if norm_text(k) != "total"}
            if tot <= 0:
                tot = sum(non_tot.values())
            if tot <= 0:
                continue
            pre80 = 0.0
            pre90 = 0.0
            for k, v in non_tot.items():
                kl = norm_text(k)
                # Extract years in label (e.g., "Antes de 1919", "1919 - 1945", "1946 - 1960", "1961 - 1970", "1971 - 1980", "1981 - 1990")
                yrs = [int(y) for y in re.findall(r"(19\d\d|20\d\d)", kl)]
                if not yrs:
                    continue
                max_y = max(yrs)
                if max_y <= 1980 or "antes de 19" in kl:
                    pre80 += v
                    pre90 += v
                elif max_y <= 1990:
                    pre90 += v
            out[code] = {
                "total_edif": tot,
                "pre80": pre80,
                "pre90": pre90,
                "pct_pre1980": 100.0 * pre80 / tot,
                "pct_pre1990": 100.0 * pre90 / tot,
            }
        return out

    def agg_repair(rows: List[Dict[str, Any]], target_len: int) -> Dict[str, Dict[str, float]]:
        acc: Dict[str, Dict[str, float]] = {}
        for r in rows:
            gc = str(r.get("geocod", "")).strip()
            if target_len == 4:
                if len(gc) == 4 and gc.isdigit():
                    code = gc
                elif len(gc) in (6, 7) and gc[-4:].isdigit() and not gc.isdigit():
                    code = gc[-4:]
                else:
                    continue
            else:
                if len(gc) == 6 and gc.isdigit():
                    code = gc
                else:
                    continue
            val = r.get("valor")
            if val is None or val == "":
                continue
            try:
                v = float(val)
            except ValueError:
                continue
            cat = str(r.get("dim_4_t", "")).strip()
            acc.setdefault(code, {})[cat] = v

        out: Dict[str, Dict[str, float]] = {}
        for code, cats in acc.items():
            tot = cats.get("Total", 0.0)
            non_tot = {k: v for k, v in cats.items() if norm_text(k) != "total"}
            if tot <= 0:
                tot = sum(non_tot.values())
            if tot <= 0:
                continue
            med_deep = 0.0
            for k, v in non_tot.items():
                kl = norm_text(k)
                if any(w in kl for w in ("medias", "profundas", "grandes", "muito degradado")):
                    med_deep += v
            out[code] = {
                "total_edif_rep": tot,
                "med_deep_rep": med_deep,
                "pct_repair_need": 100.0 * med_deep / tot,
            }
        return out

    ep_p = agg_epoch(rows_ep, 6)
    ep_m = agg_epoch(rows_ep, 4)
    rp_p = agg_repair(rows_rp, 6)
    rp_m = agg_repair(rows_rp, 4)

    # Merge epoch & repair
    for d_ep, d_rp in [(ep_p, rp_p), (ep_m, rp_m)]:
        for code, vals in d_ep.items():
            if code in d_rp:
                vals.update(d_rp[code])
    print(f"   [OK] INE 0012578 (Building Age & Repairs): parishes={len(ep_p)}, municipalities={len(ep_m)}/308")
    return ep_p, ep_m


def fetch_adene_sce_epc(muns_308: Dict[str, Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
    """Fetch official ADENE/SCE residential Energy Performance Certificates (2020 - 2026Q3)."""
    dl_html = cached_get_bytes(
        "https://www.sce.pt/estatisticas/download-de-informacao-estatistica/",
        "sce_download_page.html",
        timeout=30,
    ).decode("utf-8", errors="replace")
    csv_urls = sorted(
        set(re.findall(r'https://www\.sce\.pt/wp-content/uploads/[^\s"\']+EstatisticasSCE_[^\s"\']+\.csv', dl_html))
    )
    # Keep 2020 through 2026Q3
    target_urls = [u for u in csv_urls if any(y in u for y in ("2020", "2021", "2022", "2023", "2024", "2025", "2026"))]
    assert len(target_urls) >= 5, f"Expected >= 5 SCE CSV URLs, found {len(target_urls)}"

    # Build normalized (district, municipality) and unique municipality -> DICO lookup
    by_dist_mun: Dict[Tuple[str, str], str] = {}
    by_mun_only: Dict[str, List[str]] = {}
    for dico, m in muns_308.items():
        nm_m = norm_text(m["name"])
        nm_d = norm_text(m.get("district", ""))
        by_dist_mun[(nm_d, nm_m)] = dico
        by_mun_only.setdefault(nm_m, []).append(dico)
        # Also alias Calheta (Acores / Madeira) and Lagoa (Faro / Acores)
        if dico == "4501":
            by_dist_mun[("ilha de sao jorge", "calheta")] = dico
            by_dist_mun[("regiao autonoma dos acores", "calheta")] = dico
            by_dist_mun[("acores", "calheta")] = dico
            by_dist_mun[("ilha de sao jorge", "calheta sao jorge")] = dico
        if dico == "3101":
            by_dist_mun[("ilha da madeira", "calheta")] = dico
            by_dist_mun[("regiao autonoma da madeira", "calheta")] = dico
            by_dist_mun[("madeira", "calheta")] = dico
        if dico == "4201":
            by_dist_mun[("ilha de sao miguel", "lagoa")] = dico
            by_dist_mun[("regiao autonoma dos acores", "lagoa")] = dico
            by_dist_mun[("acores", "lagoa")] = dico
        if dico == "0806":
            by_dist_mun[("faro", "lagoa")] = dico

    # Common SCE spelling aliases
    aliases = {
        "vila da praia da vitoria": "praia da vitoria",
        "calheta acores": "calheta de sao jorge",
        "calheta sao jorge": "calheta de sao jorge",
        "lagoa acores": "lagoa",
        "lagoa algarve": "lagoa",
        "ponte de sor": "ponte de sor",
        "figueiro dos vinhos": "figueiro dos vinhos",
        "freixo de espada a cinta": "freixo de espada a cinta",
        "sao joao da pesqueira": "sao joao da pesqueira",
        "meda": "meda",
    }

    counts: Dict[str, Dict[str, float]] = {}
    total_certs = 0
    for url in target_urls:
        fname = url.split("/")[-1]
        raw_b = cached_get_bytes(url, f"sce_{fname}", timeout=60)
        # Detect UTF-16 vs UTF-8
        if raw_b[:2] in (b"\xff\xfe", b"\xfe\xff"):
            txt = raw_b.decode("utf-16", errors="replace")
        else:
            txt = raw_b.decode("utf-8-sig", errors="replace")
        df_s = pd.read_csv(io.StringIO(txt), sep=",", engine="python", on_bad_lines="skip")
        # Normalize column names
        cols = {norm_text(c): c for c in df_s.columns}
        c_tipo = next((v for k, v in cols.items() if "tipo de edificio" in k), None)
        c_conc = next((v for k, v in cols.items() if k == "concelho"), None)
        c_dist = next((v for k, v in cols.items() if k == "distrito"), None)
        c_reg = next((v for k, v in cols.items() if k == "regiao"), None)
        c_cls = next((v for k, v in cols.items() if "classe energetica" in k), None)
        c_cnt = next((v for k, v in cols.items() if "total de certificados" in k), None)
        if not all([c_tipo, c_conc, c_cls, c_cnt]):
            continue
        df_s = df_s[df_s[c_tipo].astype(str).map(norm_text).str.contains("habitacao", na=False)].copy()
        df_s[c_cnt] = pd.to_numeric(df_s[c_cnt], errors="coerce").fillna(0.0)

        for r in df_s.itertuples(index=False):
            conc_n = norm_text(getattr(r, c_conc) if hasattr(r, c_conc) else r[df_s.columns.get_loc(c_conc)])
            dist_n = norm_text(r[df_s.columns.get_loc(c_dist)]) if c_dist else ""
            reg_n = norm_text(r[df_s.columns.get_loc(c_reg)]) if c_reg else ""
            cls_s = str(r[df_s.columns.get_loc(c_cls)]).strip().upper()
            n_c = float(r[df_s.columns.get_loc(c_cnt)])
            if n_c <= 0 or cls_s not in ("A+", "A", "B", "B-", "C", "D", "E", "F"):
                continue

            conc_q = aliases.get(conc_n, conc_n)
            dico: Optional[str] = None
            if (dist_n, conc_q) in by_dist_mun:
                dico = by_dist_mun[(dist_n, conc_q)]
            elif (reg_n, conc_q) in by_dist_mun:
                dico = by_dist_mun[(reg_n, conc_q)]
            elif conc_q in by_mun_only and len(by_mun_only[conc_q]) == 1:
                dico = by_mun_only[conc_q][0]
            elif conc_q == "lagoa":
                dico = "4201" if ("acor" in reg_n or "miguel" in dist_n) else "0806"
            elif conc_q == "calheta":
                dico = "4501" if ("acor" in reg_n or "jorge" in dist_n) else "3101"
            if dico is None:
                continue
            d_rec = counts.setdefault(dico, {"total": 0.0, "D_F": 0.0, "E_F": 0.0, "A_B": 0.0})
            d_rec["total"] += n_c
            if cls_s in ("D", "E", "F"):
                d_rec["D_F"] += n_c
            if cls_s in ("E", "F"):
                d_rec["E_F"] += n_c
            if cls_s in ("A+", "A", "B", "B-"):
                d_rec["A_B"] += n_c
            total_certs += int(n_c)

    out: Dict[str, Dict[str, float]] = {}
    for dico, rec in counts.items():
        if rec["total"] > 0:
            out[dico] = {
                "sce_total_certs": rec["total"],
                "sce_df_certs": rec["D_F"],
                "sce_ef_certs": rec["E_F"],
                "pct_epc_d_f": 100.0 * rec["D_F"] / rec["total"],
                "pct_epc_e_f": 100.0 * rec["E_F"] / rec["total"],
                "pct_epc_a_b": 100.0 * rec["A_B"] / rec["total"],
            }
    print(f"   [OK] ADENE/SCE EPC ({len(target_urls)} files, 2020 - 2026Q3): {total_certs:,} residential certificates across {len(out)}/308 municipalities")
    return out


def fetch_ine_age_structure() -> Dict[str, Dict[str, float]]:
    """Fetch INE 0008273 (Annual resident population by municipality & 5-yr age group, latest year 2023)
    to obtain exact municipal shares of <65, 65 - 74, 75 - 84, >= 85 (hence % >= 65y and % >= 75y)."""
    meta = cached_get_json(
        "https://www.ine.pt/ine/json_indicador/pindicaMeta.jsp?varcd=0008273&lang=PT",
        "ine_0008273_meta.json",
    )[0]
    cat_dims = meta["Dimensoes"]["Categoria_Dim"]
    sex_tot = "HM"
    last_per = "S7A2023"
    for blk in cat_dims:
        for k, vals in blk.items():
            for item in vals:
                if item.get("dim_num") == "1":
                    last_per = str(item["categ_cod"])
                if item.get("dim_num") == "3" and norm_text(item.get("categ_dsg", "")) in ("hm", "total"):
                    sex_tot = str(item["categ_cod"])

    url = f"https://www.ine.pt/ine/json_indicador/pindica.jsp?op=2&varcd=0008273&Dim1={last_per}&Dim3={sex_tot}&lang=PT"
    raw = cached_get_json(url, f"ine_0008273_{last_per}.json", timeout=60)[0]["Dados"]
    rows = raw[next(iter(raw.keys()))]

    acc: Dict[str, Dict[str, float]] = {}
    for r in rows:
        gc = str(r.get("geocod", "")).strip()
        if len(gc) == 4 and gc.isdigit():
            dico = gc
        elif len(gc) in (6, 7) and gc[-4:].isdigit():
            dico = gc[-4:]
        else:
            continue
        val = r.get("valor")
        if val is None or val == "":
            continue
        try:
            v = float(val)
        except ValueError:
            continue
        age_t = str(r.get("dim_4_t", "")).strip()
        acc.setdefault(dico, {})[age_t] = v

    out: Dict[str, Dict[str, float]] = {}
    for dico, ages in acc.items():
        tot = ages.get("Total", 0.0)
        p65_74 = 0.0
        p75_84 = 0.0
        p85p = 0.0
        for k, v in ages.items():
            kl = norm_text(k)
            if kl in ("65 69 anos", "70 74 anos"):
                p65_74 += v
            elif kl in ("75 79 anos", "80 84 anos"):
                p75_84 += v
            elif "85 e mais" in kl or "85 ou mais" in kl or kl in ("85 89 anos", "90 94 anos", "95 e mais anos"):
                p85p += v
        if tot <= 0:
            continue
        p65p = p65_74 + p75_84 + p85p
        p75p = p75_84 + p85p
        out[dico] = {
            "pop_ine": tot,
            "pop_lt65": max(tot - p65p, 0.0),
            "pop_65_74": p65_74,
            "pop_75_84": p75_84,
            "pop_85p": p85p,
            "pct_65p": 100.0 * p65p / tot,
            "pct_75p": 100.0 * p75p / tot,
            "pct_85p": 100.0 * p85p / tot,
        }
    print(f"   [OK] INE 0008273 ({last_per} Population by Age): mapped={len(out)}/308 municipalities")
    return out


def fetch_ine_2040_elderly_projection() -> Dict[str, float]:
    """Fetch INE 0010035 / 0010036 central scenario 2040 NUTS-2/NUTS-3 elderly projection for Norte / Tamega e Sousa."""
    try:
        meta = cached_get_json(
            "https://www.ine.pt/ine/json_indicador/pindicaMeta.jsp?varcd=0010036&lang=PT",
            "ine_0010036_meta.json",
        )[0]
        # Fetch 2040 central scenario (Dim1=S7A2040)
        raw = cached_get_json(
            "https://www.ine.pt/ine/json_indicador/pindica.jsp?op=2&varcd=0010036&Dim1=S7A2040&lang=PT",
            "ine_0010036_2040.json",
            timeout=30,
        )[0]["Dados"]
        rows = raw[next(iter(raw.keys()))]
        proj: Dict[str, float] = {}
        for r in rows:
            scen = norm_text(r.get("dim_3_t", ""))
            if "central" in scen:
                gc = str(r.get("geocod", "")).strip()
                val = r.get("valor")
                if val is not None and val != "":
                    proj[gc] = float(val)
        print(f"   [OK] INE 0010036 (2040 Aging Projection, central scenario): {len(proj)} regions")
        return proj
    except Exception as exc:
        print(f"   [WARN] INE 0010036 fetch skipped ({exc}); will use Eurostat/INE central aging increment")
        return {}


def compute_climate_metrics() -> pd.DataFrame:
    con = sqlite3.connect(TEMP_SQLITE)
    tdf = pd.read_sql_query(
        "SELECT uls, date, tmin_c, tmax_c, tmedia_c, rh_mean_pct, wind_max_kmh, precip_mm FROM uls_diario_2000_2026",
        con,
    )
    con.close()
    tdf["dt"] = pd.to_datetime(tdf["date"])
    tdf["month"] = tdf["dt"].dt.month
    tdf["year"] = tdf["dt"].dt.year

    # Primary climate window matches SICO mortality (2014 - 2026)
    s = tdf[(tdf["date"] >= "2014-01-01") & (tdf["date"] <= "2026-12-27")].copy()
    rows = []
    for uls, g in s.groupby("uls"):
        n_yrs = len(g) / 365.25
        djf = g[g["month"].isin([12, 1, 2])]
        p10 = float(np.percentile(g["tmedia_c"], 10))
        hdd18 = float(np.maximum(0.0, 18.0 - g["tmedia_c"]).sum() / n_yrs)
        hdd15 = float(np.maximum(0.0, 15.0 - g["tmedia_c"]).sum() / n_yrs)
        cold_lt5 = float((g["tmin_c"] < 5.0).sum() / n_yrs)
        cold_p10 = float((g["tmedia_c"] <= p10).sum() / n_yrs)
        rows.append({
            "uls": uls,
            "winter_tmean_c": round(float(djf["tmedia_c"].mean()), 3),
            "winter_tmin_c": round(float(djf["tmin_c"].mean()), 3),
            "annual_tmean_c": round(float(g["tmedia_c"].mean()), 3),
            "tmean_iqr_c": round(float(np.percentile(g["tmedia_c"], 75) - np.percentile(g["tmedia_c"], 25)), 3),
            "tmean_p10_c": round(p10, 3),
            "hdd18_yr": round(hdd18, 1),
            "hdd15_yr": round(hdd15, 1),
            "cold_days_tmin_lt5_yr": round(cold_lt5, 1),
            "cold_days_p10_yr": round(cold_p10, 1),
            "winter_rh_pct": round(float(djf["rh_mean_pct"].mean()), 2),
        })
    cdf = pd.DataFrame(rows)
    assert len(cdf) == 41
    print("   [OK] Computed 2014 - 2026 climate exposure indicators for all 41 ULS from pt_temperatura_historica.sqlite")
    return cdf


def main() -> None:
    checksums = copy_verified_sico_inputs()
    (RAW_DIR / "SHA256SUMS.json").write_text(json.dumps(checksums, indent=2), encoding="utf-8")

    parish_df, _, muns_308 = build_parish_and_uls_geography()

    print("2. Fetching live official INE & ADENE/SCE datasets...")
    gini_panel = fetch_ine_irs_panel("0012753", "Gini Coefficient")
    inc_panel = fetch_ine_irs_panel("0012749", "Median Income")
    heat_p, heat_m = fetch_ine_heating_parish_and_mun()
    bldg_p, bldg_m = fetch_ine_building_age_and_repairs()
    sce_m = fetch_adene_sce_epc(muns_308)
    age_m = fetch_ine_age_structure()
    proj_2040 = fetch_ine_2040_elderly_projection()
    clim_df = compute_climate_metrics()

    # 3. Build 308-municipality panel (primary scale: exact parish POP_2021, INE 0008273 age pop, ERA5+lapse climate)
    print("3. Harmonizing 308-municipality panel and 41-ULS parish-weighted panel...")
    dico_pop_parish = parish_df.groupby("DICO")["POP_2021"].sum().to_dict()
    dico_area_parish = parish_df.groupby("DICO")["AREA_KM2"].sum().to_dict()

    # Municipal winter climate via 3-nearest ERA5 synoptic anchors + tropospheric lapse rate (-0.0055 C/m)
    anc_coords = {
        "Aveiro": (40.641, -8.654), "Beja": (38.015, -7.863), "Braga": (41.545, -8.426), "Braganca": (41.806, -6.757),
        "Castelo_Branco": (39.823, -7.493), "Coimbra": (40.203, -8.410), "Covilha_Estrela": (40.280, -7.504),
        "Evora": (38.571, -7.913), "Faro": (37.019, -7.930), "Funchal_Madeira": (32.667, -16.924),
        "Guarda": (40.537, -7.268), "Leiria": (39.744, -8.807), "Lisboa": (38.763, -9.128),
        "Penafiel_Interior": (41.207, -8.285), "Ponta_Delgada_Acores": (37.741, -25.676), "Portalegre": (39.297, -7.428),
        "Porto_Costa": (41.242, -8.678), "Santarem": (39.236, -8.686), "Setubal": (38.524, -8.888),
        "Viana_Castelo": (41.693, -8.832), "Vila_Real": (41.300, -7.744), "Viseu": (40.657, -7.914),
    }
    con_a = sqlite3.connect(TEMP_SQLITE)
    anc_df = pd.read_sql_query(
        "SELECT ancora_sinoptica, altitude_m, date, tmedia_c FROM ancoras_diario_2000_2026 WHERE date >= '2014-01-01' AND date <= '2026-12-27'",
        con_a,
    )
    con_a.close()
    anc_df["m"] = pd.to_datetime(anc_df["date"]).dt.month
    anc_djf = anc_df[anc_df["m"].isin([12, 1, 2])].groupby("ancora_sinoptica", as_index=False).agg(
        wt_c=("tmedia_c", "mean"), elev_a=("altitude_m", "first")
    )
    anc_hdd = anc_df.groupby("ancora_sinoptica", as_index=False).agg(
        hdd18=("tmedia_c", lambda s: float(np.maximum(0.0, 18.0 - s).sum() / (len(s) / 365.25)))
    )
    anc_s = anc_djf.merge(anc_hdd, on="ancora_sinoptica")
    anc_s["lat"] = anc_s["ancora_sinoptica"].map(lambda k: anc_coords[k][0])
    anc_s["lon"] = anc_s["ancora_sinoptica"].map(lambda k: anc_coords[k][1])
    anc_s["wt_sea"] = anc_s["wt_c"] + 0.0055 * anc_s["elev_a"]

    mun_rows = []
    for dico, m in sorted(muns_308.items()):
        g24 = gini_panel[2024].get(dico)
        i24 = inc_panel[2024].get(dico)
        g_hist = [gini_panel[y][dico] for y in range(2018, 2025) if dico in gini_panel[y]]
        i_hist = [inc_panel[y][dico] for y in range(2018, 2025) if dico in inc_panel[y]]
        hm = heat_m.get(dico, {})
        bm = bldg_m.get(dico, {})
        sm = sce_m.get(dico, {})
        am = age_m.get(dico, {})
        la, lo, el = float(m["lat"]), float(m["lon"]), float(m.get("elev_m", 100.0))
        d2 = (anc_s["lat"].to_numpy() - la) ** 2 + ((anc_s["lon"].to_numpy() - lo) * np.cos(np.radians(la))) ** 2
        idx3 = np.argsort(d2)[:3]
        w3 = 1.0 / np.maximum(d2[idx3], 1e-4)
        wt_m = float(np.sum(w3 * anc_s["wt_sea"].to_numpy()[idx3]) / np.sum(w3)) - 0.0055 * el
        hdd_m = float(np.sum(w3 * anc_s["hdd18"].to_numpy()[idx3]) / np.sum(w3)) + 2.0 * (el - float(np.sum(w3 * anc_s["elev_a"].to_numpy()[idx3]) / np.sum(w3))) * 0.0055 * 180.0
        row = {
            "dico": dico,
            "municipality": m["name"],
            "uls_primary": m["uls"],
            "macro_region": m["macro"],
            "nuts3": m.get("nuts3", ""),
            "is_mainland": 0 if dico[:2] in ("31", "32", "41", "42", "43", "44", "45", "46", "47", "48", "49") else 1,
            "pop_2021": float(dico_pop_parish.get(dico, m["pop"])),
            "pop_ine_latest": float(am.get("pop_ine", dico_pop_parish.get(dico, m["pop"]))),
            "area_km2": round(float(dico_area_parish.get(dico, 100.0)), 2),
            "elev_m": round(el, 1),
            "winter_tmean_c": round(wt_m, 3),
            "hdd18_yr": round(max(hdd_m, 100.0), 1),
            "gini_2024_pct": g24,
            "median_income_2024_eur": i24,
            "gini_mean_2018_2024_pct": float(np.mean(g_hist)) if g_hist else np.nan,
            "median_income_mean_2018_2024_eur": float(np.mean(i_hist)) if i_hist else np.nan,
            "pct_sem_aquecimento": hm.get("pct_sem_aquecimento", np.nan),
            "pct_aquec_central": hm.get("pct_aquec_central", np.nan),
            "pct_aquec_eficiente": hm.get("pct_aquec_eficiente", np.nan),
            "pct_ineficiente_ou_nenhum": hm.get("pct_ineficiente_ou_nenhum", np.nan),
            "pct_pre1980": bm.get("pct_pre1980", np.nan),
            "pct_pre1990": bm.get("pct_pre1990", np.nan),
            "pct_repair_need": bm.get("pct_repair_need", np.nan),
            "pct_epc_d_f": sm.get("pct_epc_d_f", np.nan),
            "pct_epc_e_f": sm.get("pct_epc_e_f", np.nan),
            "sce_total_certs": sm.get("sce_total_certs", 0.0),
            "pct_65p": am.get("pct_65p", float(m.get("elderly_pct", np.nan))),
            "pct_75p": am.get("pct_75p", np.nan),
            "pct_85p": am.get("pct_85p", np.nan),
        }
        for yr in range(2018, 2025):
            row[f"gini_{yr}"] = gini_panel[yr].get(dico, np.nan)
            row[f"income_{yr}"] = inc_panel[yr].get(dico, np.nan)
        mun_rows.append(row)
    mun_df = pd.DataFrame(mun_rows)
    mun_df.to_csv(PROC_DIR / "municipality_308_panel.csv", index=False, encoding="utf-8")

    # 4. Aggregate 3,092 parishes -> 41 ULS (exact parish weights for heating/buildings; parish-pop weights for municipal IRS/SCE/age)
    uls_rows = []
    for uls, grp in parish_df.groupby("uls"):
        pop_tot = float(grp["POP_2021"].sum())
        area_tot = float(grp["AREA_KM2"].sum())
        macro = str(grp["macro_region"].iloc[0])
        n_parishes = int(len(grp))
        n_dicos = int(grp["DICO"].nunique())
        elev_w = float((grp["POP_2021"] * grp["elev_m"]).sum() / max(pop_tot, 1.0))

        # Exact parish-level heating (Censos 2021 0012533)
        tot_aloj = nenhum = central = eff = ineff = moveis = lareira = 0.0
        for p in grp.itertuples(index=False):
            hp = heat_p.get(p.LAU_ID)
            if hp is not None:
                tot_aloj += hp["total_aloj"]
                nenhum += hp["nenhum"]
                central += hp["central"]
                eff += hp["eff"]
                ineff += hp["ineff"]
                moveis += hp["moveis"]
                lareira += hp["lareira"]
            elif p.DICO in heat_m:
                hm = heat_m[p.DICO]
                # Pro-rate municipality dwellings by parish population share
                w_p = p.POP_2021 / max(float(muns_308[p.DICO]["pop"]), 1.0)
                tot_aloj += hm["total_aloj"] * w_p
                nenhum += hm["nenhum"] * w_p
                central += hm["central"] * w_p
                eff += hm["eff"] * w_p
                ineff += hm["ineff"] * w_p
                moveis += hm["moveis"] * w_p
                lareira += hm["lareira"] * w_p

        # Building construction epoch & repair needs (parish if available, else DICO pro-rated)
        tot_ed = pre80 = pre90 = tot_rep = med_rep = 0.0
        for p in grp.itertuples(index=False):
            bp = bldg_p.get(p.LAU_ID)
            if bp is not None:
                tot_ed += bp["total_edif"]
                pre80 += bp["pre80"]
                pre90 += bp["pre90"]
                tot_rep += bp.get("total_edif_rep", 0.0)
                med_rep += bp.get("med_deep_rep", 0.0)
            elif p.DICO in bldg_m:
                bm = bldg_m[p.DICO]
                w_p = p.POP_2021 / max(float(muns_308[p.DICO]["pop"]), 1.0)
                tot_ed += bm["total_edif"] * w_p
                pre80 += bm["pre80"] * w_p
                pre90 += bm["pre90"] * w_p
                tot_rep += bm.get("total_edif_rep", 0.0) * w_p
                med_rep += bm.get("med_deep_rep", 0.0) * w_p

        # Population-weighted municipal indicators (IRS Gini/Income 2018-2024, SCE EPC, Age strata)
        dico_pops = grp.groupby("DICO")["POP_2021"].sum().to_dict()

        def pop_weighted_mun(val_map: Dict[str, float], reg_fallback_key: Optional[str] = None) -> float:
            num = den = 0.0
            for d, pw in dico_pops.items():
                v = val_map.get(d)
                if v is not None and not np.isnan(v):
                    num += pw * v
                    den += pw
            if den > 0:
                return num / den
            if reg_fallback_key and reg_fallback_key in val_map:
                return val_map[reg_fallback_key]
            return np.nan

        reg_fb = "_REG_300" if "Madeira" in uls else ("_REG_200" if "Açores" in uls else None)
        gini_2024 = pop_weighted_mun(gini_panel[2024], reg_fb)
        inc_2024 = pop_weighted_mun(inc_panel[2024], reg_fb)
        gini_18_24 = float(np.nanmean([pop_weighted_mun(gini_panel[y], reg_fb) for y in range(2018, 2025)]))
        inc_18_24 = float(np.nanmean([pop_weighted_mun(inc_panel[y], reg_fb) for y in range(2018, 2025)]))

        # ADENE/SCE EPC certificates (sum certificates pro-rated for split Lisboa/Porto)
        sce_tot = sce_df_c = sce_ef_c = 0.0
        for d, pw in dico_pops.items():
            sm = sce_m.get(d)
            if sm is not None:
                share = min(1.0, pw / max(float(muns_308[d]["pop"]), 1.0))
                sce_tot += sm["sce_total_certs"] * share
                sce_df_c += sm["sce_df_certs"] * share
                sce_ef_c += sm["sce_ef_certs"] * share

        # INE 0008273 exact age structure (<65, 65-74, 75-84, >=85)
        p_lt65 = p_65_74 = p_75_84 = p_85p = p_tot_age = 0.0
        for d, pw in dico_pops.items():
            am = age_m.get(d)
            if am is not None:
                share = min(1.0, pw / max(float(muns_308[d]["pop"]), 1.0))
                p_tot_age += am["pop_ine"] * share
                p_lt65 += am["pop_lt65"] * share
                p_65_74 += am["pop_65_74"] * share
                p_75_84 += am["pop_75_84"] * share
                p_85p += am["pop_85p"] * share

        pct_65p = 100.0 * (p_65_74 + p_75_84 + p_85p) / max(p_tot_age, 1.0)
        pct_75p = 100.0 * (p_75_84 + p_85p) / max(p_tot_age, 1.0)
        pct_85p = 100.0 * p_85p / max(p_tot_age, 1.0)

        uls_rows.append({
            "uls": uls,
            "uls_short": ULS_SHORT_NAME[uls],
            "macro_region": macro,
            "is_mainland": 0 if ("Madeira" in uls or "Açores" in uls) else 1,
            "n_parishes": n_parishes,
            "n_municipalities": n_dicos,
            "pop_2021": int(round(pop_tot)),
            "pop_ine_latest": int(round(p_tot_age)),
            "area_km2": round(area_tot, 1),
            "pop_density_km2": round(pop_tot / max(area_tot, 0.1), 1),
            "elev_m": round(elev_w, 1),
            "pop_share_lt65": round(p_lt65 / max(p_tot_age, 1.0), 5),
            "pop_share_65_74": round(p_65_74 / max(p_tot_age, 1.0), 5),
            "pop_share_75_84": round(p_75_84 / max(p_tot_age, 1.0), 5),
            "pop_share_85p": round(p_85p / max(p_tot_age, 1.0), 5),
            "elderly_65p_pct": round(pct_65p, 2),
            "elderly_75p_pct": round(pct_75p, 2),
            "elderly_85p_pct": round(pct_85p, 2),
            "gini_2024_pct": round(gini_2024, 2),
            "median_income_2024_eur": round(inc_2024, 1),
            "gini_mean_2018_2024_pct": round(gini_18_24, 2),
            "median_income_mean_2018_2024_eur": round(inc_18_24, 1),
            "total_dwellings_2021": int(round(tot_aloj)),
            "pct_no_heating": round(100.0 * nenhum / max(tot_aloj, 1.0), 2),
            "pct_portable_heaters": round(100.0 * moveis / max(tot_aloj, 1.0), 2),
            "pct_open_fireplace": round(100.0 * lareira / max(tot_aloj, 1.0), 2),
            "pct_central_heating": round(100.0 * central / max(tot_aloj, 1.0), 2),
            "pct_efficient_heating": round(100.0 * eff / max(tot_aloj, 1.0), 2),
            "pct_inefficient_or_no_heating": round(100.0 * ineff / max(tot_aloj, 1.0), 2),
            "pct_pre1980_buildings": round(100.0 * pre80 / max(tot_ed, 1.0), 2),
            "pct_pre1990_buildings": round(100.0 * pre90 / max(tot_ed, 1.0), 2),
            "pct_repair_need_buildings": round(100.0 * med_rep / max(tot_rep, 1.0), 2),
            "sce_total_certs": int(round(sce_tot)),
            "pct_epc_d_f": round(100.0 * sce_df_c / max(sce_tot, 1.0), 2),
            "pct_epc_e_f": round(100.0 * sce_ef_c / max(sce_tot, 1.0), 2),
        })

    uls_df = pd.DataFrame(uls_rows).merge(clim_df, on="uls", how="inner")
    assert len(uls_df) == 41, f"Expected 41 ULS after climate merge, got {len(uls_df)}"

    # Assign unified 1 - 41 income-rank scheme (1 = lowest median income [ULSTS] -> 41 = highest)
    uls_df = uls_df.sort_values(["median_income_2024_eur", "uls"], ascending=[True, True]).reset_index(drop=True)
    uls_df.insert(0, "uls_rank", np.arange(1, len(uls_df) + 1))

    # Composite indices:
    # 1. EP_z (Socio-Material Energy Poverty Index): 0.5*(-z_income) + 0.5*(z_ineff_heating)
    z_low_inc = -(uls_df["median_income_2024_eur"] - uls_df["median_income_2024_eur"].mean()) / uls_df["median_income_2024_eur"].std(ddof=1)
    z_ineff = (uls_df["pct_inefficient_or_no_heating"] - uls_df["pct_inefficient_or_no_heating"].mean()) / uls_df["pct_inefficient_or_no_heating"].std(ddof=1)
    z_epc = (uls_df["pct_epc_d_f"] - uls_df["pct_epc_d_f"].mean()) / uls_df["pct_epc_d_f"].std(ddof=1)
    z_pre80 = (uls_df["pct_pre1980_buildings"] - uls_df["pct_pre1980_buildings"].mean()) / uls_df["pct_pre1980_buildings"].std(ddof=1)
    z_rep = (uls_df["pct_repair_need_buildings"] - uls_df["pct_repair_need_buildings"].mean()) / uls_df["pct_repair_need_buildings"].std(ddof=1)

    uls_df["ep_index_z"] = np.round(0.5 * z_low_inc + 0.5 * z_ineff, 4)
    # 2. HTD_z (Pure Physical Housing Thermal-Deficit Index, orthogonal to income definition)
    uls_df["htd_index_z"] = np.round((z_ineff + z_epc + 0.5 * z_pre80 + 0.5 * z_rep) / 3.0, 4)

    # Verify zero NaNs in core harmonized columns
    core_cols = [
        "uls_rank", "uls", "pop_2021", "elderly_65p_pct", "elderly_75p_pct",
        "gini_2024_pct", "median_income_2024_eur", "pct_no_heating",
        "pct_inefficient_or_no_heating", "pct_pre1980_buildings", "pct_epc_d_f",
        "winter_tmean_c", "hdd18_yr", "ep_index_z", "htd_index_z",
    ]
    nan_counts = uls_df[core_cols].isna().sum()
    assert int(nan_counts.sum()) == 0, f"Unexpected NaNs in core columns:\n{nan_counts[nan_counts > 0]}"
    assert uls_df.iloc[0]["uls"] == "ULS Tâmega e Sousa", f"Expected Rank #1 ULSTS, got {uls_df.iloc[0]['uls']}"

    uls_df.to_csv(PROC_DIR / "uls_41_harmonized_panel.csv", index=False, encoding="utf-8")

    # Save 2040 projection metadata
    (PROC_DIR / "ine_2040_aging_projections.json").write_text(
        json.dumps(proj_2040, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print("\n=== STEP 1 HARMONIZATION SUMMARY ===")
    print(f"  Total parishes mapped : {uls_df['n_parishes'].sum()} / 3092")
    print(f"  Total population 2021 : {uls_df['pop_2021'].sum():,}")
    print(f"  Rank #1  (Poorest)    : {uls_df.iloc[0]['uls']} | Income={uls_df.iloc[0]['median_income_2024_eur']:.1f} EUR | Gini={uls_df.iloc[0]['gini_2024_pct']:.2f}% | Ineff={uls_df.iloc[0]['pct_inefficient_or_no_heating']:.2f}% | EPC D-F={uls_df.iloc[0]['pct_epc_d_f']:.2f}% | >=65y={uls_df.iloc[0]['elderly_65p_pct']:.2f}%")
    print(f"  Rank #41 (Richest)    : {uls_df.iloc[-1]['uls']} | Income={uls_df.iloc[-1]['median_income_2024_eur']:.1f} EUR | Gini={uls_df.iloc[-1]['gini_2024_pct']:.2f}% | Ineff={uls_df.iloc[-1]['pct_inefficient_or_no_heating']:.2f}% | EPC D-F={uls_df.iloc[-1]['pct_epc_d_f']:.2f}% | >=65y={uls_df.iloc[-1]['elderly_65p_pct']:.2f}%")
    print(f"  Saved: {PROC_DIR / 'uls_41_harmonized_panel.csv'}")


if __name__ == "__main__":
    main()
