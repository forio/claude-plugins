# Accessible hiding

The unified framework for hiding content accessibly. Three techniques cover essentially every hiding case in our work, and applying the wrong one in the wrong place produces specific, predictable bugs. This file explains each technique, when to reach for it, and what breaks if you misuse it.

The per-pattern files (`custom-inputs.md`, `live-regions.md`, `dialog.md`, `table.md`, `charts.md`) each include the technique-as-applied for their case. This file is the place to come for the contrast between techniques, for novel cases that compose them, or for diagnosing why a particular hidden element isn't behaving the way you expected.

## The three techniques

| Technique | Visible to sighted users? | Available to assistive tech? | Focusable / clickable? |
|---|---|---|---|
| **sr-only CSS** (clip + 1px size + absolute) | No | Yes | No (in practice — see below) |
| **`aria-hidden="true"`** | Yes | No | Yes, but produces a bug — see below |
| **`opacity: 0` at full size** | No | Yes | Yes |

These are the three combinations that come up. The fourth combination (visible *and* hidden from assistive tech *and* unfocusable) is just plain decoration — no hiding needed, no rules to follow.

### sr-only — visually hidden, kept for assistive tech

Use for non-interactive text content that should be announced by screen readers but not rendered visually. The standard CSS:

```scss
.srOnly {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  clip-path: inset(50%); // modern equivalent; `clip` is deprecated but kept for legacy support
  white-space: nowrap;
  border: 0;
}
```

Use cases across the skill:

- **Announcer regions** for dynamic content (see `live-regions.md`).
- **Chart-equivalent tables** that provide screen-reader-accessible data while the visual chart is hidden from assistive tech (see `charts.md`).
- **Dialog titles** when the design has no visible header but the dialog still needs an accessible name (see `dialog.md`).
- **Accessible name text inside icon-only buttons** (e.g., a close, refresh, or previous/next button), where the visible icon doesn't carry the action name on its own.
- **Row-context suffixes** on repeated buttons in tables ("View details" + sr-only " for {row.name}") (see `table.md`).

This technique fails for interactive form controls — see the next section.

### `aria-hidden="true"` — visible, hidden from assistive tech

Use for content that has visual purpose but no semantic purpose. Screen readers skip it entirely; sighted users see it normally.

Use cases across the skill:

- **Decorative icons** that accompany labeled text (the icon adds visual recognition but the text already says what's needed).
- **The visual element of a custom checkbox or radio** — the visual `<span>` is just paint; the native `<input>` is the real control (see `custom-inputs.md`).
- **Chart SVGs** when an equivalent table provides the data (see `charts.md`).
- **The X icon inside the Dialog close button**, paired with an sr-only "Close" label.

The critical failure mode: **never put `aria-hidden="true"` on a focusable element.** A focusable element with `aria-hidden="true"` produces a control that can be reached by keyboard or mouse but is not announced by screen readers. The user lands focus on something invisible to their screen reader — silent, confusing, unfixable from their end. The ARIA spec explicitly prohibits this combination. If you need to hide a *control* from assistive tech, you almost certainly don't want to hide it — you want to remove it from the DOM (or not render it in the first place).

### `opacity: 0` at full size — visually hidden, available to assistive tech, focusable

The Dragon-compatible overlay pattern. Use when an interactive control must be both visually replaced and operable by all assistive tech, including Dragon voice control.

The native input is rendered at the exact size and position of the visual control it replaces, on top of it, with `opacity: 0`. From every user's perspective the native input is invisible; from Dragon's perspective it's a full-size click target where the user expects it to be; from a screen reader's perspective it's a real, semantic form control.

Use cases:

- **Custom-styled checkboxes, radios, switches, toggles** (see `custom-inputs.md`).

This is the only technique in the framework that's safe for interactive form controls that need to be visually replaced. The sr-only technique breaks Dragon (the input becomes a 1px-by-1px target Dragon can't reliably hit); `aria-hidden` removes the input from screen readers; removing the input entirely loses the control's semantics.

## How to choose

Ask three questions in order:

1. **Is the element a form control or other interactive element?**
   - Yes, and it must be reachable by keyboard / screen reader / Dragon → **`opacity: 0` overlay.** The native input stays full-size at the visual control's position.
   - Yes, and it should not be reachable at all → **don't render it.** Don't try to hide a control from assistive tech — that's a bug, not a pattern.

2. **Should sighted users see it?**
   - Yes, and it has no semantic value (decoration, redundant icon) → **`aria-hidden="true"`.**
   - No, but assistive tech should announce it → **sr-only CSS.**

3. **Is the content reflecting the same data as something else nearby?**
   - If the visible version and the assistive-tech version both convey the same content (e.g., a `$` prefix shown visually AND associated via `aria-describedby`), neither needs hiding — they coexist. See `text-input.md` for an example.

If at any point the answer doesn't fit one of these, the case is likely novel enough to warrant pausing and thinking through the specific failure modes for the situation.

## What breaks each technique

### sr-only on a focusable element

Dragon's voice commands (e.g., "click [label]") compute the click target's position and size to dispatch the click. A control that's 1px × 1px and clipped off-screen has no resolvable target. Result: the voice command fails silently — the user hears no error, the control simply doesn't respond.

This is why custom-styled form controls must use `opacity: 0` at full size instead of sr-only.

### `aria-hidden="true"` on a focusable element

Keyboard focus and mouse clicks both reach focusable elements regardless of `aria-hidden`. A `<button aria-hidden="true">` is reachable by Tab and by mouse — but a screen reader will not announce it on focus, because `aria-hidden` removes it from the accessibility tree. The user lands on a control that doesn't exist as far as their screen reader is concerned. The ARIA spec explicitly prohibits this combination: authors MUST NOT use `aria-hidden` on a focusable element.

If the goal is "this button is invisible to keyboard users too," remove it from the DOM, conditionally render it, or use `disabled` if the control should remain visible but unavailable. Never combine `aria-hidden` with a focusable element.

### `display: none` or `visibility: hidden` on content meant for assistive tech

Both remove the content from the accessibility tree, defeating the entire purpose of the hidden content. A chart-equivalent table with `display: none` is invisible to sighted users *and* invisible to screen readers — strictly worse than not having it at all.

Use `display: none` only when the content is genuinely not present for any user — e.g., a tab panel that isn't the active tab.

### `opacity: 0` without a visible replacement

The point of the `opacity: 0` technique is that the visual control underneath is a real, well-designed UI element. If you make a native input transparent and don't render anything in its place, the user sees nothing and has no idea there's a control there. Click-where-you-think-something-is doesn't work because there's nothing to think about.

This isn't usually a deliberate mistake — it'd be more like forgetting to render the visual element in a refactor, or styling the visual element with `display: none` accidentally. Worth verifying that the visual element is actually painting whenever you change anything related to it.

### `opacity: 0` on something other than its visual replacement

Putting a transparent interactive element somewhere the user doesn't expect creates ghost click targets. Mouse and Dragon clicks land on the invisible thing instead of whatever's visually under it. Always anchor the transparent control to a visible element at the same coordinates that the user expects to interact with.

## Composing techniques

Some cases require multiple techniques in the same component. Two from this skill:

**Chart with equivalent table.** The chart container is `aria-hidden="true"` (visible to sighted users, hidden from screen readers); the equivalent table uses sr-only CSS (invisible to sighted users, available to screen readers). Together: sighted users see only the chart; screen-reader users see only the table.

**Custom checkbox.** The native input uses `opacity: 0` at the visual element's size and position (invisible but full-size and reachable). The visual element uses `aria-hidden="true"` (visible but ignored by assistive tech, because the native input already carries the semantics). Together: sighted users see the visual; screen-reader and Dragon users interact with the native input directly.

Both of these are documented in detail in their respective pattern files; the composition is what's worth noticing here. When in doubt, walk through the table at the top of this file for each element in the component and verify the right combination of visibility and accessibility-tree presence.

## Diagnostic checklist

If a hidden element isn't behaving as expected:

- [ ] If a screen reader isn't announcing content you expected to be announced: is the element using `display: none`, `visibility: hidden`, or inside an `aria-hidden="true"` container? Any of those would remove it from the accessibility tree.
- [ ] If a screen reader is announcing content you didn't expect: is decorative content missing `aria-hidden="true"`? Is an SVG, decorative icon, or visual element of a custom checkbox being read aloud?
- [ ] If a keyboard or mouse user can reach a control that the screen reader skips: is `aria-hidden="true"` on a focusable element? Either remove the attribute, or remove the element from the DOM / mark it disabled.
- [ ] If Dragon can't activate a control that other assistive tech can: is the control rendered with sr-only CSS instead of `opacity: 0` at full size?
- [ ] If sighted users can't see a control but assistive tech reports it exists: is `opacity: 0` applied to a control whose visual replacement isn't rendering? Inspect the visual element directly.
- [ ] If the wrong element is receiving clicks at the visible control's position: is there a transparent interactive element anchored somewhere other than the visible element?
