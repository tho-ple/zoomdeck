#!/usr/bin/env python3
"""zoomdeck CLI. Output is deliberately terse: it is read by an LLM.

  python zoomdeck.py build deck.yaml [-o out.html] [--open]   validate + render
  python zoomdeck.py check deck.yaml                          validate only
  python zoomdeck.py shot  deck.yaml [step-id ...]            build + PNG of steps (default: overview)
  python zoomdeck.py new   deck.yaml                          write a starter deck
"""
import argparse
import os
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from engine import schema, render  # noqa: E402

STARTER = """\
theme: midnight          # midnight | paper | blueprint
layout: radial           # radial | timeline | grid | zoom
title: My Topic
sub: One-line promise of the talk
children:
  - title: First idea
    items: [Point one, Point two, Point three]
  - value: "3x"
    label: what the number means
  - title: Deeper topic
    text: Short framing sentence. Children below are zoomed into.
    children:
      - quote: A line worth remembering.
        by: Someone
      - title: Detail
        items: [Fact, Fact]
"""


def load(path):
    p = Path(path)
    if not p.exists():
        sys.exit(f"error: {path} not found")
    try:
        data = yaml.safe_load(p.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        sys.exit(f"error: YAML: {e}")
    deck, root, rep = schema.validate_deck(data)
    for w in rep.warnings:
        print("warn:", w)
    if rep.errors:
        for e in rep.errors:
            print("error:", e)
        sys.exit(1)
    return deck, root


def build(path, out=None):
    deck, root = load(path)
    out = Path(out) if out else Path(path).with_suffix(".html")
    doc, stats, warns = render.render(deck, root, Path(path).resolve().parent)
    for w in warns:
        print("warn:", w)
    out.write_text(doc, encoding="utf-8")
    libs = f", libs: {'+'.join(stats['libs'])} (CDN)" if stats["libs"] else ""
    print(f"ok: {stats['slides']} slides, {stats['steps']} steps, depth {stats['depth']}, "
          f"{deck['layout']}/{deck['theme']}{libs} -> {out}")
    return out


def find_browser():
    cands = [os.environ.get("ZOOMDECK_BROWSER"), shutil.which("chrome"), shutil.which("google-chrome"),
             shutil.which("chromium"), shutil.which("msedge"),
             r"C:\Program Files\Google\Chrome\Application\chrome.exe",
             r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
             r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    return next((c for c in cands if c and Path(c).exists()), None)


def shot(path, ids):
    html = build(path).resolve()
    browser = find_browser()
    if not browser:
        sys.exit("error: no Chrome/Edge found; set ZOOMDECK_BROWSER")
    outdir = html.with_name(html.stem + "-shots")
    outdir.mkdir(exist_ok=True)
    for sid in ids or ["overview"]:
        png = outdir / f"{sid}.png"
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        f"--screenshot={png}", "--window-size=1600,900", "--virtual-time-budget=5000",
                        html.as_uri() + f"#/{sid}"], capture_output=True, timeout=60)
        print(f"shot: {png}" if png.exists() else f"error: no screenshot for {sid}")


def main():
    ap = argparse.ArgumentParser(description="zoomdeck: YAML outline -> zooming HTML presentation")
    ap.add_argument("cmd", choices=["build", "check", "shot", "new"])
    ap.add_argument("deck")
    ap.add_argument("ids", nargs="*", help="step ids for shot")
    ap.add_argument("-o", "--out")
    ap.add_argument("--open", action="store_true")
    a = ap.parse_args()
    if a.cmd == "new":
        p = Path(a.deck)
        if p.exists():
            sys.exit(f"error: {p} exists")
        p.write_text(STARTER, encoding="utf-8")
        print(f"ok: wrote {p}")
    elif a.cmd == "check":
        deck, root = load(a.deck)
        print("ok: valid")
    elif a.cmd == "build":
        out = build(a.deck, a.out)
        if a.open:
            webbrowser.open(out.resolve().as_uri())
    elif a.cmd == "shot":
        shot(a.deck, a.ids)


if __name__ == "__main__":
    main()
