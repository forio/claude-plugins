# Sliders, range inputs, and steppers

Pattern for letting the user pick a value from a range — prices, allocations, quantities, dashboard filters. **Start native.** `<input type="range">` and `<input type="number">` come with keyboard support, value semantics, and Dragon-addressable targets for free; reach for a custom `role="slider"` widget only when the design genuinely can't be met natively (and then verify it like any complex widget — see `patterns/combobox.md` for that mindset).

## Native range input

Wire it exactly like any other input (explicit `htmlFor`/`id`; see `components/text-input.md`). The thing teams miss: when the value is formatted or non-numeric, expose a human-readable version with `aria-valuetext`, because a screen reader otherwise announces only the raw number.

```tsx
const BudgetSlider = ({ value, onChange }: BudgetSliderProps) => {
  const id = useId();
  return (
    <>
      <Label htmlFor={id}>Marketing budget</Label>
      <input
        type="range"
        id={id}
        min={0}
        max={100000}
        step={1000}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        aria-valuetext={formatDollar(value)} // "$42,000", not "42000"
      />
      {/* Visible current value; <output> associates it with the control. */}
      <output htmlFor={id}>{formatDollar(value)}</output>
    </>
  );
};
```

What you get for free, no JS: Arrow keys step by `step`, PageUp/PageDown jump, Home/End go to min/max, and the value is announced as a slider. Don't reimplement these.

- **`aria-valuetext`** is required whenever the displayed value isn't the bare number — currency, percentages, or labeled stops ("Small / Medium / Large"). Update it in sync with `value`.
- **Label the units** in the `<Label>` or helper text so "42,000" is understood as dollars (see Units and prefixes in `components/text-input.md`).
- **Color isn't the only signal** for the filled track. Native handles this; if you restyle, keep the thumb position and a text value, not just a colored fill.

## Steppers (+/- around a value)

A stepper is a number value with increment/decrement buttons. Keep a real, labeled input as the value (so it's typeable and announced), and give each button a self-identifying name:

```tsx
const QuantityStepper = ({ value, onChange, label }: QuantityStepperProps) => {
  const id = useId();
  return (
    <div className={styles.stepper}>
      <Label htmlFor={id}>{label}</Label>
      <Button aria-label={`Decrease ${label}`} onClick={() => onChange(value - 1)} disabled={value <= 0}>
        −
      </Button>
      <Input
        id={id}
        inputMode="numeric"
        value={value}
        onChange={(e) => onChange(Number(e.target.value) || 0)}
      />
      <Button aria-label={`Increase ${label}`} onClick={() => onChange(value + 1)}>
        +
      </Button>
    </div>
  );
};
```

- The `<Input>` holds the value and carries the label — so a screen reader announces the field and its current number, and the user can type directly.
- Each button has a **complete accessible name** (`aria-label="Increase Quantity"`), not just "+" / "−", which read as "plus button" with no context.
- Disable a button at the min/max bound rather than letting the value run past it.
- Native `<input type="number">` with its built-in spinners is fine for simple integer cases; custom +/- buttons are for when the design calls for them or `type="number"`'s quirks (see `components/text-input.md`) get in the way.

## Custom (multi-thumb) sliders

A range with two thumbs (a min–max filter) or a heavily custom design has no native equivalent. Each thumb becomes a focusable `role="slider"` with `aria-valuemin`, `aria-valuemax`, `aria-valuenow`, `aria-valuetext`, and its own `aria-label` ("Minimum price" / "Maximum price"), plus arrow / Home / End / PageUp / PageDown handling you implement yourself, and logic so the thumbs can't cross. This is a genuinely complex widget — prefer a vetted library and verify its keyboard contract, ARIA output, and Dragon behavior against real assistive tech before trusting it (the same approach as `patterns/combobox.md`).

## Common mistakes

1. **Custom slider when a native range would do.** You lose free keyboard support and reintroduce bugs. Start native.
2. **Omitting `aria-valuetext` for formatted values.** The screen reader announces "42000" instead of "$42,000" or "Large."
3. **"+" / "−" buttons with no accessible name.** Each needs "Increase / Decrease [thing]," not a bare glyph.
4. **No visible current value.** A slider with no readout leaves sighted users guessing; pair it with an `<output>`.
5. **Reimplementing arrow-key handling on a native range.** It's already correct; custom handlers usually break it.
6. **Letting the value exceed min/max** instead of clamping it or disabling the bound control.

## Testing checklist

In addition to the universal checklist in SKILL.md:

- [ ] Tab to the control. With a native range, do Arrow keys, Home/End, and PageUp/PageDown change the value?
- [ ] With a screen reader, is the control announced as a slider/spinbutton with its current value — and the *formatted* value where `aria-valuetext` applies?
- [ ] Does every increment/decrement button announce a self-identifying name?
- [ ] Is the current value visible on screen, and does it update as the value changes?
- [ ] At the min and max bounds, is the relevant control disabled or the value clamped?
- [ ] With Dragon, can you address the control and its buttons by name?
