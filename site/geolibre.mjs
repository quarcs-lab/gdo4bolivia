// "Open in GeoLibre": a GeoLibre project file (https://geolibre.app, the open-source GIS in the browser)
// for every indicator of the CONTENT_REGISTRY with `geolibre: true`. site/build.mjs runs it and writes
// _site/geolibre/<dataset>.geolibre.json; the website opens it with
// https://web.geolibre.app/?url=<that file> (a new tab, or the embedded viewer of the indicator page).
// Generic: everything comes from project.yaml, content.js and the datasets' metadata.
//
// The project draws the dataset's wide GeoJSON (data/<dataset>/<scale>/<dataset>_wide.geojson, one feature
// per unit, a property per variable and year), fetched by GeoLibre from this website, styled as GeoLibre
// styles a graduated layer by default: five natural-breaks classes in its viridis ramp, on the headline
// variable (`geo:map`, or the entry's `geolibre: { variable, year }`). A variable with several years opens
// as two layers, its first and its last year (or the first of geo:map `panels`, which keeps a series with
// breaks within one era) in classes pooled over both, side by side with GeoLibre's swipe. Every other
// <variable>_<year> (monthly data: <variable>_<YYYY>m<MM>) stays in the layers, so users can restyle them
// in the Style panel.
// The Spanish site links to a Spanish copy (labels from site/i18n/es/).
//
// GeoLibre draws a graduated layer from the class breaks stored in the project (it does not compute
// them when a project opens), so they are computed here with a port of GeoLibre's own natural breaks
// and colour ramp (packages/core/src/color-ramp.ts, MIT License, (c) the GeoLibre authors): the map
// opens exactly as GeoLibre's Style panel would draw it.

export const GEOLIBRE_APP = 'https://web.geolibre.app/';
export const GEOLIBRE_DIR = 'geolibre';
export const projectPath = (dataset, lang = 'en') => `${GEOLIBRE_DIR}/${dataset}${lang === 'en' ? '' : `.${lang}`}.geolibre.json`;

const CLASS_COUNT = 5;
const SCHEME = 'natural-breaks';
const RAMP = 'viridis';
const RAMPS = { viridis: ['#440154', '#31688e', '#35b779', '#fde725'] };   // GeoLibre's VECTOR_COLOR_RAMPS
const MAX_NATURAL_BREAK_SAMPLES = 1000;

// ------------------------------------------------------------------ GeoLibre's classification, ported
const hex = (v) => { const n = Number.parseInt(v.slice(1), 16); return { r: (n >> 16) & 255, g: (n >> 8) & 255, b: n & 255 }; };
const toHex = (c) => `#${[c.r, c.g, c.b].map((x) => x.toString(16).padStart(2, '0')).join('')}`;
const mix = (from, to, ratio) => {
  const a = hex(from); const b = hex(to);
  return toHex({ r: Math.round(a.r + (b.r - a.r) * ratio), g: Math.round(a.g + (b.g - a.g) * ratio), b: Math.round(a.b + (b.b - a.b) * ratio) });
};
export function rampColors(ramp, count) {
  const anchors = RAMPS[ramp];
  if (count <= 0) return [];
  if (count === 1) return [anchors.at(-1)];
  return Array.from({ length: count }, (_, i) => {
    const scaled = (i / (count - 1)) * (anchors.length - 1);
    const lo = Math.floor(scaled); const hi = Math.min(anchors.length - 1, Math.ceil(scaled));
    return mix(anchors[lo], anchors[hi], scaled - lo);
  });
}

const downsample = (values, max) => {
  if (values.length <= max) return values;
  const step = (values.length - 1) / (max - 1);
  return Array.from({ length: max }, (_, i) => values[Math.round(i * step)]);
};

// Jenks natural breaks as GeoLibre computes them: the class lower bounds (the minimum first)
export function naturalBreaks(values, count) {
  const sorted = downsample(Array.from(new Set(values)).sort((a, b) => a - b), MAX_NATURAL_BREAK_SAMPLES);
  if (sorted.length <= count) return sorted;
  const limits = Array.from({ length: sorted.length + 1 }, () => Array(count + 1).fill(0));
  const variance = Array.from({ length: sorted.length + 1 }, () => Array(count + 1).fill(Number.POSITIVE_INFINITY));
  for (let k = 1; k <= count; k += 1) { limits[1][k] = 1; variance[1][k] = 0; }
  for (let i = 2; i <= sorted.length; i += 1) {
    let sum = 0; let sumSquares = 0; let weight = 0;
    for (let lower = 1; lower <= i; lower += 1) {
      const current = i - lower + 1;
      const value = sorted[current - 1];
      weight += 1; sum += value; sumSquares += value * value;
      const v = sumSquares - (sum * sum) / weight;
      const previous = current - 1;
      if (previous === 0) continue;
      for (let k = 2; k <= count; k += 1) {
        const candidate = v + variance[previous][k - 1];
        if (variance[i][k] >= candidate) { limits[i][k] = current; variance[i][k] = candidate; }
      }
    }
    limits[i][1] = 1;
    variance[i][1] = sumSquares - (sum * sum) / Math.max(1, weight);
  }
  const breaks = Array(count).fill(sorted[0]);
  let i = sorted.length;
  for (let k = count; k >= 2; k -= 1) {
    const limit = Math.max(1, limits[i][k]);
    breaks[k - 1] = sorted[limit - 1];
    i = limit - 1;
  }
  breaks[0] = sorted[0];
  return breaks.filter((b, j) => Number.isFinite(b) && (j === 0 || b > breaks[j - 1]));
}

// GeoLibre's createGraduatedStops: one stop (class lower bound and colour) per class
export function graduatedStops(values, count = CLASS_COUNT, ramp = RAMP) {
  const finite = values.filter((v) => typeof v === 'number' && Number.isFinite(v));
  const colors = rampColors(ramp, count);
  if (!finite.length) return colors.map((color, value) => ({ value, color }));
  if (Math.min(...finite) === Math.max(...finite)) return [{ value: finite[0], color: colors.at(-1) }];
  const breaks = naturalBreaks(finite, count);
  const stopColors = breaks.length === count ? colors : rampColors(ramp, breaks.length);
  return breaks.map((value, i) => ({ value, color: stopColors[i] }));
}

// ------------------------------------------------------------------ the project of one indicator
const bboxOf = (features) => {
  const b = [Infinity, Infinity, -Infinity, -Infinity];
  const walk = (c) => {
    if (typeof c[0] === 'number') { b[0] = Math.min(b[0], c[0]); b[1] = Math.min(b[1], c[1]); b[2] = Math.max(b[2], c[0]); b[3] = Math.max(b[3], c[1]); return; }
    c.forEach(walk);
  };
  features.forEach((f) => f.geometry && walk(f.geometry.coordinates));
  return b.map((x) => Number(x.toFixed(4)));
};

// The variable GeoLibre maps: the dataset's headline (geo:map), unless the registry entry names another,
// `geolibre: { variable, year }` (e.g. a log column where our own maps classify on the log scale)
export function geolibreView(item, pkg) {
  const own = typeof item.geolibre === 'object' ? item.geolibre : {};
  const view = { ...pkg['geo:map'], ...own };
  if (!view.variable || !view.year) throw new Error(`${pkg.name}: geo:map needs a variable and a year for GeoLibre`);
  return view;
}

// Interface text of the projects, by language (the variables' labels come from the metadata and its translation)
const TEXT = {
  en: { department: 'Department', abstract: 'One feature per unit, a property per variable and year (<variable>_<year>); restyle any of them in the Style panel.',
    monthly: 'One feature per unit, a property per variable and month (<variable>_<YYYY>m<MM>); restyle any of them in the Style panel.' },
  es: { department: 'Departamento', abstract: 'Una entidad por unidad y una propiedad por variable y año (<variable>_<año>); cambie el estilo de cualquiera en el panel Estilo.',
    monthly: 'Una entidad por unidad y una propiedad por variable y mes (<variable>_<AAAA>m<MM>); cambie el estilo de cualquiera en el panel Estilo.' },
};
// A period as a wide column's suffix: 2024 -> "2024", "2024-12" -> "2024m12"
export const periodSuffix = (p) => String(p).replace(/^(\d{4})-(\d{2})$/, '$1m$2');
const SUFFIX = /_(\d{4}(?:m\d{2})?)$/;
// A suffix as a label: "2024", or "Dec 2024" in the project's language
const periodLabel = (suffix, lang) => {
  const m = String(suffix).match(/^(\d{4})m(\d{2})$/);
  if (!m) return String(suffix);
  return `${new Date(Date.UTC(2000, Number(m[2]) - 1, 1)).toLocaleDateString(lang, { month: 'short', timeZone: 'UTC' })} ${m[1]}`;
};

// One project: the dataset's wide GeoJSON styled on the variable in its last year and, when the variable has
// an earlier year, also in its first, the two in classes pooled over both years and opened side by side with
// GeoLibre's swipe (split map)
export function geolibreProject({ item, pkg, geojson, siteUrl, siteName, lang = 'en', tr = null }) {
  const res = pkg.resources[0];
  const view = geolibreView(item, pkg);
  const fields = Object.fromEntries(res.schema.fields.map((f) => [f.name, f]));
  const label = tr?.meta?.fields?.[view.variable]?.title || fields[view.variable]?.title || view.variable;
  // the Atlas's two periods are nominal years (their fields record the actual ones, geo:reference_years)
  const nominal = res.schema.fields.some((f) => f['geo:reference_years']);
  const yearLabel = (y) => (nominal ? `~${y}` : periodLabel(y, lang));
  const numeric = (y) => geojson.features.some((f) => typeof f.properties[`${view.variable}_${y}`] === 'number');
  const years = Object.keys(geojson.features[0].properties)
    .filter((k) => k.startsWith(`${view.variable}_`) && k.slice(view.variable.length).match(SUFFIX)?.index === 0)
    .map((k) => k.match(SUFFIX)[1]).filter(numeric).sort();
  const last = periodSuffix(view.year);
  if (!years.includes(last)) throw new Error(`${pkg.name}: ${view.variable}_${last} is not in ${res['geo:geojson']}`);
  const panels = (pkg['geo:map']?.panels || []).map(periodSuffix);
  const firstShown = panels.length === 2 && years.includes(panels[0]) ? panels[0] : years[0];
  const shown = [...new Set([firstShown, last])];   // first year (or panel) and the last, or just the one
  const monthly = /m\d{2}$/.test(last);
  const values = shown.flatMap((y) => geojson.features.map((f) => f.properties[`${view.variable}_${y}`]));
  const stops = graduatedStops(values);
  const text = TEXT[lang] || TEXT.en;
  const bbox = bboxOf(geojson.features);
  const creators = pkg.sources.filter((s) => s['geo:role'] === 'original').map((s) => s['geo:creator']).filter(Boolean);
  const pageUrl = `${siteUrl}${item.section}/${item.id}/${lang === 'en' ? '' : `?lang=${lang}`}`;
  const title = tr?.item?.title || item.title;
  const layer = (year) => {
    const column = `${view.variable}_${year}`;
    return {
      id: `${pkg.name}-${year}`,
      name: `${label}, ${yearLabel(year)}`,
      type: 'geojson',
      source: { type: 'geojson', data: `${siteUrl}${res['geo:geojson']}` },
      visible: true,
      opacity: 1,
      metadata: {},
      style: {
        fillColor: '#3b82f6', fillOpacity: 0.8, strokeColor: '#ffffff', strokeWidth: 0.4, strokeOpacity: 0.6,
        vectorStyleMode: 'graduated', vectorStyleProperty: column, vectorStyleClassCount: CLASS_COUNT,
        vectorStyleColorRamp: RAMP, vectorStyleClassificationScheme: SCHEME,
        vectorStyleStops: stops, vectorStyleExpression: '',
      },
      // the click popup shows in GeoLibre's Identify mode; the hover tooltip shows the name and value at once
      popup: {
        click: true, hover: true, titleField: 'name', showFeatureId: false,
        fields: [
          { field: 'department', label: text.department },
          { field: column, label: `${label}, ${yearLabel(year)}`, kind: 'number', format: { decimals: 2 }, hover: true },
          { field: 'geo_id', label: 'geo_id' },
        ],
      },
      descriptiveMetadata: {
        title: tr?.meta?.title || pkg.title,
        abstract: `${tr?.item?.summary || pkg.description} ${monthly ? text.monthly : text.abstract}`,
        license: pkg.licenses?.[0]?.name || '',
        attribution: [...creators, siteName].join('; '),
        links: [{ href: pageUrl }],
      },
    };
  };
  const layers = shown.map(layer);
  const project = {
    version: '0.2.0',
    name: `${title} · ${siteName}`,
    mapView: { center: [Number(((bbox[0] + bbox[2]) / 2).toFixed(4)), Number(((bbox[1] + bbox[3]) / 2).toFixed(4))], zoom: 5, bearing: 0, pitch: 0, bbox },
    layers,
    selectedLayerId: layers.at(-1).id,
    // the map's legend panel, open (GeoLibre draws it from the layers' classes, the same in both years)
    legend: { title: `${label}, ${shown.map(yearLabel).join(' | ')}`, groupByLayer: false, order: [], overrides: {}, panelVisible: true, panelPosition: 'bottom-right' },
  };
  if (layers.length === 2) {
    // GeoLibre's swipe: the first year on the left, the last on the right. A project's plugin block replaces
    // the active plugins, so it lists the ones GeoLibre activates by default (layer control, deck.gl, effects)
    project.plugins = {
      manifestUrls: [],
      activePluginIds: ['maplibre-layer-control', 'maplibre-deckgl-viz', 'maplibre-atmosphere-effects', 'maplibre-gl-swipe'],
      mapControlPositions: { 'maplibre-gl-swipe': 'top-left' },
      settings: { 'maplibre-gl-swipe': { orientation: 'vertical', position: 50, collapsed: false, active: true,
        leftLayers: [layers[0].id], rightLayers: [layers[1].id], isDragging: false } },
    };
  }
  return project;
}

// Writes the projects of the flagged indicators into the site, one per language (geolibre/<dataset>.geolibre.json,
// geolibre/<dataset>.<lang>.geolibre.json from site/i18n/<lang>/); returns their number
export function writeGeolibreProjects({ registry, readJSON, write, siteUrl, siteName, langs = [] }) {
  let n = 0;
  const optional = (p) => { try { return readJSON(p); } catch { return null; } };
  for (const item of registry.filter((i) => i.type === 'indicator' && i.geolibre)) {
    for (const dataset of item.datasets || [item.dataset]) {
      const pkg = readJSON(`data/${dataset}/datapackage.json`);
      const geojson = readJSON(pkg.resources[0]['geo:geojson']);
      // the code tab maps the same column as the project
      const view = geolibreView(item, pkg);
      const column = `${view.variable}_${periodSuffix(view.year)}`;
      if (item.code?.geolibre && !item.code.geolibre.includes(`"${column}"`)) {
        throw new Error(`${item.id}: its geolibre code tab does not map ${column}, as its GeoLibre project does`);
      }
      for (const lang of ['en', ...langs]) {
        const tr = lang === 'en' ? null : {
          item: optional(`site/i18n/${lang}/content.json`)?.items?.[item.id],
          meta: optional(`site/i18n/${lang}/metadata/${dataset}.json`),
        };
        write(projectPath(dataset, lang), `${JSON.stringify(geolibreProject({ item, pkg, geojson, siteUrl, siteName, lang, tr }), null, 1)}\n`);
        n += 1;
      }
    }
  }
  return n;
}
