"""Renders the laid-out frames into one self-contained HTML file (impress.js inlined)."""
import base64
import html
import json
import mimetypes
import re
from pathlib import Path

from . import layout as L

KIT = Path(__file__).resolve().parent.parent

# Optional libraries, loaded from a CDN only when a slide needs them (pinned major versions).
CDN = {
    "mermaid": '<script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script>',
    "chart": '<script src="https://cdn.jsdelivr.net/npm/chart.js@4/dist/chart.umd.js"></script>',
    "hljs": '<script src="https://cdn.jsdelivr.net/npm/@highlightjs/cdn-assets@11/highlight.min.js"></script>',
    "hljs_css": '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@highlightjs/cdn-assets@11/styles/{}.min.css">',
}


def esc(s):
    return html.escape(str(s), quote=True)


def md(s):
    """Inline markdown-lite: `code`, **bold**, *em*, [text](url). Escapes everything else."""
    s = esc(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2" target="_blank">\1</a>', s)
    return s


def _h(n, tag="h2"):
    return f"<{tag}>{md(n['title'])}</{tag}>" if n.get("title") else ""


def _list(items):
    return "<ul>" + "".join(f"<li>{md(i)}</li>" for i in items) + "</ul>"


def _side(v):
    if isinstance(v, dict):
        body = _list(v.get("items", [])) if "items" in v else f"<p>{md(v.get('text', ''))}</p>"
        return (f"<h3>{md(v['title'])}</h3>" if v.get("title") else "") + body
    if isinstance(v, list):
        return _list(v)
    return f"<p>{md(v)}</p>"


class Ctx:
    def __init__(self, base_dir):
        self.base_dir = Path(base_dir)
        self.needs = set()
        self.warnings = []


def _img_src(src, ctx):
    if re.match(r"^(https?:|data:)", src):
        return src
    p = (ctx.base_dir / src)
    if not p.exists():
        ctx.warnings.append(f"image not found, left as link: {src}")
        return src
    if p.stat().st_size > 3_000_000:
        ctx.warnings.append(f"image >3MB not embedded, left as link: {src}")
        return src
    mime = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"


def content(n, ctx):
    t = n["type"]
    if t == "title":
        sub = f"<p class='sub'>{md(n['sub'])}</p>" if n.get("sub") else ""
        return _h(n, "h1") + sub
    if t == "text":
        paras = [p for p in re.split(r"\n\s*\n", str(n["text"])) if p.strip()]
        return _h(n) + "".join(f"<p>{md(p)}</p>" for p in paras)
    if t == "bullets":
        return _h(n) + _list(n["items"])
    if t == "stat":
        lab = f"<p class='label'>{md(n['label'])}</p>" if n.get("label") else ""
        return _h(n) + f"<div class='value'>{md(n['value'])}</div>" + lab
    if t == "quote":
        by = f"<cite>{md(n['by'])}</cite>" if n.get("by") else ""
        return _h(n) + f"<blockquote>{md(n['quote'])}</blockquote>" + by
    if t == "image":
        cap = f"<figcaption>{md(n['caption'])}</figcaption>" if n.get("caption") else ""
        fit = esc(n.get("fit", "contain"))
        return _h(n) + (f"<figure><img src='{esc(_img_src(n['img'], ctx))}' style='object-fit:{fit}' "
                        f"alt='{esc(n.get('caption', n.get('title', '')))}'>{cap}</figure>")
    if t == "compare":
        return _h(n) + f"<div class='cols'><div>{_side(n['left'])}</div><div>{_side(n['right'])}</div></div>"
    if t == "code":
        ctx.needs.add("hljs")
        lang = f" class='language-{esc(n['lang'])}'" if n.get("lang") else ""
        return _h(n) + f"<pre><code{lang}>{esc(n['code'])}</code></pre>"
    if t == "diagram":
        ctx.needs.add("mermaid")
        return _h(n) + f"<pre class='mermaid'>{esc(n['mermaid'])}</pre>"
    if t == "chart":
        ctx.needs.add("chart")
        return _h(n) + f"<div class='chart'><canvas data-chart='{esc(json.dumps(n['chart']))}'></canvas></div>"
    if t == "html":
        return _h(n) + f"<div class='raw'>{n['html']}</div>"
    return ""


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")[:40] or "s"


def _attrs(x, y, s, r):
    a = f'data-x="{x:.1f}" data-y="{y:.1f}" data-scale="{s:.5f}"'
    return a + (f' data-rotate="{r:.2f}"' if r else "")


def _connectors(top, layout):
    """Faint lines between the root and depth-1 frames, drawn behind everything."""
    if layout == "zoom" or not top.kids:
        return ""
    x0, y0, x1, y1 = L.bbox(top)
    w, h = x1 - x0, y1 - y0
    pts = lambda f: f"{f.x - x0:.0f},{f.y - y0:.0f}"
    if layout == "timeline":
        shapes = f"<polyline points='{' '.join(pts(f) for f in [top] + top.kids)}'/>"
    else:
        shapes = "".join(f"<line x1='{top.x - x0:.0f}' y1='{top.y - y0:.0f}' x2='{f.x - x0:.0f}' "
                         f"y2='{f.y - y0:.0f}'/>" for f in top.kids)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return (f"<svg class='links' width='{w:.0f}' height='{h:.0f}' viewBox='0 0 {w:.0f} {h:.0f}' "
            f"style='transform:translate(-50%,-50%) translate3d({cx:.1f}px,{cy:.1f}px,-2px)'>{shapes}</svg>")


def render(deck, root, base_dir):
    ctx = Ctx(base_dir)
    top = L.build(root, deck["layout"], float(deck["tilt"] or 0))
    used, ids = set(), {}

    def fid(f):
        if id(f) not in ids:
            base = _slug(f.node.get("id") or f.node.get("title") or f.node["type"])
            i, cand = 2, base
            while cand in used or cand in ("overview", "overview-end"):
                cand, i = f"{base}-{i}", i + 1
            used.add(cand)
            ids[id(f)] = cand
        return ids[id(f)]

    steps = []
    if deck["overview"]:
        ox, oy, os_ = L.overview(top)
        steps.append(f'<div id="overview" class="step overview" {_attrs(ox, oy, os_, 0)}></div>')
    count = 0
    for f, revisit in L.path(top, deck["back"]):
        a = _attrs(f.x, f.y, f.s, f.r)
        if revisit:
            steps.append(f'<div id="{fid(f)}-back" class="step ghost" {a}></div>')
            continue
        count += 1
        n = f.node
        inside = bool(f.kids) and (f.depth >= 1 or deck["layout"] == "zoom")
        cls = f"step t-{n['type']} d{f.depth} b{(f.branch - 1) % 6 + 1 if f.branch else 0}" + (" has-kids" if inside else "")
        style = f' style="--accent:{esc(n["accent"])}"' if n.get("accent") else ""
        note = f"<div class='notes'>{esc(n['note'])}</div>" if n.get("note") else ""
        steps.append(f'<div id="{fid(f)}" class="{cls}" {a}{style}><div class="body">{content(n, ctx)}</div>{note}</div>')
    if deck["overview"]:
        steps.append(f'<div id="overview-end" class="step overview" {_attrs(ox, oy, os_, 0)}></div>')

    theme_file = KIT / "themes" / f"{deck['theme']}.css"
    if not theme_file.exists():
        avail = ", ".join(p.stem for p in (KIT / "themes").glob("*.css"))
        raise SystemExit(f"error: theme '{deck['theme']}' not found (available: {avail})")
    theme_css = theme_file.read_text(encoding="utf-8")
    dark = theme_css.lstrip().startswith("/* dark")
    head_libs, tail_libs = [], []
    if "hljs" in ctx.needs:
        head_libs.append(CDN["hljs_css"].format("github-dark" if dark else "github"))
        tail_libs += [CDN["hljs"], "<script>hljs.highlightAll()</script>"]
    if "mermaid" in ctx.needs:
        tail_libs += [CDN["mermaid"], f"<script>{(KIT / 'prezikit' / 'diagrams.js').read_text(encoding='utf-8')}</script>"]
    if "chart" in ctx.needs:
        tail_libs += [CDN["chart"], f"<script>{(KIT / 'prezikit' / 'charts.js').read_text(encoding='utf-8')}</script>"]

    # extra libraries requested by the deck (loaded after the built-in ones)
    head_libs += [f'<link rel="stylesheet" href="{esc(u)}">' for u in deck["styles"]]
    tail_libs += [f'<script src="{esc(u)}"></script>' for u in deck["scripts"]]
    title = esc(root.get("title") or "Presentation")
    doc = f"""<!doctype html>
<html lang="{esc(deck['html_lang'])}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=1024">
<title>{title}</title>
<style>
{(KIT / 'prezikit' / 'base.css').read_text(encoding='utf-8')}
{theme_css}
</style>
{''.join(head_libs)}
</head>
<body class="impress-not-supported">
<div class="fallback-message"><p>Your browser does not support the features this presentation needs. Use a recent Chrome, Edge, Firefox or Safari.</p></div>
<div id="impress" data-width="{L.W}" data-height="{L.H}" data-max-scale="4" data-min-scale="0" data-perspective="0" data-transition-duration="{int(deck['transition'])}">
{_connectors(top, deck['layout'])}
{chr(10).join(steps)}
</div>
<div id="impress-toolbar"></div>
<div class="impress-progressbar"><div></div></div>
<div class="impress-progress"></div>
<script>{(KIT / 'vendor' / 'impress.min.js').read_text(encoding='utf-8')}</script>
<script>impress().init();</script>
{chr(10).join(tail_libs)}
</body>
</html>
"""
    stats = {"slides": count, "steps": len(steps), "depth": max(f.depth for f in L.walk(top)),
             "libs": sorted(ctx.needs)}
    return doc, stats, ctx.warnings
