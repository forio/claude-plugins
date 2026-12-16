# Comboboxes, typeaheads, and autocomplete

When a `<select>` isn't enough — a searchable/filterable list, async-loaded options, multi-select with rich option content — you need a combobox. This is the **most accessibility-dense widget** in common use, and most libraries get the details wrong. Forio's stance: **prefer a native `<select>` wherever it fits** (see `components/text-input.md`), and when it genuinely doesn't, treat adopting or building a combobox as a verification problem, not a styling one. This file is the checklist for that — it does not endorse a specific library.

## Decide first

- **Short, fixed list, single choice?** Use a native `<select>`. It's keyboard-, touch-, and Dragon-accessible for free.
- **Need to filter/search a long list, load options async, or show rich options?** That's a combobox — read on.
- **Picking from a known set with no free-text entry?** Consider a styled `<select>` or a plain listbox before a full editable combobox; there's less surface area to get wrong.

## What to demand from any combobox (the contract)

Whether you build it or adopt a library, it must satisfy the [WAI-ARIA APG Combobox pattern](https://www.w3.org/WAI/ARIA/apg/patterns/combobox/). Verify each point against **real assistive tech**, not the library's marketing copy:

**Structure / ARIA**

- A text `<input role="combobox">` (or a button, for a select-only combobox) with an associated `<label>` — explicit `for`/`id`, because Dragon needs it.
- `aria-expanded` reflects whether the listbox is open; `aria-controls` points at the listbox's `id`.
- The popup is `role="listbox"` with `role="option"` children. The active option is tracked with `aria-activedescendant` on the input (focus stays in the input) — roving focus is the alternative, but `aria-activedescendant` is the usual APG approach.
- The selected option(s) carry `aria-selected="true"`.

**Keyboard contract**

- Down/Up arrows move the active option (and open the list if it's closed); Home/End jump to first/last.
- Enter selects the active option; Escape closes the list (and, on a second press, can clear the input).
- Typing filters the list; the input never loses focus to the options.
- Tab moves *out* of the widget — it doesn't trap focus.

**Announcements**

- The number of results is announced as the list filters — typically a `role="status"` live region ("12 results") so screen-reader users know the list changed (see `patterns/live-regions.md`).
- The active option's label is announced as the user arrows onto it.
- For async loading, a "Loading…" / "No results" state is announced, not just shown.

**The details libraries commonly miss**

- `aria-activedescendant` actually updates on every move (some libraries set it once and forget).
- Result-count and loading states are in a live region, not silent.
- Dragon: the input is reachable by its label, and selecting an option doesn't depend on a hover-only interaction.
- Touch: the list is operable without hover, and options are at least 24×24 CSS px (WCAG 2.2 SC 2.5.8).
- Escape and outside-click both close the list and return focus sensibly.

## Building vs adopting

- **Adopting a library:** surface the choice to the developer, then run the contract above against NVDA/VoiceOver/Dragon. Many "accessible" libraries pass an automated checker but fail the live-region result count, the `aria-activedescendant` updates, or Dragon. Budget time to verify — don't assume.
- **Building from scratch:** follow the APG Combobox pattern exactly. It's a large surface; only do this when no acceptable library exists, and keep the implementation close to the APG reference example.

## Common mistakes

1. **Reaching for a combobox when a `<select>` would do.** Native is accessible for free; a combobox is a liability you take on deliberately.
2. **Trusting a library's "accessible" claim without testing.** The dense details (activedescendant, result-count announcements, Dragon) are exactly what automated checks miss.
3. **No result-count or loading announcement.** Sighted users see the list change; screen-reader users hear nothing. Wire a `role="status"` region.
4. **Focus moving into the options.** Focus should stay in the input; the active option is tracked via `aria-activedescendant`.
5. **Trapping Tab inside the widget.** Tab should leave; Escape closes the list.
6. **Sub-24px options or hover-only interaction.** Breaks touch and WCAG 2.2 SC 2.5.8.
7. **Missing explicit `<label>` `for`/`id`.** Breaks Dragon's "click [field]" command and the accessible name.

## Testing checklist

In addition to the universal checklist in SKILL.md:

- [ ] Could a native `<select>` have done this? (If yes, use it.)
- [ ] With the keyboard alone: open with Down / Alt+Down, arrow through options, Enter to select, Escape to close. Does Tab leave the widget?
- [ ] With a screen reader: is it announced as a combobox with its label and expanded state? Is the active option announced as you arrow? Is the result count announced as you type?
- [ ] Filter to zero results and to a loading state — are both announced, not just shown?
- [ ] With Dragon: can you focus the input by its label and select an option by voice?
- [ ] Are options at least 24×24 CSS px and operable without hover (touch)?
