---
name: create-indicator-website
description: Turn a new dataset plus its information (source, citation, license, variables) into a finished indicator page on the observatory's website, end to end — raw files, builder, metadata with a full variable dictionary and licenses, a static Fisher–Jenks headline map on a keyless basemap, the CONTENT_REGISTRY entry with code snippets, validation, commit and push. Use when the user hands over data for a new indicator ("add this dataset", "create the indicator page for ...", "/create-indicator-website"), or asks to rebuild an existing indicator page with the same workflow.
---

# Create an indicator page

One run takes a dataset from `raw/` to a published page at `<website>indicators/<id>/`. The project is
the data repository of a geo4<country> project: read `project.yaml` first (name, `package`, repository,
country, `site` map settings) and `CLAUDE.md`; never hard-code the country, the repository or the package.
Below, `<pkg>` is the `package` in `project.yaml` (the CLI and the import name).

The Python package is a dependency, not part of this repository: `uv sync` installs it (from PyPI, or
from a checkout next to this one when `pyproject.toml` has a `[tool.uv.sources]` entry), and
`uv run <pkg> build` runs the project's builders in `builders/`. Adding an indicator changes this
repository only; if a function of the package needs changing, stop and say so, since that is done in
the package's repository.

The page is drawn by `IndicatorDetail` in `site/src/app.jsx` and has, in order: title and summary,
the headline map, **About the dataset** (description, notice, original source with its
citation), **Explore the map** (interactive: any variable and year, from the published data),
**Variables** (name, label, description of every column), **Use it in your code**
(package and plain-URL tabs), **License**, **Cite this dataset** (APA: the original sources, then the
observatory, then the other sources), **References**, plus an *At a glance* sidebar with a link to the
dataset's folder on GitHub (`data/<dataset>/`). `site/build.mjs` pre-renders it at `indicators/<id>/` with its own
preview image and JSON-LD, and adds it to the sitemap and the search.
Variables, original source, license, citations and references are read at runtime from
`data/<dataset>/datapackage.json`, so the metadata is the single source of truth.
The sidebar, the indicator's card and its row of the landing page's "Database architecture" table (which opens
its page) show the same ways into the data, in this order: Open in GeoLibre, Open in AI Notebook (a Colab
notebook with every code box of the page and the entry's `aiPrompts` for Gemini), the wide files (GeoPackage,
GeoJSON), the panel (CSV, Stata) and the dataset's folder on GitHub.

## Hard rules

- **Never guess** a source, a citation, a license or how a variable was built. Research
  it, cite where it came from, flag what you could not confirm, and ask.
- **Ask before writing** the variable dictionary and the license: show the drafts and
  wait for approval (step 4 and step 5).
- `raw/` files are never edited; fixes go in the builder (`builders/<dataset>.py`).
- Keep generic files generic (`TEMPLATE.md` lists them): this skill, `scripts/indicator_map.py` and the site's components.
- Finish with `build`, `validate` and `pytest` all green before committing.

## Workflow

### 1. Preflight

```bash
git fetch && git status -sb        # on the default branch, up to date, clean
```

If the tree is dirty or behind, stop and ask (other sessions may be working in parallel).

### 2. Intake

Look for a brief at `raw/<dataset>/indicator.yaml` (template:
[references/indicator.yaml](references/indicator.yaml)). Interview the user for anything
missing. Ask everything in a single round, with `AskUserQuestion` where options exist:

- dataset id, scale (an active scale in `geo/scales.yaml`), source key to link units
- title, one-line summary, description, categories, tags
- original source(s): creator, citation (paper and/or dataset), DOI or URL, data homepage
- any intermediary (e.g. a repository the data passed through)
- license hints, or the user's permission arrangements
- headline map: variable and year (propose the main variable at its latest year)
- related notebooks or apps, if any

### 3. Data

Follow `CONTRIBUTING_DATA.md`:

1. `raw/<dataset>/`
2. `data/<dataset>/datapackage.json` and `data/index.json` (the files go in `data/<dataset>/<scale>/`)
3. a builder, `builders/<dataset>.py`, started from the package's template and registered in
   `DATASETS` in `builders/__init__.py`:

   ```bash
   cp "$(uv run python -c 'import <pkg>.build._template as t; print(t.__file__)')" builders/<dataset>.py
   ```

   Large or time-rich datasets have metadata keys of their own (`CONTRIBUTING_DATA.md` explains each; `ntl_viirs`
   and `ntl_viirs_m` are worked examples):
   - **monthly data**: integer `year` and `month` columns, both `geo:role: "time"`, and the primary key
     `["geo_id", "year", "month"]`; periods are written `"2024-12"`
   - **`geo:compress: true`** on a resource: the CSV is published as `.csv.gz` and the Stata file as `.dta.zip`
     (for files that would pass GitHub's 50 MB warning)
   - **`geo:wide`**: the variables of the wide GeoPackage and GeoJSON, the interactive map and GeoLibre, when
     every variable × year would pass the GeoPackage's 1998 columns
   - **`geo:breaks`**: seams, steps and partial periods of a series; comparisons across them warn
   - **coarser resources** (`department`, `country`) holding the source's own values, which
     `geo.aggregate()` returns instead of computing them

   Builders import the package by name (`from <pkg>.build.common import ids_from_units, publish,
   write_docs`) and each other relatively (`from .geo import ...`).

Metadata properties are listed in [references/metadata-fields.md](references/metadata-fields.md).

### 4. Variable dictionary (approval required)

For **every** column, keys included, draft:

- `title`: the label. A human-readable plot label in sentence case, with spaces, no codes and no year, and a short unit in parentheses if useful (≤ 45 characters).
- `description`: how the variable was **constructed**. Give the definition (numerator and denominator, or the method), the unit, the original data source and the reference year or period.

Work from the source's methodology (paper, technical annex, catalog page, the provider's
code). For many variables, delegate the research to a subagent that returns a CSV
`name,label,description,confidence,evidence`.

Write all drafts to a review file in the scratchpad: a Markdown table, ⚠ on the rows that
are not high confidence, and the evidence for them. Ask the user to approve it or send edits.
Write the dictionary into the metadata only after approval.

### 5. License (approval required)

Research each source's license and the credit it asks for, following
[references/license-guide.md](references/license-guide.md). Show the user a table with:

- source
- license, with the URL of the statement
- required credit text
- whether it is compatible with the observatory's CC BY 4.0

Flag blockers (no license, non-commercial, share-alike, no redistribution).
After the user confirms, set:

- the package's `licenses`: CC BY 4.0, or the source's license if that is stricter
- for each source: `geo:license`, `geo:attribution`, `geo:creator`, `geo:role`, `geo:homepage`
- `geo:updated`

### 6. Build and check

```bash
uv run <pkg> build <dataset>
uv run <pkg> validate <dataset>
uv run pytest
```

`pytest` also checks that every dataset in `data/index.json` has a builder. The validator checks:
- every field has a `title` and a `description`
- every license has a `name`
- `geo:map` names a variable that has data in its year

### 7. Headline map

Set `geo:map` (`{"variable", "year"}`) in the datapackage, then:

```bash
uv run python scripts/indicator_map.py <dataset>
```

It draws three Fisher–Jenks natural-break classes (Low, Middle, High), plus "No data", over a
keyless basemap whose labels sit above the units, and writes two images:
`images/indicators/<dataset>-map.webp` (the page, 1600×1000) and `images/indicators/<dataset>.webp`
(the card, 1600×900).

- **Skewed variable:** if one class swallows almost every unit (e.g. densities), show the
  user both versions and ask. `--log`, or `"classify": "log"` in `geo:map`, finds the breaks
  on the log scale; the legend stays in the original units. Zeros go in the lowest class (the legend starts at 0).
- **Two periods:** `"panels": [first, last]` in `geo:map` draws the page map as two maps side
  by side in classes pooled over both (the card keeps `year`); never put a series' break
  between them (`geo:breaks`). For monthly data the year is a month (`"2024-12"`) and the
  panels are two months, ideally the same calendar month (`["2013-12", "2024-12"]`);
  `--period 2024-06` (or `--year`) draws another period than `geo:map`'s.
- **Check:** open both images (Read) and check the title (the label and year), the legend
  ranges and counts, the No data class, readable labels and the attribution.
- **Alt text:** the script prints the class counts and the top units; use them to write the
  `imageAlt` and `mapAlt` (the pattern and the legend ranges).

### 8. Page entry

Add the `CONTENT_REGISTRY` entry in `site/src/content.js`; the fields and the snippet rules
are in [references/page-entry.md](references/page-entry.md). The structure the entry must give the
card, the page, the Database row and the AI Notebook is specified in
[docs/indicator-anatomy.md](../../../docs/indicator-anatomy.md): follow it, and run
`node site/indicators-check.mjs` until it passes (the site build runs it first and stops otherwise).
The build writes the JSON-LD `Dataset` and the map data. The seven links (GeoLibre, AI Notebook,
GeoPackage, GeoJSON, CSV, Stata, GitHub) come from `datasetLinks()` in `app.jsx`; do not add download
links or links to the data folders to the entry.

The website is bilingual (English and Spanish): translate the page and the dictionary too.
`node site/i18n/strings.mjs --extract <tmp dir>` writes the English source of what is translated;
add the item's prose to `site/i18n/es/content.json` (`items.<id>`: title, scope, summary,
description, alt texts, notice, tags, categories, the examples' titles and texts) and the dataset's
labels and descriptions to `site/i18n/es/metadata/<dataset>.json`, never translating code,
variable names, IDs, URLs or citations. `node site/i18n/strings.mjs` must report every
translation complete. Then preview:

```bash
npm ci --prefix site                # once
npm run --prefix site preview       # open http://localhost:8765/indicators/<id>/
```

Check in the browser (claude-in-chrome):
- the section order
- every variable row
- the interactive map (every variable and year draws; the legend and highest/lowest lists make sense)
- the search finds the page and its variables
- the License text
- the page in Spanish (the EN | ES switch, top right): title, text, variables, map labels
- no console errors
- no horizontal scroll at 390 px (measure inside a 390 px iframe if the window cannot be resized)
- the card on the Indicators section, and its row in the Database architecture table: the seven links in order
- the sidebar: Open in GeoLibre, Open in AI Notebook, the wide and the panel downloads, then GitHub
- each code box's Open in Colab button opens `notebooks/snippets/<id>/<box>.ipynb` (on GitHub only after the push)

### 9. Ship

Update `CLAUDE.md`'s dataset table and anything else that lists datasets, run `build`,
`validate` and `pytest` once more, then commit everything the build regenerated (data, docs,
catalog, images, the code boxes' Colab notebooks in `notebooks/snippets/` and the AI Notebook in
`notebooks/pages/`, which the
website's build writes; the Pages workflow also regenerates and commits them on push) with the attribution lines, and push to the default branch. If the user
asked for a branch and PR instead, do that.

Report back:
- the page URL (`<website>indicators/<id>/`)
- the license verdicts and any blockers
- the ⚠ rows the user approved
- anything left to do
