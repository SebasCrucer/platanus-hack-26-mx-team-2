# Ikarus — hero banner art direction

Paste-ready prompts for an image model (Midjourney v6 / DALL·E 3 / Gemini / Ideogram).
Produced with the `brandkit` art-direction skill. Tuned to the existing logo
(`project-logo.png`): the **IKARUS** wordmark rendered as an orange circuit / maze
pattern on black.

**Brand strategy**
- Category: AI security infrastructure — an MCP gateway.
- Audience: developers and AI engineers wiring agents to real tools.
- Core metaphor: **containment / boundary** — control flow sealed off from untrusted
  data flow, so a hijacked instruction never becomes a hijacked action.
- Personality: precise, vigilant, builder-native, calm under threat.

**Palette (disciplined — do not add colors)**
- Base: near-black `#0A0A0B`
- Primary accent: signal orange `#E8771E`
- Secondary: steel gray `#6B7280` / fog white `#E5E7EB`
- One alert chip only: muted red `#B43A3A` (the "blocked" state)

---

## Prompt A — wide cinematic hero (recommended, 16:9 / ~1600×500)

```
Premium dark-tech hero banner for "IKARUS", an AI-security MCP gateway.
Ultra-wide cinematic composition on a near-black canvas (#0A0A0B) with deep
negative space. Centerpiece: the word "IKARUS" as a bold geometric wordmark
whose letterforms are filled with a fine orange circuit/maze pattern (#E8771E),
glowing faintly. Behind it, a single strong metaphor: a thin vertical boundary
line of light splitting the frame — on the left, calm orange data flowing
through a gate (the trusted plan); on the right, dim red-tinted fragments of
text held back at the boundary, unable to cross (the quarantined, untrusted
data). Subtle terminal/command-frame motif, faint grid, soft scanline and film
grain texture. Restrained, sparse, art-directed — like a senior brand deck, not
a busy sci-fi poster. One muted-red "BLOCKED" chip as the only alert accent.
No clutter, no generic neon glow, no floating icons, no stock robots.
Palette strictly: black, signal orange, steel gray, one muted red.
```

## Prompt B — minimal logo lockup (for social preview / 1280×640 OG image)

```
Minimal premium brand banner on pure black (#0A0A0B). Centered: "IKARUS"
wordmark filled with a fine orange circuit-maze texture (#E8771E), large and
confident, generous negative space around it. Below it in small steel-gray
mono-spaced type: "Contain prompt injection by design." A single thin orange
underline rule. Faint grid and grain. Extremely sparse, editorial, expensive.
No other elements. Palette: black + signal orange + steel gray only.
```

## Prompt C — full 2×3 brand board (if a fuller identity board is wanted)

```
Premium brand-guidelines board for "IKARUS", an AI-security MCP gateway.
2×3 grid on a dark charcoal canvas with strong gutters and refined alignment.
Panels:
1) Logo cover — "IKARUS" wordmark in orange circuit-maze texture, large, sparse.
2) Construction — the boundary metaphor as geometry: a sealed inner core, an
   outer ring of untrusted text held outside, measured linework and crosshairs.
3) Digital application — a dark terminal/MCP frame showing a single "run_task"
   command and a data-flow trace with one row marked BLOCKED in muted red.
4) Brand essence — tagline "Text that gets parsed, never an order that gets
   executed." in large quiet type.
5) Color system — swatches: near-black, signal orange, steel gray, muted red.
6) System detail — small UI chips: "trusted", "untrusted", "sink: blocked".
Style: premium, cinematic, sparse, intentional. Palette strictly black + signal
orange + steel gray + one muted red. No clutter, no copied real-world logos.
```

---

**Usage notes**
- Render at 2× then downscale for crisp text. Image models garble long text — if
  "IKARUS" comes out malformed, generate the background/atmosphere from the prompt
  and composite the real wordmark from `project-logo.png` on top in any editor.
- Export the hero as `docs/hero.png` (or `.webp`) and add to the top of the README:
  `<img src="./docs/hero.png" alt="Ikarus" width="100%" />`
