# Working with Claude on GDO-Bolivia (the observatory repository)

This guide helps you work effectively with Claude (AI assistant) on the GeoDevelopment Observatory of Bolivia: maintaining its data, analysing them with the `geo4bolivia` package, extending the notebooks, and updating the website.

Since version 0.6 the observatory is **two repositories**:

| Repository | Holds | Website |
| --- | --- | --- |
| **`quarcs-lab/gdo4bolivia`** (this one, the data repository) | `raw/`, `builders/`, `geo/`, `data/` (one folder per dataset), `docs/`, `notebooks/`, `scripts/`, `site/`, `tests/` | the observatory, https://quarcs-lab.github.io/gdo4bolivia/ |
| **`quarcs-lab/geo4bolivia`** (the package) | `src/geo4bolivia/`, its tests, its documentation site | the package's documentation, https://quarcs-lab.github.io/geo4bolivia/ (get started, articles, function reference at `reference/`) |

The package reads this repository's published files (from GitHub, or from a local checkout) and provides the `build` and `validate` commands. This repository depends on the package (`geo4bolivia[all]` in `pyproject.toml`) and holds no package code: a change to a function, a docstring or the package's documentation is made in the package repository.

The project belongs to the family of `geo4<country>` projects that started with the **geo4cambodia template** (see `TEMPLATE.md`). **Keep generic code generic.** The generic Python code now lives in the package repository (its `TEMPLATE.md` lists it). What must stay generic here, never hard-coding Bolivia, the repository or the package name: `scripts/indicator_map.py`, the `create-indicator-website` skill and the website's components (`site/src/app.jsx`, `site/src/map.jsx`, `site/build.mjs`). They read the project from `project.yaml`, the metadata and `site/src/content.js`. The builders (`builders/`) are Bolivia-specific by design.

## Read first

| File | What it explains |
| --- | --- |
| `docs/data-infrastructure.md` | How the indicators database works: scales, geo IDs, units, metadata, aggregation rules, loading with and without the package, recipes for building and analysing indicators, an overview of the package |
| `docs/indicator-anatomy.md` | The anatomy of an indicator: its card, page, Database row and AI Notebook, what each element shows, in what order, and where it comes from; what `site/indicators-check.mjs` enforces |
| `CONTRIBUTING_DATA.md` | Step by step: add a dataset, a spatial scale, or a municipal map |
| `raw/README.md` | Every raw input, the 343-unit map and DS4Bolivia's polygon data, and DS4Bolivia's swapped homonyms |
| `TEMPLATE.md` | The two-repository layout, and what is generic and what is project-specific |
| The package repository (`quarcs-lab/geo4bolivia`; the sibling folder `../geo4bolivia-package`): `CLAUDE.md`, `TEMPLATE.md`, `RELEASING.md` | The package's modules and conventions, the contract between the two repositories, releasing on PyPI |
| https://quarcs-lab.github.io/geo4bolivia/ | The package's documentation: get started, articles that work one question each, and the function reference (`reference/`) with an example per function |

## Working across the two repositories

The observatory is two repositories that change together: a package change often needs the data repository's dependency, examples or website updated, and a data or website change can touch the package's documentation. Both are usually open side by side in one session. **This section is mirrored in `../geo4bolivia-package/CLAUDE.md`; when you change one, change the other.**

| | Data repository | Package repository |
| --- | --- | --- |
| GitHub | `quarcs-lab/gdo4bolivia` | `quarcs-lab/geo4bolivia` |
| Local folder (siblings) | `geo4bolivia/` (its name before the split; not renamed yet) | `geo4bolivia-package/` |
| Holds | `raw/`, `builders/`, `geo/`, `data/` (one folder per dataset), the observatory website (`site/`), notebooks | `src/geo4bolivia/`, its tests, its documentation site (`docs/`), the Colab notebooks of the guides |
| Instructions | `CLAUDE.md`, `TEMPLATE.md`, `CONTRIBUTING_DATA.md` | `CLAUDE.md`, `TEMPLATE.md`, `RELEASING.md` |
| Website, deployed on push to `main` | https://quarcs-lab.github.io/gdo4bolivia/ (`pages.yml`) | https://quarcs-lab.github.io/geo4bolivia/ (`docs.yml`) |
| A tag `vX.Y.Z` | freezes the data for `ref="vX.Y.Z"` | publishes the package to PyPI (`release.yml`) |

You are in the **data repository**. The local folder names do not match the GitHub names, so the package does not find the data checkout by itself: in `geo4bolivia-package/`, run its tests and docs build with `GEO4BOLIVIA_DATA_DIR=../geo4bolivia` (or rename the folder to `gdo4bolivia`, after which the package finds it by itself, and update this section in both files and `RELEASING.md`).

**Which repository a change belongs to**

| Change | Made in | Then |
| --- | --- | --- |
| A function, its arguments, docstring, figure or `.interpret()` text | package | its tests and ruff; a release if users should get it (below) |
| The package's documentation (guides, articles, reference examples, `docs/_ipython/.../00-dark.py`) | package | `tools/build_docs.py`, commit `docs/_freeze`; push deploys it |
| The build helpers (`geo4bolivia.build`), the validator, the CLI | package | also `validate` and `pytest` in the data repository |
| Raw inputs, builders, metadata, published data, `geo/` | data | `build`, `validate`, `pytest`; no release (the package reads `main`). If numbers quoted in the package's docs change, re-run those pages there |
| The observatory website, indicator pages, notebooks | data | `npm run --prefix site preview` |
| The geo4bolivia page on the website (`CONTENT_REGISTRY` entry and its snippets) | data | keep it in line with the package after a release that changes what it shows |
| Fields both `project.yaml` files have | both | keep them equal: the package bundles its own copy into the wheel |
| The shared look: Altiplano palette, Inter, the night-sky background | both | `site/src/styles.css` (data) and `docs/g4-common.scss` (package) |
| The geo4bolivia card | package draws it (`tools/build_images.py`, `hero-card.webp`) | copy it to the data repository as `images/tools/geo4bolivia-package.webp` |

**Developing across both before a release.** To try the data repository on an unreleased package, add `[tool.uv.sources]` `geo4bolivia = { path = "../geo4bolivia-package", editable = true }` to its `pyproject.toml` and `uv sync`; never commit it. Run the data repository's `validate` and `pytest` before raising its dependency to an unreleased version (uv cannot resolve it until it is on PyPI).

**Releasing `vX.Y.Z` (the order matters).** Pushing, tagging and publishing are outward steps: ask the user first. Find every version string with `grep -rn 'X\.Y\.Z' --exclude-dir={.venv,_site,_freeze,dist} .` in each repository.

1. Package: `version` in `pyproject.toml`, `__version__` in `src/geo4bolivia/__init__.py`, `CITATION.cff`; `ref="vX.Y.Z"` and the citation in `README.md` and `docs/index.qmd`; date the entry in `docs/changelog.qmd`; `uv lock`; tests and ruff; `tools/build_docs.py`; build and test the wheel in a clean environment (`RELEASING.md`); commit "Release X.Y.Z: ...", tag, push `main` and the tag. The tag publishes to PyPI.
2. Data, once PyPI has it: `geo4bolivia[all]>=X.Y.Z` and `version` in `pyproject.toml`, `CITATION.cff`, `ref="vX.Y.Z"` in `README.md`, `CLAUDE.md` and `docs/data-infrastructure.md`; `uv lock --refresh-package geo4bolivia` (retry for a minute while PyPI indexes it), `uv sync`, `validate`, `pytest`; commit "Depend on geo4bolivia X.Y.Z: ...", tag, push `main` and the tag.
3. Check `gh run list` in both (CI, Docs, Release, Pages) and the live sites.

**A change of the data layout** (a renamed scale, moved files, as in 0.8.0 when `municipality` became `map343` and `map339`, and in 0.9.0 when every dataset got its folder, `data/<dataset>/`, and in 0.10.0 when NTL4Bolivia's datasets replaced `ntl`) reverses the first two steps: the released package reads the data repository's `main`, and the package's docs build reads it too, so push the data repository's `main` first (still depending on the previous package), then release the package, then raise the data repository's dependency and tag it. Released versions that do not pin `ref=` break in between, so do it in one sitting, and say so in the changelog.

A push carrying many re-executed `docs/_freeze` pages can fail with "the remote end hung up unexpectedly": retry with `git -c http.postBuffer=524288000 push origin main`.

## Quick start prompts

```
"Load multidimensional poverty (sdg1_2_mpi) in 2012 and 2024 with geo4bolivia,
map both periods in common Fisher-Jenks classes and then their change (geo.map),
and report Moran's I and the LISA clusters of 2024 (geo.moran, geo.lisa)."
```

```
"Test beta-convergence of the Sustainable Development Index (sdg, index_sdg)
across the 343 municipalities, ~2012 to ~2024, with geo.beta_convergence, and
compare the OLS estimate with the spatial Durbin one (model="sdm")."
```

```
"Add a new dataset at the municipality scale from raw/<dataset>/, following
CONTRIBUTING_DATA.md, and register it on the website."
```

## Project structure

- **`project.yaml`**: project identity. Holds the name, the package name, the GitHub repository (`quarcs-lab/gdo4bolivia`) and default ref, the country codes (`BO`, `BOL`), the equal-area CRS (an Albers projection fitted to Bolivia), the default view of `geo.map()`, the catalog file name and the website maps' settings (`site:`). The package bundles its own `project.yaml` into the wheel; inside this checkout it reads this file on top of its own, so keep the fields they share equal.
- **The Python packages.** `geo4bolivia` is the way into the data and, since version 0.6, runs the fundamental analyses itself: exploring, maps and spatial dependence, convergence, transitions and mobility, inequality, regression, panel and spatial models, and MGWR. Each analysis is one call that returns a result object with `.fig` (Plotly), `.df`, `.gt` and `.interpret()`. `expdpy` (panels) and `geometrics` (space) are companions for specialised methods; `geo.for_expdpy()` and `geo.for_geometrics()` prepare their inputs. On the website the packages are cards of Indicators & tools with a page each (`type: 'package'` entries of `CONTENT_REGISTRY`). The geo4bolivia page is short (what it does, how to install it, one example) and links to the package's documentation site for the guides and the function reference. The website has no function reference of its own and nothing on it is generated from docstrings.
- **`site/`**: the website, built by `site/build.mjs` (Node: esbuild, Tailwind CLI, sharp; pinned in `site/package.json`) into `_site/` and deployed by `.github/workflows/pages.yml` (Pages source: GitHub Actions). `_site/` is never committed.
  - `src/content.js`: the site's constants and the `CONTENT_REGISTRY` (plain data, no JSX); `src/app.jsx`: components and the path router; `src/map.jsx`: the interactive indicator map (Leaflet, a lazy chunk); `src/snippets.js` and `notebooks.mjs`: each code box's Colab notebook (`notebooks/snippets/`, generated by the build and committed); `geolibre.mjs`: the GeoLibre projects of "Open in GeoLibre" (below); `indicators-check.mjs`: the check that every indicator has the structure of `docs/indicator-anatomy.md`, run first by the build; `src/i18n.js` and `src/overlay.js`: the languages (see Updating the website); `i18n/es/`: the Spanish translation; `src/styles.css`, `tailwind.config.cjs`, `template.html`.
  - The build pre-renders a page per route (`<section>/<id>/index.html`, with its own title, description, preview image and JSON-LD), `404.html` and `sitemap.xml`, and writes `assets/data/<dataset>.json` (map values from `data/`) and `assets/search.json` (items and every variable; `search.es.json` in Spanish).
  - Speed: the build writes smaller copies of every WebP under `images/` but the hero's (`assets/img/<path>-{480,800,1200}.webp`, plus a pre-blurred `-blur.webp` of each item's picture for its page header; cached in `site/.cache/img/`, ignored by git), and the app picks them with `srcset` (`responsive()` in `app.jsx`). Inter is served with the site (`@fontsource-variable/inter`, copied to `assets/fonts/`), not from Google Fonts. The hero globe stops drawing while it is off-screen. Keep `backdrop-blur` for one-off overlays (nav, search); cards, the marquee, the footer and code boxes use solid translucent backgrounds.
  - `data/{municipality,department,country}.geojson`: the maps' boundaries (SDSN Bolivia's 2025 municipal map, simplified), keyed by `geo_id`; generated by `scripts/web_boundaries.py`.
- **`raw/`**: original inputs. Never edit them; fixes belong in the builders. `raw/ntl4bolivia/` is a pinned, checksummed copy of NTL4Bolivia's release (`MANIFEST.csv`), kept out of the website's deploy (`site.pages_exclude` in `project.yaml`).
- **`builders/`**: the observatory's builders, the code that regenerates every published file from `raw/`. `uv run geo4bolivia build` (the package's command) imports this folder from the checkout and runs it. The contract with the package: `builders/__init__.py` defines `build_geo` (a function that writes `geo/`) and `DATASETS` (`{dataset id: function}`), and `after_build`, which the package runs last (it calls `scripts/doc_notebooks.py`). Builders import the generic helpers from the package by name (`from geo4bolivia.build.common import publish, write_docs`) and each other relatively (`from .geo import link_ds4bolivia_polygons`).

  | File | Builds |
  | --- | --- |
  | `__init__.py` | the registry: `build_geo` and `DATASETS` |
  | `geo.py` | `geo/`: units, boundaries and crosswalks of every active scale, from SDSN Bolivia's 343-unit map (map343), DS4Bolivia's 2015 polygons (map339) and the lookups in `raw/lookups/`, plus the crosswalk `map339__map343`; also `link_ds4bolivia_polygons()`, which gives polygon-based data their map339 geo IDs |
  | `sdg.py` | `sdg` (the IDS, its ranking, census population, urbanization) and `sdg01`…`sdg17` from the Atlas workbook (`BUILDERS`); checks the workbook against the normalisation bounds |
  | `pop.py` | `pop` (with `pop_density` and its log, `ln_pop_density`) |
  | `ntl4bolivia.py` | the six `ntl_*` datasets of NTL4Bolivia (`BUILDERS`) from its pinned copy in `raw/ntl4bolivia/`: checks the copy against its manifest and the units and names against map343, then publishes map343 and NTL4Bolivia's own department and country values |
  | `emb.py` | `emb`: the area-weighted (`A00`…`A63`) and population-weighted (`A00_pw`…`A63_pw`) embeddings in one panel |

  The generic helpers (`geo4bolivia.build.common`, `.gadm`, `.geoboundaries`), the builder templates (`geo4bolivia.build._template`, `._geo_template`) and every other module of the package are documented in the package repository's `CLAUDE.md`.
- **`geo/`**: the spatial backbone.
  - `scales.yaml`: the scale registry, edited by hand.
  - `units.csv/.parquet`, `boundaries/<scale>.geojson/.parquet`, `crosswalks/<from>__<to>.csv`: generated.
- **`data/<dataset>/`**: one folder per dataset (version 0.9.0; until 0.8 the files were in `data/<scale>/`, `metadata/` and `docs/datasets/`). GitHub shows its README when the folder is opened; each indicator page's sidebar and the GitHub chip of its row in the website's "Database architecture" table link there (the row itself opens the indicator's page).
  - **`data/<dataset>/<scale>/<dataset>.csv/.parquet`**: the published panel, one row per `geo_id` × `year`. Generated.
  - **`data/<dataset>/<scale>/<dataset>_wide.gpkg/.geojson`** (since 0.9.1): the same data wide, ready to map: one row per unit with `geo_id`, `name`, `province_id`, `province`, `department_id`, `department`, the source keys, `area_km2`, then every variable once per year, `<variable>_<year>` (empty columns kept). The GeoPackage carries `geo/boundaries/` and a second table, `variables` (label, description, unit, source, reference year of every column); the GeoJSON the website's lighter boundaries (`wide_geojson_boundaries` in `project.yaml`). Written by the package's `publish_wide()` (run by `write_docs()`), checked by `validate`; `geo.load(dataset, wide=True)` returns the same table. Rebuilding unchanged data writes the same bytes.
  - **`data/<dataset>/<scale>/<dataset>.dta`** (since 0.9.2): the panel for Stata (format 118, Stata 14 and later): `unit_id` (1..N in `geo_id` order, value-labelled "Name (Department)"), `geo_id`, `year`, `name`, the ID, name and value-labelled numeric code of each coarser unit (`province_id`, `province`, `province_code`, `department_*`), the source keys, `area_km2`, then the variables under their usual names. Every column has a label (the field's `title`, ≤80 characters) and notes (`notes <variable>`: description, unit, source, aggregation, reference years); `notes _dta` gives the description, the citations in order, the license, links and the dataset's `geo:notes`; it opens declared as a panel (`xtset unit_id year`). pandas writes the data and labels; the notes and the panel settings are Stata *characteristics*, which the package's `geo4bolivia.stata` writes and reads itself. Written by `publish_stata()` (run by `write_docs()`), checked by `validate`; rebuilding unchanged data writes the same bytes.
  - **`data/<dataset>/README.md`**: the dataset's documentation (folder layout, variables, files, sources, citations, license). Generated by `write_docs()`.
- **`data/<dataset>/datapackage.json`** + `data/index.json`: Frictionless metadata, the source of truth for variables (each field's `title` is its plot label, its `description` how it was built), units, sources (with their licenses and required credits), licenses, reference years, aggregation rules and the headline map (`geo:` properties). The website's indicator pages read it directly.
- **`data/README.md`**, **`definitions_gdo-bolivia.csv`**: generated from the metadata.
- **`tests/test_data.py`**: the published files validate and every dataset has a builder. **`tests/test_project.py`**: Bolivia facts. The package's generic tests (loading, aggregation, the analyses) are in the package repository and run against this repository's files.
- **`scripts/match_municipalities343.py`**: one-off matching of SDSN Bolivia's 343-unit map (2025) to the geo IDs by INE code, with the new units' IDs, names and the `changed` flag (`raw/lookups/municipalities343.csv`; it read the 339-unit `geo/` of version 0.3). **`scripts/geolibre_check.py`** (generic): the weekly check of "Open in GeoLibre" (above, Updating the website). **`scripts/doc_notebooks.py`** (generic): a Colab notebook per Python block of the Markdown docs (`notebooks/docs/`), with the blocks' badges pointed at them; `build` runs it last (`after_build`). **`scripts/web_boundaries.py`**: simplifies `geo/boundaries/` for the website (`site/data/*.geojson`). **`scripts/match_municipalities.py`**: one-off matching of the GADM municipality codes to DS4Bolivia (`raw/lookups/municipalities339_gadm.csv`; rerunning it needs the GADM file, no longer in the repo). **`scripts/indicator_map.py`** (generic): the indicator pages' headline maps and cards, three Fisher–Jenks classes on the `site/data/` boundaries over Esri's keyless World Dark Gray Canvas; with `geo:map` `panels` the page map shows each period side by side in classes pooled over both (settings in `project.yaml` `site:`, which also holds the five-class `ramp` of the interactive maps and the `boundary_credit`). **`scripts/site_images.py`**: renders the website's other images. **`scripts/app_images.py`**: the cards of NTL4Bolivia's Earth Engine apps, screenshots of the live apps in headless Chrome (one at a time), cropped to 1600×900. **`scripts/copy_ntl4bolivia.py`** and **`scripts/ntl4bolivia_metadata.py`**: the pinned copy of NTL4Bolivia in `raw/ntl4bolivia/` and the metadata of its six datasets (see Updating NTL4Bolivia). **`scripts/project_images.py`**: the Projects cards (`images/projects/`) and pillar, from pictures drawn in ChatGPT with its `PROMPTS` (Bolivian places only, no maps or borders); any map on a card is drawn by the script from the official `site/data/` boundaries. **`scripts/new_project.py`** + `scripts/template/*.tpl`: the template generator; it still writes the one-repository layout of version 0.5 (see `TEMPLATE.md`).
- **`notebooks/`**: Colab notebooks paired with MyST `.md` files through jupytext. They load the data with geo4bolivia and run their analyses with its functions (`geo.map`, `geo.moran`, `geo.lisa`, `geo.beta_convergence`, `geo.inequality`, `geo.mgwr`, ...), keeping other libraries for what the package does not cover.
  - `geo4bolivia_quickstart`: the package tutorial (discover, load, understand, change, scales, link, raster, save).
  - `three_packages`: one question (did the IDS converge, ~2012 to ~2024?) answered with geo4bolivia, then taken one specialised step further with expdpy and with geometrics.
  - `eda`, `esda`, `esda_dependence`, `esda_inequality`, `esda_heterogeneity`, `eda_esda`: ported from DS4Bolivia, on multidimensional poverty (`sdg1_2_mpi`, 2012 and 2024) and night-time lights (`ln_ntl_mean` of `ntl_viirs`, 2013 standing for ~2012, and 2024).
  - `embeddings_mpi_ml`: predicting poverty from satellite embeddings (scikit-learn, xgboost).
  - `sdg_dynamics`: change, convergence, rank mobility and spatial dynamics of the SDG Atlas 2026, ~2012 to ~2024.
  - `ntl_atlas`: NTL4Bolivia's night-time lights: annual levels and space within an era (2013 | 2024), dynamics 2013–2024 (convergence, clubs, transitions, mobility, with the break warnings explained), and the monthly series (seasons, December to December, the cloud and fire flags).
  - The notebooks of the package's own guides and articles are in the package repository (`notebooks/` there), not here.
- **`apps/`**: Google Earth Engine app source (`.js`).
- **`code/`**: pointers to data-preparation code.
- **`images/`**: site assets.
- **`.claude/skills/create-indicator-website/`**: the skill that turns a dataset and its information into an indicator page (generic; port it with the template).
- **Licenses**: code MIT (`LICENSE`), data CC BY 4.0 (`LICENSE-DATA`), except where a source requires otherwise. The boundaries of map343 and of every coarser scale (`geo/boundaries/`, `site/data/`, every map) come from SDSN Bolivia's municipal map of 2025, which SDSN Bolivia licenses under CC BY 4.0 (since 2026-11-26; it stated no open license before); credit it as "SDSN Bolivia (2025). Límites Municipales Bolivia 2025 [Archivo shapefile]. https://sdsnbolivia.org/datos-espaciales/". map339's come from GeoBolivia's municipal map of 2015 as geoBoundaries publishes it (gbOpen BOL ADM3, public domain; credit geoBoundaries, Runfola et al. 2020). `project.yaml` `site.boundary_credit` gives each map's credit. No GADM geometry is in the repository since version 0.2; GADM's codes and names stay as source keys (`gid`, `name_gadm`). SDSN Bolivia licenses the SDG Atlas 2026 under CC BY 4.0 too. **Citations** of every dataset (its README, its page, `geo.cite()`) list its original sources first, then the observatory, which processes and maintains the data (`citation` in `project.yaml`), then the other sources (boundaries, intermediaries); the order comes from each source's `geo:role` (`metadata.citations()` in the package).
- `geo4cambodia/` and `ds4bolivia/` at the root, if present, are local reference clones. They are ignored by git and pytest; never edit or commit them.

## Environment setup (uv)

```bash
uv sync                                    # the geo4bolivia package with every extra + the notebooks' and builders' libraries
uv run geo4bolivia build [geo|<dataset>]   # regenerate geo/, data/, docs/ from raw/ (runs builders/)
uv run python scripts/doc_notebooks.py     # a Colab notebook per Python block of the docs (build runs it too)
uv run geo4bolivia validate                # check IDs, schemas, nesting, URLs, CSV = Parquet
uv run geo4bolivia list                    # datasets x scales x years
uv run geo4bolivia search poverty          # find variables; `info <dataset>` describes a dataset
uv run pytest                              # tests/test_data.py + tests/test_project.py
uv run jupyter lab notebooks/              # open notebooks
uv run jupytext --sync notebooks/*.ipynb   # re-pair after editing a notebook
uv add --group analysis <package>          # add a notebook library (commit uv.lock)
npm ci --prefix site                       # website build tools (once)
npm run --prefix site preview              # build with base / and serve at http://localhost:8765/
npm run --prefix site build                # build _site/ for the Pages URL (CI adds --full)
uv run python scripts/web_boundaries.py    # regenerate the website's boundaries (site/data/) from geo/boundaries/
```

- Always use `uv run` for Python and Jupyter.
- **Where the package comes from.** `pyproject.toml` describes a project that is not published (`gdo4bolivia`, `package = false`) and depends on `geo4bolivia[all]>=0.11.0`, normally from PyPI. While a version is in development, `[tool.uv.sources]` points the dependency at a sibling checkout of the package, installed editable (`geo4bolivia = { path = "../geo4bolivia-package", editable = true }`), so edits there take effect here at once. That block is for development only: remove it and run `uv lock` once the version is on PyPI, so a fresh clone installs the released package.
- **Package changes are made and tested in the package repository** (`uv sync --all-extras`, `uv run pytest -n 6 -p no:warnings` and `uv run ruff check src tests` there). Its data tests read this checkout when it sits next to the package under the repository's name (`gdo4bolivia`) or when `GEO4BOLIVIA_DATA_DIR` points to it, and GitHub otherwise. After a package change that touches the build helpers or the validator, also run `validate` and `pytest` here.
- After changing anything in `raw/`, a `data/<dataset>/datapackage.json`, `geo/scales.yaml` or `builders/`, run `build`, `validate` and `pytest`, and commit the regenerated files.
- **Dependencies.** The rule of a light default install with heavier libraries in extras (`[dynamics]`, `[mgwr]`, `[panel]`, `[raster]`, `[all]`) now belongs to the package repository (its `RELEASING.md`). Here `dependencies` holds only the package; the `analysis` group holds what the notebooks use besides it (matplotlib, seaborn, folium, contextily, splot, scikit-learn, xgboost, jupyter, jupytext, expdpy, geometrics) and the `dev` group what the builders, tests and image scripts need (openpyxl for the Atlas workbook, pytest, pillow). The `constraint-dependencies` (numba, quantecon, giddy) mirror the package's.
- **Versions and releases.** The package is released from its own repository (`RELEASING.md` there). This repository is tagged with the same `vX.Y.Z` at each release, so `ref="v0.11.0"` freezes the data; keep `version` in `pyproject.toml` and `CITATION.cff` equal to the package version. Data changes need no release: the package reads `main` by default.
- In a builder or a script, `geo4bolivia.scales` is the public function `geo.scales()` (a table), not the module; for the registry use `from geo4bolivia.scales import scales as registry`.
- Commit `uv.lock` after changing dependencies. Never commit `.venv/`.
- The notebooks install packages only when they are missing, so they run unchanged in Colab and locally.

## Spatial scales and geo IDs

Every unit has one **geo ID** (`geo_id`). Administrative IDs are numbered as in GADM 4.1 and nest by prefix. **Municipal maps are scales named by their number of units**: `map343` is SDSN Bolivia's municipal map of 2025 (343 municipalities and indigenous autonomies, GAIOC, the units of the SDG Atlas 2026), `map339` GeoBolivia's map of 2015 (339 municipalities, via geoBoundaries, public domain; DS4Bolivia's polygons). Both are coverage-cleaned and lightly simplified (~100 m); provinces, departments and the country are exact unions of map343, and map339's units nest in them by ID (`nesting: ids`). The two maps share geo IDs, so a geo ID alone does not say which map: each dataset records its map (`geo:scale`), and the package's spatial functions take `map=`. Source keys are kept as columns in `geo/units.csv`.

| Scale | Units | geo ID | Source keys kept | Datasets |
| --- | --- | --- | --- | --- |
| `country` | 1 | `BO` | `gid` | `ntl_*` (NTL4Bolivia's own values) |
| `department` | 9 | `BO-04` (La Paz) | `gid` (GADM), `ine_code` (`02`) | `ntl_*` (NTL4Bolivia's own values) |
| `province` | 113 | `BO-04-17` (Murillo) | `gid`, `ine_code` (`0201`) | — |
| `map343` | 343 | `BO-04-17-04` (Nuestra Señora de La Paz) | `gid` (`GID_3`), `ine_code` (`020101`), `asdf_id` (DS4Bolivia polygon; empty for the 10 changed units), `mun_id` (INE code as integer), `ine_code_2024` and `mun_id_2024` (INE's 2024 codes), `name_ds4bolivia`, `name_gadm` | `sdg`, `sdg01`…`sdg17`, `ntl_viirs`, `ntl_viirs_rh`, `ntl_dmsp`, `ntl_dmsp_rh`, `ntl_viirs_m`, `ntl_viirs_m_rh` (343) |
| `map339` | 339 | `BO-04-17-04` (the same IDs as map343) | the same, `asdf_id` for all 339 | `pop`, `emb` (339) |
| `grid10k` | planned | `BO-G10K-r012c034` | — | — |

- Every unit row carries `<scale>_id` columns for each scale it lies in (`department_id`, `province_id`, ...). A municipality has one row per map, so `geo_id` is unique within a scale, not across `geo/units.csv`.
- `geo/crosswalks/map339__map343.csv` gives the share of each map339 unit's area in each map343 unit (slivers under 1% dropped), to move data between the maps.
- Department and province numbers follow GADM order and **differ from INE codes** (La Paz is `BO-04` here and `02` in INE). GADM skips province index 1 in La Paz, so La Paz provinces run `BO-04-02` to `BO-04-21`.
- **Holes.** The map leaves the salt flats of Uyuni and Coipasa and lakes Poopó and Uru Uru outside every municipality, so they are holes at every scale and `area_km2` excludes them. Lake Titicaca lies outside the country.
- Harmonized names: municipalities follow the SDG Atlas 2026 (e.g. "Nuestra Señora de La Paz"; the SDSN map's fuller name where the Atlas shortens it); departments use DS4Bolivia's spelling; provinces come from `raw/lookups/province_names.csv` (hand-checked; GADM writes names without spaces; SDSN's province names have typos). `name_ds4bolivia` and `name_gadm` keep the older spellings.
- **Municipal maps.** Since version 0.8 every municipal map is its own scale, `map<units>` (until 0.7 the one map was the scale `municipality`, the 343-unit map). The 339 units of the 2015 map (GeoBolivia, numbered as GADM) kept their geo IDs in map343; the four created since (TIOC-Raqaypampa `BO-02-12-04`, San Pedro de Macha `BO-07-04-05`, TIOC-Jatun Ayllu Yura `BO-07-02-04`, TIOC-Territorio Indígena Multiétnico `BO-03-09-01` in the new province `BO-03-09`) are numbered after them. Six municipalities lost territory to them (Colquechaca, Mizque, Porco, Tomave, San Ignacio, Santa Ana): same geo ID, two outlines. Data computed on the 2015 polygons (`pop`, `emb`) are published on map339 for all 339 units. A future map becomes another scale (`map<N>`, with `raw/lookups/municipalities<N>.csv`); see `CONTRIBUTING_DATA.md`. Merging a map339 panel with a map343 panel on `geo_id` works (the IDs are shared), but pandas drops the recorded map, so spatial calls on the result need `map="map339"` or `map="map343"`.
- **DS4Bolivia's swapped homonyms.** San Javier (Beni/Santa Cruz), El Puente (Tarija/Santa Cruz) and Santa Rosa (Beni/Pando): DS4Bolivia attaches each pair's attribute rows (names, INE codes, SDG Atlas 2020 values) to the other polygon. Polygon-based data (`pop`, `emb`) link by `asdf_id`; the SDG Atlas 2026 links by INE code. Evidence in `raw/README.md`; `swapped` flags them in the lookup.
- Municipality names repeat across departments (eight names shared by 17 units: seven pairs and San Pedro three times) and four provinces are called Cercado, so link municipal tables by code (`key="mun_id"`, `"ine_code"` or `"asdf_id"`) rather than by name. `geo.link()` refuses ambiguous names instead of guessing.

## Datasets

| Dataset | Years | Notes |
| --- | --- | --- |
| `sdg` | 2012, 2024 | Atlas de los ODS en Bolivia 2026 (Andersen & Argandoña, SDSN Bolivia): the Sustainable Development Index `index_sdg` (IDS, mean of the 15 goal indices, 0–100) and its ranking `rank_sdg`; census `population` (2012, 2024; `sum`) and `urbanization` (2024; `weighted_mean:population`) |
| `sdg01`…`sdg17` | 2012, 2024 | the Atlas's goals, one dataset per goal (15; none for SDG 12 or 14): the goal index `index_sdgN` (0–100) and its 2–11 indicators `sdg<goal>_<target>_<code>` (81 in all; `sdg1_2_mpi` is multidimensional poverty). **Two periods stored at the nominal years 2012 (~2012) and 2024 (~2024)**; each field's actual years are in `geo:reference_years` (e.g. 2008 and 2023 for the health survey). Normalisation bounds: `raw/lookups/sdg2026_thresholds.csv` (Cuadro 21) |
| `pop` | 2001–2020 | gridded population (WorldPop 1 km, via DS4Bolivia), map339 (339 units); `sum`. `pop_density` (people per km² of the unit's 2015 area) and `ln_pop_density` (its natural log, since 2026-11-26; what GeoLibre maps); `none` |
| `ntl_viirs`, `ntl_viirs_rh` | 1992–2024 | NTL4Bolivia 2.2 (Mendez 2026), the Subnational Nighttime Lights Atlas of Bolivia, on map343: zonal statistics of the VIIRS-like light of Cheng et al. (2026) (91 statistics; 83 in the reharmonized `_rh` dataset, whose era 1 is rescaled unit by unit, with 95% intervals). Headlines: `ntl_mean` (plain mean over land, nW/cm²/sr), `ntl_pw` (population-weighted mean) and their logs `ln_ntl_mean`, `ln_ntl_pw` (missing where the value is 0). Rules checked against NTL4Bolivia's department values (`sum`, `weighted_mean:n_px`, ...); the department and country resources hold NTL4Bolivia's own values, which `geo.aggregate()` returns |
| `ntl_dmsp`, `ntl_dmsp_rh` | 1992–2024 | the same for the DMSP-like light of Chiovelli et al. (2026), in digital numbers (99 and 83 statistics) |
| `ntl_viirs_m`, `ntl_viirs_m_rh` | Apr 1992 – Dec 2024 | monthly (`year` and `month`; 393 months, 134,799 rows): 39 and 32 statistics of the monthly VIIRS-like light, with flags for clouds (`flag_obs_gap`) and fires (`flag_fire`); CSV as `.csv.gz`, Stata as `.dta.zip` |
| `emb` | 2017 | 64 satellite embedding dimensions, area-weighted (`A00`–`A63`) and population-weighted (`A00_pw`–`A63_pw`; until 0.8 the dataset `embpw`), map339 (339 units); `none` |

**Breaks in the night-light series** (`geo.breaks("ntl_viirs")`): each joins two satellite eras at a seam (VIIRS-like 2011|2012, DMSP-like 2013|2014, monthly 2012-03|2012-04), the source's VIIRS input changed in January 2017 (dim units step up), and 1992 and 2012 cover nine months in the VIIRS-like series. A comparison across a break warns (`geo.BreakWarning`); the reharmonized datasets adjust the seam (a note instead) but only reduce the 2017 step. Compare periods within one era (the website's maps: 2013 | 2024, DMSP-like 2014 | 2024, monthly Dec 2013 | Dec 2024), and months with the same month of another year. Only the headlines and their logs are in the wide files, the interactive map and GeoLibre (`geo:wide`). The old `ntl` (DS4Bolivia's lights per capita, map339, 2012–2020) was retired in 0.10.0; `geo.load("ntl", ref="v0.9.2")` still has it.

**Updating NTL4Bolivia.** For a new release: `uv run python scripts/copy_ntl4bolivia.py --repo ../ntl4bolivia --ref vX.Y` (copies the files from the tag, checks them against its SHA256SUMS and writes `raw/ntl4bolivia/MANIFEST.csv`; `--check` verifies the copy), then `uv run python scripts/ntl4bolivia_metadata.py` if the columns changed (it holds every choice: titles, units, rules, breaks, sources; edit it rather than the JSON), then `build`, `validate`, `pytest` and `scripts/indicator_map.py <dataset>` for each map. NTL4Bolivia uses INE's 2024 codes (`ine_code_2024`); the builder joins on `geo_id`.

Load one SDG indicator in both periods: `geo.load("sdg01", variables="sdg1_2_mpi")`; one period: `years=2024`; its change per unit: `geo.change(df, "sdg1_2_mpi")`. Every SDG variable but `rank_sdg` aggregates as a census-population-weighted mean (`weighted_mean:population`), and the package loads the weights from `sdg` itself (`geo:weights`): `geo.aggregate(df, to="department", dataset="sdg01")`. These approximate, but are not, the Atlas's department figures.

## Loading, building and analysing

```python
!pip install -q "geo4bolivia[all]"                  # Google Colab; plain geo4bolivia runs all but the lines marked [extra]
import geo4bolivia as geo

# --- find, load, prepare, build
geo.datasets(); geo.dictionary("sdg01")             # catalog; variables with label and description
geo.search("poverty"); geo.info("sdg03")            # find variables; a dataset's documentation
geo.reference_years("sdg03"); print(geo.cite("sdg03"))   # actual years; citation and credits
df  = geo.load("ntl_viirs")                         # panel: geo_id, year, variables
mpi = geo.load("sdg01", variables="sdg1_2_mpi", groups=["department"])   # + name, department
geo.describe(mpi); geo.change(mpi, "sdg1_2_mpi")    # labelled summary; change and ranks per unit
gdf = geo.load("ntl_viirs", years=2024, geometry=True)   # with boundaries
m   = geo.load("ntl_viirs_m", periods=["2013-12", "2024-12"])   # monthly: year, month
geo.annual(geo.load("ntl_viirs_m"))                 # months averaged into years (n_months)
geo.breaks("ntl_viirs")                             # seams, steps, partial periods
dep = geo.load("ntl_viirs", scale="department")    # NTL4Bolivia's own department values
wide = geo.load("pop", wide="pop")                  # one column per year (pop2001, ...)
wide = geo.load("sdg01", wide=True, geometry=True)   # the wide file: <variable>_<year>, names, boundaries
geo.units("map343"); geo.boundaries("department"); geo.crosswalk("map339", "map343")   # maps: map343, map339
geo.aggregate(geo.load("pop"), to="department", dataset="pop")       # up the hierarchy (metadata rules)
panel = geo.combine({"ntl_viirs": "ln_ntl_mean", "sdg01": "sdg1_2_mpi"}, scale="map343", extra=[my_panel])
geo.overlay(pop_2020, grid_gdf, extensive=["pop"], id_col="cell")    # non-nested units, area-weighted
mine = geo.link(table, scale="map343", on="mun_id", key="mun_id")   # INE codes -> geo_id
geo.zonal("raster.tif", scale="map343", stats=["sum", "mean"], name="light", year=2020)   # [raster]
geo.save(panel, "name", scale="map343", directory="my_data", variables={...})

# --- analyse: the first argument is a dataset id or a panel with geo_id (and year)
# every function but map returns a result with .fig (Plotly), .df, .gt (where a table helps) and .interpret()
geo.correlation("sdg01"); geo.extremes(mpi, "sdg1_2_mpi", year=2024)   # correlations; highest and lowest units
geo.distribution(mpi, "sdg1_2_mpi", by="department")                  # distribution per year or per group
geo.scatter("sdg", "urbanization", "index_sdg", year=2024)            # two variables, with a fitted line
geo.trend("ntl_viirs", "ln_ntl_mean", by="department", first=2017)  # a variable over time
geo.seasonality("ntl_viirs_m", "ntl_mean", by="department", first=2017)   # monthly: each month vs its year
geo.anomalies("ntl_viirs_m", "ntl_mean", baseline=(2017, 2019), first=2020)   # vs the same months of 2017-2019
geo.compare_series("ntl_viirs", "ntl_dmsp", "ntl_mean")   # do two series rank the units alike, year by year?
geo.map(mpi, "sdg1_2_mpi", year=[2012, 2024], scheme="fisher_jenks")  # a Plotly figure: both years, common classes
geo.map(mpi, "sdg1_2_mpi", change=True)                               # change between the first and last year
w = geo.weights("map343", method="knn", k=6)                    # optional: every spatial function defaults to queen
geo.connectivity("map343", w)                                   # the neighbour links on a map
geo.moran(mpi, "sdg1_2_mpi", year=2024); geo.lisa(mpi, "sdg1_2_mpi", year=2024, w=w)   # global and local clustering
geo.beta_convergence("sdg", "index_sdg")       # LEVELS (logged internally); two years suffice; model="sdm" adds space
geo.sigma_convergence("pop", "pop")            # LEVELS; needs 3+ years (pop, ntl_*), not the two-period SDG data
geo.convergence_clubs("ntl_viirs", "ln_ntl_mean", first=2017)   # used as given: pass LOGS (or log=True)
geo.transitions("ntl_viirs", "ntl_mean", first=2017)            # Markov chains [dynamics]; also spatial_
geo.lisa_transitions("sdg", "index_sdg"); geo.rank_mobility("sdg", "index_sdg")   # who moved between two years
geo.inequality("sdg", "index_sdg")                                    # Gini and Theil in each year
geo.theil_decomposition("sdg", "index_sdg", by="department")          # between and within departments
geo.regression("sdg", "index_sdg", "urbanization")                    # OLS; fixed_effects=, cluster=
geo.panel_model(panel, "ln_ntl_mean", "ln_density")    # pooled, between, FE, RE, Hausman [panel]
geo.spatial_diagnostics("sdg", "index_sdg", "urbanization")           # is space left in the residuals? which model?
geo.spatial_model("sdg", "index_sdg", "urbanization", model="durbin") # direct, indirect and total impacts
geo.mgwr("sdg", "index_sdg", "urbanization")   # multiscale GWR [mgwr], about a minute; the package has no plain GWR

# --- companions, for specialised methods
gdf, df, df_dict = geo.for_geometrics(ntl_panel)                     # geometrics: LEVELS for beta/sigma convergence (logged internally); LOGS for convergence clubs
df, df_def = geo.for_expdpy("ntl_viirs", variables="ln_ntl_mean", groups=["department"])   # for expdpy
```

- **Use the package's analysis functions first.** Write an analysis by hand with esda, spreg or statsmodels, or hand the data to expdpy or geometrics, only for a method the package does not have (e.g. plain GWR, bivariate LISA, event studies, machine learning). Arguments and results of every function are in the reference, https://quarcs-lab.github.io/geo4bolivia/reference/; check a signature with `help(geo.lisa)` before writing code.
- **Location of the data.** Outside the repo, the package reads from GitHub: `ref=` or `GEO4BOLIVIA_REF` pins a tag or commit (`ref="v0.11.0"`), and `GEO4BOLIVIA_DATA_DIR` points it to a checkout. Inside the repo it reads local files.
- **Without the package**, use the raw URLs, e.g. `https://raw.githubusercontent.com/quarcs-lab/gdo4bolivia/main/data/ntl_viirs/map343/ntl_viirs.csv` (a monthly panel is `.csv.gz`, which `pd.read_csv` reads as it is).
- **Documentation must always show both ways** of loading: with the package and with plain URLs.

## Updating the website

**The website is bilingual.** English is the source; Spanish lives in `site/i18n/es/`:
- `ui.json`: the interface strings of `app.jsx` and `map.jsx`, keyed by their English text. Wrap new interface text in `t('...')` (placeholders as `t('{n} results', { n })`) and add its Spanish here; a paragraph with links is written twice, under `language() === 'es'`.
- `content.json`: the site's constants, the package cards (`workflow`) and every `CONTENT_REGISTRY` item's prose (`items.<id>`). Code, variable names, IDs, URLs and citations are never translated; citations keep the English title.
- `metadata/<dataset>.json`: each dataset's title and its variables' labels and descriptions (the Variables table, the interactive map's labels and the search).
- `node site/i18n/strings.mjs` checks that every translation is complete (the build warns otherwise); `--extract <dir>` writes the English source of what is translated. Numbers keep the decimal point, as on the maps; thousands are grouped with a space (`100 000`).
- The language comes from `?lang=es|en`, else the visitor's last choice (the EN | ES switch at the top right, remembered in the browser), else the country (the browser's time zone in a Spanish-speaking country), else the browser's language. The pre-rendered HTML (titles, descriptions, JSON-LD) stays in English.

The landing page has three components: **Indicators & tools** (one section, `#indicators`, whose cards are filtered by type: indicators, packages, notebooks, apps; `#tools` lands there with the tools selected), **Projects** and **Insights** (plus Events once it has items). Indicator and tool pages keep their own paths, `indicators/<id>/` and `tools/<id>/`.

All content is data in the `CONTENT_REGISTRY` array in `site/src/content.js`. To add an item:

1. Add an object with these fields, copying an existing entry of the same type for the type-specific fields:
   - `id`, `type` (`indicator` | `package` | `notebook` | `app` | `project` | `insight` | `event`), `section` (`indicators` | `tools` | `projects` | `insights` | `events`); `type: 'project'` goes with `section: 'projects'`
   - `title`, `summary`, `description`, `tags`
   - `image`, `imageAlt`
   - `date`, `pinned`
2. Put images in `images/<section>/` as WebP, at most 1600 px wide. The build makes the smaller copies the cards load; reference the original path. Indicator maps and cards are rendered by `uv run python scripts/indicator_map.py <dataset>`; the other cards by `uv run python scripts/site_images.py`.
3. The item automatically gets a card, a pre-rendered page at `<website><section>/<id>/` (title, description, preview image from its card, JSON-LD), a sitemap entry and a place in the search. Old `#/<section>/<id>` links redirect there.
4. Check it with `npm run --prefix site preview`; pushing to `main` deploys it.
5. Type-specific fields:
   - **New indicator: the anatomy of an indicator.** Every indicator has one structure in four places, its card on the landing page, its page (`indicators/<id>/`), its row in the Database architecture table and its AI Notebook in Colab, all drawn from its `CONTENT_REGISTRY` entry and `data/<dataset>/`. **[`docs/indicator-anatomy.md`](docs/indicator-anatomy.md) is the spec**: every element, its order, the field or file it comes from, how it is generated, its Spanish, with sketches of the card and the sidebar. Follow it for every new dataset; **`node site/indicators-check.mjs`** enforces it (the site build runs it first and stops when an indicator misses a required field, the four code tabs `python`, `pandas`, `gpkg`, `geolibre`, 4–6 `aiPrompts`, its images, its `datapackage.json` with `geo:map`, its CSV, Stata, GeoPackage and GeoJSON, or its Spanish). Use the **`create-indicator-website` skill** (`.claude/skills/`), which runs the whole workflow: data, metadata, approved dictionary and licenses, map, page, checks, commit. In short:
     - The card, the Database row and the page sidebar offer the same seven links in one order: **GeoLibre, AI Notebook, GeoPackage, GeoJSON, CSV, Stata, GitHub** (`datasetLinks()` in `app.jsx`, drawn as `DataChip`s on the card and the row). A new way into the data goes into `datasetLinks()`, never into one place alone. The row opens the indicator's page (same tab); the last row, `geo`, opens `geo/` on GitHub.
     - The page: header (`scope`, `title`, `summary` over the blurred card), the headline map (`map`), then About (with `notice` and the original source), Explore the map (ours or GeoLibre's), Variables, Use it in your code (the four tabs, then `examples`), License, Cite this dataset, References. Variables, sources, licenses, citations and references come from `data/<dataset>/datapackage.json`: edit the metadata, not the page.
     - **Open in AI Notebook** opens `notebooks/pages/<id>.ipynb` (`pageNotebook()` in `snippets.js`, written by `site/notebooks.mjs`, English on both sites): the title and summary, the `aiPrompts` for Gemini, the variables, one Setup cell, every code box of the page without its own installs and imports, the license and citations.
   - **Open in GeoLibre** (every indicator, since 2026-11-26). GeoLibre (https://geolibre.app, opengeos, MIT) is an open-source GIS that runs in the browser; the links are `https://web.geolibre.app/?url=<site>geolibre/<dataset>[.<lang>].geolibre.json`, project files that `site/geolibre.mjs` writes into `_site/` at every build (never committed), one per language (the Spanish site links to `.es`, labels from `site/i18n/es/`). Each draws the wide GeoJSON, fetched from the site, styled on `geo:map`'s variable (or the entry's `geolibre: { variable, year }`, e.g. `ln_pop_density` for population, whose own maps classify on the log scale) as GeoLibre's Style panel would: five natural-breaks classes, viridis; GeoLibre only draws the class breaks a project stores, so the module ports its classification. A variable with several years opens as two layers, its first and last year in classes pooled over both, side by side with GeoLibre's swipe. The page's "Our map | GeoLibre" switch embeds GeoLibre's viewer (an iframe, loaded only when chosen); the `geolibre` code tab is GeoLibre's own Python widget, and the build fails if it maps another column than the project. `scripts/geolibre_check.py` (run every Monday by `.github/workflows/geolibre.yml`) checks GeoLibre's side (project version, ramp, a fingerprint of the ported code, default plugins), the live projects and data, and that GeoLibre's Python package opens them. GeoLibre's time slider filters features by a date (long data) and cannot step through the wide files' year columns.
   - The interactive map (`site/src/map.jsx`) maps any variable and year, or its change between the first and last year: five Fisher–Jenks classes, logs for very skewed positive variables, change classes split at zero. The build writes the page's `Dataset` JSON-LD (without `distribution`) and its interactive-map data.
   - **Package:** `scope` (the pip command), `install`, `quickstart` (code tabs), optionally `features` (`{title, fns, text}`) and `links` (kinds `colab`, `docs`, `pypi`, `github`); copy an existing entry. Keep the geo4bolivia page short: what the package does, how to install it, one example and links to its documentation site (https://quarcs-lab.github.io/geo4bolivia/), PyPI and its repository. Guides, articles and the function reference belong on the documentation site, in the package repository; do not copy them into the website.
   - **Project:** `links` (kind `external`, first one is the "Visit" button; `[]` shows "website coming soon"), optionally `team`, `status`, `citation`, and `related`. Its card image: draw the picture in ChatGPT from a prompt added to `PROMPTS` (Bolivia only, no maps, outlines or borders), save it as `gdo-<id>.png`, then `uv run python scripts/project_images.py [folder]`; describe the picture in `imageAlt`. Write the description only from the project's own website or the user's information.
   - **Insight:** add only published work whose DOI and abstract you have checked, with its full citation. Use the **`create-insight-page` skill** (`.claude/skills/`). Each insight has a pedagogical summary in Markdown, `site/insights/<id>.en.md` and `.es.md` (front matter `title` and `subtitle`, which are the item's `title` and `summary`; then Executive Summary, which is its `description`, Core Concepts, Key Takeaways, Open Questions & Next Actions), rendered at build time by `site/insights.mjs` (marked) into `assets/insights/<id>.<lang>.html`. It may also have a YouTube video per language in `media` (optional; with videos, one in each language, `lang: 'en' | 'es'`, and the page shows the visitor's), and `citation`, `doi` and a `links` entry to the DOI, shown at the end as "Cite this paper". Its card is drawn by `uv run python scripts/insight_images.py --generate`: a Codex-drawn picture (no maps) with a map from the official boundaries. `node site/insights-check.mjs` checks all of this, and the site build runs it. The Projects, Insights and Events sections (and their nav links) appear automatically once they have at least one item.

**Every code box assumes Google Colab.**
- Each Python snippet on the website (indicator tabs, package quickstarts, the build example) starts with a runnable `!pip install -q <what it needs>`. The same goes for code blocks in README and docs.
- Install `geo4bolivia` (plus `expdpy` or `geometrics` when used). Name the extra a snippet needs: `"geo4bolivia[raster]"` for `geo.zonal()`, `[dynamics]` for `geo.transitions()` and `geo.spatial_transitions()`, `[mgwr]` for `geo.mgwr()`, `[panel]` for `geo.panel_model()`.
- Plain-URL snippets that only use pandas, geopandas or plotly need no install line, since Colab has them.
- **Every snippet shows its result as an interactive Plotly Express figure** (`import plotly.express as px`), with the simplest syntax: data, `x`/`y`/`color`, plus only `hover_name` (unit names), `labels={...}` and `title`; no custom colours or templates. Maps use `px.choropleth_map(gdf, geojson=gdf.geometry, locations=gdf.index, color=..., hover_name="name", center={"lat": -16.3, "lon": -64}, zoom=4)` with a continuous scale. Use long tables (`groupby(..., as_index=False)`, department names via `.map()`) rather than `unstack()`. Only the last expression of a Colab cell displays, so add `.show()` to any other figure. Keep lines within about 84 characters so they fit the website's code box. A snippet that runs one of the package's analyses ends with the result's own figure instead (`res.fig`, or the figure `geo.map()` returns), after `print(res.interpret())` where the reading helps: those figures are Plotly already. The geometrics and expdpy quickstarts keep their own `.fig` for the same reason, and the `geolibre` tabs end with GeoLibre's own map widget (`m`).
- There are no R or Stata examples.
- Maintainer commands (`uv ...`, releasing) stay as terminal commands.
- **Every Python code box opens its own Colab notebook.** On the website the "Open in Colab" button in the box's footer bar (`CodeBlock`'s `colab` prop, a notebook path; `CodeTabs` sets it) opens a notebook with exactly that box's code, so the snippet must run on its own in a fresh Colab session (its `!pip install` line and every import). `site/notebooks.mjs` (run by `site/build.mjs`; it needs no npm packages) writes these notebooks from the `CONTENT_REGISTRY` and `SHARED_SNIPPETS` (`site/src/snippets.js`) into `notebooks/snippets/<item id>/<slot>.ipynb` (`python`, `pandas`, `example-N`, `install`, `quickstart-python`, `step-<id>`, `build`; `snippets/<id>.ipynb` for a shared box) and removes stale ones; Colab opens them from GitHub, and the Pages workflow regenerates and commits them on every push to `main` if a snippet changed without them. The page notebooks of Open in AI Notebook (`notebooks/pages/`) are written, checked and committed the same way. Never edit them by hand. In README and the Markdown docs (including the generated dataset docs) it is the Colab badge below each Python block, which opens that block's notebook too: write the block with a badge to the blank notebook, `[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/notebooks/empty.ipynb)`, then run `uv run python scripts/doc_notebooks.py`, which writes `notebooks/docs/<doc>/box-<n>.ipynb` and points the badge at it. `geo4bolivia build` runs it itself at the end (`after_build` in `builders/__init__.py`), and on every push to `main` the Pages workflow regenerates both sets of notebooks and commits them back when they changed (then `git pull`); a pull request only checks them. Running the script or the site build locally is optional. Not for BibTeX or terminal commands.

Design tokens are defined in `site/tailwind.config.cjs`, in the **Altiplano palette** (the night over the Salar de Uyuni, Laguna Verde, Laguna Colorada's flamingos): `lagoon-950…500` backgrounds, `salt-100…700` text greys, `brand-rose` (#d1405a, buttons, with white text), `brand-flamingo` (#ff8597, accent text), `brand-turquoise` (#5ad6c6, highlights and links) and `sand-200…400` (packages). Content types have their own hues: indicators teal, packages sand, notebooks violet, apps orange, projects sky, insights rose, events emerald. `scripts/site_images.py` uses the same colours: `SITE_PALETTE` is the maps' lagoon-to-flamingo ramp. The emblem (`images/logo/`) is drawn by the same script: the nine departments shaded by multidimensional poverty inside a satellite's orbit. The page background is the Altiplano's night sky, fixed behind the content: faint stars over a blue-to-teal gradient (`body::before` in `site/src/styles.css`, the same as the package documentation's dark theme); the root wrapper is transparent so it shows, and opaque sections such as the hero sit on top of it. Keep text contrast at WCAG AA or better, keep `prefers-reduced-motion` working, and give every image meaningful `alt` text.

## Preferred libraries

**geo4bolivia** first: use its functions for everything they cover (loading, maps, spatial dependence, convergence, transitions, inequality, regression, panel and spatial models, MGWR). Then pandas, geopandas and plotly for data handling and other figures; libpysal, esda, spreg, mapclassify, inequality and statsmodels (the libraries the package itself builds on) for a method it lacks; scikit-learn and xgboost for machine learning; matplotlib, seaborn and splot only where a notebook needs a static figure. **expdpy** (https://cmg777.github.io/expdpy/) is the companion for specialised panel methods (within/between variation, correlated random effects, IV, event studies) and **geometrics** (https://quarcs-lab.github.io/geometrics/) for specialised spatial methods (plain GWR, a spatial model under several weights matrices, teaching sandboxes); reach them through `geo.for_expdpy()` and `geo.for_geometrics()`.
