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

<a href="https://colab.research.google.com/github/quarcs-lab/gdo4bolivia/blob/main/notebooks/esda_heterogeneity.ipynb" target="_parent"><img src="https://colab.research.google.com/assets/colab-badge.svg" alt="Open In Colab"/></a>

# Spatial heterogeneity: a multiscale GWR (MGWR) of poverty on night-time lights

Part of the [GeoDevelopment Observatory of Bolivia](https://quarcs-lab.github.io/gdo4bolivia/).

Night-time lights are a common proxy for economic activity. Is their link with poverty the same everywhere in Bolivia? This notebook relates **multidimensional poverty** (`sdg1_2_mpi`, 0–1; **higher = poorer**) from the Atlas de los ODS en Bolivia 2026 to the **log of night-time light** (`ln_ntl_mean`, the log of the mean light over each unit's land) from NTL4Bolivia, and lets the relationship vary over space with a multiscale geographically weighted regression (MGWR). It does so twice: poverty around the 2012 census on lights in 2013, and poverty around the 2024 census on lights in 2024.

Every step is one function of the [`geo4bolivia`](https://quarcs-lab.github.io/geo4bolivia/) package:

1. **Load** the two datasets and pair their years
2. **A global benchmark**: one slope for the whole country ([`geo.regression`](https://quarcs-lab.github.io/geo4bolivia/reference/regression.html)), and a test of what it leaves in its residuals ([`geo.spatial_diagnostics`](https://quarcs-lab.github.io/geo4bolivia/reference/spatial_diagnostics.html))
3. **MGWR in 2012** ([`geo.mgwr`](https://quarcs-lab.github.io/geo4bolivia/reference/mgwr.html)): bandwidths and their intervals, coefficient maps, significance, local collinearity, and fit against global models
4. **MGWR in 2024**, and what changed
5. **Summary**

+++

## 0. Setup

In Google Colab the next cell installs the package with its MGWR extra (it brings the mgwr library; Colab already has the rest). Locally, `uv sync` has installed everything already.

```{code-cell} ipython3
import importlib.util

if any(importlib.util.find_spec(p) is None for p in ["geo4bolivia", "mgwr"]):
    !pip install -q "geo4bolivia[mgwr]"
```

```{code-cell} ipython3
import os
import sys
import warnings

import pandas as pd
import plotly.express as px
import plotly.io as pio

import geo4bolivia as geo

warnings.filterwarnings("ignore")
os.environ["PYTHONWARNINGS"] = "ignore"     # also in the worker processes that MGWR starts
# Plotly: Colab's own renderer there; elsewhere load plotly.js from its CDN to keep the file small
pio.renderers.default = "colab" if "google.colab" in sys.modules else "notebook_connected"
print("geo4bolivia", geo.__version__)
```

## 1. Load the data

Poverty comes from the SDG Atlas, which gives each of the 343 municipalities and indigenous autonomies two values: one near the 2012 census and one near the 2024 census, stored as the years 2012 and 2024. Night-time lights come from [NTL4Bolivia](https://doi.org/10.5281/zenodo.24919719), the Subnational Nighttime Lights Atlas of Bolivia (Mendez 2026), which summarises the VIIRS-like light of Cheng et al. (2026) over the same 343 units every year from 1992 to 2024 (`ntl_viirs`); the datasets join on `geo_id`, and every spatial step uses the 2025 map of the Atlas (`map343`).

`ln_ntl_mean` is the natural logarithm of the mean light over the unit's land (nW/cm²/sr). It is missing where no light was recorded at all (a mean of 0), so each regression uses the units with some light that year. The lights of 2013 go with the poverty of ~2012 (2012 itself covers only April to December, and its first VIIRS months sit low), and the lights of 2024 with the poverty of ~2024: the lights of 2013 are stored below in the rows of 2012, so that each period is one "year" of the panel.

```{code-cell} ipython3
mpi = geo.load("sdg01", variables="sdg1_2_mpi", groups=["department"])
ntl = geo.load("ntl_viirs", variables="ln_ntl_mean", years=[2013, 2024])
ntl["year"] = ntl["year"].replace({2013: 2012})     # lights of 2013 next to poverty of ~2012

df = mpi.merge(ntl.dropna(subset=["ln_ntl_mean"]), on=["geo_id", "year"])   # units with light
for year, part in df.groupby("year"):
    dark = mpi.loc[(mpi["year"] == year) & ~mpi["geo_id"].isin(part["geo_id"]), "name"]
    print(f"{year}: {len(part)} units | without light: {', '.join(dark)}")
df.head()
```

```{code-cell} ipython3
geo.describe(df)
```

Between the two periods poverty fell sharply and its spread narrowed, while the log light rose (mean −4.31 in 2013, −3.15 in 2024) and its spread narrowed too (standard deviation 2.31, then 1.98). The darkest lit unit of 2013, Baures (Beni), is far from the rest: a log of −12.9, against a first quartile of −5.93.

+++

## 2. A global benchmark

### One slope for the whole country

`geo.scatter` plots the two variables with the least-squares line, and `geo.regression` gives the same line as a regression table with robust standard errors.

```{code-cell} ipython3
geo.scatter(df, "ln_ntl_mean", "sdg1_2_mpi", year=2012, color="department",
            title="Night-time lights (2013) and multidimensional poverty (~2012)")
```

```{code-cell} ipython3
ols = geo.regression(df, "sdg1_2_mpi", "ln_ntl_mean", year=2012)
ols.gt
```

Across the country, brighter municipalities are less poor. The slope is −0.027: one more log point of mean light (about 2.7 times more light) goes with an MPI 0.027 lower, about a quarter of the standard deviation of poverty across these units (0.105). Lights alone account for 35% of the variation in poverty (R² = 0.355). The cloud of points is wide, which suggests that one line may not fit every region.

### What the global model leaves out

If one line described every part of the country, its residuals would be scattered over the map at random. `geo.spatial_diagnostics` tests that: Moran's I of the residuals, and the Lagrange multiplier tests for the two standard spatial models.

```{code-cell} ipython3
diag = geo.spatial_diagnostics(df, "sdg1_2_mpi", "ln_ntl_mean", year=2012)
diag
```

The residuals are clearly clustered: their Moran's I is 0.458, and every test rejects the absence of spatial dependence. Neighbouring municipalities are poorer, or less poor, than their lights predict *together*. Both robust tests reject, and the larger one points to a spatial error model, which would keep one slope and let neighbours share what the model leaves out. This notebook asks a different question: whether the slope itself changes from place to place.

+++

## 3. MGWR in 2012

A geographically weighted regression fits a regression at every municipality, giving more weight to the municipalities near it. Each coefficient becomes a surface that can be mapped. The **bandwidth** is the number of nearest municipalities that enter each local regression: a small bandwidth means a relationship that changes over short distances, and a bandwidth close to the number of units (329) one that is about the same everywhere.

The multiscale version (MGWR) finds **one bandwidth per term**, here one for the intercept and one for the slope on lights. `geo.mgwr` follows the workflow of the [mgwr library](https://github.com/pysal/mgwr): the variables are z-standardized, so the coefficients are in standard deviations; the kernel is an adaptive bisquare; the bandwidths minimise the AICc; and the local t-tests of each term are corrected for multiple testing. One fit takes about half a minute.

```{code-cell} ipython3
mg = geo.mgwr(df, "sdg1_2_mpi", "ln_ntl_mean", year=2012)
print(mg.interpret())
```

### Bandwidths and their intervals

```{code-cell} ipython3
mg.gt_bw
```

```{code-cell} ipython3
print("Bandwidths:", mg.bw)
print("95% intervals:", mg.bw_interval)
```

MGWR selects **44 nearest municipalities for the intercept** (95% interval 44 to 46) and **72 for the slope on lights** (68 to 84). Both are far below 329, so both the level of poverty at given lights and its link with lights are local processes. The slope varies over a somewhat larger scale than the intercept, and the two intervals do not overlap: a single bandwidth for both terms would have hidden that difference.

One limit to know: the search of the mgwr library does not try very small bandwidths. With two terms the smallest it considers is 44, so read the bandwidth of the intercept as "as local as the search goes": the true scale may be smaller.

### The coefficient maps

`mg.figs` holds one map per term. Municipalities whose coefficient is not significant after the correction are grey.

```{code-cell} ipython3
mg.figs["ln_ntl_mean"]
```

```{code-cell} ipython3
mg.figs["const"]
```

```{code-cell} ipython3
geo.distribution(mg.df, "ln_ntl_mean_coef", by="department", kind="box",
                 title="Local slope on lights by department, 2012").fig
```

```{code-cell} ipython3
local = geo.add_names(mg.df, groups=["department"])
by_dep = local.groupby("department", as_index=False).agg(
    units=("geo_id", "size"),
    mean_slope=("ln_ntl_mean_coef", "mean"), sd_slope=("ln_ntl_mean_coef", "std"),
    significant_slopes=("ln_ntl_mean_significant", "sum"),
    mean_intercept=("const_coef", "mean"))
by_dep.sort_values("mean_slope").round(2)
```

```{code-cell} ipython3
def names(table, column, n=5):
    return ", ".join(f"{a} ({b}, {c:.2f})" for a, b, c in
                     zip(table["name"].head(n), table["department"], table[column]))

print("Steepest slopes:", names(local.nsmallest(5, "ln_ntl_mean_coef"), "ln_ntl_mean_coef"))
print("Flattest slopes:", names(local.nlargest(5, "ln_ntl_mean_coef"), "ln_ntl_mean_coef"))
print("Highest intercepts:", names(local.nlargest(5, "const_coef"), "const_coef"))
print("Lowest intercepts:", names(local.nsmallest(5, "const_coef"), "const_coef"))
```

- **The sign never changes.** Every one of the 329 local slopes is negative, from −1.42 to −0.21 standard deviations of poverty per standard deviation of lights. The global slope on the same scale is the correlation of section 2, −0.60. More light goes with less poverty everywhere; what varies is the strength, about sevenfold.
- **The slope is steepest in the southern Andes.** The department averages are −1.17 in Chuquisaca, −1.08 in Potosí, −1.04 in Tarija and −1.01 in Cochabamba, and the steepest slopes of all are in the north of Potosí and the neighbouring west of Chuquisaca (Ravelo −1.42, Poroma −1.40, Ocurí −1.39, Colquechaca −1.36, Tacobamba −1.34).
- **It is flattest in the Amazonian north.** Beni averages −0.37, with Baures, Magdalena, San Ramón and San Javier the flattest (−0.21 to −0.24), followed by Urubichá in the north of Santa Cruz (−0.25). The slopes of Santa Cruz (−0.48), La Paz (−0.49) and Pando (−0.51) are also weaker than the global one.
- **Potosí and Santa Cruz are split.** Their slopes spread more than those of any other department (standard deviations 0.29 and 0.21). In Potosí they are steep in the north (about −1.36 in the province of Chayanta) and flat in the south-west (about −0.47 in Nor Lípez and Daniel Campos); in Santa Cruz they are steepest in the Chaco province of Cordillera (−0.86 on average) and flattest in the north and east.
- **The intercept map** shows the level of poverty at average lights, in standard deviations. On average it is positive (poorer than the lights suggest) in Cochabamba (0.66), Chuquisaca (0.40) and Potosí (0.31), and negative in Santa Cruz (−0.44), Beni (−0.24) and Tarija (−0.21). The highest intercepts are again in the north of Potosí and the west of Chuquisaca (Ravelo 1.04, Poroma 1.01, Colquechaca, Ocurí, Toro Toro), and the lowest in the east of Santa Cruz, along the border with Brazil (Puerto Suárez −0.79, Puerto Quijarro, El Carmen Rivero Tórrez, Roboré, San Matías).

### Significance and local collinearity

Each term has its own critical value, because a term with a smaller bandwidth runs more independent local tests. `local_cn` is the condition number of each local regression: above about 30, the local coefficients cannot be told apart from each other.

```{code-cell} ipython3
print("Critical |t| after correction:", {k: round(v, 2) for k, v in mg.critical_t.items()})
print("Significant slopes:", mg.df["ln_ntl_mean_significant"].sum(), "of", len(mg.df),
      "| significant intercepts:", mg.df["const_significant"].sum())
print("Slopes with |t| > 1.96:", (mg.df["ln_ntl_mean_t"].abs() > 1.96).sum())
print("Negative slopes:", (mg.df["ln_ntl_mean_coef"] < 0).sum())
print("Local condition number: median", round(mg.df["local_cn"].median(), 2),
      "| maximum", round(mg.df["local_cn"].max(), 2))
```

After the correction (critical |t| of 2.88 for the slope, against the usual 1.96), **325 of the 329 slopes are significant**; without it, all 329 would be. The table above gives them by department: every slope is significant except four in Beni (12 of its 16 are), where the slopes are also flattest.

The local condition numbers are small (median 1.56, maximum 4.42, far below 30): with one regressor, the intercept and the slope are well identified everywhere.

### Fit against global models

Is the local model worth its complexity? R² does not depend on the units of the variables, but the AICc does, and the AICc of MGWR refers to the z-standardized variables. So the comparison fits the global regression on the same standardized variables, and computes its AICc from the fitted statsmodels object (`.models`) with the formula the mgwr library uses. The package has no function for that number.

The tests of section 2 pointed to a spatial error model, which keeps one slope and lets neighbours share what the model leaves out. `geo.spatial_model` fits it on the same variables, as a second global benchmark.

```{code-cell} ipython3
def standardized(data, columns):
    z = data.copy()
    z[columns] = (z[columns] - z[columns].mean()) / z[columns].std(ddof=0)
    return z

def aicc(fit):                        # AICc of a least-squares fit, as in the mgwr library
    n, k = int(fit.nobs), len(fit.params)
    return -2 * fit.llf + 2 * n * (k + 1) / (n - k - 2)

def compare(year, mg):
    """Global models on the z-standardized variables of one period, against MGWR."""
    z = standardized(df[df["year"] == year], ["sdg1_2_mpi", "ln_ntl_mean"])
    ols_z = geo.regression(z, "sdg1_2_mpi", "ln_ntl_mean")
    err = geo.spatial_model(z, "sdg1_2_mpi", "ln_ntl_mean", model="error")
    print(f"Global standardized slope: {ols_z.df['estimate'][0]:.2f} | "
          f"spatial error model: AIC {err.aic:.1f}, lambda {err.lam:.2f}")
    table = pd.DataFrame(
        {"least squares": [ols_z.summary["r2"][0], ols_z.summary["r2_adj"][0],
                           aicc(ols_z.models[0]), len(ols_z.models[0].params)],
         "MGWR": [mg.r2, mg.model_obj.adj_R2, mg.aicc, mg.model_obj.ENP]},
        index=["R²", "adjusted R²", "AICc", "effective parameters"])
    return table.round(3)

compare(2012, mg)
```

```{code-cell} ipython3
resid = geo.moran(mg.df, "residual")
print(f"Moran's I of the residuals: least squares {diag.moran_i_resid:.3f}, "
      f"MGWR {resid.moran_i:.3f} (pseudo p = {resid.p_sim:.3f})")
```

- **Against least squares.** Letting the intercept and the slope vary raises R² from 0.355 to 0.721 (adjusted: 0.353 to 0.690) and lowers the AICc from 795.5 to 588.5. The AICc penalises the extra flexibility: MGWR uses the equivalent of 32.5 parameters, against 2.
- **Against the spatial error model.** A single slope with spatially correlated errors (λ = 0.69) has an AIC of 659.8: better than least squares, and well above the 588.5 of MGWR. The two criteria count parameters slightly differently, so the comparison is approximate, but the gap is wide. Around 2012, coefficients that vary over space describe these data better than one slope with spatial dependence.
- **Residuals.** MGWR absorbs most of the spatial pattern that least squares left in its residuals: their Moran's I falls from 0.458 to 0.105, small but still distinguishable from zero (pseudo p = 0.003). `mg.fig` maps them.

+++

## 4. MGWR in 2024

The Atlas measures poverty again around the 2024 census, the year of the latest lights. The same steps, on the units with light in 2024, show whether the link has changed. Because MGWR standardizes the variables within each period, the slopes of the two periods are comparable even though poverty fell a lot.

```{code-cell} ipython3
ols24 = geo.regression(df, "sdg1_2_mpi", "ln_ntl_mean", year=2024)
diag24 = geo.spatial_diagnostics(df, "sdg1_2_mpi", "ln_ntl_mean", year=2024)
slope24 = ols24.df.set_index("term").loc["ln_ntl_mean"]
corr24 = geo.scatter(df, "ln_ntl_mean", "sdg1_2_mpi", year=2024).corr
print(f"Global slope {slope24['estimate']:.4f} (SE {slope24['std_error']:.4f}), "
      f"R² {ols24.summary.loc[0, 'r2']:.3f}, correlation {corr24:.2f}")
print(f"Moran's I of its residuals {diag24.moran_i_resid:.3f}; the tests point to: {diag24.recommendation}")
```

```{code-cell} ipython3
mg24 = geo.mgwr(df, "sdg1_2_mpi", "ln_ntl_mean", year=2024)
mg24.gt_bw
```

```{code-cell} ipython3
mg24.figs["ln_ntl_mean"]
```

```{code-cell} ipython3
resid24 = geo.moran(mg24.df, "residual")
print("Bandwidths:", mg24.bw, "| 95% intervals:", mg24.bw_interval)
print("Significant slopes:", mg24.df["ln_ntl_mean_significant"].sum(), "of", len(mg24.df),
      "| negative slopes:", (mg24.df["ln_ntl_mean_coef"] < 0).sum(),
      "| range:", mg24.df["ln_ntl_mean_coef"].min().round(2), "to",
      mg24.df["ln_ntl_mean_coef"].max().round(2))
print("Local condition number: maximum", round(mg24.df["local_cn"].max(), 2))
print(f"Moran's I of the residuals: least squares {diag24.moran_i_resid:.3f}, "
      f"MGWR {resid24.moran_i:.3f} (pseudo p = {resid24.p_sim:.3f})")
compare(2024, mg24)
```

### The local slopes in both periods

```{code-cell} ipython3
both = mg.df.merge(mg24.df, on=["geo_id", "name"], suffixes=("_2012", "_2024"))
both = geo.add_names(both, groups=["department"])
r = both["ln_ntl_mean_coef_2012"].corr(both["ln_ntl_mean_coef_2024"])
print(f"Units in both fits: {len(both)}; correlation of their local slopes: {r:.2f}")

px.scatter(both, x="ln_ntl_mean_coef_2012", y="ln_ntl_mean_coef_2024", color="department",
           hover_name="name", title="Local slopes on lights in both periods",
           labels={"ln_ntl_mean_coef_2012": "Local slope, poverty ~2012 on lights 2013",
                   "ln_ntl_mean_coef_2024": "Local slope, poverty ~2024 on lights 2024"})
```

```{code-cell} ipython3
means = both.groupby("department", as_index=False)[
    ["ln_ntl_mean_coef_2012", "ln_ntl_mean_coef_2024"]].mean()
means = means.rename(columns={"ln_ntl_mean_coef_2012": "2012", "ln_ntl_mean_coef_2024": "2024"})
long = means.melt(id_vars="department", var_name="period", value_name="mean local slope")

px.bar(long, x="department", y="mean local slope", color="period", barmode="group",
       title="Mean local slope on lights by department").show()
means.sort_values("2012").round(2)
```

- **The global link persists and is weaker.** In 2024 the slope is −0.0095 in MPI units, about a third of the slope of ~2012, but poverty itself is far lower. On the standardized scale the association falls from −0.60 to −0.43, and R² from 0.355 to 0.185. The residuals of the global model are almost as clustered as before (Moran's I 0.427), and the tests again point to a spatial error model.
- **It is still local.** MGWR keeps the intercept bandwidth at 44 (interval 44 to 48) and raises R² to 0.594 (adjusted 0.550), with an AICc of 731.9 against 899.0 for least squares. The Moran's I of the residuals falls to 0.089 (pseudo p = 0.007). The spatial error model has an AIC of 776.5, again between the two.
- **The slope varies over the same scale.** Its bandwidth is 71 nearest municipalities (interval 69 to 112, which overlaps the 68 to 84 of ~2012), and the local slopes span about the same range: −1.40 to −0.16, against −1.42 to −0.21. All 339 are again negative, 233 are significant after the correction, and no local condition number exceeds 4.1.
- **The map is much the same.** The local slopes of the 329 units in both fits correlate at 0.95. Most department averages moved towards zero: Tarija's and Cochabamba's from about −1.0 to −0.78, Chuquisaca's from −1.17 to −0.98, and Santa Cruz's and Pando's from about −0.5 to −0.27, while Potosí (−1.00), Oruro (−0.80) and Beni (−0.35) barely changed. Potosí now has the steepest average slope, and Santa Cruz and Pando the flattest.

Both fits compare places within a single year, so the break in the lights series of January 2017 (`geo.breaks("ntl_viirs")`) does not affect them; and the lights of 2013 stand for ~2012, a year after the census.

+++

## Summary

- **One sign, many strengths.** In both periods every local slope is negative (329 around 2012, 339 in 2024): brighter municipalities are less poor everywhere. The strength of the link varies about sevenfold around 2012 (−1.42 to −0.21) and ninefold in 2024 (−1.40 to −0.16).
- **The global model misses a spatial pattern.** One slope for the country accounts for 35% of the variation in poverty around 2012 and leaves clustered residuals (Moran's I = 0.458). MGWR accounts for 72%, has a much lower AICc than least squares and than a spatial error model, and leaves residuals that are only weakly clustered (0.105).
- **Two local processes, at different scales.** The intercept has a bandwidth of 44 nearest municipalities in both periods, the smallest the search considers. The slope on lights has one of 72 around 2012 and 71 in 2024: the scale of the link did not change, while its strength weakened in most departments.
- **Where lights are informative.** As a proxy for poverty, night-time lights carry most information in the southern Andes (Chuquisaca, Potosí, Tarija and Cochabamba), and least in the Amazonian north (Beni), where the local slopes are flattest and some are not significant, and in the lowlands of Santa Cruz and Pando. The companion notebook `embeddings_mpi_ml` tests whether satellite embeddings do better.
- **Caveats.** These are associations from a model with one explanatory variable, not causal effects. MGWR shows where an association differs, not why: local coefficients absorb omitted factors that vary over space (altitude, remoteness, access to markets). Each local regression rests on few units, and the units with no recorded light (14 around 2012, 4 in 2024) are left out.

Related notebooks: `esda_dependence` (spatial autocorrelation of poverty), `esda_inequality` (Theil and Gini decompositions) and `ntl_atlas` (the night-time lights themselves: levels, dynamics and monthly series). The package's article [Spatial heterogeneity: MGWR](https://quarcs-lab.github.io/geo4bolivia/articles/heterogeneity.html) explains the method step by step, and the [function reference](https://quarcs-lab.github.io/geo4bolivia/reference/mgwr.html) documents every option of `geo.mgwr`.
