# Text input (base-build)

Reference for composing `~/components/ui/input/input` and `~/components/ui/label/label` correctly. Both wrappers are intentionally minimal — they apply styling and not much else. Everything accessibility-relevant (`for`/`id`, helper text, units, error states, validation) is the consumer's responsibility to wire up.

This file establishes the canonical composition pattern so all of that wiring is consistent across projects.

**In this file:** When to use · The minimum label/id pattern · Helper text & format hints · Units & prefixes · Auto-formatted numeric values · Field-level errors · Group-level errors · Native `<select>` · Inputs in multiplayer (non-editor view) · Common mistakes · Testing checklist.

## When to use this component

Free-form text input — names, comments, decimal numbers, formatted values, any single-line text field. For multi-line input use a `<textarea>` with the same composition pattern; the wiring rules below apply identically.

## When NOT to use this component

- **Selection from a known list of options** — use a `<select>` for short lists, or build a combobox when richer behavior is needed. Don't use a text input with autocomplete-as-selection.
- **Boolean state** — use a checkbox or switch (see `patterns/custom-inputs.md`).

## Imports

```tsx
import { Input } from '~/components/ui/input/input';
import { Label } from '~/components/ui/label/label';
```

## The minimum correct pattern

Every input must have an explicit `id`, and its `<Label>` must use `htmlFor` pointing at that `id`:

```tsx
const NameField = () => {
  const [value, setValue] = useState('');

  return (
    <Label htmlFor="participant-name">
      Your name
      <Input
        id="participant-name"
        value={value}
        onChange={(e) => setValue(e.target.value)}
      />
    </Label>
  );
};
```

The label visually wraps the input (using `<Label layout="stack">` by default). The `htmlFor`/`id` association is what screen readers and Dragon use — wrapping alone is not enough (see `patterns/custom-inputs.md` for why).

For dynamic or repeated inputs (table rows, mapped lists) where hardcoded IDs aren't practical, use `useId`:

```tsx
const PriceRow = ({ value, onChange }: PriceRowProps) => {
  const id = useId();
  return (
    <Label htmlFor={id}>
      Price
      <Input id={id} value={value} onChange={onChange} inputMode="decimal" />
    </Label>
  );
};
```

Either approach works. The rule is just: explicit `id`, explicit `htmlFor`, always.

## Helper text and format hints

When a field has a non-obvious format, constraint, or example value, provide visible helper text and associate it with the input using `aria-describedby`:

```tsx
const PercentField = () => {
  return (
    <>
      <Label htmlFor="discount-rate">
        Annual discount rate
        <Input
          id="discount-rate"
          aria-describedby="discount-rate-help"
          inputMode="decimal"
        />
      </Label>
      <p id="discount-rate-help" className={styles.helpText}>
        Enter a value between 0 and 1. For example, 0.05 for 5%.
      </p>
    </>
  );
};
```

Screen readers announce the helper text after the field's label when the input receives focus.

### When the design asks for a tooltip

Tooltips are generally discouraged because they hide information behind hover, fail on touch devices, and have inconsistent screen-reader support — see `patterns/tooltips.md` for the full rationale and the accessible pattern when one is genuinely unavoidable. The short version: prefer visible helper text; if a tooltip is truly required, wire its content to the input via `aria-describedby`, make the trigger keyboard-reachable, and ensure the tooltip is hoverable, persistent, and dismissable with Escape (WCAG 1.4.13).

## Units and prefixes

When a field has a unit (`$`, `%`, `units/month`, etc.), display it visibly and associate it with the input via `aria-describedby`:

```tsx
const PriceField = () => {
  return (
    <Label htmlFor="price">
      Price
      <div className={styles.inputWithUnit}>
        <span className={styles.unitPrefix} id="price-unit">$</span>
        <Input
          id="price"
          aria-describedby="price-unit"
          inputMode="decimal"
        />
      </div>
    </Label>
  );
};
```

Some screen readers and configurations will announce the visible `$` *and* the `aria-describedby` association, producing a double mention. That double-announcement is the lesser problem: some screen readers and user settings skip `aria-describedby` content, and some skip standalone punctuation symbols, so keeping the unit both visible/announced *and* programmatically associated ensures every user gets the information at least once.

If the unit is a word (`units/month`, `kWh`), the same pattern applies:

```tsx
<Input id="usage" aria-describedby="usage-unit" />
<span id="usage-unit">units/month</span>
```

For both prefix and suffix together (e.g., currency with a frequency: "$ ___ per month"), use a space-separated `aria-describedby`:

```tsx
<Input id="rent" aria-describedby="rent-prefix rent-suffix" />
```

The screen reader reads the descriptions in order, after the label.

## Auto-formatted numeric values

For currency and similar values that benefit from visual formatting (grouping separators, fixed decimal places), use a text input with `inputMode="decimal"`, parse the raw string for application logic, and apply formatting on blur:

```tsx
const CurrencyField = ({ value, onChange }: CurrencyFieldProps) => {
  // The "display" string is what's painted in the input; the "value" prop
  // is the canonical number used by the rest of the app.
  const [display, setDisplay] = useState(() => formatDollar(value));

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setDisplay(e.target.value);
  };

  const handleBlur = () => {
    const parsed = parseDollar(display);
    if (parsed !== null) {
      onChange(parsed);
      setDisplay(formatDollar(parsed)); // "1000" → "$1,000.00"
    }
    // If parse fails, leave the display string as-is so the user
    // can correct what they typed without losing it.
  };

  return (
    <Label htmlFor="budget">
      Budget
      <Input
        id="budget"
        value={display}
        onChange={handleChange}
        onBlur={handleBlur}
        inputMode="decimal"
      />
    </Label>
  );
};
```

Why this pattern works for accessibility:

- **`inputMode="decimal"`** triggers a numeric keypad on mobile while still allowing decimals and grouping characters. `type="number"` is worse for currency (rejects separators, strips trailing zeros, fights browser-imposed validation).
- **Blur-based formatting** means the caret never jumps mid-typing. Screen readers using "speak when typing" announce characters as the user types them; rewriting the value while they type would cause confusing re-announcements. Reformatting on blur is silent from a screen reader's perspective until the user re-enters the field.
- **Keeping the bad input visible** on parse failure lets the user fix what they typed rather than losing it. Pair this with field-level error display (next section) so they know the parse failed.

Don't put the unit symbol *inside* the input's display string when you also have a separate visible unit element — pick one. Either the dollar sign is part of the formatted display (so the input shows `$1,000.00` and there's no prefix element), or the prefix element shows the dollar sign and the input value is `1,000.00`. Doing both produces a doubled dollar sign on screen.

## Field-level errors

A field has its own error when its own value is invalid (e.g., "must be a positive number"). Two jobs need doing, and it's cleanest to give each its **own element**:

- a **persistent error-text element** that `aria-describedby` points at, so the screen reader re-reads the error whenever focus returns to the field (paired with `aria-invalid`); and
- a **separate live region** that announces the error the moment it appears, when focus has just left the field.

Keep these as two different elements. Putting `role="alert"` (a live region) on the *same* node that `aria-describedby` references makes some screen readers (NVDA, JAWS) announce the error twice — once as the live region fires, once as the description is read — and can interfere with VoiceOver's handling of `aria-describedby` entirely.

```tsx
const PriceField = () => {
  const [value, setValue] = useState('');
  const [error, setError] = useState('');

  const handleBlur = () => {
    // Don't flag a field the user merely tabbed past without engaging with.
    if (value.trim() === '') {
      setError('');
      return;
    }
    const parsed = parseDollar(value);
    setError(parsed === null || parsed < 0 ? 'Enter a positive dollar amount.' : '');
  };

  return (
    <>
      <Label htmlFor="price">
        Price
        <Input
          id="price"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onBlur={handleBlur}
          aria-describedby="price-help price-error"
          aria-invalid={!!error}
          inputMode="decimal"
        />
      </Label>
      <p id="price-help">Enter the price in dollars.</p>

      {/* Persistent error text — the aria-describedby target. NOT a live region,
          so it's read on focus without double-announcing. */}
      <p id="price-error">{error}</p>

      {/* Separate, visually-hidden live region — announces the error the instant
          it appears (focus has already left the field). Never the describedby target. */}
      <div role="alert" className={styles.srOnly}>{error}</div>
    </>
  );
};
```

A few important details:

- **The `aria-describedby` target (`#price-error`) is not a live region.** It carries the visible error text and is announced when the user focuses or re-focuses the field. `aria-invalid={!!error}` keeps the invalid state in sync so the field still announces as invalid on return. The `aria-describedby` list also includes `price-help`, read in order before the error.
- **The `role="alert"` region is separate and visually hidden** (`styles.srOnly`), mirroring `error`. It exists only to announce the change the instant the error appears. It's always mounted; only its text changes (the live-region mounting rule from `patterns/live-regions.md`). Because the two elements fire at different moments — alert on blur, description on focus return — the user hears the error once each time, never doubled.
- **Validate only once the user has engaged.** The `if (value.trim() === '')` guard keeps an untouched field from flagging an error just because the user tabbed past it while surveying the form. Surface "required"-type errors at submit via the form-level summary instead. (See the polite-vs-assertive discussion in `patterns/live-regions.md` — for inline field errors some teams prefer `role="status"`/`aria-live="polite"` to reduce interruption, reserving assertive `role="alert"` for the submit-time summary; the engagement guard matters more than the politeness level.)

## Group-level errors

A group-level error stems from the *relationship* between multiple fields, not from any one field's value being individually invalid. Common Forio cases: a set of spending inputs that collectively exceed a budget; allocations that should sum to 100%; multiple decisions that conflict with each other.

The wiring pattern: a single error message lives in a `role="alert"` container above the group; each participating input includes that error's ID in its `aria-describedby` list (alongside any field-specific descriptions).

```tsx
const SpendingDecisions = ({ rd, marketing, ops, budget }: SpendingDecisionsProps) => {
  const total = rd + marketing + ops;
  const groupError = total > budget
    ? `Total spending ($${total.toLocaleString()}) exceeds budget ($${budget.toLocaleString()}).`
    : '';

  return (
    <fieldset>
      <legend>Spending decisions</legend>

      {/* Persistent group-error text — the aria-describedby target (not a live region). */}
      <p id="spending-group-error">{groupError}</p>
      {/* Separate, visually-hidden live region announces the group error when it appears. */}
      <div role="alert" className={styles.srOnly}>{groupError}</div>

      <Label htmlFor="rd">
        R&D
        <Input
          id="rd"
          aria-describedby="rd-help spending-group-error"
          inputMode="decimal"
          /* ... */
        />
      </Label>
      <p id="rd-help">Annual R&D spending in dollars.</p>

      <Label htmlFor="marketing">
        Marketing
        <Input
          id="marketing"
          aria-describedby="marketing-help spending-group-error"
          inputMode="decimal"
          /* ... */
        />
      </Label>
      <p id="marketing-help">Annual marketing spending in dollars.</p>

      {/* …ops field, same pattern… */}
    </fieldset>
  );
};
```

This works because:

- A screen-reader user navigating to any field in the group hears its label, its specific help text, and the group error — so they always have context for why the form is invalid.
- A single live region announces the error once (not once per field), and a single persistent `#spending-group-error` element is what every input's `aria-describedby` references — so focusing any field reads the group error as context, without the double-announcement a combined alert + describedby node would cause. Both elements are always mounted; only their text changes.

### What about `aria-invalid` on group-level errors?

The semantically tricky question: which inputs should be marked `aria-invalid="true"` when the error comes from the *combination*?

The honest answer is that there's no universally-agreed-upon convention. Two reasonable approaches, pick consistently:

- **Mark none of the individual fields as `aria-invalid`.** The group-level alert announces the problem; no individual field is "wrong" in isolation. This is more semantically accurate but means screen readers don't communicate the invalid state when the user re-focuses one of the participating fields later.
- **Mark all participating fields as `aria-invalid="true"` while the group error is active.** Less semantically clean (every field is announced as invalid even though no individual value is wrong), but the invalid state persists across focus changes.

When there's also a field-level error on one of the inputs (e.g., one value is itself negative *and* the total exceeds budget), that field should be `aria-invalid="true"` regardless — the group rule applies on top.

If unsure, default to the "mark all participating fields" approach. It's louder but harder to miss.

## Native `<select>` elements

The wiring rules above apply identically to a `<select>`: explicit `<label htmlFor={id}>` plus matching `id`, `aria-describedby` for any helper text or unit, `aria-invalid` and `aria-describedby` for error association. The native element handles keyboard navigation, option list rendering, and accessible-name announcement on its own — no additional ARIA needed beyond the wiring around it.

```tsx
const RoleField = () => {
  return (
    <>
      <Label htmlFor="role">
        Role
        <select id="role" aria-describedby="role-help">
          <option value="">Choose…</option>
          <option value="ceo">CEO</option>
          <option value="cfo">CFO</option>
          <option value="cmo">CMO</option>
        </select>
      </Label>
      <p id="role-help">Pick the role you'll play this round.</p>
    </>
  );
};
```

A few specifics worth noting:

- **The first option is often a placeholder** (`<option value="">Choose…</option>`). Pair this with the `required` attribute on the `<select>` if the field is required — submission with the placeholder selected will fail native validation. Don't substitute a placeholder for the `<label>`.
- **Don't use `<select>` for boolean state.** A two-option select ("yes" / "no") is harder to use than a checkbox or `role="switch"`.
- **Styling a `<select>` cross-browser is constrained** — fine for most cases, but if the design needs custom rendering of options (icons, multi-line descriptions, grouping with rich content), that's the threshold where a custom listbox or combobox starts being justified. See SKILL.md's "If you are building something not covered by this list" guidance.

## Inputs in multiplayer sims (non-editor view)

When a teammate is the editor and other teammates see the shared inputs in real-time, the non-editor's input is disabled but its value updates as the editor types. The input itself should reflect the value visually; announcement of changes happens via a separate `role="status"` region (see `patterns/live-regions.md` for the full editor-pattern example).

The input-specific wiring:

```tsx
const SharedPriceField = () => {
  // …editor / non-editor detection from useGuardedSession, queries, etc…

  return (
    <>
      <Label htmlFor="price">
        Price
        <Input
          id="price"
          value={display}
          onChange={playerIsEditor ? handleChange : undefined}
          onBlur={playerIsEditor ? handleBlur : undefined}
          disabled={!playerIsEditor}
          aria-describedby={
            playerIsEditor ? 'price-help' : 'price-help price-editor-note'
          }
          inputMode="decimal"
        />
      </Label>
      <p id="price-help">Price for this round.</p>
      {!playerIsEditor && (
        <p id="price-editor-note">
          Read-only — only the team editor can change this value.
        </p>
      )}
    </>
  );
};
```

Two things to flag:

- The `disabled` attribute is the right choice for non-editors. It removes the input from the tab order, prevents typing, and gets announced as "dimmed" or "unavailable" by screen readers. Don't use `readOnly` for this case — `readOnly` keeps the input focusable and typing-attemptable, which is the wrong behavior when the user genuinely can't edit.
- The "you're not the editor" note is conditionally added to `aria-describedby` so screen-reader users hear the context when they navigate to a disabled input. Without it, they'd hear "Price, dimmed" and have to infer why.

The actual announcement of "editor changed this to $X" lives in a `role="status"` region elsewhere on the page — see the editor-pattern section of `patterns/live-regions.md` for the announcement logic.

## Common mistakes

1. **Implicit label association without `htmlFor`/`id`.** Wrapping `<label><input /></label>` is not enough — Dragon NaturallySpeaking needs explicit `for`/`id` to recognize the association. Always provide both.
2. **Using `<input type="number">` for currency.** Rejects grouping separators, strips trailing zeros, fights browser validation, exposes spinner UI. Use `type="text"` with `inputMode="decimal"` instead.
3. **Reformatting the value while the user is typing.** Caret jumps cause confusing re-announcements for screen-reader users using "speak when typing." Reformat on blur, not on change.
4. **Implementing a designed tooltip without `aria-describedby` association.** If a design specifies tooltip-only helper text, the tooltip content still needs to be linked to the input via `aria-describedby` so screen-reader users get it. (And if the design isn't final yet, push back — visible helper text serves more users.)
5. **Forgetting `aria-invalid` alongside the error message.** The error is announced when it appears, but if the user navigates away and back, the screen reader won't know the field is still in an invalid state. Always toggle `aria-invalid` in sync with the error.
6. **Putting `role="alert"` on the same element that `aria-describedby` points at.** The live region and the description double up — NVDA/JAWS announce the error twice, and VoiceOver may drop the description. Use two elements: a persistent (non-live) `aria-describedby` target plus a separate, visually-hidden `role="alert"` region. (Whichever element is the live region must also be mounted *before* its content changes — never conditionally rendered together with its content.)
7. **Putting the same unit in the formatted display AND a separate prefix element.** Produces a doubled symbol on screen and doubled announcements. Pick one.
8. **Using `readOnly` instead of `disabled` for non-editors in multiplayer.** `readOnly` keeps the input focusable and typing-attemptable. Non-editors genuinely cannot edit — `disabled` is the right state.
9. **Showing a `$` or `%` visually without associating it with `aria-describedby`.** Visible-only means some screen-reader users won't hear it (depending on punctuation-reading settings). Use `aria-describedby` to link the unit element to the input — even if it's also visible.
10. **Auto-correcting a parse failure on blur (resetting to a previous good value or 0).** The user loses their input and has no idea what went wrong. Show an error instead and leave the bad value visible so they can fix it.

## Testing checklist

In addition to the universal checklist in SKILL.md:

- [ ] Inspect the DOM. Does every input have an `id`, and every `<label>` a `htmlFor` matching it?
- [ ] Tab to the input. Does the screen reader announce the label, the type of field, and any helper text or unit?
- [ ] Enter invalid input and blur. Is the error announced? Tab away and back — does the screen reader still communicate that the field is invalid?
- [ ] For currency/numeric inputs: type a value with separators (e.g., "1,234.50"). Does the field accept it? Does it format correctly on blur? Is the caret position reasonable after formatting?
- [ ] For group-level errors: trigger the group error condition. Is the group alert announced when it appears? Is each participating input's helper text and the group error both announced when navigating to it?
- [ ] For multiplayer disabled inputs: as a non-editor, can you tab to the field? (You should not be able to — it's `disabled`.) Does the screen reader announce why it's unavailable?
- [ ] With Dragon if available: say "click [label]". Does focus move to the input?
- [ ] At 200% browser zoom, are the label, input, unit, helper text, and error all visible and not clipped?
