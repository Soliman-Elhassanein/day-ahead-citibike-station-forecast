#!/usr/bin/env python3
"""presentation-kit build: fuse base + library options + slides into ONE html file.

Usage:
    python3 build.py <deck-folder>

<deck-folder> must contain:
    slides.html    the <section class="slide"> blocks (content only)
    config.json    {"title", "background", "theme", "transition"}

Output:
    <deck-folder>/dist/presentation.html   (self-contained, open in any browser)

Library choices refer to files in libraries/:
    background  -> libraries/backgrounds/<name>.js        (name in BGKit.register)
    theme       -> libraries/themes/<name>.css            (class .tablet.<name>)
    transition  -> libraries/transitions/<name>.css
"""
import json
import sys
from pathlib import Path

MARKERS = {
    "@@TITLE@@": lambda c: c["title"],
    "@@BACKGROUND@@": lambda c: c["background"],
    "@@THEME_CLASS@@": lambda c: c["theme"],
    "/* @@BASE_CSS@@ */": lambda c: (KIT / "base/base.css").read_text(),
    "/* @@THEME_CSS@@ */": lambda c: (KIT / f"libraries/themes/{c['theme']}.css").read_text(),
    "/* @@LIGHT_CSS@@ */": lambda c: (KIT / "base/light.css").read_text(),
    "/* @@TRANSITION_CSS@@ */": lambda c: (KIT / f"libraries/transitions/{c['transition']}.css").read_text(),
    "<!-- @@SLIDES@@ -->": lambda c: (DECK / "slides.html").read_text(),
    "/* @@BGKIT_JS@@ */": lambda c: (KIT / "base/bg-kit.js").read_text(),
    "/* @@BACKGROUND_JS@@ */": lambda c: (KIT / f"libraries/backgrounds/{c['background']}.js").read_text(),
    "/* @@DECK_JS@@ */": lambda c: (KIT / "base/deck.js").read_text(),
}

KIT = Path(__file__).resolve().parent


def build(deck_dir: Path) -> Path:
    config = json.loads((deck_dir / "config.json").read_text())
    missing = [k for k in ("title", "background", "theme", "transition") if k not in config]
    if missing:
        sys.exit(f"config.json missing keys: {missing}")

    bg = KIT / f"libraries/backgrounds/{config['background']}.js"
    if not bg.exists():
        avail = ", ".join(p.stem for p in (KIT / "libraries/backgrounds").glob("*.js"))
        sys.exit(f"unknown background '{config['background']}'. Available: {avail}")

    html = (KIT / "base/template.html").read_text()
    # scope deck dir for SLIDES marker
    global DECK
    DECK = deck_dir
    for marker, fill in MARKERS.items():
        if marker not in html:
            sys.exit(f"template is missing marker {marker}")
        html = html.replace(marker, fill(config), 1)

    leftovers = [m for m in MARKERS if m in html]
    if leftovers:
        sys.exit(f"markers not replaced (nested content?): {leftovers}")

    out = deck_dir / "dist" / "presentation.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)
    print(f"built {out} ({out.stat().st_size // 1024} KB, "
          f"bg={config['background']}, theme={config['theme']}, transition={config['transition']})")
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    deck = Path(sys.argv[1]).resolve()
    if not (deck / "slides.html").exists() or not (deck / "config.json").exists():
        sys.exit(f"{deck} must contain slides.html and config.json")
    build(deck)
