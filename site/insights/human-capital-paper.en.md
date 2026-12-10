---
title: Where human capital gets stuck in Bolivia
subtitle: Malnutrition, language barriers and unequal schooling cluster in space, and they draw a map of seven or eight regions that ignores the departmental borders.
---

## Executive Summary

Five obstacles to building human capital (child malnutrition, not speaking Spanish, boys’ and girls’ secondary dropout, and unequal years of schooling) are not scattered at random across Bolivia’s 339 municipalities: they **cluster in space**. Combining hot-spot analysis with an algorithm that draws regions from the data, the study finds a large high-constraint cluster in the centre of the country, a high-dropout cluster in the north, and **eight (or seven) “analytical regions” whose borders cross the departmental ones**. The lesson for policy: these problems need coordination across local governments, not department by department.

## Core Concepts

### 1. 🧩 The question

> 💡 **Big idea:** a municipality tends to look like its neighbours. If problems cluster, policy should follow the clusters, not only the official map.

The study asks two things at once:

- 📊 **Attribute similarity**: which municipalities face similar constraints?
- 📍 **Location similarity**: are those municipalities next to each other?

A region that satisfies both is a **spatial cluster**.

### 2. 📚 The data: five constraints

All five come from the Municipal Atlas of the SDGs in Bolivia (SDSN Bolivia, 2020), for 339 municipalities.

| Constraint | What it measures | Source year | Average |
|---|---|---|---|
| 🍽️ Chronic child malnutrition | % of children under 5 | 2016 | 23.7% |
| 🗣️ Non-Spanish speakers | % of people 3+ without Spanish as a mother tongue, first or second language | 2012 | 15.1% |
| 🎒 Secondary dropout, boys | % of enrolled boys who drop out | 2017 | 5.0% |
| 🎒 Secondary dropout, girls | % of enrolled girls who drop out | 2017 | 4.1% |
| ⚖️ Education inequality | Gini of years of schooling, ages 25–65 | 2012 | 0.39 |

**First look at the maps:** malnutrition, non-Spanish speaking and education inequality pile up in the **centre and west**; dropout follows a different pattern, higher in the **north-east**.

### 3. 🛠️ The method in three steps

```
Five constraints -> PCA (2 summary scores) -> Local Moran (hot and cold spots) -> Max-p (regions for every municipality)
```

| Step | Tool | Plain-language job |
|---|---|---|
| 1 | **Principal components (PCA)** | Squeeze five variables into two scores that keep most of the information |
| 2 | **Local Moran’s I (LISA)** | Find statistically significant **hot spots** (high next to high) and **cold spots** (low next to low) |
| 3 | **Max-p regionalization** | Group *all* municipalities into contiguous, similar regions; the number of regions is decided by the data |

**Step 1 in numbers.** The two scores explain **72%** of the variation:

- **PC1 (45%)**: the “**deprivation**” score: malnutrition, education inequality and non-Spanish speaking.
- **PC2 (27%)**: the “**dropout**” score: boys’ and girls’ secondary dropout (sign reversed: low PC2 = high dropout).

**Step 2 settings.** Neighbours share a border or a corner (queen contiguity); significance at **p = 0.01**, stricter than usual, to avoid false alarms from testing many municipalities.

**Step 3 settings.** Each region must hold at least **10% of the population**; borders must be contiguous; nothing else is imposed.

### 4. 🔥 What the hot spots show

**Deprivation (PC1).** Strong clustering: global **Moran’s I = 0.57**.

| | Municipalities | Malnutrition | Education Gini | Non-Spanish speakers |
|---|---|---|---|---|
| 🔴 Hot spots (centre) | 32 | 37.5% | 0.53 | 43.8% |
| 🔵 Cold spots (scattered) | 18 | 19.2% | 0.33 | 5.2% |

**Dropout (PC2).** Clustering too (Moran’s I = 0.39). A large **high-dropout cluster in the north**: 27 municipalities where 8.1% of boys and 7.6% of girls drop out. A low-dropout group of 15 municipalities: 4.9% and 4.1%.

> ⚠️ **Limit of hot spots:** most municipalities (284 of 339 for PC1) are “not significant”. Hot-spot analysis says nothing about them.

### 5. 🗺️ A new map of Bolivia

Max-p fills that gap and classifies **every** municipality.

| | Administrative map | Analytical map |
|---|---|---|
| Units | 9 departments | 8 regions (PC1) or 7 regions (PC2) |
| Origin | History and politics, largely colonial | The data: similar constraints + contiguity |
| Inside each unit | Shared location only | Shared location **and** shared constraints |

Key findings:

- 🧭 **Regions cross department borders.** The constraints spill over administrative lines.
- 🧩 **Departments are uneven inside.** Cochabamba and La Paz each contain five analytical regions; Pando and Beni only two.
- ✅ **The two methods agree where it matters.** The central hot spot of deprivation falls inside one Max-p region (Region 4).

### 6. 🤝 Hot spots or regions? Both.

**Q: Which method is better?**
A: Neither alone. They answer different questions.

**Q: Why not just use Max-p?**
A: It classifies everyone, but it does not flag the extreme cores or the outliers.

**Q: Why not just use hot spots?**
A: They find the extremes but leave the middle unclassified.

```
Step 1: Local Moran -> find the extreme cores (hot and cold spots)
Step 2: Max-p -> place every other municipality in a region
Result: robust clusters for research and policy priorities
```

> 🎯 **Policy insight:** when one municipality’s underdevelopment reinforces its neighbours’, it forms a spatial poverty trap. Fixing it takes several local governments acting together.

## Key Takeaways

- 📍 **Human capital constraints cluster.** Neighbouring municipalities face similar obstacles.
- 🔴 **The centre is the hardest hit**: 32 municipalities combine high malnutrition (37.5%), unequal schooling (Gini 0.53) and many non-Spanish speakers (43.8%).
- 🎒 **Dropout has its own geography**, concentrated in the north.
- 🗺️ **Bolivia splits into 7–8 data-driven regions** whose borders ignore the nine departments.
- 🤝 **Use both tools in sequence**: hot spots for the extremes, Max-p for everyone else.

## Open Questions & Next Actions

**Questions to think about**

1. ❓ If the hardest-hit region spans several departments, **who should lead the policy response**, and how should budgets be shared?
2. ❓ Did these clusters **persist or dissolve** between ~2012 and ~2024?

**Next steps**

- 🔁 **Update the analysis with the observatory’s data.** The SDG Atlas 2026 has close counterparts of all five constraints at ~2012 and ~2024 for 343 municipalities: chronic malnutrition [`sdg2_2_dcn`](indicators/municipalities343-sdg02/), non-Spanish speakers [`sdg10_2_esp`](indicators/municipalities343-sdg10/), secondary dropout of girls and boys [`sdg4_1_asm` and `sdg4_1_ash`](indicators/municipalities343-sdg04/), and the Gini of years of schooling [`sdg10_4_gin`](indicators/municipalities343-sdg10/). Definitions differ from the 2020 Atlas, so compare patterns, not levels.
- 🧪 **Test robustness**, as the authors suggest: other neighbour definitions, other Max-p size thresholds, or another constrained-clustering method.
