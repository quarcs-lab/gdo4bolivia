---
name: create-insight-page
description: Turn a published paper (a PDF, plus its two video summaries) into an insight page on the observatory's website — a pedagogical summary in English and Spanish, the YouTube video in the visitor's language, the full citation with the DOI, and a card image that pairs an AI-drawn picture with a map drawn from the official boundaries. Use when the user hands over a paper for the Insights section ("add this paper to Insights", "create the insight page for ...", "/create-insight-page"), or asks to redo an existing insight in this format.
---

# Create an insight page

One run takes a published paper to a page at `<website>insights/<id>/`. Generic: the project's name, site
and palette come from `project.yaml`, `site/src/content.js` and `CLAUDE.md`; nothing here names a country.

## What an insight page is

| Element | Where it lives | Shown |
| --- | --- | --- |
| Summary, English and Spanish | `site/insights/<id>.en.md`, `site/insights/<id>.es.md` | the page body, rendered by `site/insights.mjs` |
| Title, subtitle | the summary's front matter = the item's `title` and `summary` (EN in `content.js`, ES in `site/i18n/es/content.json`) | the card and the page header |
| Executive Summary | the first section = the item's `description` (both languages) | search, structured data, no-JS page |
| Videos (optional) | `media: [{ kind: 'youtube', id, lang: 'en', label }, { ..., lang: 'es', label }]`, or `[]` for none | only the one in the visitor's language (English otherwise) |
| Citation, DOI | `citation`, `doi`, and `links: [{ label: 'Read the paper', url: <doi>, kind: 'paper' }]` | "Cite this paper" at the end; the button in the sidebar |
| Card image | `images/insights/<id>.webp` (1600 × 900) from `scripts/insight_images.py` | the card, the header, link previews |

`node site/insights-check.mjs` enforces it (the site build runs it and stops on an error). Videos are optional, but an insight with videos needs one in each language.

## Steps

1. **Read the whole paper**, every page, figures included. Check the citation and the DOI against it
   (authors, year, title, journal, volume, issue, pages). Add only published work with a DOI.
2. **Ask the user** for anything missing: whether there are videos and, if so, the two YouTube links (English, Spanish), and whether a
   follow-up with the observatory's data belongs in the next steps. Do not assume.
3. **Draft the summary** (spec below) in English, then in natural Spanish (not a literal translation;
   numbers keep the decimal point, as on the site's maps). Links inside the site are relative to its root
   (`indicators/<id>/`). Show both to the user and **wait for approval**.
4. **The item** in `CONTENT_REGISTRY` (`type: 'insight'`, `section: 'insights'`, `subtype: 'Paper'`): copy the
   front matter's title and subtitle into `title`/`summary`, and the Executive Summary's plain text (no `**`,
   backticks or link syntax) into `description`; the same three in `site/i18n/es/content.json` `items.<id>`
   with the Spanish `tags`, `imageAlt`, `subtype` and link labels. `related`: the indicators and notebooks it uses.
5. **The card image**: add a prompt to `PROMPTS` in `scripts/insight_images.py` (Bolivian place or theme of
   the paper; its rules forbid maps, borders, text and recognisable faces) and, if a key figure is a map, a
   function in `MAPS` that recomputes it with the observatory's data on the official boundaries. Run
   `uv run python scripts/insight_images.py --generate` (Codex CLI) and look at the result; redraw with
   `--all` if it is not good. Write `imageAlt` (EN and ES) saying the picture is AI-drawn and what the map shows.
6. **Check**: `node site/insights-check.mjs`, `node site/i18n/strings.mjs`, then
   `npm run --prefix site preview` and look at the page in English and `?lang=es` (video, tables, call-outs,
   flowcharts, citation at the end) and the card on the landing page.
7. **Commit**; ask the user before pushing.

## The summary (the user's specification)

Role: an expert text editor and a university professor renowned for highly accessible, pedagogical
summaries. Summarise the paper so that it is easy to understand, retain and act upon, for **beginners** in
the topic. Keep it **short: under 20% of the paper** (the check warns above 2,500 words; aim at 1,000–1,500).

- **Tone and style:** crisp language, short sentences, highly pedagogical phrasing.
- **Visual organisation:** clear section and subsection headings.
- **Pedagogical toolkit** — choose what fits the paper:
  - title and subtitle (the ultimate summary of the paper: think carefully about them)
  - emoji bullet points
  - highlighted key phrases in **bold**
  - comparative Markdown tables (when comparing concepts)
  - short, punchy Q&As
  - call-out boxes for crucial insights (blockquotes, `>`)
  - simple text flowcharts (`A -> B -> C`): write them in a code block **without a language**; each line
    becomes a row of steps with arrows

**Required structure** (the check enforces the headings, in this order):

```markdown
---
title: <title>
subtitle: <subtitle>
---

## Executive Summary            (es: ## Resumen ejecutivo)
2–3 sentences.

## Core Concepts                (es: ## Conceptos clave)
The main body, with ### subsections and the toolkit.

## Key Takeaways                (es: ## Conclusiones clave)
3–5 high-impact bullets.

## Open Questions & Next Actions   (es: ## Preguntas abiertas y próximos pasos)
2 thought-provoking questions and 1–2 suggested next steps.
```

Stay faithful to the paper: every number from its text or tables, no claim it does not make. When the
observatory has newer data on the same question, one next step may point to its indicator pages, saying
how the definitions differ.
