# presentation-kit

A portable slide-deck kit: one **base** (the deck shell — dotted background,
moving canvas layer, control bar, keyboard navigation, light/dark theme) plus
swappable **libraries** (animated backgrounds, color themes, slide transitions,
slide patterns). Any agent (or human) can pick options, write slides, and build
a single self-contained HTML presentation.

## Quick start

```bash
mkdir mydeck
# write mydeck/slides.html (slide sections) and mydeck/config.json
python3 build.py mydeck
# -> mydeck/dist/presentation.html — open in a browser
```

Controls: `← → / Space` navigate · `L` light/dark · `F` fullscreen · dots jump.

## Options

- **Backgrounds** (the moving layer): `transliteration-field` (the original
  Arabic↔Arabizi particle field), `constellation`, `aurora`, `starfield`,
  `rain-code`, `waves`, `dot-pulse`
- **Themes**: `midnight-pink` (original), `forest-teal`, `ocean-blue`,
  `sunset-amber`
- **Transitions**: `rise`, `slide-left`, `zoom`
- **Slide patterns**: see `libraries/slide-patterns/patterns.html`

Full instructions for agents: `AGENTS.md`. The `example/` folder shows a deck
built with the kit (`python3 build.py example`).
