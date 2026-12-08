# Metadata the indicator page needs

`data/<dataset>/datapackage.json` is a Frictionless Data Package with `geo:` extensions
(the full list is in `docs/data-infrastructure.md`; the package's `metadata` and `validate` modules read and check them). The page
reads the properties below at runtime; the validator enforces the starred ones.

## Package

| Property | Use on the page |
| --- | --- |
| `name`*, `title`*, `description`* | Heading of the variable table when a page shows several datasets |
| `licenses`* | License section: the license of the published files. Usually CC BY 4.0, or the source's license if that is stricter. Each entry has a `name`* (SPDX id or `LicenseRef-...`), `title` and `path` (URL) |
| `sources`* | About (the `original` ones), License, References and the citations: each `title` is the source's APA citation; the page, the README and `geo.cite()` list the `original` sources first, then the observatory (`citation` in `project.yaml`), then the others. See below |
| `geo:map` | Headline map: `{"variable": "...", "year": 2020}`, optionally `"scale"`, `"classify": "log"` and, for datasets with an initial and a final period, `"panels": [first, last]` (the page map shows both side by side in pooled classes; the card shows `year`) |
| `geo:updated` | "Last updated" in the License section (ISO date) |
| `geo:notes`, `geo:notebooks` | Generated README, `geo.info()` |
| `geo:weights` | Where a `weighted_mean:<field>` weight lives when it is not a field of this dataset, e.g. `{"population": "sdg"}`; `geo.aggregate()` loads it from there (checked by `validate`) |
| `geo:wide` | The variables of the wide GeoPackage and GeoJSON (and so of the interactive map and GeoLibre), when not every variable fits: a GeoPackage holds at most 1998 columns. Without it, every variable |
| `geo:breaks` | Breaks of the series, each `{"kind": "seam" \| "step" \| "partial", "between": [last_before, first_after]` or `"periods": [...]`, `"label"`, optionally `"description"`, `"fields"` (fnmatch patterns of the variables it concerns) and `"adjusted": true` (the data correct it: a note, not a warning)}. Functions warn (`geo.BreakWarning`) when a comparison crosses one; `geo.breaks(dataset)` lists them |

## Resource

The builder's `publish()` writes `geo:period`, `geo:years` (every year with rows) and `geo:units` (units with rows) from the data, and for monthly data `geo:frequency: "monthly"` and `geo:months`; `geo.datasets()` and the page show them and `validate` checks them. Do not edit them by hand: rebuild.

- **`geo:compress: true`**: the CSV is published as `.csv.gz` and the Stata file as `.dta.zip` (Parquet stays plain); the page's downloads and `site/indicators-check.mjs` take the file names from `geo:path` and `geo:dta`.
- **Several resources**: the first is the dataset's map (`geo:scale`, e.g. `map343`); further resources at coarser scales (`department`, `country`) hold the source's own values, each with its own schema (it may have fields the map does not, listed on the page as "only in the files of"). `geo.aggregate()` returns those values when the input is the dataset's own, unchanged and complete.

## Source

```json
{
  "title": "Full citation, APA style (the paper if there is one, else the dataset).",
  "path": "https://doi.org/...",
  "geo:role": "original",
  "geo:creator": "Organisation or authors who produced the data",
  "geo:homepage": "https://provider.example/data",
  "geo:license": {"name": "CC-BY-4.0", "title": "Creative Commons Attribution 4.0 International License",
                  "path": "URL of the page that states the license"},
  "geo:attribution": "The credit sentence the provider asks for, verbatim"
}
```

- **Roles.**
  - `original`: whoever produced the measurements.
  - `intermediary`: tools, repositories and boundary files the data passed through. These
    appear under References and License, not in About.
- **No open license.** Use a `LicenseRef-...` name and state the facts in the `title`, e.g.
  "No open license stated (© Publisher); used and shared with the permission of ...".

## Field (every column, keys included)

| Property | Use |
| --- | --- |
| `name`* | Variable name |
| `title`* | **Label**: a readable plot label (sentence case, spaces, no codes or year, ≤ 45 characters) |
| `description`* | **How it was built**: definition, unit, original source, reference year or period |
| `geo:unit`, `geo:aggregation`, `geo:source`, `geo:role`, `geo:reference_years` | Package and docs (`geo:source` also goes in the map's data credit) |

`geo.dictionary(dataset)` returns `variable, label, description, unit, role, aggregation, source, reference_years`; `geo.search()` finds variables by words in their `name`, `title` and `description`, so write them so users can find them.
