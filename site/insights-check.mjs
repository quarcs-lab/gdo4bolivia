// Check that every insight (type 'insight' in CONTENT_REGISTRY) has the structure of an insight page:
//   - its summary in every language, site/insights/<id>.<lang>.md, with a title, a subtitle and the four
//     sections in order (site/insights.mjs SECTIONS);
//   - the card's title and summary equal to the summary's title and subtitle, and its description equal to
//     the Executive Summary, in English (content.js) and in each translation (i18n/<lang>/content.json);
//   - the full citation, the DOI and a link to it, and its image;
//   - videos are optional; an insight that has any (`media`, `kind: 'youtube'`, `lang`) has one in each language.
// site/build.mjs runs it first and stops on an error.  `node site/insights-check.mjs` runs it alone.
//
// Generic: nothing here names the project.
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { readInsight, SECTIONS } from './insights.mjs';

const SITE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(SITE, '..');

export async function runInsightsCheck() {
  const C = await import(pathToFileURL(join(SITE, 'src/content.js')));
  const i18n = join(SITE, 'i18n');
  const langs = existsSync(i18n) ? readdirSync(i18n).filter((l) => existsSync(join(i18n, l, 'content.json'))) : [];
  const tr = Object.fromEntries(langs.map((l) => [l, JSON.parse(readFileSync(join(i18n, l, 'content.json'), 'utf8'))]));
  const errors = [];
  const warnings = [];
  for (const item of C.CONTENT_REGISTRY.filter((i) => i.type === 'insight')) {
    const err = (m) => errors.push(`${item.id}: ${m}`);
    if (!item.citation) err('no citation');
    if (!item.doi) err('no doi');
    else if (!(item.links || []).some((l) => l.url === item.doi)) err('no link to the DOI in links');
    if (!item.image || !existsSync(join(ROOT, item.image))) err(`image missing (${item.image})`);
    for (const lang of ['en', ...langs]) {
      const s = readInsight(item.id, lang);
      if (!s) { err(`no summary site/insights/${item.id}.${lang}.md`); continue; }
      const card = lang === 'en' ? item : { ...item, ...(tr[lang].items?.[item.id] || {}) };
      const want = SECTIONS[lang];
      const got = s.sections.map((x) => x.heading);
      if (want ? got.join('|') !== want.join('|') : got.length !== 4) err(`${lang}: sections ${JSON.stringify(got)}, expected ${JSON.stringify(want || '4 sections')}`);
      if (!s.title || !s.subtitle) err(`${lang}: the front matter needs a title and a subtitle`);
      if (card.title !== s.title) err(`${lang}: title differs from the summary's title "${s.title}"`);
      if (card.summary !== s.subtitle) err(`${lang}: summary differs from the summary's subtitle`);
      if (card.description !== s.summary) err(`${lang}: description differs from the Executive Summary`);
      const videos = (item.media || []).filter((m) => m.kind === 'youtube');
      if (videos.length && !videos.some((m) => m.lang === lang && m.id)) err(`${lang}: no YouTube video in this language (the others have one)`);
      if (s.words > 2500) warnings.push(`${item.id}: the ${lang} summary has ${s.words} words; keep it short (under 20% of the paper)`);
    }
  }
  for (const w of warnings) console.warn(`insights-check: warning: ${w}`);
  for (const e of errors) console.error(`insights-check: ${e}`);
  return errors.length === 0;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const ok = await runInsightsCheck();
  if (ok) console.log('insights-check: every insight has its summaries, citation and DOI');
  process.exit(ok ? 0 : 1);
}
