"""Write the metadata of NTL4Bolivia's six datasets from its own dictionary (raw/ntl4bolivia/).

For each dataset it writes ``data/<id>/datapackage.json`` (three resources: map343, department and country, each with
its own schema), its Spanish texts ``site/i18n/es/metadata/<id>.json``, and lists the datasets in ``data/index.json``
(retiring the old ``ntl``). Run it once per NTL4Bolivia release, after ``scripts/copy_ntl4bolivia.py``; then
``uv run geo4bolivia build ntl_viirs`` (and the others) fills in the coverage fields and writes the files.

Where the texts come from:
- a field's ``title``: the English name in NTL4Bolivia's website dictionary, shortened to 45 characters or fewer
  (``shorten()``, ``TITLES``); its ``description``: the definition in NTL4Bolivia's ``variables.csv``; its unit: the
  ``units`` column there, else a unit by kind (``unit_of()``)
- Spanish: the dictionary's Spanish name (title) and plain text and caveat (description)
- aggregation rules: a rule (``RULES``) is kept only when it reproduces NTL4Bolivia's own department values from the
  municipal ones (relative error 1e-6); the others are ``none``
- the sources, licenses, breaks and notes: NTL4Bolivia's READMEs and DATA_GUIDE §2 and §8 (version 2.2)

Usage: uv run python scripts/ntl4bolivia_metadata.py [--check]
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw" / "ntl4bolivia"
VERSION = "2.2"
UPDATED = "2026-12-08"

# The notebooks that use each dataset (geo:notebooks): the atlas notebook describes all six
_ATLAS = {"title": "The nighttime lights atlas with geo4bolivia", "path": "../../notebooks/ntl_atlas.ipynb"}
_NB = lambda title, name: {"title": title, "path": f"../../notebooks/{name}.ipynb"}
NOTEBOOKS = {
    "*": [_ATLAS],
    "ntl_viirs": [
        _ATLAS,
        _NB("Find, load and understand Bolivia's subnational data with geo4bolivia", "geo4bolivia_quickstart"),
        _NB("Exploratory data analysis of multidimensional poverty", "eda"),
        _NB("Spatial inequality of poverty and night-time lights", "esda_inequality"),
        _NB("Where do lights predict poverty? GWR and MGWR", "esda_heterogeneity"),
        _NB("Poverty in Bolivia: an extended EDA and ESDA", "eda_esda"),
        _NB("Predicting poverty from satellite embeddings", "embeddings_mpi_ml"),
    ],
}
REPO = "https://github.com/quarcs-lab/ntl4bolivia"
RAW_URL = "https://raw.githubusercontent.com/quarcs-lab/gdo4bolivia/main"
MAX_TITLE = 45
PROBLEMS: list[str] = []

CC_BY = {"name": "CC-BY-4.0", "title": "Creative Commons Attribution 4.0 International License",
         "path": "https://creativecommons.org/licenses/by/4.0/"}

# --- the six datasets ----------------------------------------------------------------------------------------------

DATASETS = {
    "ntl_viirs": dict(folder="viirs-like-original", family="viirs", rh=False, monthly=False, n=91,
                      title="Night-time lights, VIIRS-like (NTL4Bolivia)",
                      es="Luces nocturnas, tipo VIIRS (NTL4Bolivia)"),
    "ntl_viirs_rh": dict(folder="viirs-like-reharmonized", family="viirs", rh=True, monthly=False, n=83,
                         title="Night-time lights, VIIRS-like reharmonized (NTL4Bolivia)",
                         es="Luces nocturnas, tipo VIIRS rearmonizadas (NTL4Bolivia)"),
    "ntl_dmsp": dict(folder="dmsp-like-original", family="dmsp", rh=False, monthly=False, n=99,
                     title="Night-time lights, DMSP-like (NTL4Bolivia)",
                     es="Luces nocturnas, tipo DMSP (NTL4Bolivia)"),
    "ntl_dmsp_rh": dict(folder="dmsp-like-reharmonized", family="dmsp", rh=True, monthly=False, n=83,
                        title="Night-time lights, DMSP-like reharmonized (NTL4Bolivia)",
                        es="Luces nocturnas, tipo DMSP rearmonizadas (NTL4Bolivia)"),
    "ntl_viirs_m": dict(folder="viirs-like-monthly-original", family="viirs", rh=False, monthly=True, n=39,
                        title="Monthly night-time lights, VIIRS-like (NTL4Bolivia)",
                        es="Luces nocturnas mensuales, tipo VIIRS (NTL4Bolivia)"),
    "ntl_viirs_m_rh": dict(folder="viirs-like-monthly-reharmonized", family="viirs", rh=True, monthly=True, n=32,
                           title="Monthly night-time lights, VIIRS-like reharmonized (NTL4Bolivia)",
                           es="Luces nocturnas mensuales, tipo VIIRS rearmonizadas (NTL4Bolivia)"),
}
SCALES = ("map343", "department", "country")
DROPPED = {"mun_name", "dept", "period", "level", "zone", "name"}   # names come from geo/units; period from year, month

# --- aggregation rules, kept only where they reproduce NTL4Bolivia's department values -----------------------------

RULES = [  # (fnmatch pattern, rule); the first match wins
    ("era", "max"), ("viirs_phase", "max"), ("vnl_phase", "max"), ("partial_year", "max"),
    ("n_px", "sum"), ("n_px_all", "sum"), ("n_px_lit*", "sum"), ("n_px_gt63*", "sum"),
    ("pop_wp_2024", "sum"), ("pop_lit*", "sum"),
    ("ntl_sum_lit*", "sum"), ("ntl_sum_gt63*", "sum"), ("ntl_sum*", "sum"),
    ("ntl_mean_litt*", "weighted_mean:n_px_litt"), ("ntl_mean_lit*", "weighted_mean:n_px_lit"),
    ("ntl_mean_gt63*", "weighted_mean:n_px_gt63"),
    ("ntl_mean", "weighted_mean:n_px"), ("ntl_mean_rh", "weighted_mean:n_px"),
    ("ntl_mean_rh_lo", "weighted_mean:n_px"), ("ntl_mean_rh_hi", "weighted_mean:n_px"),
    ("share_lit*", "weighted_mean:n_px"), ("share_gt63*", "weighted_mean:n_px"),
    ("ntl_pw", "weighted_mean:pop_wp_2024"), ("ntl_pw_rh", "weighted_mean:pop_wp_2024"),
    ("ntl_pw_rh_lo", "weighted_mean:pop_wp_2024"), ("ntl_pw_rh_hi", "weighted_mean:pop_wp_2024"),
    ("pop_share_lit", "weighted_mean:pop_wp_2024"),
    ("ntl_min*", "min"), ("ntl_max*", "max"),
]

# --- breaks: which fields each applies to -------------------------------------------------------------------------

QUIET = ["era", "viirs_phase", "vnl_phase", "partial_year", "n_px", "n_px_all", "pop_wp_2024", "flag_*", "fifth",
         "link_*", "adj_2017_*", "obs_none_*", "fire_*", "ine_mun_id", "geo_id", "year", "month"]
LIGHT = ["ntl_*", "ln_ntl_*", "n_px_lit*", "n_px_gt63*", "share_lit*", "share_gt63*", "share_light_*", "pop_lit*",
         "pop_share_lit*", "n_clusters_*", "primacy_*", "moran_i*", "sett_*"]

# --- titles ---------------------------------------------------------------------------------------------------------

TITLES = {  # where the rules of shorten() are not enough (English)
    "sett_pw_gini_tv": "Settlement light p.p. (Gini), yearly pop.",
    "sett_pw_theil_tv": "Settlement light p.p. (Theil T), yearly pop.",
    "ntl_pw_gini_lit_tv": "Gini among people, lit only, yearly pop.",
    "ntl_pw_theil_lit_tv": "Theil T among people, lit only, yearly pop.",
    "ntl_pw_mld_lit_tv": "MLD among people, lit only, yearly pop.",
    "ntl_lpp_gini_lit_tv": "Gini of light per person, lit, yearly pop.",
    "ntl_lpp_theil_lit_tv": "Theil T of light per person, lit, yearly pop.",
    "ntl_lpp_mld_lit_tv": "MLD of light per person, lit, yearly pop.",
    "ntl_pw_atk05_tv": "Atkinson (0.5) among people, yearly pop.",
    "ntl_pw_top10_tv": "Top 10 % share among people, yearly pop.",
    "ntl_pw_top1_tv": "Top 1 % share among people, yearly pop.",
    "ntl_pw_hoover_tv": "Hoover among people, yearly pop.",
    "ntl_pw_theil_tv": "Theil T among people, yearly pop.",
    "ntl_pw_gini_tv": "Gini among people, yearly pop.",
    "ntl_pw_cv_tv": "CV among people, yearly pop.",
    "ntl_lpp_atk05_tv": "Atkinson (0.5), light per person, yearly pop.",
    "ntl_lpp_top10_tv": "Top 10 % share, light per person, yearly pop.",
    "ntl_lpp_top1_tv": "Top 1 % share, light per person, yearly pop.",
    "ntl_pw_rh_rs": "PW mean, on the reconstruction's scale",
    "ntl_pw_rh_ds": "PW mean, on the DMSP scale",
    "ntl_nldi_tv": "Night Light Development Index, yearly pop.",
}


def shorten(name: str) -> str:
    """NTL4Bolivia's English column name, within MAX_TITLE characters."""
    m = re.match(r"^(Lower|Upper) end of the 95 % interval: (.+)$", name)
    if m:
        base = re.sub(r"\s*\([^)]*\)$", "", m[2])
        return f"{base}, 95% {'low' if m[1] == 'Lower' else 'high'}"
    name = name.replace(", on the reconstruction’s scale", ", reconstruction scale")
    name = name.replace(", on the reconstruction's scale", ", reconstruction scale")
    name = name.replace("Inequality between settlements (Gini of their light)", "Gini of light between settlements")
    name = name.replace("Inequality between settlements (Theil T of their light)", "Theil T of light between settlements")
    name = name.replace("Light per person between settlements", "Settlement light per person")
    name = name.replace("Night Light Development Index (NLDI)", "Night Light Development Index")
    name = name.replace(": part within units", ", within units").replace(": part between units", ", between units")
    if len(name) > MAX_TITLE:
        name = name.replace(", yearly people", ", yearly pop.")
    if len(name) > MAX_TITLE:
        name = name.replace(", lit only", ", lit")
    if len(name) > MAX_TITLE:
        name = re.sub(r"\s*\([^)]*\)(?=,|$)", "", name, count=1)
    return name


def shorten_es(name: str) -> str:
    m = re.match(r"^(?:Extremo|Límite) (inferior|superior) del intervalo (?:de|del) 95 ?%: (.+)$", name)
    if m:
        base = re.sub(r"\s*\([^)]*\)$", "", m[2])
        return f"{base}, 95 % {'inf.' if m[1] == 'inferior' else 'sup.'}"
    if len(name) > MAX_TITLE:
        name = name.replace(", población anual", ", pob. anual").replace(", personas de cada año", ", pob. anual")
    if len(name) > MAX_TITLE:
        name = name.replace(", solo lo iluminado", ", iluminado").replace(", solo iluminados", ", iluminados")
    return name


# --- units -------------------------------------------------------------------------------------------------------------

def unit_of(name: str, units: str, entry: dict, family: str) -> str:
    units = (units or "").strip()
    if units:
        return units.replace("share (0-1)", "share (0–1)")
    base = re.sub(r"_rh$", "", name)
    if base.startswith("ln_"):
        return "natural log of " + ("nW/cm²/sr" if family == "viirs" else "DN")
    if base.startswith("flag_") or base in ("partial_year",) or base.startswith("link_identified"):
        return "0/1"
    if base in ("era", "viirs_phase", "vnl_phase", "fifth"):
        return "code"
    if base.startswith(("link_ln", "link_sd", "link_common_sd")):
        return "log points"
    if base.startswith("link_weight"):
        return "weight (0–1)"
    if base.startswith("adj_2017"):
        return "factor"
    if base.startswith("sett_zipf"):
        return "exponent"
    if base.endswith(("_cv", "_cv_tv")) or base == "ntl_cv":
        return "ratio"
    return "index"


# --- helpers -----------------------------------------------------------------------------------------------------------

def read_panel(folder: str, monthly: bool) -> pd.DataFrame:
    path = RAW / folder / ("panel.csv.gz" if monthly else "panel.csv")
    return pd.read_csv(path, dtype={"ine_mun_id": str}, low_memory=False)


def matches(name: str, patterns) -> bool:
    return any(fnmatch.fnmatchcase(name, p) for p in patterns)


def rule_for(name: str) -> str:
    for pattern, rule in RULES:
        if fnmatch.fnmatchcase(name, pattern):
            return rule
    return "none"


def verify_rules(panel: pd.DataFrame, agg: pd.DataFrame, names: list[str], monthly: bool) -> dict[str, str]:
    """The rule of every variable, kept only where it reproduces the published department values."""
    keys = ["year", "month"] if monthly else ["year"]
    units = pd.read_csv(ROOT / "geo" / "units.csv", dtype=str)
    dep_of = units[units["scale"] == "map343"].set_index("geo_id")["department_id"]
    ine_of = units[units["scale"] == "department"].set_index("geo_id")["ine_code"]
    p = panel.assign(_dep=panel["geo_id"].map(dep_of).map(ine_of).astype(int))
    d = agg[agg["level"] == "dept"].assign(_dep=lambda x: x["zone"].astype(int)).set_index(["_dep", *keys])
    out, dropped = {}, []
    for name in names:
        rule = rule_for(name)
        if rule == "none" or name not in d.columns:   # a rule that cannot be checked is not kept
            out[name] = "none"
            continue
        g = p.groupby(["_dep", *keys])
        if rule == "sum":
            got = g[name].sum(min_count=1)
        elif rule in ("min", "max"):
            got = getattr(g[name], rule)()
        else:
            w = rule.split(":", 1)[1]
            ok = p[name].notna() & p[w].notna()
            num = (p[name] * p[w]).where(ok).groupby([p["_dep"], *[p[k] for k in keys]]).sum(min_count=1)
            den = p[w].where(ok).groupby([p["_dep"], *[p[k] for k in keys]]).sum(min_count=1)
            got = num / den
        want = d[name].reindex(got.index)
        a, b = got.to_numpy(dtype=float), want.to_numpy(dtype=float)
        both = ~np.isnan(a) & ~np.isnan(b)
        same_missing = (np.isnan(a) == np.isnan(b)).all()
        close = np.allclose(a[both], b[both], rtol=1e-6, atol=1e-9)
        if same_missing and close:
            out[name] = rule
        else:
            out[name] = "none"
            dropped.append(f"{name} ({rule})")
    if dropped:
        print(f"    rules that do not reproduce the department values (set to none): {', '.join(dropped)}")
    return out


def sdg_geo_id() -> tuple[dict, dict]:
    pkg = json.loads((ROOT / "data" / "sdg" / "datapackage.json").read_text())
    field = next(f for f in pkg["resources"][0]["schema"]["fields"] if f["name"] == "geo_id")
    es = json.loads((ROOT / "site" / "i18n" / "es" / "metadata" / "sdg.json").read_text())["fields"]["geo_id"]
    return field, es


def id_field(scale: str) -> tuple[dict, dict]:
    if scale == "map343":
        return sdg_geo_id()
    if scale == "department":
        return ({"name": "geo_id", "title": "Department ID", "type": "string",
                 "description": "Department geo ID (BO-DD), numbered as in GADM 4.1: it differs from INE's department "
                                "code (La Paz is BO-04 here and 02 in INE).",
                 "geo:role": "id", "constraints": {"required": True, "pattern": r"^BO-\d{2}$"}},
                {"title": "ID del departamento",
                 "description": "Geo ID del departamento (BO-DD), numerado como en GADM 4.1: difiere del código "
                                "departamental del INE (La Paz es BO-04 aquí y 02 en el INE)."})
    return ({"name": "geo_id", "title": "Country ID", "type": "string", "description": "Country geo ID (BO, Bolivia).",
             "geo:role": "id", "constraints": {"required": True, "pattern": "^BO$"}},
            {"title": "ID del país", "description": "Geo ID del país (BO, Bolivia)."})


# --- sources, breaks, notes -------------------------------------------------------------------------------------------

def sources(spec: dict, gdo: str) -> list[dict]:
    ntl = {
        "title": f"Mendez, C. (2026). NTL4Bolivia: The Subnational Nighttime Lights Atlas of Bolivia [Data set "
                 f"{spec['folder']}, version {VERSION}]. Nagoya University. https://doi.org/10.5281/zenodo.24919719",
        "path": "https://doi.org/10.5281/zenodo.24919719", "geo:role": "original",
        "geo:creator": "Carlos Mendez (Nagoya University)", "geo:homepage": "https://quarcs-lab.github.io/ntl4bolivia/",
        "geo:license": dict(CC_BY),
        "geo:attribution": f"Cite NTL4Bolivia and name the statistic (the column) you use: Mendez, C. (2026). "
                           f"NTL4Bolivia: The Subnational Nighttime Lights Atlas of Bolivia [data set "
                           f"{spec['folder']}, version {VERSION}]. Nagoya University. "
                           f"https://doi.org/10.5281/zenodo.24919719"}
    if spec["family"] == "viirs":
        lights = {
            "title": "Cheng, H., Geng, M., Li, X., Li, S., Zhao, M., Lin, C., Wang, J., Gong, P., & Zhou, Y. (2026). A "
                     "temporally consistent global 500 m-resolution monthly VIIRS-like nighttime light dataset "
                     "(1992–2024). Earth System Science Data, 18(5), 3449–3479. Data: "
                     "https://doi.org/10.25442/hku.31321315.v2",
            "path": "https://doi.org/10.5194/essd-18-3449-2026", "geo:role": "original",
            "geo:creator": "Hongquan Cheng, Yuyu Zhou, Xuecao Li and co-authors (The University of Hong Kong)",
            "geo:license": {**CC_BY, "path": "https://doi.org/10.25442/hku.31321315.v2"},
            "geo:attribution": "The VIIRS-like " + ("monthly images" if spec["monthly"] else "annual composites")
                               + " of Cheng et al. (2026), CC BY 4.0 on their HKU Data Hub record "
                                 "(https://doi.org/10.25442/hku.31321315.v2)."}
    else:
        lights = {
            "title": "Chiovelli, G., Michalopoulos, S., Papaioannou, E., & Regan, T. (2026). Illuminating the Global "
                     "South. The Economic Journal, 136(680), 2822–2853. Data: Harmonized Nighttime Lights, 1992–2025, "
                     "https://doi.org/10.5281/zenodo.20558766",
            "path": "https://doi.org/10.1093/ej/ueaf134", "geo:role": "original",
            "geo:creator": "Giorgio Chiovelli, Stelios Michalopoulos, Elias Papaioannou and Tanner Regan",
            "geo:license": {**CC_BY, "path": "https://doi.org/10.5281/zenodo.20558766"},
            "geo:attribution": "The harmonized DMSP-like series (bloomtopcode_fix) of Chiovelli et al. (2026), "
                               "CC BY 4.0 on its Zenodo record (https://doi.org/10.5281/zenodo.20558766)."}
    out = [ntl, lights, {
        "title": "Bondarenko, M., Priyatikanto, R., Tejedor-Garavito, N., Zhang, W., McKeen, T., Cunningham, A., "
                 "Woods, T., Hilton, J., Cihan, D., Nosatiuk, B., Brinkhoff, T., Tatem, A., & Sorichetta, A. (2025). "
                 "Constrained estimates of 2015–2030 total number of people per grid square at a resolution of 3 arc "
                 "seconds (approximately 100 m at the equator), R2025A version v1. WorldPop, University of "
                 "Southampton.",
        "path": "https://doi.org/10.5258/SOTON/WP00839", "geo:role": "intermediary",
        "geo:creator": "WorldPop, University of Southampton", "geo:homepage": "https://www.worldpop.org",
        "geo:license": {**CC_BY, "path": "https://doi.org/10.5258/SOTON/WP00839"},
        "geo:attribution": "The people weight (WorldPop R2025A, 2024) of the people statistics."}, {
        "title": "SDSN Bolivia (2025). Límites Municipales Bolivia 2025 [Shapefile]. https://sdsnbolivia.org/datos-espaciales/",
        "path": "https://sdsnbolivia.org/datos-espaciales/", "geo:role": "intermediary",
        "geo:creator": "SDSN Bolivia, from the Ministerio de Planificación del Desarrollo, the Instituto Nacional de "
                       "Estadística and the Viceministerio de Autonomías",
        "geo:license": {**CC_BY, "title": CC_BY["title"] + " (licensed by SDSN Bolivia)"},
        "geo:attribution": "SDSN Bolivia (2025). Límites Municipales Bolivia 2025 [Archivo shapefile]. "
                           "https://sdsnbolivia.org/datos-espaciales/"}, {
        "title": "Pekel, J.-F., Cottam, A., Gorelick, N., & Belward, A. S. (2016). High-resolution mapping of global "
                 "surface water and its long-term changes. Nature, 540, 418–422 (JRC Global Surface Water, Yearly "
                 "Water Classification History v1.4).",
        "path": "https://doi.org/10.1038/nature20584", "geo:role": "intermediary",
        "geo:creator": "European Commission, Joint Research Centre",
        "geo:license": {"name": "JRC-GSW", "title": "Free to use with attribution (Copernicus programme)",
                        "path": "https://global-surface-water.appspot.com/"},
        "geo:attribution": "The land mask: permanent water of each year left out of the area statistics."}, {
        "title": "Schaaf, C., & Wang, Z. (2021). MCD43A3 MODIS/Terra+Aqua BRDF/Albedo Daily L3 Global 500m V061; "
                 "Didan, K. (2021). MOD13A1 MODIS/Terra Vegetation Indices 16-Day L3 Global 500m V061; Jarvis, A., "
                 "Reuter, H. I., Nelson, A., & Guevara, E. (2008). Hole-filled SRTM for the globe, version 4. NASA "
                 "EOSDIS LP DAAC and CGIAR-CSI.",
        "path": "https://doi.org/10.5067/MODIS/MCD43A3.061", "geo:role": "intermediary",
        "geo:creator": "NASA LP DAAC; CGIAR-CSI",
        "geo:license": {"name": "NASA-EOSDIS", "title": "NASA Earth science data: open, free of restrictions",
                        "path": "https://www.earthdata.nasa.gov/engage/open-data-services-software-policies"},
        "geo:attribution": "The salt-flat mask of the area statistics."}]
    if spec["monthly"]:
        out += [{
            "title": "Elvidge, C. D., Baugh, K., Zhizhin, M., Hsu, F. C., & Ghosh, T. (2017). VIIRS night-time "
                     "lights. International Journal of Remote Sensing, 38(21), 5860–5879 (the monthly composites' "
                     "cloud-free coverage, band cf_cvg).",
            "path": "https://doi.org/10.1080/01431161.2017.1342050", "geo:role": "intermediary",
            "geo:creator": "Earth Observation Group, Payne Institute, Colorado School of Mines",
            "geo:license": {"name": "EOG", "title": "Free to use with attribution",
                            "path": "https://eogdata.mines.edu/products/vnl/"},
            "geo:attribution": "The cloud flags (obs_none_share, flag_obs_gap)."}, {
            "title": "Giglio, L., Schroeder, W., & Justice, C. O. (2016). The collection 6 MODIS active fire detection "
                     "algorithm and fire products. Remote Sensing of Environment, 178, 31–41 (NASA FIRMS).",
            "path": "https://doi.org/10.1016/j.rse.2016.02.054", "geo:role": "intermediary",
            "geo:creator": "NASA FIRMS",
            "geo:license": {"name": "NASA-EOSDIS", "title": "NASA Earth science data: open, free of restrictions",
                            "path": "https://www.earthdata.nasa.gov/engage/open-data-services-software-policies"},
            "geo:attribution": "The fire flags (fire_share, flag_fire)."}]
    else:
        out.append({
            "title": "Instituto Nacional de Estadística (INE). Censos Nacionales de Población y Vivienda 1992, 2001, "
                     "2012 and 2024. La Paz: INE.",
            "path": "https://www.ine.gob.bo/", "geo:role": "intermediary",
            "geo:creator": "Instituto Nacional de Estadística de Bolivia",
            "geo:license": {"name": "INE", "title": "Public data (cite INE)", "path": "https://www.ine.gob.bo/"},
            "geo:attribution": "The census population behind ntl_pc_census (light per person), interpolated between "
                               "censuses."})
    out.append({
        "title": "Gorelick, N., Hancher, M., Dixon, M., Ilyushchenko, S., Thau, D., & Moore, R. (2017). Google Earth "
                 "Engine: Planetary-scale geospatial analysis for everyone. Remote Sensing of Environment, 202, 18–27.",
        "path": "https://doi.org/10.1016/j.rse.2017.06.031", "geo:role": "intermediary",
        "geo:creator": "Google",
        "geo:license": {"name": "GEE-ToS", "title": "Google Earth Engine Terms of Service",
                        "path": "https://earthengine.google.com/terms/"},
        "geo:attribution": "Processing: the zonal statistics were computed in Google Earth Engine."})
    return out


STEP_RH = {
    "viirs": "corrected by a per-pixel offset (c0), which reduces the step without removing it: the median change in "
             "log mean light from 2016 to 2017 in the darkest two fifths of units falls from 0.47 and 0.44 to 0.33 "
             "and 0.28, against about 0.05 in other years, so compare years on one side of 2017",
    "dmsp": "corrected by a factor per unit and family (adj_2017_mean, adj_2017_pw), which reduces the step without "
            "removing it: the median change in log mean light from 2016 to 2017 in the darkest fifth of units falls "
            "from 0.44 to 0.17, against 0.02 from 2017 to 2018, so compare years on one side of 2017",
}


def breaks(gdo: str, spec: dict, names: list[str], entries: dict) -> list[dict]:
    """The breaks of a dataset (NTL4Bolivia's README and DATA_GUIDE §8)."""
    light = [n for n in names if matches(n, LIGHT)]
    rescaled = [n for n in light if (entries.get(n, {}).get("x") or {}).get("kind") == "level"
                or re.match(r"^(ln_)?ntl_(mean|pw|sum|min|max|p\d\d|pw_p\d\d|sd|pw_sd|pc_census)(_lit|_litt|_gt63)?_rh"
                            r"(_lo|_hi|_rs|_ds)?$", n)]
    if spec["monthly"]:
        seam_at, step_at = ["2012-03", "2012-04"], ["2016-12", "2017-01"]
        eras = "era 1 (reconstructed from DMSP, April 1992 – March 2012) and era 2 (VIIRS, from April 2012)"
    elif spec["family"] == "viirs":
        seam_at, step_at = [2011, 2012], [2016, 2017]
        eras = "era 1 (reconstructed from DMSP, 1992–2011) and era 2 (VIIRS, 2012–2024)"
    else:
        seam_at, step_at = [2013, 2014], [2016, 2017]
        eras = "era 1 (DMSP-OLS, 1992–2013) and era 2 (derived from VIIRS, 2014–2024)"
    out = []
    if not spec["rh"]:
        out.append({"kind": "seam", "between": seam_at, "label": f"Satellite seam between {eras}",
                    "description": "a change across it mixes growth with the change of satellite, so compare periods "
                                   f"within one era, or use {gdo}_rh",
                    "fields": LIGHT})
    elif spec["monthly"]:
        out.append({"kind": "seam", "between": seam_at,
                    "label": f"Satellite seam between {eras}, reduced by the links but not removed",
                    "description": "in the second to fourth fifths of brightness a seam of the other sign remains, so "
                                   "compare months within one era",
                    "fields": LIGHT})
    else:
        out.append({"kind": "seam", "between": seam_at, "adjusted": True,
                    "label": f"Satellite seam between {eras}, reharmonized (era 1 rescaled unit by unit by an "
                             "estimated link)",
                    "description": "the links are estimates, so carry the 95% intervals of era 1 (_lo, _hi); the "
                                   "statistics other than the plain and PW means were linked, not tested",
                    "fields": rescaled})
        out.append({"kind": "seam", "between": seam_at,
                    "label": f"Satellite seam between {eras}, for the statistics a link does not rescale",
                    "description": "inequality statistics, shares and counts are computed on each era's own images, so "
                                   "compare them within one era",
                    "fields": [n for n in light if n not in rescaled]})
        if spec["family"] == "viirs":
            out.append({"kind": "seam", "between": seam_at,
                        "label": "Residual seam of the PW mean in the darkest fifth of units",
                        "description": "+0.54 log points across the seam (NTL4Bolivia's continuity check C1 fails "
                                       "for ntl_pw_rh)",
                        "fields": [n for n in ("ntl_pw_rh", "ntl_pw_rh_lo", "ntl_pw_rh_hi", "ntl_pw_rh_rs",
                                               "ln_ntl_pw_rh") if n in names]})
    step = {"kind": "step", "between": step_at, "label": "Step in January 2017 (the source's VIIRS input changed)",
            "description": "dim units step up most", "fields": LIGHT}
    if spec["rh"] and not spec["monthly"]:
        # NTL4Bolivia corrects it (QUALITY L06), but the dim fifths still step up (measured on the panels of 2.2),
        # so the step warns as in the monthly dataset
        step.update(label="Step in January 2017 (the source's VIIRS input changed), reduced by NTL4Bolivia's "
                          "correction but not removed",
                    description=STEP_RH[spec["family"]])
    elif spec["rh"]:
        step["description"] = "the offset subtracted from every pixel from January 2017 reduces the step of the dim " \
                              "fifths but does not remove it"
    out.append(step)
    if spec["family"] == "viirs" and not spec["monthly"]:
        out.append({"kind": "partial", "periods": [1992, 2012],
                    "label": "Nine-month years (1992 and 2012 cover April to December only, partial_year)",
                    "description": "use 1993 and 2013 as endpoints", "fields": LIGHT})
    if spec["monthly"]:
        out.append({"kind": "partial", "periods": [f"2012-{m:02d}" for m in range(4, 13)],
                    "label": "The first VIIRS months (April to December 2012, flag_viirs_2012) sit low against the "
                             "VIIRS era's trend",
                    "description": "do not use them as a base month", "fields": LIGHT})
    for b in out:
        b["fields"] = [p for p in b["fields"] if any(fnmatch.fnmatchcase(n, p) for n in names)]
    return out


def notes(gdo: str, spec: dict, panel: pd.DataFrame, head: str) -> list[str]:
    mean, pw = (f"ntl_mean{'_rh' if spec['rh'] else ''}", f"ntl_pw{'_rh' if spec['rh'] else ''}")
    zero = lambda c: f"{(panel[c] == 0).mean() * 100:.1f} %"
    what = "unit-months" if spec["monthly"] else "unit-years"
    docs = f"{REPO}/tree/v{VERSION}/datasets/{spec['folder']}"
    out = [
        f"From NTL4Bolivia {VERSION}, the Subnational Nighttime Lights Atlas of Bolivia ({REPO}; dataset "
        f"`{spec['folder']}`). NTL4Bolivia computes its statistics on SDSN Bolivia's 2025 municipal map: the same 343 "
        "units and the same geometry as map343 (its boundary file is byte-identical to geo/boundaries/map343.geojson), "
        "so the panel joins every map343 dataset, such as the SDG Atlas 2026, on geo_id.",
        "`ine_mun_id` is INE's 2024 code (geo/units `ine_code_2024`). Seven municipalities of Omasuyos (La Paz) and "
        "Ñuflo de Chávez (Santa Cruz) were renumbered between the code list of the SDG Atlas 2026 (`ine_code`) and "
        "the 2024 census: link other tables by geo_id, or say which list a code comes from "
        "(`geo.link(table, \"map343\", on=..., key=\"ine_code_2024\")`).",
        "The department and country files are NTL4Bolivia's own zonal statistics of each department and of Bolivia "
        "(every pixel whose centre lies in it), not averages of the municipalities. They include statistics no rule "
        "can aggregate (the inequality indices) and the split of the Theil and MLD indices into the part within "
        "municipalities and the part between them (`*_within`, `*_between`). `geo.aggregate()` returns these "
        "published values when it is given the dataset's own municipal values; `published=False` computes them from "
        "the municipalities by the aggregation rules instead.",
        f"Breaks in the series: `geo.breaks(\"{gdo}\")` lists them (the seam between the satellite eras, the step of "
        "January 2017" + (", the nine-month years 1992 and 2012" if spec["family"] == "viirs" and not spec["monthly"]
                          else "") + (", the first VIIRS months" if spec["monthly"] else "") +
        "), and the functions that compare periods (geo.change, geo.map, the convergence, dynamics and inequality "
        "functions) warn when a comparison crosses one.",
        f"Zeros: `{mean}` is 0 in {zero(mean)} of {what} and `{pw}` in {zero(pw)}. The logs (`ln_{mean}`, "
        f"`ln_{pw}`) are missing where the value is 0 (a pure log, no constant added): say how many units a growth "
        "rate uses.",
        "The people weight is WorldPop R2025A of 2024, fixed for all periods: a people statistic (the PW mean and "
        "its percentiles) moves only with light, never with where people live"
        + (" (the `_tv` inequality statistics, 2015–2024 only, use each year's WorldPop)." if not spec["monthly"]
           else "."),
        "The wide files (GeoPackage, GeoJSON), the website's interactive map and GeoLibre carry only the headline "
        f"statistics and their logs ({', '.join('`' + v + '`' for v in head)}); the long files (CSV, Parquet, Stata) "
        f"carry all {spec['n']} statistics, the flags and the identifiers.",
        f"NTL4Bolivia's documentation of this dataset: {docs} (README; DATA_GUIDE §7, every statistic, and §8, the "
        "caveats; METHODS; INEQUALITY; QUALITY).",
    ]
    if spec["rh"]:
        out.append("Each unit's links (their estimate, uncertainty, prior and the fifth of brightness used) are in "
                   f"NTL4Bolivia's data/links.csv ({docs}/data/links.csv), not republished here; the panel carries "
                   "each unit's link columns (`link_*`).")
    if spec["monthly"]:
        out.append("Monthly data: one row per unit, year and month, April 1992 to December 2024 (`year`, `month`). "
                   "Light has a seasonal cycle: compare a month with the same month of another year, or take yearly "
                   "means with `geo.annual()`. Flags mark cloudy months (`flag_obs_gap`), fires (`flag_fire`), "
                   "repeated reconstructed months (`flag_repeat_months`) and the first VIIRS months "
                   "(`flag_viirs_2012`). The municipal CSV is published gzipped (`.csv.gz`) and its Stata file zipped "
                   "(`.dta.zip`, `xtset unit_id ym`).")
    return out


# --- the datapackage -----------------------------------------------------------------------------------------------

def field_type(series: pd.Series, declared: str) -> str:
    if declared == "string":
        return "string"
    if declared == "integer" and series.notna().all() and pd.api.types.is_integer_dtype(series):
        return "integer"
    return "number"


def build(gdo: str) -> tuple[dict, dict]:
    spec = DATASETS[gdo]
    folder, monthly = spec["folder"], spec["monthly"]
    print(f"  {gdo} ({folder})")
    panel = read_panel(folder, monthly)
    agg = pd.read_csv(RAW / folder / "aggregates.csv", dtype={"zone": str}, low_memory=False)
    var = pd.read_csv(RAW / folder / "variables.csv", dtype=str).fillna("")
    dic = json.loads((RAW / folder / "dictionary.json").read_text(encoding="utf-8"))
    entries = {c["v"]: c for c in dic["aggregates"]}
    entries.update({c["v"]: c for c in dic["panel"]})
    defs = {}
    for _, r in var.iterrows():
        if r["file"] in ("data/aggregates.csv", "data/panel.csv"):
            defs.setdefault(r["variable"], r) if r["file"] == "data/aggregates.csv" else defs.__setitem__(r["variable"], r)
    times = ["year", "month"] if monthly else ["year"]
    rh = "_rh" if spec["rh"] else ""
    head = [f"ntl_mean{rh}", f"ntl_pw{rh}", f"ln_ntl_mean{rh}", f"ln_ntl_pw{rh}"]

    panel_vars = [c for c in panel.columns if c not in DROPPED and c not in ("geo_id", *times, "ine_mun_id")]
    agg_vars = [c for c in agg.columns if c not in DROPPED and c not in times]
    logs = [c for c in panel_vars if c.startswith("ln_")]
    top_vars = agg_vars + [c for c in logs if c not in agg_vars]
    rules = verify_rules(panel, agg, sorted(set(panel_vars) | set(top_vars)), monthly)

    es_fields: dict[str, dict] = {}
    titles_seen: dict[str, str] = {}

    def text_field(name: str, frame: pd.DataFrame) -> dict:
        e, r = entries.get(name, {}), defs.get(name)
        if r is None:
            raise SystemExit(f"{gdo}: no definition of {name} in variables.csv")
        base = re.sub(r"_rh$", "", name)
        title = TITLES.get(base) or shorten(e.get("en", {}).get("name") or r["label"])
        if len(title) > MAX_TITLE:
            PROBLEMS.append(f"{gdo}: title of {name} is {len(title)} characters: {title!r}; add it to TITLES")
        if title in titles_seen and titles_seen[title] != name:
            raise SystemExit(f"{gdo}: {name} and {titles_seen[title]} share the title {title!r}")
        titles_seen[title] = name
        f = {"name": name, "title": title, "type": field_type(frame[name], r["type"]),
             "description": r["definition"] or r["label"],
             "geo:unit": unit_of(name, r["units"], e, spec["family"]),
             "geo:aggregation": rules.get(name, "none"), "geo:source": "NTL4Bolivia"}
        es = e.get("es") or {}
        if es:
            desc = es.get("plain", "")
            if es.get("caveat"):
                desc = f"{desc} {es['caveat']}".strip()
            es_fields[name] = {"title": shorten_es(es.get("name", "")), "description": desc}
        return f

    def time_fields() -> list[dict]:
        out = []
        for t in times:
            r, e = defs[t], entries.get(t, {})
            f = {"name": t, "title": "Year" if t == "year" else "Month", "type": "integer",
                 "description": r["definition"], "geo:role": "time", "constraints": {"required": True}}
            if t == "month":
                f["constraints"].update(minimum=1, maximum=12)
            out.append(f)
            es = e.get("es") or {}
            es_fields[t] = {"title": "Año" if t == "year" else "Mes", "description": es.get("plain", "")}
        return out

    resources = []
    for scale in SCALES:
        idf, id_es = id_field(scale)
        es_fields.setdefault("geo_id", id_es) if scale == "map343" else None
        fields = [dict(idf), *time_fields()]
        if scale == "map343":
            frame = panel
            r = defs["ine_mun_id"]
            fields.append({"name": "ine_mun_id", "title": "INE municipality code (2024)", "type": "string",
                           "description": r["definition"] + " It equals geo/units `ine_code_2024`; seven units differ "
                                                            "from the code list of the SDG Atlas 2026 (`ine_code`).",
                           "geo:role": "source_key", "geo:units_column": "ine_code_2024", "geo:source": "NTL4Bolivia",
                           "constraints": {"required": True, "pattern": r"^\d{6}$"}})
            es_fields["ine_mun_id"] = {"title": "Código municipal del INE (2024)",
                                       "description": "Código municipal del INE de 2024 (geo/units `ine_code_2024`); "
                                                      "siete unidades difieren de la lista de códigos del Atlas de "
                                                      "los ODS 2026 (`ine_code`)."}
            names = panel_vars
        else:
            frame = agg.copy()
            for c in logs:
                src = c[3:]
                frame[c] = np.log(frame[src].where(frame[src] > 0))
            names = top_vars
        fields += [text_field(n, frame) for n in names]
        path = f"data/{gdo}/{scale}/{gdo}.csv" + (".gz" if monthly and scale == "map343" else "")
        res = {"name": f"{gdo}-{scale}", "path": f"{RAW_URL}/{path}", "format": "csv",
               "mediatype": "text/csv", "encoding": "utf-8", "geo:scale": scale}
        if monthly and scale == "map343":
            res.update(compression="gz", **{"geo:compress": True})
        res.update({"geo:path": path, "geo:parquet": f"data/{gdo}/{scale}/{gdo}.parquet",
                    "geo:source_geometry": {
                        "map343": "NTL4Bolivia's zonal statistics on SDSN Bolivia's 2025 municipal map (a pixel belongs "
                                  "to the unit that contains its centre), the geometry of map343; linked by geo_id",
                        "department": "NTL4Bolivia's zonal statistics of each department (every pixel whose centre "
                                      "lies in it), not averages of its municipalities; linked by INE department code",
                        "country": "NTL4Bolivia's zonal statistics of Bolivia (every pixel whose centre lies in it)"}[scale],
                    "schema": {"primaryKey": ["geo_id", *times], "fields": fields}})
        resources.append(res)

    names_all = sorted({f["name"] for r in resources for f in r["schema"]["fields"]})
    unclassified = [n for n in names_all if not matches(n, LIGHT) and not matches(n, QUIET)]
    if unclassified:
        raise SystemExit(f"{gdo}: fields neither light nor quiet for the breaks: {unclassified}")
    first, last = ("2013-12", "2024-12") if monthly else ((2013, 2024) if spec["family"] == "viirs" else (2014, 2024))
    lights = "Cheng et al. (2026)" if spec["family"] == "viirs" else "Chiovelli et al. (2026)"
    kind = "VIIRS-like" if spec["family"] == "viirs" else "DMSP-like"
    when = "every month from April 1992 to December 2024" if monthly else "every year from 1992 to 2024"
    eras = {("viirs", False): "reconstructed from DMSP, 1992–2011; VIIRS, 2012–2024",
            ("viirs", True): "reconstructed from DMSP, April 1992 – March 2012; VIIRS, from April 2012",
            ("dmsp", False): "DMSP-OLS, 1992–2013; derived from VIIRS, 2014–2024"}[(spec["family"], monthly)]
    if spec["rh"]:
        series = ("The reharmonized series: era 1 is rescaled unit by unit by a link estimated where the eras meet "
                  f"({eras}), so that a change across the seam is measured on one scale; the era-1 values of the "
                  "plain and PW means carry 95% intervals.")
    else:
        series = (f"The original series, as the source gives it: its two satellite eras ({eras}) meet at a seam, so "
                  "compare periods within one era.")
    description = (f"Night-time lights for Bolivia's 343 municipalities and indigenous territories, {when}: "
                   f"{spec['n']} zonal statistics of the {kind} light of {lights}, from NTL4Bolivia, the Subnational "
                   f"Nighttime Lights Atlas of Bolivia (version {VERSION}). They describe the light over each unit's "
                   "land (the plain mean, the total, percentiles, the lit share, ...), where its people live (the "
                   "population-weighted mean, the light of the median resident, ...) and how unequal the light is "
                   f"inside it. {series} The departments and Bolivia have their own exact values.")
    pkg = {
        "name": gdo, "title": spec["title"], "description": description, "version": VERSION,
        "licenses": [dict(CC_BY)], "sources": sources(spec, gdo), "geo:categories": ["Economy"],
        "geo:notes": notes(gdo, spec, panel, head),
        "geo:notebooks": NOTEBOOKS.get(gdo, NOTEBOOKS["*"]),
        "geo:updated": UPDATED,
        "geo:wide": head,
        "geo:breaks": breaks(gdo, spec, names_all, entries),
        "geo:map": {"variable": f"ntl_mean{rh}", "year": last, "panels": [first, last], "classify": "log"},
        "resources": resources,
    }
    es = {"title": spec["es"], "fields": es_fields}
    missing_es = [n for n in names_all if n not in es_fields or not es_fields[n].get("title")]
    if missing_es:
        raise SystemExit(f"{gdo}: no Spanish text for {missing_es}")
    return pkg, es


def dump(obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="only report what would change")
    args = ap.parse_args()
    changed = []
    for gdo in DATASETS:
        pkg, es = build(gdo)
        targets = {ROOT / "data" / gdo / "datapackage.json": pkg,
                   ROOT / "site" / "i18n" / "es" / "metadata" / f"{gdo}.json": es}
        for path, obj in targets.items():
            if path.name == "datapackage.json" and path.is_file():
                old = json.loads(path.read_text())
                # keep what the build writes (coverage, the wide and Stata paths)
                for r_new in obj["resources"]:
                    r_old = next((r for r in old.get("resources", []) if r["name"] == r_new["name"]), {})
                    for k, v in r_old.items():
                        if k not in r_new and k.startswith("geo:"):
                            r_new[k] = v
                    order = [k for k in r_old if k in r_new] + [k for k in r_new if k not in r_old]
                    r_new_sorted = {k: r_new[k] for k in order}
                    r_new.clear()
                    r_new.update(r_new_sorted)
            text = dump(obj)
            if not path.is_file() or path.read_text() != text:
                changed.append(str(path.relative_to(ROOT)))
                if not args.check:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(text)
    if PROBLEMS:
        sys.exit("\n".join(PROBLEMS))
    index_path = ROOT / "data" / "index.json"
    index = json.loads(index_path.read_text())
    datasets = [d for d in index["datasets"] if d != "ntl"]
    at = datasets.index("pop") + 1 if "pop" in datasets else len(datasets)
    datasets = datasets[:at] + [d for d in DATASETS if d not in datasets] + datasets[at:]
    new_index = {**index, "datasets": datasets,
                 "retired": {**index.get("retired", {}), "ntl": {"replaced_by": "ntl_viirs", "ref": "v0.9.2"}}}
    if dump(new_index) != index_path.read_text():
        changed.append("data/index.json")
        if not args.check:
            index_path.write_text(dump(new_index))
    print(("would change: " if args.check else "wrote: ") + (", ".join(changed) or "nothing"))
    if args.check and changed:
        sys.exit(1)


if __name__ == "__main__":
    main()
