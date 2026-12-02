"""Deck schema: validation, type inference, short LLM-friendly errors and warnings."""
import difflib
import re

DECK_KEYS = {"theme", "layout", "tilt", "back", "overview", "transition", "html_lang", "scripts", "styles"}
COMMON = {"type", "title", "id", "children", "note", "accent"}
TYPES = {
    "title":   {"sub"},
    "text":    {"text"},
    "bullets": {"items"},
    "stat":    {"value", "label"},
    "quote":   {"quote", "by"},
    "image":   {"img", "caption", "fit"},
    "compare": {"left", "right"},
    "code":    {"code", "lang"},
    "diagram": {"mermaid"},
    "chart":   {"chart"},
    "html":    {"html"},
}
# first matching key decides the type when `type` is omitted
INFER = [("items", "bullets"), ("value", "stat"), ("quote", "quote"), ("img", "image"),
         ("left", "compare"), ("code", "code"), ("mermaid", "diagram"), ("chart", "chart"),
         ("html", "html"), ("text", "text")]
LAYOUTS = {"radial", "timeline", "grid", "zoom"}
CHART_TYPES = {"bar", "line", "pie", "doughnut", "radar", "hbar"}

LIMITS = {"bullets": 6, "words": 60, "title_chars": 60, "children": 8, "depth": 3}


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, path, msg):
        self.errors.append(f"{path}: {msg}")

    def warn(self, path, msg):
        self.warnings.append(f"{path}: {msg}")


def _suggest(key, allowed):
    m = difflib.get_close_matches(key, sorted(allowed), n=1)
    return f" (did you mean '{m[0]}'?)" if m else f" (allowed: {', '.join(sorted(allowed))})"


def _words(s):
    return len(re.findall(r"\w+", str(s)))


def infer_type(node):
    if "type" in node:
        return node["type"]
    for key, t in INFER:
        if key in node:
            return t
    return "title"


def validate_deck(data):
    """Returns (deck_settings, root_node, report). Root node = top-level minus deck keys."""
    rep = Report()
    if not isinstance(data, dict):
        rep.err("deck", "top level must be a mapping")
        return {}, {}, rep
    deck = {k: data[k] for k in DECK_KEYS if k in data}
    root = {k: v for k, v in data.items() if k not in DECK_KEYS}
    deck.setdefault("theme", "midnight")
    deck.setdefault("layout", "radial")
    deck.setdefault("tilt", 0)
    deck.setdefault("back", True)
    deck.setdefault("overview", deck["layout"] != "zoom")  # in zoom the root already is the overview
    deck.setdefault("transition", 1000)
    deck.setdefault("html_lang", "en")
    for k in ("scripts", "styles"):
        deck.setdefault(k, [])
        if not isinstance(deck[k], list) or not all(isinstance(u, str) for u in deck[k]):
            rep.err(k, "must be a list of URLs or local paths")
    if deck["layout"] not in LAYOUTS:
        rep.err("layout", f"unknown '{deck['layout']}'" + _suggest(deck["layout"], LAYOUTS))
    root = _node(root, "root", 0, rep)
    return deck, root, rep


def _node(node, path, depth, rep):
    if isinstance(node, str):  # shorthand: a bare string is a title slide
        node = {"title": node}
    if not isinstance(node, dict):
        rep.err(path, "slide must be a mapping or string")
        return {"type": "title", "title": "?", "children": []}
    t = infer_type(node)
    if t not in TYPES:
        rep.err(path, f"unknown type '{t}'" + _suggest(t, TYPES))
        t = "title"
    allowed = COMMON | TYPES[t]
    for k in node:
        if k not in allowed:
            owner = next((tt for tt, keys in TYPES.items() if k in keys), None)
            hint = (f" ('{k}' belongs to type {owner}; set type: {owner} or drop it)" if owner
                    else _suggest(k, COMMON.union(*TYPES.values())))
            rep.err(path, f"unknown key '{k}' for type {t}" + hint)
    n = dict(node)
    n["type"] = t
    _check_fields(n, path, rep)

    kids = n.get("children") or []
    if not isinstance(kids, list):
        rep.err(path, "children must be a list")
        kids = []
    if len(kids) > LIMITS["children"]:
        rep.warn(path, f"{len(kids)} children; >{LIMITS['children']} gets crowded, group them")
    if kids and depth + 1 > LIMITS["depth"]:
        rep.warn(path, f"depth {depth + 1}; deeper than {LIMITS['depth']} zooms get tiny")
    n["children"] = [_node(k, f"{path}.children[{i}]", depth + 1, rep) for i, k in enumerate(kids)]
    return n


def _check_fields(n, path, rep):
    t = n["type"]
    title = n.get("title")
    if title and len(str(title)) > LIMITS["title_chars"]:
        rep.warn(path, f"title {len(str(title))} chars; keep <= {LIMITS['title_chars']}")
    req = {"bullets": "items", "stat": "value", "quote": "quote", "image": "img",
           "code": "code", "diagram": "mermaid", "chart": "chart", "html": "html", "text": "text"}
    if t in req and req[t] not in n:
        rep.err(path, f"type {t} needs '{req[t]}'")
        return
    if t == "title" and not title:
        rep.err(path, "title slide needs 'title'")
    if t == "bullets":
        items = n["items"]
        if not isinstance(items, list):
            rep.err(path, "items must be a list")
        elif len(items) > LIMITS["bullets"]:
            rep.warn(path, f"{len(items)} bullets; keep <= {LIMITS['bullets']} or split into children")
    if t == "text" and _words(n["text"]) > LIMITS["words"]:
        rep.warn(path, f"text {_words(n['text'])} words; keep <= {LIMITS['words']}")
    if t == "compare":
        for side in ("left", "right"):
            if side not in n:
                rep.err(path, f"compare needs '{side}'")
    if t == "chart":
        c = n["chart"]
        if not isinstance(c, dict):
            rep.err(path, "chart must be a mapping {type, labels, data|series}")
            return
        ct = c.get("type", "bar")
        if ct not in CHART_TYPES:
            rep.err(path, f"chart.type '{ct}'" + _suggest(ct, CHART_TYPES))
        labels = c.get("labels") or []
        series = c.get("series") or ({"": c["data"]} if "data" in c else None)
        if not series:
            rep.err(path, "chart needs 'data' (list) or 'series' (name: list)")
        else:
            for name, vals in series.items():
                if not isinstance(vals, list) or len(vals) != len(labels):
                    rep.err(path, f"chart series '{name or 'data'}' length != labels length ({len(labels)})")
