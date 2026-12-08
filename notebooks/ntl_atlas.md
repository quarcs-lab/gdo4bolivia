---
jupytext:
  formats: ipynb,md:myst
  text_representation:
    extension: .md
    format_name: myst
    format_version: 0.13
    jupytext_version: 1.19.6
kernelspec:
  display_name: Python 3
  name: python3
---

<a href="https://colab.research.google.com/github/quarcs-lab/gdo4bolivia/blob/main/notebooks/ntl_atlas.ipynb" target="_parent"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a>

# The nighttime lights atlas with geo4bolivia

Part of the [GeoDevelopment Observatory of Bolivia](https://quarcs-lab.github.io/gdo4bolivia/).

[NTL4Bolivia](https://doi.org/10.5281/zenodo.24919719), the Subnational Nighttime Lights Atlas of Bolivia (Mendez 2026), measures the light that Bolivia emits at night in each of its 343 municipalities and indigenous autonomies (the 2025 map, `map343`), every year from 1992 to 2024 and every month from April 1992 to December 2024. It summarises the global VIIRS-like light of Cheng et al. (2026), 500 m pixels, with dozens of statistics per unit: the light over its land, the light where its people live, how unequal the light is inside it. The observatory publishes it as six datasets:

| Dataset | Periods | Series |
| --- | --- | --- |
| `ntl_viirs` | 1992–2024, yearly | VIIRS-like light of Cheng et al. (2026), as the source gives it |
| `ntl_viirs_rh` | 1992–2024, yearly | the same, reharmonized: the years before 2012 rescaled, unit by unit, to the VIIRS era |
| `ntl_dmsp` | 1992–2024, yearly | DMSP-like light of Chiovelli et al. (2026), as the source gives it |
| `ntl_dmsp_rh` | 1992–2024, yearly | the same, reharmonized |
| `ntl_viirs_m` | April 1992 – December 2024, monthly | VIIRS-like light, every month |
| `ntl_viirs_m_rh` | April 1992 – December 2024, monthly | the same, reharmonized |

Every dataset also publishes its own exact values for the 9 departments and for Bolivia, computed from the pixels. This notebook works with the original VIIRS-like series, `ntl_viirs` and `ntl_viirs_m`, in three parts:

1. **Levels**: where Bolivia is lit in 2013 and 2024, how the light clusters in space, how unequal it is, and the departments' published values
2. **Dynamics, 2013–2024**: did the dim municipalities catch up (β- and σ-convergence), do they form convergence clubs, and how mobile are their positions?
3. **The monthly series**: the trend of each department, December-to-December change, monthly data made annual, and the flags that mark doubtful months
4. **Takeaways**

Every analysis is one function of the [`geo4bolivia`](https://quarcs-lab.github.io/geo4bolivia/) package. Each returns a result that shows its figure and a reading of its numbers; the text below adds what the numbers mean for Bolivia.

+++

## 0. Setup

In Google Colab the next cell installs the package (a few seconds: Colab already has most of its dependencies). Locally, `uv sync` has installed it already.

```{code-cell} ipython3
import importlib.util

if importlib.util.find_spec("geo4bolivia") is None:
    !pip install -q "geo4bolivia[dynamics]"
```

```{code-cell} ipython3
import sys
import warnings

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.io as pio

import geo4bolivia as geo

warnings.filterwarnings("ignore")
pd.set_option("display.width", 120)
# Plotly: Colab's own renderer there; elsewhere load plotly.js from its CDN to keep the file small
pio.renderers.default = "colab" if "google.colab" in sys.modules else "notebook_connected"
print("geo4bolivia", geo.__version__)
```

## The data and the breaks in the series

| Variable | Meaning |
| --- | --- |
| `ntl_mean` | Mean light over the unit's land (nW/cm²/sr): its total light divided by its land pixels |
| `ln_ntl_mean` | Its natural log; missing where the unit recorded no light at all (a mean of 0) |
| `ntl_pw` | Brightness where people live: the mean light of the pixels weighted by their population (WorldPop 2024) |
| `ntl_gini` | Concentration of light inside the unit: the Gini index of its land pixels |

A series of light built from satellites is not seamless, and the metadata records where it breaks. `geo.breaks()` lists them, and every function that compares periods warns when the periods it compares cross one:

```{code-cell} ipython3
geo.breaks("ntl_viirs")[["kind", "between", "periods", "label"]]
```

The VIIRS era starts in April 2012, so 2012 has only nine months, and those first months sit low against the era's trend. This notebook therefore compares **2013**, the first full year of VIIRS, with **2024**, the last. That keeps the comparison inside one satellite era, away from the seam of 2011–2012, but it crosses the step of January 2017; Part 2 shows what that means.

```{code-cell} ipython3
YEARS = (2013, 2024)
ntl = geo.load("ntl_viirs", variables=["ntl_mean", "ln_ntl_mean", "ntl_pw", "ntl_gini"],
               years=YEARS, groups=["department"])
dark = ntl[ntl["ntl_mean"] == 0]
print("Units:", ntl["geo_id"].nunique(), "| years:", ntl["year"].min(), "to", ntl["year"].max())
print("Units with no light at all, by year:", dark.groupby("year").size().to_dict())
for year in YEARS:
    print(f"In {year}:", ", ".join(dark.loc[dark["year"] == year, "name"]))

# the units with some light in every year: the analyses that take logs need them
lit = ntl[ntl.groupby("geo_id")["ntl_mean"].transform("min") > 0]
print("Units with some light in every year:", lit["geo_id"].nunique())
```

## Part 1. Levels: where Bolivia is lit

### Maps, 2013 and 2024

Light is very skewed, a few cities against hundreds of dim rural municipalities, so the maps show its log. `year=[2013, 2024]` draws both years side by side in the same natural-breaks classes (Fisher–Jenks), computed over both years so the maps compare. The units without any light have no log and are left blank.

```{code-cell} ipython3
geo.map(ntl, "ln_ntl_mean", year=[2013, 2024], scheme="fisher_jenks")
```

`geo.change()` puts the two years side by side, with each unit's change and ranks:

```{code-cell} ipython3
change = geo.change(ntl, "ntl_mean")
print("Units whose light rose, 2013 to 2024:", (change["ntl_mean_change"] > 0).sum(), "of", len(change))
print("Median mean light:", change["ntl_mean_2013"].median().round(3), "in 2013 and",
      change["ntl_mean_2024"].median().round(3), "in 2024")
change.nlargest(6, "ntl_mean_2024")[["name", "department", "ntl_mean_2013", "ntl_mean_2024"]].round(2)
```

Light rose in 330 of the 343 units between 2013 and 2024, and the mean light of the median unit almost quadrupled, from 0.008 to 0.031 nW/cm²/sr. The units without any light fell from 14 to 4. Most of the light is in a few cities: El Alto (32.2 in 2024), Colcapirhua and Cochabamba in the metropolitan area of Cochabamba, Oruro and Santa Cruz de la Sierra are the brightest units. Because `ntl_mean` averages over all the land of a unit, it ranks small, fully built-up municipalities above large ones whose cities are surrounded by countryside.

### Spatial clustering in 2024

```{code-cell} ipython3
mor = geo.moran(ntl, "ln_ntl_mean", year=2024)
print(mor.interpret())
mor.fig
```

```{code-cell} ipython3
lisa = geo.lisa(ntl, "ln_ntl_mean", year=2024)
lisa.fig
```

```{code-cell} ipython3
clusters = geo.add_names(lisa.df, groups=["department"])
clusters = clusters[clusters["cluster"].isin(["High-High", "Low-Low", "High-Low", "Low-High"])]
for kind in ["High-Low", "Low-High"]:
    print(f"{kind}:", ", ".join(clusters.loc[clusters["cluster"] == kind, "name"]))
clusters.groupby(["department", "cluster"]).size().unstack(fill_value=0)
```

Light is strongly clustered in space: Moran's I of its log is 0.583 in 2024 (pseudo p = 0.001, over the 339 units with some light). The LISA map finds 46 hot spots (High-High), in Cochabamba (20), La Paz (14), Santa Cruz (10) and Oruro (2), the departments of the country's central axis, and 57 cold spots (Low-Low), led by the lowlands of Beni (15) and Pando (10), with 11 in Santa Cruz. Four bright units stand among dim neighbours (High-Low: Trinidad, Mapiri, Uyuni and Tupiza) and one dim unit among bright ones (Low-High: Jesús de Machaka).

### Inequality

The Gini and Theil indices measure gaps in levels, so they use the mean light itself; the Theil index needs values above zero, so they use the units with some light in every year.

```{code-cell} ipython3
ineq = geo.inequality(lit, "ntl_mean")
print(ineq.interpret())
print(ineq.df.set_index("year").loc[[2013, 2016, 2017, 2024], ["gini", "theil"]].round(3).to_string())
ineq.fig
```

Light is spread very unequally across municipalities: the Gini index is 0.932 in 2013 and 0.907 in 2024, the Theil index 2.72 and 2.47. The darker half of the units holds about 1% of all the light, and the brightest tenth 92% in 2013 and 88% in 2024. Both indices narrowed significantly, but about a third of the fall happens between 2016 and 2017 (Gini 0.931 to 0.922, Theil 2.691 to 2.605), across the step of January 2017 that Part 2 explains: part of the narrowing is the step. [`esda_inequality`](https://colab.research.google.com/github/quarcs-lab/gdo4bolivia/blob/main/notebooks/esda_inequality.ipynb) splits these indices within and between departments.

### The departments' published values

NTL4Bolivia computes the light of each department from its pixels, so the departments have exact values, including statistics that no rule could aggregate from the municipalities, such as the Gini index of the light inside each department. Given the dataset's own municipal values, `geo.aggregate()` returns those published values and lists them in `attrs["geo:published"]`:

```{code-cell} ipython3
dep = geo.add_names(geo.aggregate(ntl, to="department"))
print("Published values:", dep.attrs["geo:published"])
dep_table = dep.pivot(index="name", columns="year", values=["ntl_mean", "ntl_pw", "ntl_gini"])
dep_table = dep_table.loc[:, (slice(None), [2013, 2024])].round(3)
dep_table.sort_values(("ntl_pw", 2024), ascending=False)
```

```{code-cell} ipython3
px.bar(dep[dep["year"].isin([2013, 2024])], x="name", y="ntl_pw",
       color=dep.loc[dep["year"].isin([2013, 2024]), "year"].astype(str), barmode="group",
       labels={"name": "Department", "ntl_pw": "Brightness where people live (nW/cm²/sr)",
               "color": "Year"},
       title="Brightness where people live, by department")
```

The two measures rank the departments differently. Cochabamba has the highest mean light over its land (0.336 in 2024), but Oruro (41.6) and La Paz (40.5) are the brightest where people live, ahead of Cochabamba (28.5): the light over the land depends on how much of it is empty, the light where people live on how bright the places are where they live. Beni and Pando are the darkest by both measures. Where people live, the light rose in every department but Pando (7.8 in 2013, 6.0 in 2024). Inside every department the light is extremely concentrated: the Gini index of its land pixels lies between 0.982 (Cochabamba) and 0.998 (Beni and Pando) in 2024, a little below its 2013 value in all nine. These are the published values, exact; an average of the municipalities would be far off ([`geo4bolivia_quickstart`](https://colab.research.google.com/github/quarcs-lab/gdo4bolivia/blob/main/notebooks/geo4bolivia_quickstart.ipynb) shows how far).

+++

## Part 2. Dynamics, 2013–2024

### A warning about the step of January 2017

The first comparison of 2013 with 2024 is β-convergence: did the municipalities with less light in 2013 gain more by 2024? It runs on the levels of `ntl_mean`, which the function logs itself, so it uses the units with some light in every year. The cell lets the package's warning through:

```{code-cell} ipython3
with warnings.catch_warnings():
    warnings.simplefilter("always", geo.BreakWarning)
    beta = geo.beta_convergence(lit, "ntl_mean")
print(beta.interpret())
beta.fig
```

**The warning.** The comparison of 2013 with 2024 crosses a break that the metadata records: in January 2017 the source changed its VIIRS input, and the series steps up, dim units most. The package warns (`BreakWarning`, above) and the reading of the result repeats it under "Breaks in the series". A step is not growth: a convergence measured across it mixes the catch-up of the dim units with the step that lifted them. The warning is shown here once; the setup cell silences warnings, but every reading below keeps its paragraph on the breaks.

Read with that in mind, the light of the 328 units with light in every year converged: the slope of growth on the initial level is −0.0189 (SE 0.0021), a speed of 2.1% a year and a half-life of about 33 years. A check that stays on one side of the step is the same regression from 2017 to 2024:

```{code-cell} ipython3
beta17 = geo.beta_convergence(lit, "ntl_mean", first=2017)
for label, res in [("2013-2024", beta), ("2017-2024", beta17)]:
    print(f"{label}: slope {res.beta_total:.4f} (SE {res.se_total:.4f}), "
          f"half-life {res.half_life:.1f} years, R² {res.r2:.2f}")
```

From 2017 to 2024 the slope is smaller, −0.0156 (SE 0.0016), the half-life longer (41.9 years against 32.6) and the initial level explains less of the growth (R² 0.20 against 0.35). Dim units still catch up within one side of the step, but more slowly than the full period suggests, as expected if the step lifted dim units most.

### σ-convergence: did the gaps narrow?

```{code-cell} ipython3
sigma = geo.sigma_convergence(lit, "ntl_mean")
print(sigma.interpret())
print("Standard deviation of the logs:",
      sigma.df.set_index("year").loc[[2013, 2016, 2017, 2024], "std"].round(3).to_dict())
sigma.fig
```

The dispersion of the logs narrowed by about 1.59% a year (significant at 1%): σ-convergence. Here too the step shows: the standard deviation of the logs fell from 2.307 in 2013 to 2.247 in 2016, then to 2.118 in 2017, and to 1.942 in 2024.

### Convergence clubs

β-convergence asks whether the dim units caught up on average. Clubs (Phillips and Sul's test) ask whether all units head towards one level, or groups of them towards levels of their own. The function takes the series as given, so it gets the logs (about 15 seconds):

```{code-cell} ipython3
clubs = geo.convergence_clubs(lit, "ln_ntl_mean")
print(clubs.interpret())
clubs.fig
```

```{code-cell} ipython3
clubs.fig_map
```

```{code-cell} ipython3
members = geo.add_names(clubs.df, groups=["department"])
members["club"] = members["club"].map(lambda c: "Divergent" if c == 0 else f"Club {c}")
club_table = members[members["year"].isin(YEARS)].pivot_table(
    index="club", columns="year", values="value", aggfunc="mean").round(2)
club_table["units"] = members.drop_duplicates("geo_id").groupby("club").size()
club_table["departments"] = (members.drop_duplicates("geo_id").groupby("club")["department"]
                             .agg(lambda d: ", ".join(f"{k} {v}" for k, v in d.value_counts().head(3).items())))
for club in club_table.index[club_table["units"] <= 3]:
    print(f"{club}:", ", ".join(members.drop_duplicates("geo_id").query("club == @club")["name"]))
club_table
```

Global convergence is rejected (log t statistic −201): the 328 units do not head towards one common level. The test finds **8 clubs**, which the table orders from the brightest: Club 1 (43 units, mostly in Cochabamba, La Paz and Santa Cruz) has a mean log light of −0.16 in 2013 and 0.60 in 2024; the largest clubs, 4 (86 units) and 5 (73), sit in the middle; Club 7 (27 units, Beni first) and Club 8 (Ayata, Nueva Esperanza and Filadelfia) are the darkest, Club 8 at −7.14 in 2013 and −6.83 in 2024. Aiquile, San Pablo and Porongo fit no club. Every club's light rose, and the clubs kept their order: the dim units grew faster on average (β-convergence), but towards levels of their own, not towards the cities.

### Transitions between classes of light

```{code-cell} ipython3
trans = geo.transitions(lit, "ln_ntl_mean")
print(trans.interpret())
trans.fig
```

With the units divided into five classes of log light, a unit stays in its class from one year to the next with probability 0.885; the brightest class is the stickiest (0.972), the second the most mobile (0.793). The Shorrocks index is 0.143 on a scale from 0 to 1.25: positions change slowly.

### Rank mobility

Ranks keep the units without light (they share the last ranks), so `rank_mobility` uses all 343:

```{code-cell} ipython3
ranks = geo.rank_mobility(ntl, "ntl_mean", 2013, 2024)
print(ranks.interpret())
ranks.fig
```

The ordering of the municipalities hardly changed: the Spearman correlation of the rankings of 2013 and 2024 is 0.929, and 67% of the units are in the same fifth in both years (88% of the brightest fifth). Units moved 25.4 positions on average (median 18). The largest climb, Aucapata (rank 330 to 178), started from no light at all in 2013; the largest fall is Toledo, from 137 to 284.

+++

## Part 3. The monthly series

`ntl_viirs_m` has the same statistics every month. `periods=` picks a range of months; the VIIRS era starts in April 2012. The flags mark months to read with care:

| Flag | Meaning |
| --- | --- |
| `flag_obs_gap` | Clouds hid more than a tenth of the unit's usual light that month; the source records the hidden pixels as 0, so the month reads darker than it was (from April 2012) |
| `flag_fire` | More than a tenth of the unit's light that month fell on pixels where NASA FIRMS detected an active fire: the light may be burning, not settlement (from November 2000) |
| `flag_viirs_2012` | April to December 2012, the source's first VIIRS months, which sit 0.09 to 0.20 log points below the era's trend |

```{code-cell} ipython3
monthly = geo.load("ntl_viirs_m", periods=("2012-04", "2024-12"), groups=["department"],
                   variables=["ntl_mean", "ln_ntl_mean", "flag_obs_gap", "flag_fire",
                              "flag_viirs_2012"])
print("Rows:", len(monthly), "| units:", monthly["geo_id"].nunique(),
      "| months:", monthly[["year", "month"]].drop_duplicates().shape[0])
geo.breaks("ntl_viirs_m")[["kind", "between", "label"]]
```

### The trend of each department

The departments' monthly values are published too; with `by="name"` the trend draws one line per department, and marks the breaks on the date axis:

```{code-cell} ipython3
dep_m = geo.load("ntl_viirs_m", scale="department", names=True, variables="ln_ntl_mean")
trend = geo.trend(dep_m, "ln_ntl_mean", by="name", units=False, first="2012-04")
trend.fig
```

```{code-cell} ipython3
bolivia = geo.load("ntl_viirs_m", scale="country", variables="ntl_mean", periods=("2012-04", "2024-12"))
bolivia = bolivia.assign(date=pd.to_datetime(bolivia[["year", "month"]].assign(day=1)))
light = bolivia.set_index("date")["ntl_mean"]
print("Bolivia, mean light over land:",
      {f"{d:%Y-%m}": round(v, 4) for d, v in light
       .loc[["2012-04", "2012-12", "2013-12", "2016-12", "2017-01", "2024-12"]].items()})
print("Log change, December 2016 to January 2017:",
      round(np.log(light["2017-01"].iloc[0] / light["2016-12"].iloc[0]), 3),
      "| December 2013 to December 2024:", round(np.log(light["2024-12"].iloc[0] / light["2013-12"].iloc[0]), 3))
px.line(bolivia, x="date", y="ntl_mean",
        labels={"date": "Month", "ntl_mean": "Mean light over land (nW/cm²/sr)"},
        title="Bolivia: mean light over land, every month")
```

The first figure draws the published monthly light of each department, in logs, from April 2012, with the breaks marked on the date axis. For Bolivia as a whole, the mean light over land was 0.0379 nW/cm²/sr in April 2012 and 0.0395 in December 2012, low against the 0.0489 of December 2013 (the first VIIRS months, `flag_viirs_2012`). It reached 0.0622 in December 2016 and jumped to 0.0723 in January 2017, the step: 0.15 log points in one month, against 0.551 from December 2013 to December 2024. More than a quarter of the growth over the period happens in the month of the step.

### December to December

On monthly data `geo.change()` compares two months; `first="2013-12"` and `last="2024-12"` compare the same calendar month eleven years apart, which removes the seasons:

```{code-cell} ipython3
dec = geo.change(monthly, "ln_ntl_mean", first="2013-12", last="2024-12")
print("Units:", dec["ln_ntl_mean_change"].notna().sum(),
      "| mean change:", round(dec["ln_ntl_mean_change"].mean(), 3), "log points")
print("Units flagged for clouds:",
      monthly[monthly["month"].eq(12)].groupby("year")["flag_obs_gap"].sum().to_dict())
dec.nlargest(5, "ln_ntl_mean_change")[["name", "department", "ln_ntl_mean_2013m12",
                                       "ln_ntl_mean_2024m12", "ln_ntl_mean_change"]].round(2)
```

From December 2013 to December 2024 the log of the mean light rose by 1.275 points on average, over the 329 units with light in both months. The largest rises are in units almost without light in 2013 (Baures, Teoponte, Catacora, Tahua, San Andrés de Machaca), where a log magnifies small changes. December falls in the rainy season, and in some years clouds hide much of the light: 7 units are flagged for clouds in December 2013 and 12 in December 2024, but 72 in December 2012 and 70 in December 2023. One month is a fragile base; the next section compares it with the annual mean.

### Monthly data made annual

`geo.annual()` turns a monthly panel into an annual one (the mean of the months, by default, or a sum, the last month...); `min_months=12` keeps complete years only. Here it takes the mean light of each year and counts the months flagged for clouds and for fires, and compares the result with the annual dataset `ntl_viirs`:

```{code-cell} ipython3
annual = geo.annual(monthly[monthly["year"] >= 2013], ["ntl_mean", "flag_obs_gap", "flag_fire"],
                    how={"ntl_mean": "mean", "flag_obs_gap": "sum", "flag_fire": "sum"},
                    min_months=12)
both = annual.merge(geo.load("ntl_viirs", variables="ntl_mean", years=YEARS),
                    on=["geo_id", "year"], suffixes=("_months", "_annual"))
both = both[both["ntl_mean_annual"] > 0]
both["ratio"] = both["ntl_mean_months"] / both["ntl_mean_annual"]
print("Correlation of the two:", round(both[["ntl_mean_months", "ntl_mean_annual"]].corr().iloc[0, 1], 4))
both.groupby("flag_obs_gap")["ratio"].agg(["count", "median"]).round(3).rename_axis(
    "months flagged for clouds")
```

The mean of the months follows the annual dataset closely (correlation 0.9996), but it is not the same thing: the annual values come from the source's annual composites, while a month under clouds reads darker than it was. In the unit-years without any month flagged for clouds, the mean of the months is 0.998 of the annual value (median); with one flagged month 0.960, with three 0.866, with five 0.792.

The annual means of the months also give a change from 2013 to 2024, which the seasons and single cloudy months distort less. Against it, the change from December to December:

```{code-cell} ipython3
ln_annual = np.log(annual["ntl_mean"].where(annual["ntl_mean"] > 0))
ln_annual = annual.assign(ln=ln_annual).pivot(index="geo_id", columns="year", values="ln")
compare = dec.set_index("geo_id")[["name", "department", "ln_ntl_mean_change"]].assign(
    annual_change=ln_annual[2024] - ln_annual[2013]).dropna()
compare["gap"] = compare["ln_ntl_mean_change"] - compare["annual_change"]
print("Units:", len(compare), "| mean change, December to December:",
      round(compare["ln_ntl_mean_change"].mean(), 3), "| annual means:",
      round(compare["annual_change"].mean(), 3), "| correlation:",
      round(compare[["ln_ntl_mean_change", "annual_change"]].corr().iloc[0, 1], 3))
print("Units whose two changes differ by more than 0.5 log points:", (compare["gap"].abs() > 0.5).sum())
clouds = monthly[monthly["month"].eq(12) & monthly["year"].isin(YEARS)].pivot(
    index="geo_id", columns="year", values="flag_obs_gap")
compare.join(clouds.add_prefix("clouds_dec_")).sort_values("gap").head(5).round(2)
```

On average the two changes agree: 1.275 log points from December to December and 1.251 between the annual means, over the same 329 units (correlation 0.923). For single units they can differ a lot: in 36 units by more than 0.5 log points. Apolo (La Paz) lost 0.83 log points from December to December but gained 1.52 between the annual means; its December 2024 is flagged for clouds. For a change over a period, the annual values are the safer base.

### The flags

```{code-cell} ipython3
recent = monthly[monthly["year"] >= 2013]
by_month = (recent.groupby("month", as_index=False)[["flag_obs_gap", "flag_fire"]].mean()
            .melt(id_vars="month", var_name="flag", value_name="share"))
print(by_month.pivot(index="flag", columns="month", values="share").round(3).to_string())
print("Units ever flagged:", (recent.groupby("geo_id")[["flag_obs_gap", "flag_fire"]].max() == 1)
      .sum().to_dict())
px.line(by_month, x="month", y="share", color="flag", markers=True,
        labels={"month": "Calendar month", "share": "Share of units flagged", "flag": "Flag"},
        title="Months flagged for clouds and fires, 2013-2024")
```

```{code-cell} ipython3
print("Share of unit-months flagged, by department (2013-2024):")
print(recent.groupby("department")[["flag_obs_gap", "flag_fire"]].mean().round(3)
      .sort_values("flag_fire", ascending=False).to_string())
print("Months flagged for fires, by year:", recent.groupby("year")["flag_fire"].sum().to_dict())
fires = recent.groupby(["geo_id", "name", "department"], as_index=False)["flag_fire"].sum()
fires.nlargest(6, "flag_fire")
```

```{code-cell} ipython3
geo.map(fires, "flag_fire", map="map343", title="Months flagged for fires, 2013-2024")
```

Clouds and fires follow the seasons. From January to March 7% to 9% of the units are flagged for clouds each month (8.1%, 8.7% and 7.2%), against almost none from May to October. Fires peak in the dry season: 5.3% of the units in July, 8.0% in August, 9.8% in September and 8.2% in October. The fire flag is most common in Santa Cruz (9.6% of the unit-months), Beni (8.9%), Pando (8.6%) and Tarija (7.6%), the cloud flag in Pando (10.6%) and Beni (5.1%). From 2013 to 2024, 270 units have at least one month flagged for clouds and 212 at least one flagged for fires, and the unit-months flagged for fires rose from 96 in 2013 to 249 in 2022 and 210 in 2024. Ascención de Guarayos (68 months), Camiri and Bermejo (56 each), Caranavi (48) and Concepción (47) are flagged for fires most often: in such units part of the light of the dry season may be burning, not settlement. Before reading a monthly change, drop or mark the flagged months.

+++

## Takeaways

- **Light spread.** Between 2013 and 2024 the light rose in 330 of the 343 units; the mean light of the median unit rose from 0.008 to 0.031 nW/cm²/sr, and the units without any light fell from 14 to 4.
- **Concentrated and clustered.** A few cities hold most of the light (the brightest tenth of the units 88% of it in 2024; Gini 0.907), and light clusters in space (Moran's I 0.583 in 2024), with hot spots in Cochabamba, La Paz and Santa Cruz and cold spots in the lowlands of Beni and Pando.
- **Convergence, in clubs.** Dim units grew faster (β = −0.0189, half-life about 33 years; −0.0156 and 42 years within 2017–2024), and the dispersion narrowed, but the units form 8 clubs that converge to levels of their own, and the ranking barely moved (Spearman 0.929).
- **Breaks matter.** The step of January 2017 raised Bolivia's mean light by 0.15 log points in one month, against 0.551 from December 2013 to December 2024. A comparison across it mixes growth with a change of input: the package warns (`BreakWarning`), `geo.breaks()` lists the breaks, and the reharmonized datasets (`_rh`) link the two satellite eras and reduce the step of 2017 without removing it.
- **Monthly data need care.** Clouds (January to March) and fires (July to October) flag months; a cloudy month reads darker, so the mean of a year's months falls below the annual value as flagged months add up, and a change from one December to another differs by more than 0.5 log points from the change of the annual means in 36 units. `geo.annual()` turns a monthly panel into an annual one.

**Sources.** Mendez, C. (2026). NTL4Bolivia: The Subnational Nighttime Lights Atlas of Bolivia [Data set viirs-like-original, version 2.2]. Nagoya University. https://doi.org/10.5281/zenodo.24919719. Cheng, H., Geng, M., Li, X., Li, S., Zhao, M., Lin, C., Wang, J., Gong, P., & Zhou, Y. (2026). A temporally consistent global 500 m-resolution monthly VIIRS-like nighttime light dataset (1992–2024). *Earth System Science Data*, 18(5), 3449–3479. https://doi.org/10.5194/essd-18-3449-2026. `print(geo.cite("ntl_viirs"))` gives the full citation with every source, including the population (WorldPop) and the boundaries (SDSN Bolivia 2025).

Related notebooks: [`sdg_dynamics`](https://colab.research.google.com/github/quarcs-lab/gdo4bolivia/blob/main/notebooks/sdg_dynamics.ipynb) (the same methods on the SDG Atlas), [`eda`](https://colab.research.google.com/github/quarcs-lab/gdo4bolivia/blob/main/notebooks/eda.ipynb) and [`esda_heterogeneity`](https://colab.research.google.com/github/quarcs-lab/gdo4bolivia/blob/main/notebooks/esda_heterogeneity.ipynb) (poverty and lights) and [`esda_inequality`](https://colab.research.google.com/github/quarcs-lab/gdo4bolivia/blob/main/notebooks/esda_inequality.ipynb) (inequality of poverty and lights, within and between departments). The methods are documented, with examples, in the package's [function reference](https://quarcs-lab.github.io/geo4bolivia/reference/).
