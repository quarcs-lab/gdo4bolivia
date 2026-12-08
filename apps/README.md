# Web applications

Interactive GeoDevelopment apps for Bolivia, built on Google Earth Engine (GEE). They run in the browser.

| App | Launch | Source |
| --- | --- | --- |
| GeoExplorer v1.0 — Bolivia: space-time dynamics of population, night-time lights, land cover and GDP (2013–2019) | [geoexplorer1v100bolivia](https://carlos-mendez.projects.earthengine.app/view/geoexplorer1v100bolivia) | [`geoexplorer1v100bolivia.js`](geoexplorer1v100bolivia.js) |

## NTL4Bolivia's apps

[NTL4Bolivia](https://quarcs-lab.github.io/ntl4bolivia/), the Subnational Nighttime Lights Atlas of Bolivia, has an Earth Engine app for each of its six datasets (the observatory's `ntl_*` datasets) and a seventh for NASA's daily Black Marble nights. Click a place: the app draws three rings around it, 1, 5 and 10 km, and Earth Engine computes the plain mean or the population-weighted mean of the light in each ring, over the same images as the dataset. Their sources are in NTL4Bolivia's repository, [`gee-apps/`](https://github.com/quarcs-lab/ntl4bolivia/tree/main/gee-apps), not here. Add `#lang=es` to a link for Spanish.

| App | Dataset | What it charts | Source |
| --- | --- | --- | --- |
| [VIIRS-like lights, 1992–2024](https://carlos-mendez.projects.earthengine.app/view/ntl4bolivia-viirs-like-original) | `ntl_viirs` | every year, 1992–2024, over the VIIRS-like images of Cheng et al. (2026); the lines break at the seam between the satellite eras | [`viirs-like-original.js`](https://github.com/quarcs-lab/ntl4bolivia/blob/main/gee-apps/viirs-like-original.js) |
| [VIIRS-like lights, reharmonized](https://carlos-mendez.projects.earthengine.app/view/ntl4bolivia-viirs-like-reharmonized) | `ntl_viirs_rh` | every year, on one scale through the seam: the years before 2012 rescaled unit by unit | [`viirs-like-reharmonized.js`](https://github.com/quarcs-lab/ntl4bolivia/blob/main/gee-apps/viirs-like-reharmonized.js) |
| [DMSP-like lights, 1992–2024](https://carlos-mendez.projects.earthengine.app/view/ntl4bolivia-dmsp-like-original) | `ntl_dmsp` | every year, over the DMSP-like images of Chiovelli et al. (2026), in digital numbers | [`dmsp-like-original.js`](https://github.com/quarcs-lab/ntl4bolivia/blob/main/gee-apps/dmsp-like-original.js) |
| [DMSP-like lights, reharmonized](https://carlos-mendez.projects.earthengine.app/view/ntl4bolivia-dmsp-like-reharmonized) | `ntl_dmsp_rh` | every year, on one scale through the 2013–2014 seam | [`dmsp-like-reharmonized.js`](https://github.com/quarcs-lab/ntl4bolivia/blob/main/gee-apps/dmsp-like-reharmonized.js) |
| [Monthly VIIRS-like lights](https://carlos-mendez.projects.earthengine.app/view/ntl4bolivia-viirs-like-monthly-original) | `ntl_viirs_m` | the twelve months of a chosen year; the map shows any month from April 1992 to December 2024 | [`viirs-like-monthly-original.js`](https://github.com/quarcs-lab/ntl4bolivia/blob/main/gee-apps/viirs-like-monthly-original.js) |
| [Monthly lights, reharmonized](https://carlos-mendez.projects.earthengine.app/view/ntl4bolivia-viirs-like-monthly-reharmonized) | `ntl_viirs_m_rh` | the same, over reharmonized images that the app builds as it runs | [`viirs-like-monthly-reharmonized.js`](https://github.com/quarcs-lab/ntl4bolivia/blob/main/gee-apps/viirs-like-monthly-reharmonized.js) |
| [Black Marble, night by night](https://carlos-mendez.projects.earthengine.app/view/ntl4bolivia-black-marble-daily) | none | NASA's Black Marble daily light (VNP46A2), night by night since 19 January 2012, over a window of 1 to 24 months | [`black-marble-daily.js`](https://github.com/quarcs-lab/ntl4bolivia/blob/main/gee-apps/black-marble-daily.js) |

The apps are by Carlos Mendez (Nagoya University), after Jeff Howarth's (Middlebury College) *lights change time neighborhood* app, and are licensed CC BY 4.0, as the rest of NTL4Bolivia. NTL4Bolivia's [`gee-apps/README.md`](https://github.com/quarcs-lab/ntl4bolivia/blob/main/gee-apps/README.md) explains what each app computes. The pictures of their cards on the website are screenshots taken by `scripts/app_images.py`.

## Using the GEE source

1. Open the [Earth Engine code editor](https://code.earthengine.google.com/).
2. Paste the contents of a `.js` file into a new script and press **Run**.

`geoexplorer1v100bolivia.js` comes from [DS4Bolivia](https://github.com/quarcs-lab/ds4bolivia/tree/master/apps). It shows WorldPop population (`WorldPop/GP/100m/pop`), VIIRS night-time lights (`NOAA/VIIRS/DNB/ANNUAL_V21`), land cover and gridded GDP (`projects/sat-io/open-datasets/GRIDDED_EC-GDP`) for Bolivia's 339 municipalities.
