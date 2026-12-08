// Interactive indicator map (Leaflet), loaded only on indicator pages. It draws the dataset's values
// (assets/data/<dataset>.json, written by site/build.mjs from data/) on the units of its scale
// (assets/data/<scale>.geojson, written by scripts/web_boundaries.py), in five Fisher-Jenks classes
// over the keyless basemap of project.yaml's `site` block. When a variable has two or more years,
// "Change" maps its difference between the first and the last (or the two periods of geo:map `panels`,
// which never straddle a break in the series), in classes split at zero. Monthly data ("2024-12") get a
// Year and a Month select. Very skewed variables that are never negative (or geo:map `classify: "log"`)
// are classified on logs, zeros in the lowest class.
import React, { useEffect, useMemo, useRef, useState } from 'react';
import L from 'leaflet';
import { MAP_VIEW } from './content.js';
import { t, language, fetchMetadataTranslation } from './i18n.js';

const SITE = __SITE_CONFIG__;   // project.yaml `site`, injected by the build
const COLORS = { background: '#071417', no_data: '#5c6b6a', classes: ['#1f8a80', '#ec8f99', '#ffd9de'], ...(SITE.colors || {}) };
const BASEMAP = SITE.basemap || {};
// project.yaml `site.boundary_credit`: one text, or one per scale (map) with a `default`
const creditOf = (scale) => {
  const c = SITE.boundary_credit;
  const text = c && typeof c === 'object' ? (c[scale] || c.default) : c;
  return text ? String(text).replace(/</g, '&lt;') : '';
};
const boundaryCredit = (scale) => {
  const own = creditOf(scale);
  const outlines = creditOf('department');
  if (!own) return '';
  return `${t('Boundaries:')} ${own}${outlines && outlines !== own ? `; ${t('department outlines:')} ${outlines}` : ''}`;
};
// Change maps: falls (most negative first) and rises (smallest first), up to three classes each
const FALLS = ['#13605f', '#3f9c8f', '#9fd3c7'];
const RISES = ['#f3b3bc', '#ec8f99', '#d84a64'];
const CHANGE = 'change';
const N_CLASSES = 5;

const cache = {};
const getJSON = (url) => cache[url] || (cache[url] = fetch(url).then((r) => {
  if (!r.ok) throw new Error(`${r.status} ${url}`);
  return r.json();
}).catch((err) => { delete cache[url]; throw err; }));

// Fisher-Jenks natural breaks: the upper bound of each of k classes (exact, O(k n²); n is a few hundred)
const jenks = (values, k) => {
  const x = [...values].sort((a, b) => a - b);
  const n = x.length;
  if (n <= k) return x;
  const lower = Array.from({ length: n + 1 }, () => Array(k + 1).fill(0));
  const cost = Array.from({ length: n + 1 }, () => Array(k + 1).fill(Infinity));
  for (let j = 1; j <= k; j++) { lower[1][j] = 1; cost[1][j] = 0; }
  for (let l = 2; l <= n; l++) {
    let s = 0, s2 = 0, w = 0;
    for (let m = 1; m <= l; m++) {
      const i = l - m + 1, v = x[i - 1];
      s += v; s2 += v * v; w += 1;
      const variance = s2 - (s * s) / w;
      if (i > 1) for (let j = 2; j <= k; j++) {
        if (cost[l][j] >= variance + cost[i - 1][j - 1]) { lower[l][j] = i; cost[l][j] = variance + cost[i - 1][j - 1]; }
      }
    }
    lower[l][1] = 1; cost[l][1] = s2 - (s * s) / w;
  }
  const breaks = Array(k).fill(0);
  let end = n;
  for (let j = k; j >= 1; j--) { breaks[j - 1] = x[end - 1]; end = lower[end][j] - 1; }
  return breaks;
};

// Colours of k classes, interpolated along a list of colours (low ... high)
const hex = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16));
const ramp = (anchors, k) => Array.from({ length: k }, (_, i) => {
  const t = (i / (k - 1)) * (anchors.length - 1), a = Math.floor(t), f = t - a;
  const [c0, c1] = [hex(anchors[a]), hex(anchors[Math.min(a + 1, anchors.length - 1)])];
  return `#${c0.map((v, j) => Math.round(v + (c1[j] - v) * f).toString(16).padStart(2, '0')).join('')}`;
});
const PALETTE = COLORS.ramp && COLORS.ramp.length === N_CLASSES ? COLORS.ramp : ramp(COLORS.classes, N_CLASSES);

const fmt = (v) => {
  if (v === null || v === undefined) return t('No data');
  if (Number.isNaN(v)) return t('No data');
  const a = Math.abs(v);
  if (a >= 1000) return Math.round(v).toLocaleString('en-US');
  if (a >= 100) return v.toFixed(1);
  if (a >= 1) return v.toFixed(2);
  return String(Number(v.toPrecision(3)));
};

const signed = (v) => (v === null || v === undefined || Number.isNaN(v) ? t('No data') : `${v > 0 ? '+' : ''}${fmt(v)}`);

// Classes of a change split at zero: Fisher-Jenks within the falls and within the rises
const changeClasses = (present) => {
  const neg = present.filter((v) => v < 0), pos = present.filter((v) => v >= 0);
  const k = (v) => Math.min(3, new Set(v).size, Math.max(1, Math.floor(v.length / 5)));   // about 5+ units per class
  const kNeg = neg.length ? k(neg) : 0, kPos = pos.length ? k(pos) : 0;
  const negBreaks = kNeg ? jenks(neg, kNeg) : [];
  const posBreaks = kPos ? jenks(pos, kPos) : [];
  return {
    breaks: [...negBreaks, ...posBreaks],
    colors: [...FALLS.slice(3 - kNeg), ...RISES.slice(0, kPos)],
    lows: [...negBreaks.map((_, i) => (i === 0 ? Math.min(...neg) : negBreaks[i - 1])),
      ...posBreaks.map((_, i) => (i === 0 ? Math.min(...pos) : posBreaks[i - 1]))],
  };
};

const useMapData = (dataset, lang) => {
  const [state, setState] = useState({ status: 'loading' });
  useEffect(() => {
    let live = true;
    setState((s) => (s.status === 'ready' && s.dataset === dataset ? s : { status: 'loading' }));
    getJSON(`assets/data/${dataset}.json`)
      .then((data) => Promise.all([data, getJSON(`assets/data/${data.scale}.geojson`), getJSON('assets/data/department.geojson'), fetchMetadataTranslation(dataset, lang)]))
      .then(([data, units, departments, tr]) => {
        const labelled = tr ? { ...data, variables: data.variables.map((v) => ({ ...v, title: tr.fields?.[v.name]?.title || v.title })) } : data;
        if (live) setState({ status: 'ready', dataset, data: labelled, units, departments });
      })
      .catch(() => { if (live) setState({ status: 'error' }); });
    return () => { live = false; };
  }, [dataset, lang]);
  return state;
};

// A monthly period, "2024-12", as "Dec 2024" in the page's language
const monthName = (m, lang) => new Date(Date.UTC(2000, Number(m) - 1, 1)).toLocaleDateString(lang, { month: 'short', timeZone: 'UTC' });
const periodText = (p, lang) => (/^\d{4}-\d{2}$/.test(String(p)) ? `${monthName(p.slice(5), lang)} ${p.slice(0, 4)}` : String(p));

const Select = ({ id, label, value, onChange, options, disabled }) => (
  <label htmlFor={id} className="flex flex-col gap-1 text-xs font-semibold uppercase tracking-wider text-salt-400 min-w-0">
    {label}
    <select id={id} value={value} onChange={(e) => onChange(e.target.value)} disabled={disabled}
            className="w-full rounded-lg bg-lagoon-900 border border-white/15 px-3 py-2 text-sm font-normal normal-case tracking-normal text-salt-100 disabled:opacity-70 focus:border-brand-turquoise">
      {options.map(([v, text]) => <option key={v} value={v}>{text}</option>)}
    </select>
  </label>
);

export default function IndicatorMap({ datasets, id = 'map' }) {
  const [dataset, setDataset] = useState(datasets[0]);
  const lang = language();
  const state = useMapData(dataset, lang);
  const [choice, setChoice] = useState({ variable: null, year: null });
  const el = useRef(null);
  const leaflet = useRef(null);
  const current = useRef({});

  // The dataset's headline variable and year by default
  const data = state.status === 'ready' ? state.data : null;
  const variable = data && (data.variables.find((v) => v.name === choice.variable)
    || data.variables.find((v) => v.name === data.default?.variable) || data.variables[0]);
  const years = variable ? Object.keys(variable.years).sort() : [];
  const monthly = data?.freq === 'monthly';
  // "Change" compares the dataset's two panels when the variable has both (they stay within one era of a
  // series with breaks), else its first and last period
  const panels = (data?.default?.panels || []).map(String);
  const [first, last] = panels.length === 2 && panels.every((p) => years.includes(p)) ? panels : [years[0], years[years.length - 1]];
  const changeLabel = t('Change {first}→{last}', { first: periodText(first, lang), last: periodText(last, lang) });
  const year = choice.year === CHANGE && years.length > 1 ? CHANGE
    : years.includes(String(choice.year)) ? String(choice.year)
      : years.includes(String(data?.default?.year)) && variable?.name === data?.default?.variable ? String(data.default.year) : years[years.length - 1];
  const isChange = year === CHANGE;
  const yearText = isChange ? t('between {first} and {last}', { first: periodText(first, lang), last: periodText(last, lang) }) : periodText(year, lang);
  // Monthly data: a Year select (with "Change") and a Month select of the year's months
  const calendarYears = monthly ? [...new Set(years.map((p) => p.slice(0, 4)))] : [];
  const monthsOf = (y) => years.filter((p) => p.startsWith(`${y}-`));
  const pickYear = (y) => {
    if (y === CHANGE) return setChoice((c) => ({ ...c, year: CHANGE }));
    const inYear = monthsOf(y);
    const month = !isChange && year ? year.slice(5) : null;
    return setChoice((c) => ({ ...c, year: inYear.find((p) => p.slice(5) === month) || inYear[inYear.length - 1] }));
  };
  const logClasses = data?.default?.classify === 'log' && variable?.name === data?.default?.variable;

  // Values by geo_id, classes and legend for the chosen variable and year (or change)
  const view = useMemo(() => {
    if (!variable || !year) return null;
    const valueAt = (i) => {
      if (!isChange) return variable.years[year][i];
      const [a, b] = [variable.years[first][i], variable.years[last][i]];
      return a === null || b === null ? null : Number((b - a).toPrecision(6));
    };
    const values = Object.fromEntries(data.units.map((u, i) => [u, valueAt(i)]));
    const present = Object.values(values).filter((v) => v !== null);
    if (isChange) {
      const sorted = [...present].sort((a, b) => a - b);
      const { breaks, colors, lows } = changeClasses(present);
      const classOf = (v) => (v === null ? -1 : breaks.findIndex((b) => v <= b + Math.abs(b) * 1e-9 + 1e-12));
      const counts = breaks.map((_, i) => present.filter((v) => classOf(v) === i).length);
      const ranked = data.units.filter((u) => values[u] !== null).sort((a, b) => values[b] - values[a]);
      return { values, breaks, lows, counts, classOf, colors, ranked, min: sorted[0], max: sorted[sorted.length - 1],
        missing: data.units.length - present.length, skewed: false, change: true,
        rises: present.filter((v) => v > 0).length, falls: present.filter((v) => v < 0).length };
    }
    const sorted = [...present].sort((a, b) => a - b);
    // classify very skewed values that are never negative (e.g. density, light) on logs: the classes are
    // natural breaks of the logs of the positive values, and zeros fall in the lowest class
    const positives = sorted.filter((v) => v > 0);
    const skewed = sorted[0] >= 0 && positives.length > N_CLASSES
      && (logClasses || positives[positives.length - 1] / positives[Math.floor(positives.length / 2)] > 20);
    const breaks = skewed
      ? jenks(positives.map(Math.log), Math.min(N_CLASSES, new Set(positives).size)).map(Math.exp)
      : jenks(present, Math.min(N_CLASSES, new Set(present).size));
    const classOf = (v) => (v === null ? -1 : breaks.findIndex((b) => v <= b + Math.abs(b) * 1e-9 + 1e-12));
    const counts = breaks.map((_, i) => present.filter((v) => classOf(v) === i).length);
    const ranked = data.units.filter((u) => values[u] !== null).sort((a, b) => values[b] - values[a]);
    const colors = breaks.length === N_CLASSES ? PALETTE : ramp(COLORS.ramp || COLORS.classes, Math.max(breaks.length, 2));
    const lows = breaks.map((_, i) => (i === 0 ? sorted[0] : breaks[i - 1]));
    return { values, breaks, lows, counts, classOf, colors, ranked, min: sorted[0], max: sorted[sorted.length - 1], missing: data.units.length - present.length, skewed };
  }, [data, variable, year, isChange, first, last, logClasses]);
  current.current = { view, variable, year, yearText };

  // Create the map once the boundaries are in
  useEffect(() => {
    if (state.status !== 'ready' || leaflet.current || !el.current) return undefined;
    if (!document.querySelector('link[data-leaflet]')) {
      const link = Object.assign(document.createElement('link'), { rel: 'stylesheet', href: 'assets/leaflet.css' });
      link.dataset.leaflet = '';
      document.head.appendChild(link);
    }
    const map = L.map(el.current, { center: MAP_VIEW.center, zoom: MAP_VIEW.zoom, minZoom: 4, maxZoom: 11, zoomSnap: 0.5, scrollWheelZoom: false, attributionControl: false });
    L.control.attribution({ prefix: false }).addAttribution([boundaryCredit(state.data && state.data.scale), BASEMAP.attribution].filter(Boolean).join(' · ')).addTo(map);
    map.createPane('labels').style.zIndex = 650;
    map.getPane('labels').style.pointerEvents = 'none';
    if (BASEMAP.base) L.tileLayer(BASEMAP.base, { maxZoom: 16 }).addTo(map);
    if (BASEMAP.labels) L.tileLayer(BASEMAP.labels, { maxZoom: 16, pane: 'labels' }).addTo(map);
    const style = (f) => {
      const { view: v } = current.current;
      const c = v ? v.classOf(v.values[f.properties.geo_id]) : -1;
      return { color: COLORS.background, weight: 0.5, fillOpacity: 0.85, fillColor: c < 0 ? COLORS.no_data : v.colors[c] };
    };
    const units = L.geoJSON(state.units, {
      style,
      onEachFeature: (f, layer) => {
        layer.bindTooltip(() => {
          const { view: v, variable: va, yearText: y } = current.current;
          const name = String(f.properties.name).replace(/</g, '&lt;');
          const value = v?.change ? signed(v.values[f.properties.geo_id]) : fmt(v?.values[f.properties.geo_id]);
          return `<strong>${name}</strong><br>${va ? `${v?.change ? t('Change in ') : ''}${va.title.replace(/</g, '&lt;')} (${y}): ${value}` : ''}`;
        }, { sticky: true, className: 'gdo-tooltip', direction: 'top', offset: [0, -8] });
        layer.on({ mouseover: () => layer.setStyle({ weight: 2, color: '#ffffff' }), mouseout: () => units.resetStyle(layer) });
      },
    }).addTo(map);
    L.geoJSON(state.departments, { interactive: false, style: { color: '#e3ecea', weight: 1.2, opacity: 0.7, fill: false } }).addTo(map);
    map.fitBounds(units.getBounds(), { padding: [8, 8] });
    leaflet.current = { map, units, style };
    return undefined;
  }, [state.status]);

  useEffect(() => () => { if (leaflet.current) { leaflet.current.map.remove(); leaflet.current = null; } }, []);
  useEffect(() => { if (leaflet.current) leaflet.current.units.setStyle(leaflet.current.style); }, [view]);

  const pick = (key) => (value) => setChoice((c) => ({ ...c, [key]: value }));
  const nameOf = useMemo(() => Object.fromEntries((state.units?.features || []).map((f) => [f.properties.geo_id, f.properties.name])), [state.units]);
  const unitInner = variable?.unit?.match(/\(([^)]*)\)/)?.[1];   // "index (0-100)" -> "0-100"
  const unit = variable?.unit && !variable.title.includes(variable.unit) && !(unitInner && variable.title.includes(`(${unitInner})`))
    ? ` (${variable.unit})` : '';

  return (
    <div>
      <div className={`grid grid-cols-1 gap-3 mb-4 ${datasets.length > 1 ? `sm:grid-cols-[minmax(0,1fr)_minmax(0,2fr)_8rem${monthly ? '_8rem' : ''}]` : monthly ? 'sm:grid-cols-[minmax(0,1fr)_8rem_8rem]' : 'sm:grid-cols-[minmax(0,1fr)_8rem]'}`}>
        {datasets.length > 1 && <Select id={`${id}-dataset`} label={t('Dataset')} value={dataset} onChange={(d) => { setDataset(d); setChoice({ variable: null, year: null }); }} options={datasets.map((d) => [d, d])} />}
        <Select id={`${id}-variable`} label={t('Variable')} value={variable?.name || ''} onChange={(v) => setChoice({ variable: v, year: null })}
                options={(data?.variables || []).map((v) => [v.name, `${v.title} (${v.name})`])} disabled={!data} />
        {monthly ? <>
          <Select id={`${id}-year`} label={t('Year')} value={isChange ? CHANGE : (year || '').slice(0, 4)} onChange={pickYear}
                  options={[...calendarYears.map((y) => [y, y]), ...(years.length > 1 ? [[CHANGE, changeLabel]] : [])]} disabled={years.length < 2} />
          <Select id={`${id}-month`} label={t('Month')} value={isChange ? '' : year || ''} onChange={pick('year')}
                  options={isChange ? [['', '–']] : monthsOf((year || '').slice(0, 4)).map((p) => [p, monthName(p.slice(5), lang)])} disabled={isChange} />
        </> : (
          <Select id={`${id}-year`} label={t('Year')} value={year || ''} onChange={pick('year')}
                  options={[...years.map((y) => [y, y]), ...(years.length > 1 ? [[CHANGE, changeLabel]] : [])]} disabled={years.length < 2} />
        )}
      </div>
      <div className="relative rounded-xl overflow-hidden border border-white/10 bg-lagoon-900">
        <div ref={el} role="region" aria-label={variable ? (isChange ? t('Interactive map of the change in {v} {when} by municipality', { v: variable.title, when: yearText }) : t('Interactive map of {v} in {year} by municipality', { v: variable.title, year: yearText })) : t('Interactive map')}
             aria-describedby={`${id}-summary`} className="h-[420px] sm:h-[520px] w-full" />
        {state.status !== 'ready' && (
          <p className="absolute inset-0 flex items-center justify-center text-sm text-salt-400 p-6 text-center" role={state.status === 'error' ? 'alert' : 'status'}>
            {state.status === 'error' ? t('The map could not be loaded.') : t('Loading the map…')}
          </p>
        )}
      </div>
      {view && (
        <div className="mt-4 grid grid-cols-1 md:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] gap-6 text-sm">
          <div>
            <p id={`${id}-summary`} className="text-salt-300 mb-3">
              {view.change
                ? t('Change in {v} {when}: {min} to {max} across {n} municipalities; it rose in {rises} and fell in {falls}', { v: `${variable.title}${unit}`, when: yearText, min: signed(view.min), max: signed(view.max), n: data.units.length - view.missing, rises: view.rises, falls: view.falls })
                : t('{v}, {year}: {min} to {max} across {n} municipalities', { v: `${variable.title}${unit}`, year: yearText, min: fmt(view.min), max: fmt(view.max), n: data.units.length - view.missing })}
              {view.missing > 0 && t(', {n} without data', { n: view.missing })}. {t('Hover over or tap a municipality for its value.')}
            </p>
            <ul className="space-y-1.5" aria-label={t('Legend')}>
              {view.breaks.map((b, i) => (
                <li key={i} className="flex items-center gap-2 text-salt-300">
                  <span className="w-5 h-3.5 rounded-sm flex-shrink-0" style={{ background: view.colors[i] }} aria-hidden="true"></span>
                  {view.change ? `${signed(view.lows[i])} – ${signed(b)}` : `${fmt(view.lows[i])} – ${fmt(b)}`} <span className="text-salt-400">({view.counts[i]})</span>
                </li>
              ))}
              {view.missing > 0 && (
                <li className="flex items-center gap-2 text-salt-300">
                  <span className="w-5 h-3.5 rounded-sm flex-shrink-0" style={{ background: COLORS.no_data }} aria-hidden="true"></span>{t('No data')} <span className="text-salt-400">({view.missing})</span>
                </li>
              )}
            </ul>
            <p className="text-xs text-salt-400 mt-3">{view.change ? t("Final minus initial value; Fisher–Jenks natural breaks within the falls (green) and within the rises (rose), so the classes split at zero. Whether a rise is progress depends on the variable.") : `${t('Fisher–Jenks natural breaks')}${view.skewed ? (view.min === 0 ? t(', computed on the logs of the positive values because they are very skewed; zeros are in the lowest class') : t(', computed on logs because the values are very skewed')) : ''}.`} {t('Holes are salt flats and lakes outside any municipality.')}</p>
          </div>
          <div className="grid grid-cols-2 gap-4">
            {[[t('Highest'), view.ranked.slice(0, 5)], [t('Lowest'), view.ranked.slice(-5).reverse()]].map(([label, list]) => (
              <div key={label}>
                <h3 className="text-xs font-bold uppercase tracking-widest text-salt-400 mb-2">{label}</h3>
                <ol className="space-y-1 text-salt-300">
                  {list.map((u) => <li key={u} className="flex justify-between gap-2"><span className="truncate">{nameOf[u] || u}</span><span className="font-mono text-xs text-salt-200">{view.change ? signed(view.values[u]) : fmt(view.values[u])}</span></li>)}
                </ol>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
