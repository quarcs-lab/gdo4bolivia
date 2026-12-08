"""NTL4Bolivia, the Subnational Nighttime Lights Atlas of Bolivia: raw/ntl4bolivia -> data/ntl_*.

Six datasets (``DATASETS`` in scripts/copy_ntl4bolivia.py), each on map343 (the municipalities) and with NTL4Bolivia's
own department and country values. The metadata (``data/<id>/datapackage.json``) is written by
scripts/ntl4bolivia_metadata.py from NTL4Bolivia's dictionary; this builder checks the raw copy against its manifest,
links the units by geo_id (NTL4Bolivia uses the observatory's map343 geometry and geo IDs) and the departments by INE
code, derives the departments' and Bolivia's logs, and publishes.
"""

import importlib.util
from functools import partial

import numpy as np
import pandas as pd

from geo4bolivia import metadata, store
from geo4bolivia.build.common import ids_from_units, publish, write_docs

SCALE = "map343"
RAW = "raw/ntl4bolivia"
FOLDERS = {
    "ntl_viirs": "viirs-like-original",
    "ntl_viirs_rh": "viirs-like-reharmonized",
    "ntl_dmsp": "dmsp-like-original",
    "ntl_dmsp_rh": "dmsp-like-reharmonized",
    "ntl_viirs_m": "viirs-like-monthly-original",
    "ntl_viirs_m_rh": "viirs-like-monthly-reharmonized",
}
MONTHLY = {"ntl_viirs_m", "ntl_viirs_m_rh"}


def _check_manifest() -> None:
    path = store.repo_root() / "scripts" / "copy_ntl4bolivia.py"
    spec = importlib.util.spec_from_file_location("copy_ntl4bolivia", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    problems = module.check()
    if problems:
        raise ValueError("raw/ntl4bolivia does not match its manifest:\n- " + "\n- ".join(problems))


def _fields(dataset: str, scale: str) -> list[str]:
    return [f["name"] for f in metadata.fields(dataset, scale)]


def build(dataset: str) -> None:
    _check_manifest()
    root = store.repo_root()
    folder = root / RAW / FOLDERS[dataset]
    monthly = dataset in MONTHLY
    times = ["year", "month"] if monthly else ["year"]

    # the municipalities: NTL4Bolivia's units are map343's, with the same geo IDs and names
    panel = pd.read_csv(folder / ("panel.csv.gz" if monthly else "panel.csv"), dtype={"ine_mun_id": str},
                        low_memory=False)
    units = pd.read_csv(root / "geo" / "units.csv", dtype=str)
    ours = units[units["scale"] == SCALE].set_index("geo_id")
    names = panel.drop_duplicates("geo_id").set_index("geo_id")["mun_name"]
    if set(names.index) != set(ours.index):
        raise ValueError(f"{dataset}: NTL4Bolivia's units are not map343's")
    differ = names[names != ours.loc[names.index, "name"]]
    if len(differ):
        raise ValueError(f"{dataset}: names differ from map343's: {differ.head().to_dict()}")
    expected = [f for f in _fields(dataset, SCALE)]
    extra = sorted(set(panel.columns) - set(expected) - {"mun_name", "dept", "period"})
    if extra:
        raise ValueError(f"{dataset}: columns not in the metadata: {extra} (rerun scripts/ntl4bolivia_metadata.py)")
    publish(dataset, SCALE, panel)

    # the departments and Bolivia: NTL4Bolivia's own zonal statistics, linked by INE department code
    agg = pd.read_csv(folder / "aggregates.csv", dtype={"zone": str}, low_memory=False)
    by_ine = ids_from_units("department", "ine_code")
    for scale, level in (("department", "dept"), ("country", "nation")):
        part = agg[agg["level"] == level].copy()
        if scale == "department":
            part["geo_id"] = part["zone"].str.zfill(2).map(by_ine)
            if part["geo_id"].isna().any() or part["geo_id"].nunique() != 9:
                raise ValueError(f"{dataset}: the departments do not link by INE code")
        else:
            part["geo_id"] = "BO"
        if part.duplicated(["geo_id", *times]).any():
            raise ValueError(f"{dataset}[{scale}]: more than one row per unit and period")
        for name in _fields(dataset, scale):
            if name.startswith("ln_") and name not in part.columns:
                value = part[name[3:]]
                part[name] = np.log(value.where(value > 0))
        publish(dataset, scale, part)
    write_docs(dataset)


BUILDERS = {dataset: partial(build, dataset) for dataset in FOLDERS}
