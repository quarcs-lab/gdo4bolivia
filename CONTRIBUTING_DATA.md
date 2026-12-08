# Adding data

Every dataset is a **panel**: one row per spatial unit (`geo_id`) and `year` (and `month`, for [monthly data](#monthly-data)), with one column per variable. Each dataset has a folder of its own, `data/<dataset>/`: its Frictionless datapackage (`datapackage.json`, the metadata), a generated `README.md`, and one subfolder per map or scale with the panel (`data/<dataset>/<scale>/<dataset>.csv` and `.parquet`). Datasets are regenerated from untouched originals in `raw/` by `uv run geo4bolivia build`, which runs the builders in [`builders/`](builders/). How the pieces fit together is explained in [`docs/data-infrastructure.md`](docs/data-infrastructure.md).

The `geo4bolivia` command and the helpers the builders use come from the Python package, which lives in its own repository ([quarcs-lab/geo4bolivia](https://github.com/quarcs-lab/geo4bolivia)) and is installed here by `uv sync`. Adding data changes this repository only: the originals, the metadata and a builder.

> To build an indicator for your own analysis (in Colab, without contributing it), you need none of this. Use `geo.link()`, `geo.zonal()`, `geo.combine()` and `geo.save()`, described in [section 6 of the guide](docs/data-infrastructure.md#6-building-your-own-indicators-with-the-package).

## Add a dataset at an existing scale

1. **Put the originals in `raw/<dataset>/`** and list them in `raw/README.md`. Never edit them. If something must be fixed, fix it in the builder, so the fix is documented and reproducible.
2. **Describe it in `data/<dataset>/datapackage.json`.** Copy an existing package (e.g. `data/pop/datapackage.json`), or the one `geo.save()` writes, and edit:
   - `name`, `title`, `description`, `geo:categories`, `geo:notes`, `geo:updated`
   - `licenses`: the license of the published files. CC BY 4.0 (`LICENSE-DATA`), unless a source requires otherwise
   - `sources`: one entry per source with its full citation in APA (`title`, `path`) and `geo:role` (`original` or `intermediary`). The dataset's citations list the `original` sources first, then the observatory (`citation` in `project.yaml`), then the others, the boundaries included. Add `geo:creator`, `geo:homepage`, `geo:license` (`{name, title, path}`, the source's own license) and `geo:attribution` (the credit sentence it asks for)
   - `geo:map`: the headline map of the website, `{"variable": ..., "year": ...}` (add `"classify": "log"` for very skewed variables, and `"panels"` for two periods side by side; [below](#the-headline-map-geomap))
   - optionally `geo:wide` (the variables of the wide files, for [large datasets](#large-datasets-compressed-files-and-geowide)) and `geo:breaks` (where the series changes source, [below](#breaks-in-a-series))
   - one resource per scale with:
     - `path`: the public URL, `https://raw.githubusercontent.com/<repository>/main/<geo:path>`
     - `geo:scale` and `geo:period` (`[first, last]` year; the build rewrites it from the data, with `geo:years` and `geo:units`)
     - `geo:path` and `geo:parquet`: `data/<dataset>/<scale>/<dataset>.csv` and `.parquet`
     - a second resource at a coarser scale only when the source publishes its own values there ([below](#values-a-source-publishes-at-coarser-scales))
   - `schema.fields`, in output column order:
     - `geo_id`, with role `id` and the scale's ID pattern
     - `year`, with role `time` (and `month`, also with role `time`, for monthly data)
     - optionally the original key, with role `source_key` and `geo:units_column` naming the matching column of `geo/units.csv`
     - every field, keys included, with a `title` (a readable label for plots) and a `description` that says how it was built (definition, unit, source, year)
     - the variables, also with `geo:unit`, `geo:source` and `geo:aggregation`
     - for values stored at nominal years (e.g. an atlas's initial and final periods), `geo:reference_years` with the actual years behind each stored year (see `data/sdg01/datapackage.json`)

   Then add the dataset id to `data/index.json`.
3. **Write a builder.** Copy the package's template, `geo4bolivia.build._template` ([source](https://github.com/quarcs-lab/geo4bolivia/blob/main/src/geo4bolivia/build/_template.py)), to `builders/<dataset>.py`:
   ```bash
   cp "$(uv run python -c 'import geo4bolivia.build._template as t; print(t.__file__)')" builders/<dataset>.py
   ```
   It reads the raw file, maps its key to `geo_id`, and calls `publish()` and `write_docs()`:
   - map a source code with `ids_from_units(scale, "<units column>")`
   - map names with `geo4bolivia.link(df, scale, on=...)`
   - import the package by its name (`from geo4bolivia import store`, `from geo4bolivia.build.common import ids_from_units, publish, write_docs`) and another builder of the folder relatively (`from .geo import link_ds4bolivia_polygons`)

   Register the builder in `DATASETS` in `builders/__init__.py`: import the module (`from . import <dataset>`) and add `"<dataset>": <dataset>.build`.
4. **Build and check:**
   ```bash
   uv run geo4bolivia build <dataset>
   uv run geo4bolivia validate <dataset>
   uv run pytest
   ```
   `publish()` writes the columns in schema order with schema types. `write_docs()` writes the wide files (`data/<dataset>/<scale>/<dataset>_wide.gpkg` and `.geojson`: one row per unit, a column per variable and year, with boundaries) and the Stata file (`data/<dataset>/<scale>/<dataset>.dta`: the panel with names, labels and notes, declared as a panel; from each field's `title` and `description`, so write them well) and generates `data/<dataset>/README.md`. `validate` reports any mismatch between the data, the metadata and `geo/`, and `pytest` fails when a dataset listed in `data/index.json` has no builder.

   Then look at the result the two ways users will load it. With the package (inside this repository it reads the local files, so it shows what you just built), here for `pop`:
   ```python
   !pip install -q geo4bolivia
   import geo4bolivia as geo

   print(geo.dictionary("pop"))                 # the variables, as the metadata describe them
   geo.map("pop", "pop_density", year=2020)     # the published values on a map
   ```
   [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/quarcs-lab/gdo4bolivia/blob/main/notebooks/docs/contributing-data/box-1.ipynb)

   And by plain URL, once the files are pushed:
   ```python
   import pandas as pd
   import plotly.express as px

   BASE = "https://raw.githubusercontent.com/quarcs-lab/gdo4bolivia/main/"
   df = pd.read_csv(BASE + "data/pop/map339/pop.csv")
   px.histogram(df[df.year == 2020], x="pop_density", title="Population density, 2020")
   ```
   [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/quarcs-lab/gdo4bolivia/blob/main/notebooks/docs/contributing-data/box-2.ipynb)
5. **Optional: add it to the website.** The `create-indicator-website` skill (`.claude/skills/`) does this end to end. By hand:
   - render the headline map and the card with `uv run python scripts/indicator_map.py <dataset>`
   - add an `indicator` entry to `CONTENT_REGISTRY` in `site/src/content.js` (copy an existing one), with every field, the four code tabs and the questions for the AI Notebook (`aiPrompts`), and its Spanish in `site/i18n/es/`
   - check it with `node site/indicators-check.mjs`, then preview it with `npm run --prefix site preview`

   Every indicator has the same card, page, Database row and AI Notebook: [docs/indicator-anatomy.md](docs/indicator-anatomy.md) specifies each element, its order and where it comes from, and the site build stops when an indicator misses a piece.

   The page reads the variables, sources and licenses from the metadata; the build writes its JSON-LD `Dataset` (without download URLs), its interactive-map data and its search entry.

### Aggregation rules (`geo:aggregation`)

| Rule | Use for | Example |
| --- | --- | --- |
| `sum` | counts and totals that add up across units | population, GDP, zonal sums of lights (`ntl_sum`) |
| `weighted_mean:<field>` | rates and averages, weighted by another field of the dataset, or of the dataset that the package property `geo:weights` names | a poverty rate weighted by a `pop` field; the SDG indicators, weighted by `population` from `sdg`; the mean light `ntl_mean`, weighted by its land pixels `n_px` |
| `mean`, `min`, `max` | unweighted summaries (use with care) | the brightest pixel, `ntl_max` |
| `none` | values that cannot be aggregated without extra data | logs, HP trends, inequality indices, per-capita values without population |

`geo.aggregate()` and `geo.combine()` use these rules to move data up the hierarchy. `aggregate()` raises an error for `none` variables requested explicitly and otherwise leaves them out with a warning; `combine()` drops them with a warning. An explicit rule (`rules=`) keeps them. When the source publishes its own values at the target scale, `aggregate()` returns those instead (next section). Check a rule against such values where they exist: `scripts/ntl4bolivia_metadata.py` kept a rule for a night-time light statistic only when it reproduced NTL4Bolivia's department values from the municipal ones, and set the others to `none`.

## Special cases

### Values a source publishes at coarser scales

Some sources compute their statistics for the departments and the country themselves, from the pixels, not from the municipalities: NTL4Bolivia does, so a department's Gini index of light, which no rule can aggregate, exists. Publish such values as resources of the same dataset at those scales, `data/<dataset>/department/` and `data/<dataset>/country/`, as `builders/ntl4bolivia.py` does:

- add one resource per scale to the datapackage (`geo:scale` `"department"`, its paths, its own `schema`, and a `geo:source_geometry` saying what the values were computed on). Its fields may differ from the finest scale's: a field that exists only at the coarser scales (NTL4Bolivia's `*_within` and `*_between` decompositions) is listed there alone, and the website's Variables table marks it "only in the files of: departments, country"
- in the builder, link the units to their geo IDs (by INE department code, for instance) and call `publish(dataset, "<scale>", table)` for each scale before `write_docs(dataset)`
- keep the aggregation rules of the finest scale: they still serve the scales without published values (provinces) and tables you build

`geo.aggregate()` then returns the published values, and records them in `attrs["geo:published"]`, when the table holds the dataset's own values at its finest scale (unmodified, as `geo.load()` returns them) and every unit of the target; a variable named in `rules=` is computed by the rule, and `published=False` computes every variable. `geo.load(dataset, scale="department")` reads the published file.

### Monthly data

A monthly panel has one row per unit, year and month. Add a field `month` (integer, 1 to 12, role `time`) after `year`, and make the primary key `["geo_id", "year", "month"]`. The build recognises it and writes `geo:frequency: "monthly"`, `geo:months` (the first and last month, `["1992-04", "2024-12"]`) and, if months inside that range have no rows, `geo:months_missing`; `geo:period` stays `[first year, last year]`. Elsewhere in the metadata a period is a month written `"YYYY-MM"`: in `geo:map` (`"year": "2024-12"`, `"panels": ["2013-12", "2024-12"]`) and in `geo:breaks`. The wide files then have a column per variable and month (`ntl_mean_2024m12`), and the Stata file a monthly date `ym` (format `%tm`) and `xtset unit_id ym`. In the package, `geo.load()` takes `months=` and `periods=`, `geo.annual()` averages the months of each year, and the analyses compare the same calendar month of two years by default. `ntl_viirs_m` is the example.

### Large datasets: compressed files and `geo:wide`

- **`geo:compress: true`** in a resource publishes its CSV gzipped and its Stata file zipped: set its `geo:path` to `data/<dataset>/<scale>/<dataset>.csv.gz`, its `path` to the matching URL and `compression: "gz"` (Frictionless). The build writes the gzip without a file time and the zip with a fixed date, so rebuilding unchanged data writes the same bytes, and `validate` checks the names. pandas reads a `.csv.gz` URL as it is; Stata opens the `.dta.zip` after `unzipfile`. The monthly night-time lights use it on map343: their CSVs take 56 and 88 MB uncompressed and 18 and 23 MB gzipped (GitHub warns about files over 50 MB and refuses files over 100 MB).
- **`geo:wide`** lists the variables of the wide files (`<dataset>_wide.gpkg` and `.geojson`), of `geo.load(dataset, wide=True)`, of the interactive map and of GeoLibre, on the package or, for one scale, on a resource; without it every variable goes in. A GeoPackage layer holds at most 1,998 columns, and a variable takes one column per period, so a dataset with many variables and periods must list a few: the night-time lights list their headlines, `["ntl_mean", "ntl_pw", "ln_ntl_mean", "ln_ntl_pw"]`, which gives 140 columns per annual layer and 1,580 per monthly one. The long panels and the Stata files keep every variable. `validate` checks the names and the limit.

### Breaks in a series

When a series joins two sources, or its source changes, a comparison across the change mixes growth with the change. Record each break in the package property `geo:breaks`, a list of entries:

| Key | Meaning |
| --- | --- |
| `kind` | `seam` (two sources joined), `step` (a change of the source within a series) or `partial` (periods that cover part of the time, such as a year with nine months) |
| `between` | for a seam or a step: the last period before and the first after, `[2011, 2012]` or `["2012-03", "2012-04"]` |
| `periods` | for a partial break: the periods it affects, `[1992, 2012]` |
| `label`, `description` | what it is, and how to work with it; the package prints them in its warnings and in `.interpret()` |
| `fields` | optional: the variables it affects, as `fnmatch` patterns (`"ntl_*"`, `"ln_ntl_*"`); every variable when absent |
| `adjusted` | optional, `true` when the dataset corrects for the break (as the reharmonized night-time lights do at the seam): the package then adds a note instead of a warning |

`geo.breaks("<dataset>")` lists them, and every function that compares periods (`change`, `map(change=True)`, convergence, transitions, ...) emits a `geo.BreakWarning` when the comparison crosses one, without refusing it. `validate` checks the kinds, the periods and that each pattern matches a field. The night-time light datasets are the examples: `scripts/ntl4bolivia_metadata.py` writes their seams, the step of January 2017 and the partial years.

### The headline map (`geo:map`)

`geo:map` chooses the variable and period of the indicator page's headline map, its card and the first view of the interactive map: `{"variable": "ntl_mean", "year": 2024}`. Add:

- `"classify": "log"` for a very skewed variable: the classes are computed on the logarithms of the positive values, and zeros go into the lowest class. `validate` refuses it for a variable with negative values.
- `"panels": [first, last]` to show two periods side by side in classes pooled over both (`"panels": [2013, 2024]`, or months on monthly data); the interactive map's "Change" then compares these two periods, and GeoLibre opens them as its two layers. Choose periods within one era of a series with breaks.

Render the map and card with `uv run python scripts/indicator_map.py <dataset>` (`--period` draws another period).

## Retire a dataset

When a dataset is replaced, delete its builder, its `raw/` files and its folder `data/<dataset>/`, remove it from `DATASETS` in `builders/__init__.py` and from the `datasets` of `data/index.json`, and record it under `retired` there, with its replacement and the last release that has it:

```json
"retired": {"ntl": {"replaced_by": "ntl_viirs", "ref": "v0.9.2"}}
```

`geo.load("ntl")` then raises an error that names the replacement and the release, and `geo.load("ntl", ref="v0.9.2")` still returns the old data. Remove its page from the website, or redirect it (`REDIRECTS`), and say so in the changelog.

## Add a new spatial scale

Scales are registered in [`geo/scales.yaml`](geo/scales.yaml). `grid10k` is already reserved (`status: planned`); municipal maps are scales named `map<units>` (below).

- **Administrative scales** nest by prefix: `BO-04-17-04` lies in province `BO-04-17`.
  1. Put the boundaries in `raw/boundaries/`.
  2. In `builders/geo.py`, add their units (`geo_id`, `scale`, `name`, `parent_id`) and their layer. The package's helpers do most of it: `geo4bolivia.build.gadm` (`from_gadm`, or `gadm_units` from GADM codes alone) does this for any GADM file, and `geo4bolivia.build.geoboundaries` (`from_polygons`, or `from_geoboundaries` for geoBoundaries files) builds every layer from a polygon file of the finest scale and a `key -> geo_id` lookup, cleaning and simplifying it as a coverage.
  3. Set `status: active`. `publish_geo()` (`geo4bolivia.build.common`) then adds the `<scale>_id` column and the crosswalks to every coarser scale.
- **Groupings** (unions of whole units of another scale, e.g. statistical regions made of whole departments) set `children:` to the scale they group. They then nest exactly and work with `geo.aggregate()`.
- **Grids, custom zones and historical boundaries** do not nest. Give them an `id_pattern` such as `^BO-G10K-r\d{3}c\d{3}$` and boundaries in `geo/boundaries/<scale>.parquet`. Use `geo.overlay()` / `geo.overlay_weights()` to move data onto or off them with area weights.

### Add a municipal map

Bolivia keeps creating municipalities and indigenous autonomies, so every municipal map is a scale of its own, named by its number of units: `map343` (SDSN Bolivia's map of 2025, the units of the SDG Atlas 2026) and `map339` (GeoBolivia's map of 2015, on whose polygons DS4Bolivia computed `pop` and `emb`). Data stay on the map they were computed on, and the package's spatial functions draw and find neighbours on that map (`map=` names it for a table that does not record it).

A new map keeps every published ID meaningful when its new units are carved out of existing ones: the units that exist on both maps keep their geo IDs, and the new ones are numbered after the last municipality of their province (a new province where INE created one). The maps then share IDs, as map339 and map343 do:

1. **Boundaries.** Put the official map in `raw/boundaries/<source><year>/` unedited, with an INE code per polygon, and document it in `raw/README.md` (source, license, citation).
2. **Match it.** Write a one-off script like `scripts/match_municipalities343.py` that matches the map to the current geo IDs by INE code, numbers the new units, compares each polygon with its old one (area overlap) and flags the units whose territory `changed`. Review its lookup (`raw/lookups/municipalities<N>.csv`) by hand.
3. **Register it.** Add `map<N>` to `geo/scales.yaml` with the same `id_pattern` and `parent: province`. If the provinces stay unions of another map, add `nesting: ids` (its units lie in their province by ID; the validator then only asks for most of each unit to lie inside it).
4. **Build.** In `builders/geo.py`, add its units (`geo_id`, `scale`, `name`, `parent_id` and source keys) and its layer (`from_polygons(..., scale="map<N>")`), as `_units_2015()` does for map339; new provinces go in `NEW_PROVINCES`. Add a crosswalk to the other maps by area, as `_crosswalk_2015()` does (`geo/crosswalks/map339__map343.csv`). If the new map should become the one the provinces and departments are unions of, switch `MAP` and `LEVELS`.
5. **Data.** Publish each dataset on the map it was computed on (`geo:scale` in its metadata, `SCALE` in its builder). Update `tests/test_project.py`.
6. **Website.** Regenerate `site/data/` (`scripts/web_boundaries.py` writes one file per map), its credit in `project.yaml` (`site.boundary_credit`), and every map and card of the datasets on it; rename the page IDs that carry the unit count (`municipalities<N>-<dataset>`), with `REDIRECTS` from the old ones.

When a map's units cannot keep the IDs (e.g. municipalities merged or redrawn wholesale), give it its own `id_pattern` (e.g. `^BO-INE-\d{6}$`) and `parent: null` unless every unit lies at least 99.5% inside one province, and link it to the other maps with `geo.overlay_weights("map343", "<scale>", id_col="geo_id")` and `geo.overlay()`.

After any change: `uv run geo4bolivia build && uv run geo4bolivia validate && uv run pytest`. The build ends by giving every Python block of the docs a Colab notebook of its own (`scripts/doc_notebooks.py`); after a hand edit of a doc, the website's workflow does it on the next push to `main` and commits the result.
