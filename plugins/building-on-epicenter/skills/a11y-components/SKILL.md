---
name: a11y-components
description: Build accessible UI components for Forio simulations. Use whenever working on interactive UI — dialogs/modals, buttons, links/NavLinks, form inputs/validation, tables (sortable/selectable/scrollable), tabs, nav menus, charts, data visualizations — or page structure like landmarks, heading hierarchy, skip links, focus management on route/phase changes. Also when styling custom form controls (checkboxes, radios, switches/toggles, native selects — not custom listbox/combobox widgets), when announcing dynamic content (toasts, validation errors, chat messages, round/phase transitions, live multiplayer updates), or any time accessibility, WCAG, ARIA, screen readers, keyboard navigation, focus indicators, high-contrast/forced-colors mode, zoom/reflow, or Dragon speech recognition come up — even when not named, and especially when reviewing/refactoring an interactive component. Not needed for pure data/state/logic work that merely touches a button or input with no markup, styling, or assistive-tech concern.
---

# Accessible Components for Forio Simulations

A reference for building interactive UI that meets WCAG 2.2 AA and works for real assistive-technology users: screen readers (NVDA, VoiceOver, JAWS), Dragon speech recognition, keyboard-only users, and users with zoom or high-contrast modes.

Two failure modes drive most accessibility bugs we see:

1. **Misusing base-build components** — assuming the wrapper handles everything when you still need to provide an accessible name, wire labels correctly, or preserve focus indicators.
2. **Rolling custom interactive elements** without knowing what assistive tech needs — especially custom-styled form controls where the visual and the focusable element are different elements in the DOM.

This skill addresses both.

## How to use this skill

When this skill triggers:

1. Read this SKILL.md in full.
2. Identify which reference file(s) apply from the table below and read those.
3. Apply the universal rules in this file plus the specific pattern guidance to the developer's task.
4. Output working code along with a short note on what the developer should test before considering the work done.

If the developer's task is a general accessibility question (e.g., "is this WCAG-compliant?") rather than a coding task, answer from the universal rules and the relevant pattern file directly — no code output needed.

## Project conventions

Code examples in this skill assume two project conventions that vary across base-build derivatives:

- **Import paths** like `~/components/ui/dialog/dialog`. Most Forio projects use `~` as an alias to `src/`, but verify against the project's actual `tsconfig.json` or equivalent before applying examples verbatim.
- **An `srOnly` class** (or equivalent visually-hidden utility) available via CSS Modules — typically `styles.srOnly`. If a project uses a different class name (e.g., a global `.sr-only` utility, `.visually-hidden`, etc.), substitute the equivalent. The CSS itself is the standard sr-only pattern (see `patterns/accessible-hiding.md`).

## Reference files by task

The skill is split into two folders. **`components/`** documents specific base-build wrapper components (Button, Dialog, Link, Table, text Input) — reach for these when a styled base-build component already exists. **`patterns/`** documents cross-cutting techniques and compositions you build from native elements (custom inputs, live regions, tabs, navigation, page structure, charts, accessible hiding, tooltips, sliders, comboboxes). The directory prefix is just where the file lives, not a priority or category signal.

| You're working on… | Read this |
|---|---|
| A custom-styled checkbox, radio group, switch, or toggle | `patterns/custom-inputs.md` |
| A slider, range input, or number stepper | `patterns/sliders-and-steppers.md` |
| A Dialog or modal from base-build | `components/dialog.md` |
| A Button — any kind | `components/button.md` |
| A Link — react-router `Link` / `NavLink`, accessible names, current state, disabled links | `components/link.md` |
| Tabs / tablist / tabpanels — switching between mutually-exclusive content views | `patterns/tabs.md` |
| Site or sim navigation with dropdown sub-sections | `patterns/nav-menu.md` |
| A text input from base-build (label wiring, validation, error patterns) | `components/text-input.md` |
| A combobox, typeahead, or autocomplete — or vetting a dropdown/listbox library | `patterns/combobox.md` |
| A table — sortable headers, interactive cells, copy-to-clipboard, scroll containment | `components/table.md` |
| Dynamic content that needs to be announced — status updates, round transitions, errors | `patterns/live-regions.md` |
| A chart or data visualization, including the screen-reader-accessible data table that accompanies it | `patterns/charts.md` |
| Page-level structure — landmarks, heading hierarchy, skip links, focus management on route or phase changes | `patterns/page-structure.md` |
| Choosing between hiding techniques (sr-only vs `aria-hidden` vs `opacity: 0`), or diagnosing why hidden content isn't being announced correctly | `patterns/accessible-hiding.md` |
| A tooltip or hover/focus content — or deciding whether to use one at all | `patterns/tooltips.md` |

If you are building something not covered by this list, start with native HTML elements and ARIA semantics. A styled `<select>` covers most dropdown cases; a disclosure pattern (a `<button>` with `aria-expanded` toggling visibility of an adjacent region — see the Disclosure buttons section of `components/button.md`) covers many show/hide cases with just one ARIA attribute and native button keyboard behavior. For a genuinely complex widget (a typeahead combobox, a custom listbox), see `patterns/combobox.md` for the verification approach before reaching for a library. When you do use a library, surface that choice to the developer and verify its keyboard behavior, ARIA output, and Dragon support against real assistive tech — many libraries claim accessibility without delivering it on the details that matter.

## Universal rules

These hold regardless of which specific pattern is being implemented.

**Every interactive control needs an accessible name.** Buttons, links, inputs, dialogs, and any focusable element must communicate their purpose to a screen reader. Visible text content satisfies this for most controls. For icon-only buttons, dialogs without a visible title, or any control whose visible content does not describe it, add `aria-label` or `aria-labelledby`. A dialog with no title is a WCAG failure regardless of how it's implemented.

**Every form control needs a label, associated explicitly with `for` and `id`.** Do not rely on implicit wrapping (`<label><input /></label>`). Dragon NaturallySpeaking does not recognize implicit label association, and the "click [field name]" voice command will fail. The label can still visually wrap the input — the rule is about the attribute pair, not the DOM structure. This applies to base-build inputs and custom controls equally.

**Keyboard must reach and operate every interactive control.** Every focusable element must be in the tab order, or reachable via the expected keys for composite widgets (arrow keys within a menu, tabs, or radio group). Every action available with a mouse must be available with a keyboard. If you find yourself adding a `tabIndex={0}` to a non-semantic element, stop and ask whether you should be using a native `<button>` or `<a>` instead — they come with the right keyboard behavior for free.

**Focus must always be visible.** Never use `outline: none` without providing a replacement focus indicator with at least 3:1 contrast against the background. Use `:focus-visible` rather than `:focus` so the indicator appears for keyboard focus but not mouse clicks.

**Color is never the only carrier of meaning.** Required fields, errors, status states, chart series, and any other distinction must use at least one signal in addition to color — text, icon, pattern, or position.

**Test with keyboard alone, then with a screen reader, before considering work done.** Tab through the component without touching the mouse and verify focus order makes sense. Then activate NVDA (Windows) or VoiceOver (macOS) and verify the screen reader announces names, roles, and states correctly. Claude cannot run a screen reader — surface this as a step for the developer.

## What to test (universal checklist)

Use this as a baseline for any component. Specific patterns add to it.

- [ ] Tab into and out of the component with the keyboard. Is focus order logical?
- [ ] Is there a clearly visible focus indicator with at least 3:1 contrast?
- [ ] Can every action be triggered with the expected keys (Enter, Space, arrows where appropriate)?
- [ ] Does every form control have a `<label>` with `for` matching the input's `id`?
- [ ] Does every interactive control have an accessible name (visible text, `aria-label`, or `aria-labelledby`)?
- [ ] With a screen reader running, does the component announce its name, role, and current state?
- [ ] At 200% zoom, is the component still usable without horizontal scrolling (within a reasonable layout)? Treat 200% as the minimum target, and check the project's own accessibility requirements for full reflow (WCAG 1.4.10).
- [ ] In forced-colors mode (Windows high-contrast), is the component still visible and operable?
- [ ] Is every pointer target at least 24×24 CSS px, or covered by a WCAG 2.2 SC 2.5.8 exception (inline target, sufficient spacing, or an equivalent control elsewhere)?
- [ ] If the component animates (transitions, transforms), is the motion removed or reduced under `prefers-reduced-motion: reduce`?
