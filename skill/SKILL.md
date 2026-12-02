---
name: zoomdeck
description: Create zooming canvas HTML presentations (impress.js) from a compact YAML outline with zoomdeck. Use when the user asks for a zooming, zoomable-canvas, non-linear or impress.js presentation, or an HTML talk that zooms into topics. You write only the YAML; the scripts compute the layout and the HTML.
---

# zoomdeck: zooming presentations from YAML

Toolkit: `{{KIT}}`. You write **only YAML**. Never write, read or patch the generated HTML.

## Workflow
1. Write `<name>.yaml` in the user's folder, following the schema below.
2. `python "{{KIT}}/zoomdeck.py" build <name>.yaml`. Fix every `error:` and act on each `warn:`.
3. Optional visual check (each image costs tokens): `python "{{KIT}}/zoomdeck.py" shot <name>.yaml overview <step-id>...`,
   then Read the PNGs in `<name>-shots/`. Step ids are slugified titles ("2011: impress.js" becomes `2011-impress-js`).
4. To change something, edit the YAML and rebuild. Give the user the path to the `.html` file (arrow keys or click to navigate).

## Schema
The top level is the root slide plus deck settings:
```yaml
theme: midnight        # midnight (dark) | paper (light) | blueprint (dark, technical)
layout: radial         # how depth-1 topics sit around the root, see "Layouts"
tilt: 4                # optional: degrees of playful rotation for depth-1 frames
back: true             # zoom back out to a parent after its children (default true)
overview: true         # start/end on the whole canvas (default true, false for zoom)
scripts: [url]         # optional extra libraries; styles: [css url]
title: Talk title      # root slide (type title)
sub: subtitle
children: [ ...slides ]
```
A slide's type is inferred from its keys, so `type:` is rarely needed. Every slide may have `title`, `children`, `note`, `accent` (CSS colour), `id`.
```
bullets  items: [..]                    stat   value: "3x", label
text     text (blank line = new para)   quote  quote, by
image    img (local path gets embedded, or a URL), caption, fit: contain|cover
compare  left/right: {title, items} or a list
code     code, lang                     diagram  mermaid: (Mermaid source)
chart    chart: {type: bar|hbar|line|pie|doughnut|radar, labels: [..], data: [..] | series: {name: [..]}}
html     html (raw escape hatch)        title  title, sub
```
A bare string is a title slide: `- "Section name"`. Inline markdown works: `**bold**` (accent colour), `*em*`, `` `code` ``, `[link](url)`.

## Layouts and nesting
- `children` of depth-1 and deeper slides appear **inside** their parent as small frames, and the presentation zooms into them. That is the zooming-canvas effect. Use nesting for detail instead of crowding a slide.
- radial: hub and spokes, 3–7 topics. timeline: chronology or process. grid: many equal items. zoom: everything nested inside the root (≤ 6 topics).
- Order matters. Presentation order is depth-first in YAML order.

## Content rules
- One idea per frame: ≤ 6 bullets, ≤ 60 words, titles ≤ 60 characters. Max 3 levels deep.
- Vary slide types. Use stat for a key number, quote for a punchline, diagram for a flow.
- Use only numbers the user gave you or that you verified. Never invent statistics for a stat or chart.

## Libraries: allowed, and here is how
Using open-source libraries is fine. Mermaid, Chart.js and highlight.js load automatically from a CDN
when a slide needs them (so presenting needs internet; tell the user). impress.js is bundled for offline use.
For anything else (KaTeX, D3, icons, fonts), add the URL to `scripts:`/`styles:` and use it in an `html` slide.
Wrap inline scripts in `addEventListener('load', ...)`. For licenses, prior art, a worked KaTeX example
and image sources, read `{{KIT}}/docs/libraries.md` (only when needed).
