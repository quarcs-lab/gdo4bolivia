// The summaries of the Insights: one Markdown file per item and language, site/insights/<id>.<lang>.md,
// with a YAML front matter (title, subtitle) and four sections in this order:
//
//   ## Executive Summary | ## Core Concepts | ## Key Takeaways | ## Open Questions & Next Actions
//
// (in Spanish: Resumen ejecutivo | Conceptos clave | Conclusiones clave | Preguntas abiertas y próximos pasos).
// site/build.mjs renders them to assets/insights/<id>.<lang>.html; site/insights-check.mjs checks them.
// Links inside the site are written relative to the site's root (indicators/<id>/), as <base href> resolves them.
//
// Generic: nothing here names the project.
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Marked } from 'marked';
import YAML from 'yaml';

const SITE = dirname(fileURLToPath(import.meta.url));
export const INSIGHTS_DIR = join(SITE, 'insights');
export const SECTIONS = {
  en: ['Executive Summary', 'Core Concepts', 'Key Takeaways', 'Open Questions & Next Actions'],
  es: ['Resumen ejecutivo', 'Conceptos clave', 'Conclusiones clave', 'Preguntas abiertas y próximos pasos'],
};

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

const marked = new Marked({
  gfm: true,
  renderer: {
    // a code block without a language is a text flowchart (A -> B -> C): one styled line per row
    code({ text, lang }) {
      if (lang) return `<pre><code class="language-${esc(lang)}">${esc(text)}</code></pre>\n`;
      const rows = text.split('\n').filter((r) => r.trim()).map((r) =>
        `<li>${r.split(/\s*->\s*/).map((s) => `<span class="flow-step">${esc(s)}</span>`).join('<span class="flow-arrow" aria-hidden="true">→</span>')}</li>`);
      return `<ol class="flow" role="list">${rows.join('')}</ol>\n`;
    },
    // wide tables scroll sideways on small screens
    table(token) {
      const cell = (c, tag) => `<${tag}${c.align ? ` style="text-align:${c.align}"` : ''}>${this.parser.parseInline(c.tokens)}</${tag}>`;
      const head = `<tr>${token.header.map((c) => cell(c, 'th')).join('')}</tr>`;
      const body = token.rows.map((r) => `<tr>${r.map((c) => cell(c, 'td')).join('')}</tr>`).join('');
      return `<div class="table-wrap"><table><thead>${head}</thead><tbody>${body}</tbody></table></div>\n`;
    },
    // links that leave the site open in a new tab
    link({ href, title, tokens }) {
      const text = this.parser.parseInline(tokens);
      const external = /^https?:/.test(href);
      return `<a href="${esc(href)}"${title ? ` title="${esc(title)}"` : ''}${external ? ' target="_blank" rel="noopener noreferrer"' : ''}>${text}</a>`;
    },
  },
});

const plainText = (md) => md.replace(/\*\*|__|`/g, '').replace(/\[([^\]]+)\]\([^)]+\)/g, '$1').replace(/\s+/g, ' ').trim();

// { title, subtitle, sections: [{ heading, markdown }], summary (plain text of the first section), html }
export function readInsight(id, lang) {
  const file = join(INSIGHTS_DIR, `${id}.${lang}.md`);
  if (!existsSync(file)) return null;
  const src = readFileSync(file, 'utf8');
  const m = src.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
  const front = m ? YAML.parse(m[1]) || {} : {};
  const body = m ? m[2] : src;
  const sections = [];
  for (const part of body.split(/^## /m).slice(1)) {
    const nl = part.indexOf('\n');
    sections.push({ heading: part.slice(0, nl).trim(), markdown: part.slice(nl + 1).trim() });
  }
  return {
    file, title: front.title, subtitle: front.subtitle, sections,
    summary: sections[0] ? plainText(sections[0].markdown) : '',
    html: marked.parse(body),
    words: body.split(/\s+/).filter(Boolean).length,
  };
}
