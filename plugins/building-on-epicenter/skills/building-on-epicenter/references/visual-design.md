# Visual design — the Forio house style

This file is the **standing design brief** for all UI work, in every phase — building screens, theming, chart styling, polish.

Use Anthropic's **Frontend Design** skill alongside it whenever it's available. Availability depends on the surface: claude.ai and Cowork usually preload it as a public skill; in Claude Code it's a plugin, and **you cannot install a plugin mid-session** — hand the person this one-liner so future sessions have it:

```
claude plugin install frontend-design@claude-plugins-official
```

**If the skill isn't available, do not stall and do not skip UI work: this file is the complete design authority on its own — proceed against it.** What the Frontend Design skill adds when present is craft: the plan → review → build → critique process, the quality floor (responsive, keyboard focus, reduced motion, contrast), and calibration against generic AI-generated looks. Hold yourself to those standards either way.

This file provides the identity, and identity wins: where this spec pins an axis, follow it exactly (the Frontend Design skill's own rule is that the brief's words always win — this is the brief). Where it leaves an axis free, that's where per-sim design invention belongs.

## Which brand leads

1. **The client supplied brand assets** (asked for in the opening questions): their brand leads everything the player and facilitator see. Implement it faithfully. Forio recedes to attribution (below).
2. **No client brand:** the Forio house style below is the default — not your own taste, not the model's habitual palette.

Either way, the scaffold's shipped look is **not** a third option: the `dev-base-build` branches were built with little design consideration and are a **wiring reference only, never a visual reference**. Replacing the shipped tokens and restyling the primitives is part of the build, not polish.

## The Forio palette

| Token | Hex | Use |
| --- | --- | --- |
| Forio Navy | `#123387` | The signature color. Headlines, primary text, header bands, dark surfaces. Carries most of the visual weight with white. |
| Burnt Orange | `#C65102` | "Look here." Primary actions, the emphasized stat, accent words in a headline. 1–2 appearances per view. |
| Forio Cyan | `#0090D3` | Spice. The wordmark slash, bullet markers, data highlights, links. Sparingly. |
| Ink | `#1E1E1E` | Strong dark text where Navy is wrong (rare). |
| Body | `#4F4F4F` | Default body copy on light. |
| Rule | `#E2E2E2` | Hairlines, dividers, card borders. |
| Soft BG | `#F8F8F8` | Card fills, quiet panels. |
| White | `#FFFFFF` | Default background. |
| Success Green | `#6F9A00` | Positive deltas only. |
| Error Red | `#CB000E` | Negative deltas and errors only — never decorative. |

**Proportions: roughly 60/25/10/5.** White and Navy carry the surface; Orange punches through once or twice; Cyan accents. A view that's mostly orange or mostly cyan is wrong.

**Hard rules** (from the brand book — not preferences):

- Reverse cleanly: white text on Navy, Orange, or Cyan. Never Navy text on Orange, never Orange on Cyan.
- Orange is never a background for body copy or large surfaces.
- Cyan is never body text — too low contrast.
- Green and red mean deltas, nothing else.
- Nothing off-palette. No purple, no indigo, ever.

## Type

**One typeface: Poppins**, three weights — Regular 400, Medium 500, Bold 700. Load it (bundled or from a font host) with a sans-serif system fallback. Headings Bold in Navy (white on dark); body Regular in Body grey; UI labels Medium.

Set a deliberate scale for the UI — slides run enormous, screens don't. Big hero numbers on a dashboard are a Forio signature (a giant Navy figure with an orange `+` or `%`), so use scale where a number is the point.

An accent word inside a headline is colored Burnt Orange — not bolded further, not italicized. The uppercase tracked orange eyebrow label is a Forio signature: use it deliberately and sparingly, one per view at most. (The frontend-design skill flags all-caps labels as a generic tell; a brand-mandated signature overrides that heuristic — the tell is *unconsidered* caps everywhere, not one deliberate eyebrow.)

## Implementation: tokens first

Express the palette in `src/styles/tokens.scss` as the source palette, then map it onto whatever semantic token names the scaffold's components actually consume (read the file — names vary by branch):

```scss
:root {
  --forio-navy: #123387;
  --forio-orange: #C65102;
  --forio-cyan: #0090D3;
  --ink: #1E1E1E;
  --text-body: #4F4F4F;
  --rule: #E2E2E2;
  --bg-soft: #F8F8F8;
  --bg: #FFFFFF;
  --delta-up: #6F9A00;
  --delta-down: #CB000E;
}
```

Restyle the shipped primitives (`Card`, buttons, etc.) at the token/variant level once, rather than overriding per view. A client brand replaces the values in this one file — that's the point of doing it here.

## Charts

Series colors, in order: Navy `#123387`, Cyan `#0090D3`, Bright Blue `#00C4FF`, Yellow `#FFEB43`. Green/red only for positive/negative deltas. The entity → color map from the Charts section of `references/frontend.md` draws from this sequence, so Team 1 is Navy everywhere, Team 2 Cyan everywhere. Never a purple chart bar.

## Attribution

The `/forio` wordmark is Poppins Bold; the slash is Forio Cyan on light backgrounds, white on dark; the letters are monochrome (Ink or Navy on light, white on dark). Never color the slash orange.

Default: a quiet `/forio`-marked "Built on Forio" in the footer or login screen. When the client's brand leads, keep the attribution but keep it quiet — and confirm placement with the person, since contracts differ. Don't splash Forio branding across a client-branded sim.

## What still varies per sim

The spec deliberately leaves these free, and this is where the frontend-design skill's per-brief invention belongs: the layout concept, the hero treatment of each view, what the *one* memorable element is (a Forio-palette take on the sim's subject — a market ticker, a map, a big live number), density and rhythm appropriate to the audience, and empty/loading states in the sim's own vocabulary. Ground these in the sim's subject matter, per the design skill's process. Two Forio sims should be recognizably siblings, not twins.

## Banned defaults

The point of this whole file is that output should not read as "another AI-built interface." Beyond the frontend-design skill's own calibration list, these are the tells that keep appearing in sim builds — all prohibited:

- indigo/violet/purple anywhere
- the warm-cream + terracotta combination
- uniform heavy border-radius on every element regardless of hierarchy
- identical rounded cards in an even grid as the answer to every layout
- gradient washes as decoration; gradient hero headers
- an icon glued to every heading
- centered single-column layouts with no hierarchy
- the same soft grey shadow under everything

If a view could pass for a generic SaaS dashboard with the labels swapped, it isn't done.
