# zoomdeck

Zooming canvas presentations in HTML, from a short YAML outline, designed so an LLM
writes **only the content** while scripts do the rest.

![Radial overview](docs/img/radial-overview.png)

```
 you / the LLM write            zoomdeck computes                  you get
 ┌────────────────┐     ┌──────────────────────────────┐     ┌────────────────────┐
 │ talk.yaml      │ ──► │ layout.py  positions, zoom   │ ──► │ talk.html          │
 │ topics, nesting│     │ render.py  slide templates,  │     │ one file, impress  │
 │ short content  │     │            theme, libraries  │     │ inlined, offline*  │
 └────────────────┘     └──────────────────────────────┘     └────────────────────┘
        ▲                                                             │
        └──────── edit the YAML, rebuild (never touch the HTML) ──────┘
```

On the demo deck the YAML is about **340 tokens**, versus about 3,400 for the HTML it
generates (not counting the runtime). The LLM also never writes coordinates, which it
is bad at.

## Quick start

```bash
pip install pyyaml
python zoomdeck.py new talk.yaml           # starter outline
python zoomdeck.py build talk.yaml --open  # -> talk.html
python zoomdeck.py shot talk.yaml overview # PNG check via headless Chrome/Edge
python zoomdeck.py check talk.yaml         # validate only
```

Navigate with the arrow keys or space, or click any frame. `#/step-id` in the URL jumps to a step.

## The outline

```yaml
theme: midnight          # midnight | paper | blueprint
layout: radial           # radial | timeline | grid | zoom
title: Why we migrate
sub: Q3 plan
children:
  - value: "3x"                  # -> stat slide (type inferred from keys)
    label: faster builds
  - title: Risks
    items: [Downtime, Training]  # -> bullets
    children:                    # nested = shown inside, zoomed into
      - quote: Measure twice.
        by: Ops
```

Slide types: `title text bullets stat quote image compare code diagram chart html`.
The full schema is in [skill/SKILL.md](skill/SKILL.md). Mistakes get short, fixable errors:

```
error: root.children[0]: unknown key 'itmes' for type title (did you mean 'items'?)
error: root.children[1]: chart series 'data' length != labels length (2)
warn:  root.children[2]: 9 bullets; keep <= 6 or split into children
```

## Layouts

Depth-1 topics are arranged around the root. Deeper topics sit **inside** their parent
frame, so reaching them is a zoom-in (the zooming-canvas effect). After visiting a topic's
children, the presentation zooms back out to that topic.

```
 radial                 timeline                 grid                zoom
     ┌─┐                ┌─┐   ┌─┐   ┌─┐          ┌───┐            ┌──────────┐
 ┌─┐  │  ┌─┐          ┌─┐ ·─·   ·─·   ·          └───┘            │  ROOT    │
   ·─ROOT─·            └─┘   ┌─┐   ┌─┐         ┌─┐┌─┐┌─┐          │ ┌─┐┌─┐┌─┐│
 ┌─┐  │  ┌─┐                 └─┘   └─┘         └─┘└─┘└─┘          │ └─┘└─┘└─┘│
     └─┘                                                         └──────────┘
```

| ![zoomed in](docs/img/zoomed-in.png) | ![timeline, paper theme](docs/img/timeline-paper.png) |
|---|---|
| ![grid](docs/img/grid.png) | ![zoom, blueprint theme](docs/img/zoom-blueprint.png) |

## Using it with Claude Code

```bash
python install_skill.py   # installs ~/.claude/skills/zoomdeck/SKILL.md pointing at this folder
```

Then ask Claude for "a zooming presentation about X". The skill teaches Claude the schema
in about 900 tokens and tells it to work only on the YAML.

## Libraries

impress.js (MIT) is bundled. Mermaid, Chart.js and highlight.js load from a CDN only when
a slide uses them (\*these need internet when presenting). Any other library can be added
with `scripts:` / `styles:` and used in an `html` slide. Licenses, prior art (Hovercraft!,
Sozi, reveal.js, Marp, Slidev) and image sources are in [docs/libraries.md](docs/libraries.md).

## Layout of this repo

```
zoomdeck.py         CLI (build, check, shot, new)
engine/             schema.py (validation), layout.py (positions), render.py (HTML),
                    base.css, charts.js, diagrams.js
themes/*.css        a theme is ~10 CSS variables; copy one to make your own
vendor/             impress.js 1.1.0 + its MIT license
skill/SKILL.md      Claude Code skill (installed by install_skill.py)
examples/           demo.yaml, history.yaml
```

## License

MIT. impress.js is © Bartek Szopka, MIT (see `vendor/impress.LICENSE`).
