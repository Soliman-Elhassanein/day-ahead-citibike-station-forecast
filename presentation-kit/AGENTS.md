# AGENTS.md — how to build a presentation with this kit

This folder is a self-contained presentation kit. Copy the whole folder into any
project (it has no dependencies beyond Python 3 for the build step). Do not edit
`base/` or `libraries/` — treat them as read-only. Your output is ONE
self-contained HTML file that opens in any browser, no server needed.

## Layout

```
presentation-kit/
├── AGENTS.md                 <- you are here
├── README.md                 <- same instructions, shorter
├── build.py                  <- fuses everything into one HTML file
├── base/
│   ├── template.html          <- deck shell: dotted background, moving canvas layer,
│   │                             slide zone, control bar (dots, prev/next, theme, fullscreen)
│   ├── base.css               <- structure + all slide component styles (colors come from theme)
│   ├── light.css              <- light-theme overrides (build.py loads it AFTER the theme, on purpose)
│   ├── deck.js                <- engine: arrows/space navigation, dots, counter, L=light theme,
│   │                             F=fullscreen, per-slide accent, count-up numbers
│   └── bg-kit.js              <- plug-in system for animated backgrounds
└── libraries/                 <- the swappable options (pick via config.json)
    ├── backgrounds/           <- the moving thing behind the slides
    ├── themes/                <- color palettes
    ├── transitions/           <- how slides enter
    └── slide-patterns/patterns.html  <- copy-paste blocks for slide content
```

## Workflow to generate a deck for a topic

1. Create a deck folder next to the kit (or anywhere): `mydeck/`
   with two files: `slides.html` and `config.json`.
2. Write `config.json`:

   ```json
   {
     "title": "Deck title",
     "background": "constellation",
     "theme": "midnight-pink",
     "transition": "rise"
   }
   ```

3. Write `slides.html` containing ONLY the slide sections. Rules:
   - Every slide is `<section class="slide">…</section>`. First slide also gets
     class `cover`. A slide gets an optional per-slide accent:
     `<section class="slide" data-accent="#60a5fa">`.
   - Build slides from the blocks in `libraries/slide-patterns/patterns.html`
     (cover, stats, bars, tables, chat, before/after, flow, architecture,
     callout, references). Replace placeholder text with topic content.
   - Counting numbers: `data-count="88.4" data-dec="1" data-suffix="%"`
     (optional `data-comma="1"` for thousands separators).
   - Keep each slide to ~6 direct children; content must fit 1280×720.
4. Build: `python3 build.py mydeck` → writes `mydeck/dist/presentation.html`.
5. Verify: open the output in a browser (or headless screenshot). Check:
   arrow keys and space navigate, dots jump, `L` toggles light theme,
   `F` fullscreen, bars grow, numbers count up, background animates.
   If the chosen background is missing, build.py lists valid names and stops.

## Library options (what you may put in config.json)

| Option        | Values (file stems)                                             |
|---------------|-----------------------------------------------------------------|
| background    | transliteration-field, constellation, aurora, starfield, rain-code, waves, dot-pulse |
| theme         | midnight-pink, forest-teal, ocean-blue, sunset-amber             |
| transition    | rise, slide-left, zoom                                           |

Pick per topic, e.g.: tech/AI → `rain-code` or `constellation`; calm/business →
`waves` or `aurora`; space/physics → `starfield`; retro-terminal → `rain-code`;
this kit's signature look → `transliteration-field` (Arabic/arabizi glyphs —
fitting for language/NLP topics). `dot-pulse` echoes the dotted base grid.

## Writing a new background option (only if asked)

One file in `libraries/backgrounds/<name>.js`:

```js
BGKit.register('<name>', {
  init: function (W, H, api) { return { /* particles, etc. */ }; },
  tick: function (ctx, W, H, t, api, state) { /* draw one frame */ }
});
```

`api.accent` is `[r,g,b]` and follows the slide accent; `api.light` is the
light-theme flag. Keep it subtle: low alphas (≤ 0.5), slow motion. Then the new
name is usable in `config.json`. Same pattern for a theme (CSS vars scoped to
`.tablet.<name>`) or a transition (CSS on `.slide.active > *`).

## Things this kit does NOT do

No speaker notes, no PDF export, no per-slide different transitions, no
images/media. It is a single HTML file with system fonts, by design.
