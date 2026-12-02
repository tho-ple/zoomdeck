# Libraries: what exists, what zoomdeck uses, what you may use

**Short version:** using open-source libraries is fine and encouraged. Everything listed here
has a permissive license (MIT, ISC, BSD, OFL). You can use these libraries in any deck, including
commercial ones, with no attribution on the slides. If you **copy a library's file into a
project** (vendoring), keep its license file next to it. That is the only obligation.

Licenses were checked against npm and PyPI on 2026-12-02.

## Built in (zoomdeck handles them for you)

```
impress.js   MIT    runtime: canvas, zoom transitions, keys, hash URLs   vendored, offline
Mermaid      MIT    `mermaid:` diagrams (flowchart, sequence, gantt...)  CDN, on demand
Chart.js     MIT    `chart:` bar/hbar/line/pie/doughnut/radar            CDN, on demand
highlight.js BSD-3  `code:` syntax colouring                             CDN, on demand
```

CDN libraries load only if a slide uses them. **They need internet at presentation time.**
If you will present offline, avoid those slide types or vendor the files yourself.

## Add-on libraries (through `scripts:` / `styles:` and `html` slides)

```
KaTeX         MIT    maths typesetting
D3            ISC    custom data visualisations
Lucide        ISC    icons (or paste the SVG straight into an html slide)
Anime.js      MIT    extra animation inside a slide
Google Fonts  OFL    fonts: add the CSS URL to `styles:`, set --font in a theme
```

Example: a KaTeX formula.

```yaml
styles:  [https://cdn.jsdelivr.net/npm/katex@0.16/dist/katex.min.css]
scripts: [https://cdn.jsdelivr.net/npm/katex@0.16/dist/katex.min.js]
children:
  - title: The formula
    html: |
      <div id="f1" style="font-size:80px"></div>
      <script>addEventListener('load', () => katex.render('E = mc^2', f1))</script>
```

Inline scripts in `html` slides run before the `scripts:` libraries have loaded, so wrap
them in `addEventListener('load', ...)`.

## Prior art: other zooming / HTML presentation tools

```
impress.js   MIT     zoomable canvas in plain HTML. zoomdeck builds on it.
Hovercraft!  MIT     reStructuredText -> impress.js; you still position slides yourself.
Sozi         MPL-2   draw in Inkscape, animate frames over the SVG; GUI-first.
reveal.js    MIT     linear/2-D slide stack, markdown, auto-animate; no zoom canvas.
Marp, Slidev MIT     markdown -> linear slides; great when you don't need zooming.
Commercial   hosted canvas-presentation services; proprietary, not covered here.
```

What zoomdeck adds: the layout is computed from the outline's structure, and the
input is a compact YAML that an LLM can write and edit cheaply.

## Assets (images)

- Your own images and diagrams can be used freely.
- Unsplash and Pexels photos are free to use without attribution. You may not resell them unmodified.
- Wikimedia Commons: the license varies per file (often CC BY-SA, which requires attribution).
  Use `caption:` for the credit.
- Do not take logos, screenshots or photos from arbitrary websites unless you have the rights.
