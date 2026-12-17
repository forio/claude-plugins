# Custom-styled form controls

Pattern for custom-styled checkboxes, radio buttons, switches, and toggles where the native browser appearance does not match the design and no base-build component covers the case.

**In this file:** When to use · When *not* to use · The core overlay pattern · Why each rule exists (label, hiding, focus, `aria-hidden`, `pointer-events`, 24px target) · Radio groups · Switches / toggles · Disabled state · Common mistakes · Testing checklist.

## When to use this pattern

You need a checkbox, radio button, or toggle that does not match the native browser default appearance, **and** there is no base-build component (`src/components/ui/`) that already covers it. Common reasons:

- Brand styling requires custom shapes, colors, sizes, or animations the native control cannot provide.
- The control needs to display alongside custom content (icons, descriptions, illustrations) in a specific layout.
- The simulation includes custom interaction states (e.g., "partially selected" group headers) that go beyond native styling.

## When NOT to use this pattern

- **Custom-styled `<select>` dropdowns** — most "we need a custom dropdown" cases can be solved by styling a native `<select>`. It comes with keyboard navigation, Dragon support, and platform-native open/close behavior. Build a custom listbox or combobox from scratch only when the design genuinely requires something native can't do (e.g., multi-select with checkbox cells, async typeahead with filtering, rich option content with images and descriptions). The accessibility surface for custom listboxes is significantly larger than for checkbox/radio — if you must build or adopt one, see `patterns/combobox.md` for the verification checklist.
- **Sliders, range inputs, and number steppers** — these are a separate pattern with their own value-announcement concerns; see `patterns/sliders-and-steppers.md`.
- **Anything already covered by a base-build component** — check `src/components/ui/` first. The base build's components have already been wired up correctly; if one exists for your case, the right answer is to use it (or extend it via `cva` variants), not reimplement.

## The core pattern

The native input is rendered at the **exact same size and position** as the visual control, layered on top, with `opacity: 0`. The visual control sits underneath, styled however the design requires. Clicking, tapping, or pointer-activating the visual area activates the input directly because the input is physically over it. Keyboard activation and assistive-tech activation work because the native input is a real, full-size form control in the document.

### Checkbox example

```tsx
import styles from './checkbox.module.scss';

interface CheckboxProps {
  id: string;
  name: string;
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
  disabled?: boolean;
}

const Checkbox = ({ id, name, label, checked, onChange, disabled }: CheckboxProps) => {
  return (
    <label htmlFor={id} className={styles.checkboxLabel}>
      <span className={styles.checkboxWrapper}>
        <input
          type="checkbox"
          id={id}
          name={name}
          checked={checked}
          disabled={disabled}
          onChange={(e) => onChange(e.target.checked)}
          className={styles.nativeInput}
        />
        <span className={styles.checkboxVisual} aria-hidden="true">
          {checked && <CheckIcon />}
        </span>
      </span>
      <span className={styles.checkboxLabelText}>{label}</span>
    </label>
  );
};
```

```scss
// checkbox.module.scss

.checkboxLabel {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;

  &:has(.nativeInput:disabled) {
    cursor: not-allowed;
    opacity: 0.6;
  }
}

.checkboxWrapper {
  position: relative;
  display: inline-block;
  width: 1.25rem;
  height: 1.25rem;
  flex-shrink: 0;
}

.nativeInput {
  // Cover the visual control exactly; stay full-size so Dragon
  // can resolve it as a real click target. Do NOT use sr-only,
  // off-screen positioning, or 1px clipping — see "Why each rule
  // exists" below.
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  margin: 0;
  opacity: 0;
  cursor: inherit;

  // Move the focus indicator to the visual element since the
  // native input is invisible.
  &:focus-visible + .checkboxVisual {
    outline: 2px solid var(--focus-ring, currentColor);
    outline-offset: 2px;
  }
}

.checkboxVisual {
  position: absolute;
  inset: 0;
  border: 2px solid var(--checkbox-border, currentColor);
  border-radius: 4px;
  background: var(--checkbox-bg, transparent);
  display: grid;
  place-items: center;
  pointer-events: none; // clicks should go to the native input
  transition: background-color 120ms ease;

  // Reflect the checked state visually
  .nativeInput:checked + & {
    background: var(--checkbox-bg-checked, currentColor);
    border-color: var(--checkbox-border-checked, currentColor);
  }

  .nativeInput:disabled + & {
    background: var(--checkbox-bg-disabled, transparent);
    border-color: var(--checkbox-border-disabled, currentColor);
  }
}

// Respect users who ask for reduced motion. A color fade is mild, but the
// switch thumb slides — guard any transition or transform behind this query.
@media (prefers-reduced-motion: reduce) {
  .checkboxVisual {
    transition: none;
  }
}
```

## Why each rule exists

This pattern is opinionated because each rule prevents a specific failure mode. Knowing the *why* matters: developers who only follow the recipe will reintroduce the same bugs when they tweak it.

For the full framework of accessible hiding techniques across the skill — including why `opacity: 0` is the right choice here when sr-only is the right choice elsewhere — see `patterns/accessible-hiding.md`.

### Use explicit `for` / `id`, never implicit label wrapping

Dragon NaturallySpeaking's "click [field name]" voice command relies on explicit `for`/`id` association — without it, the command fails silently and the control can't be activated by voice. Since we can't detect when a Dragon user is on the page, always provide explicit `for`/`id`. The label can still visually wrap the input; the rule is about the attribute pair, not the DOM nesting.

### Do not visually hide the input off-screen or with clipping

Common "visually hidden" CSS patterns — `position: absolute; left: -9999px`, `clip-path: inset(50%)`, 1px-by-1px clipping, the `.sr-only` utility class — all break Dragon, which needs a resolvable, full-size click target at the visual control's actual position. Render the native input at the visual element's size and position with `opacity: 0` instead: invisible to sighted users, fully targetable by Dragon, semantics intact for screen readers.

### Put the focus indicator on the visual element

The native input has `opacity: 0` and is therefore invisible — including its own focus indicator. A keyboard user tabbing to the control would have no way to know they had reached it. Use a CSS sibling selector (`:focus-visible + .checkboxVisual`) to draw the focus indicator on the visible element when the native input receives keyboard focus.

Use `:focus-visible` rather than `:focus`. `:focus-visible` only matches when the browser determines focus should be visually indicated — keyboard focus, not mouse click. This prevents the focus ring from appearing on every mouse click.

### Mark the visual element `aria-hidden="true"`

The visual `<span>` is decorative — the screen reader gets the actual control state (checked, unchecked, label, role) from the native input. Marking the visual `aria-hidden="true"` prevents some screen readers from announcing the visual element's content (e.g., a check icon with an alt text or `aria-label`) in addition to the native input, which can cause duplicate or confusing output like "checked, checkmark icon, checked".

### Set `pointer-events: none` on the visual element

If a click lands on the visual element instead of the native input (for example, if the visual sticks out a pixel or two beyond the input due to a border), the click will not toggle the input. Setting `pointer-events: none` on the visual forces all clicks within the wrapper to pass through to the native input.

### Meet the 24px minimum target size (WCAG 2.2)

The visual control in the example is `1.25rem` (~20px) — below the 24×24 CSS px minimum that WCAG 2.2 SC 2.5.8 (Target Size, Minimum) sets for pointer targets. Custom-styling the control removes the user-agent-controlled-sizing exception native checkboxes rely on, so the rule now applies to you. In the label-wrapping pattern the **entire `<label>` is the click target** (visual box plus text), which usually clears 24px comfortably. But a control rendered without a large adjacent label — a checkbox alone in a dense table cell, a compact toggle — needs its hit area padded to at least 24×24 px even if the painted box stays 20px. Other 2.5.8 exceptions: inline targets within a sentence, targets with at least 24px of spacing to their neighbors, and an equivalent control available elsewhere on the page.

## Radio groups

A group of radio buttons needs additional structure beyond a single radio: they share a `name` attribute (only one selected at a time), and the group itself needs an accessible label.

Use `<fieldset>` with `<legend>`:

```tsx
import styles from './radio-group.module.scss';

interface RoleOption {
  value: string;
  label: string;
}

interface RadioGroupProps {
  legend: string;
  name: string;
  options: RoleOption[];
  value: string;
  onChange: (value: string) => void;
}

const RadioGroup = ({ legend, name, options, value, onChange }: RadioGroupProps) => {
  return (
    <fieldset className={styles.radioGroup}>
      <legend className={styles.legend}>{legend}</legend>
      {options.map((option) => {
        const id = `${name}-${option.value}`;
        return (
          <label key={option.value} htmlFor={id} className={styles.radioLabel}>
            <span className={styles.radioWrapper}>
              <input
                type="radio"
                id={id}
                name={name}
                value={option.value}
                checked={value === option.value}
                onChange={() => onChange(option.value)}
                className={styles.nativeInput}
              />
              <span className={styles.radioVisual} aria-hidden="true" />
            </span>
            {option.label}
          </label>
        );
      })}
    </fieldset>
  );
};
```

The visual styling follows the same pattern as the checkbox — the native input covers the visual element with `opacity: 0`, focus moves to the visual on `:focus-visible`, the visual reflects the `:checked` state via sibling selectors.

**If `<legend>` doesn't fit your layout** — its historical styling constraints can fight flex or grid layouts — keep the `<fieldset>` and `<legend>` for their semantics, but visually hide the legend and render a styled visual duplicate (marked with `aria-hidden="true"`) alongside it:

```tsx
<fieldset className={styles.radioGroup}>
  <legend className={styles.visuallyHiddenLegend}>{legend}</legend>
  <div className={styles.legendVisual} aria-hidden="true">{legend}</div>
  {/* radios */}
</fieldset>
```

```scss
.visuallyHiddenLegend {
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

.legendVisual {
  // No semantic role — style freely without breaking screen-reader output.
  font-weight: 600;
  margin-bottom: 0.5rem;
}
```

The real `<legend>` keeps the group's semantic label for screen readers and for Dragon's group-aware commands. The visual duplicate (marked `aria-hidden="true"`) is yours to lay out however the design needs.

This is safe even though we just said not to visually hide *inputs* this way: `<legend>` is not an interactive control, so Dragon's voice commands don't target it. The standard sr-only CSS pattern is fine for non-interactive text content.

**Native radio behavior you get for free** (and should not reimplement with custom JavaScript):

- Tab moves to the radio group, then to the next focusable element after the group.
- Arrow keys move between radios within the group and select the new one.
- Only one radio with a given `name` can be selected at a time.

If you ever find yourself adding `onKeyDown` handlers to a radio group, you are likely re-doing work the browser already does correctly — stop and check.

## Switches / toggles

A toggle that represents a single on/off setting can be implemented as a checkbox with `role="switch"`:

```tsx
<label htmlFor={id} className={styles.switchLabel}>
  <span className={styles.switchLabelText}>{label}</span>
  <span className={styles.switchWrapper}>
    <input
      type="checkbox"
      role="switch"
      id={id}
      checked={enabled}
      onChange={(e) => onChange(e.target.checked)}
      className={styles.nativeInput}
    />
    <span className={styles.switchTrack} aria-hidden="true">
      <span className={styles.switchThumb} />
    </span>
  </span>
</label>
```

`role="switch"` lets supporting screen readers expose the control as a switch and announce its state as "on / off" rather than "checked / unchecked", which matches the visual metaphor. Support is good in current desktop screen readers (JAWS, macOS VoiceOver, NVDA 2023.1+), but it is not universal — iOS/iPadOS Safari + VoiceOver still falls back to announcing a checkbox ("checked / unchecked"), and exact wording varies by AT and version. That fallback is just a normal, fully usable checkbox, so the role is safe to add — but treat the "on / off" wording as a progressive enhancement, not a guarantee, and verify it on your actual NVDA/JAWS/VoiceOver targets. A switch is strictly binary: never give it a mixed/indeterminate state (`aria-checked="mixed"` is invalid for `role="switch"` and is treated as `false`) — use a plain checkbox if you need a third state.

Use a switch for binary state toggles (notifications on/off, dark mode on/off). Use a regular checkbox for selection in a list of options or agreement to a term.

The visual styling is the same overlay pattern — the native input is positioned over the full switch (track + thumb) area with `opacity: 0`, focus moves to the track via `:focus-visible + .switchTrack`, and the thumb position is driven by the `:checked` state.

## Disabled state

Use the native `disabled` attribute on the input, not CSS-only fakery. The native attribute:

- Removes the input from the tab order (correct behavior for disabled controls).
- Causes screen readers to announce the control as "dimmed" or "unavailable".
- Prevents form submission of the value.

Style the visual element via the disabled sibling selector:

```scss
.nativeInput:disabled + .checkboxVisual {
  opacity: 0.5;
  border-color: var(--checkbox-border-disabled);
}
```

If you need a control to appear interactive but communicate that it cannot be used right now, consider using `aria-disabled="true"` instead of `disabled` — the control stays in the tab order and stays announced as a checkbox, but assistive tech communicates its unavailable state. This is a less common need; only reach for it if you have a specific reason.

## Common mistakes

1. **Implicit label wrapping to "save the `for`/`id` step."** Breaks Dragon voice commands. Always use explicit `for` and `id`.
2. **Using `.sr-only` or `display: none` to hide the native input.** Breaks Dragon. `display: none` additionally removes the input from the tab order.
3. **Forgetting to put focus on the visual element.** The native input is invisible, so a keyboard user has no idea where they are. Always use `:focus-visible + .visualElement` to draw the focus indicator on the visible part.
4. **Using `:focus` instead of `:focus-visible` for the focus indicator.** Causes the focus ring to appear on every mouse click, not just keyboard focus.
5. **Omitting `aria-hidden="true"` on the visual element.** Some screen readers will announce the visual's content (e.g., check icon `alt` text) on top of the input's state, producing confusing duplicate output.
6. **Omitting `pointer-events: none` on the visual element.** Clicks that land slightly outside the input but inside the visual will not toggle the input.
7. **Forgetting `<fieldset>` / `<legend>` for radio groups.** Screen reader users hear each radio's label but not what they are choosing between.
8. **Giving radios in the same group different `name` attributes.** Radios with different `name`s do not form a single group — users can select more than one.
9. **Reimplementing arrow-key navigation for radios with JavaScript.** The browser already handles this. Custom handlers usually break it.
10. **Applying `disabled` styling without the `disabled` attribute.** A grey-looking-but-still-clickable control is worse than a grey-and-disabled one.

## Testing checklist

In addition to the universal checklist in SKILL.md:

- [ ] Tab to the control. Is there a clearly visible focus indicator on the **visual** element with at least 3:1 contrast?
- [ ] Activate with Space (and Enter for radios in some browsers). Does the state change?
- [ ] In a radio group, do Arrow keys move between options and update selection?
- [ ] Inspect the DOM. Does every `<label>` have a `for` attribute matching the input's `id`?
- [ ] Inspect the DOM. Is the native input full-size and full-coverage over its visual element (not positioned off-screen, not 1px × 1px)?
- [ ] With NVDA or VoiceOver, navigate to the control. Is the label read? Is the role announced ("checkbox", "radio button", "switch")? Is the current state announced?
- [ ] For radio groups, does the screen reader announce the legend text as the group's label?
- [ ] With Dragon if available, say "click [label text]". Does the right control activate?
- [ ] At 200% browser zoom, is the control still visible and operable? (Check the project's own accessibility requirements for full reflow, WCAG 1.4.10.)
- [ ] In Windows forced-colors mode (or via `forced-colors: active` emulation in DevTools), is the control still visible and the state still distinguishable?
