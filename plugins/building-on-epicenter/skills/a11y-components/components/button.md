# Button (base-build)

Reference for using `~/components/ui/button/button` correctly. The wrapper is a styled native `<button>` with `cva` variants for `variant` (primary / secondary / ghost / danger), `size` (sm / md / icon), and `fullWidth`. It accepts all standard button props and forwards them through. Everything accessibility-relevant — accessible name, disabled handling, ARIA state, loading announcement — is the consumer's responsibility.

## When to use this component

Any in-page action that triggers behavior without navigation: submitting a form, opening a dialog, toggling state, advancing a round, copying to clipboard, expanding a disclosure.

## When NOT to use this component

- **Navigation between routes.** Use an `<a>` (or the project's `Link` component). Buttons trigger actions; links navigate. Styling a button to look like a link or vice-versa is fine; using the wrong semantic element is not.
- **Boolean state with a slider-style affordance** (e.g., notifications on/off, dark mode on/off). Use a checkbox with `role="switch"` — see `patterns/custom-inputs.md`.

## Imports

```tsx
import { Button } from '~/components/ui/button/button';
```

## The minimum correct button

A button needs an accessible name. For most buttons that's just visible text content:

```tsx
<Button onClick={handleSubmit}>Submit</Button>
```

Nothing else is required. The wrapper renders a native `<button>` — keyboard activation (Enter and Space), focus, and announcement-as-button all work for free.

## Disabled state

Use the native `disabled` attribute, not CSS-only fakery. The native attribute removes the button from the tab order, prevents activation by keyboard or mouse, and gets announced as "dimmed" or "unavailable":

```tsx
<Button onClick={handleSubmit} disabled={!formIsValid}>Submit</Button>
```

## Icon-only buttons

When the button's visible content is just an icon, it needs an explicit accessible name. Two patterns work; both are used in our codebases:

**`aria-label` directly:**

```tsx
<Button onClick={handleClose} aria-label="Close" variant="ghost">
  <XIcon aria-hidden="true" />
</Button>
```

**sr-only label text inside the button:**

```tsx
<Button onClick={handleClose} variant="ghost">
  <XIcon aria-hidden="true" />
  <span className={styles.srOnly}>Close</span>
</Button>
```

Either is acceptable. The sr-only-span approach is slightly easier to inspect (the label is visible in the DOM as content rather than as an attribute) and translates more naturally with i18n helpers that target text nodes. The `aria-label` approach is more compact. Pick consistently within a project.

In both cases the icon itself is `aria-hidden="true"` — the screen reader gets the name from the label, and announcing the icon's content (its `aria-label` or implicit role) on top would produce duplicate or fragmented output.

See `patterns/accessible-hiding.md` for the broader framework on accessible-name techniques.

## Disclosure buttons

A button that shows or hides an adjacent region (FAQ rows, "show more" sections, expandable panels) needs `aria-expanded` to communicate the current state. Set the value explicitly — don't omit it expecting a default:

```tsx
const DisclosureSection = () => {
  const [isOpen, setIsOpen] = useState(false);
  const panelId = useId();

  return (
    <>
      <Button
        onClick={() => setIsOpen((open) => !open)}
        aria-expanded={isOpen}
        aria-controls={panelId}
      >
        {isOpen ? 'Hide details' : 'Show details'}
      </Button>
      {isOpen && (
        <div id={panelId}>
          {/* …content… */}
        </div>
      )}
    </>
  );
};
```

Two details that matter:

- `aria-expanded` value matches the current state — `true` when the region is visible, `false` when it isn't. Always set explicitly.
- `aria-controls` points at the ID of the region the button controls. Include it for correctness; support for the jump-to-controlled-region shortcut is inconsistent across screen readers.

### Disclosure groups (accordions)

When several disclosures stack together — an FAQ, a set of expandable result sections — give each one its own trigger button wrapped in a heading at the right level, so screen-reader users can navigate the group by heading:

```tsx
const FaqAccordion = ({ faqs }: { faqs: Faq[] }) => {
  const [openId, setOpenId] = useState<string | null>(null);

  return (
    <>
      {faqs.map((faq) => {
        const panelId = `${faq.id}-panel`;
        const isOpen = openId === faq.id;
        return (
          <div key={faq.id}>
            <h3>
              <Button
                aria-expanded={isOpen}
                aria-controls={panelId}
                onClick={() => setOpenId(isOpen ? null : faq.id)}
              >
                {faq.question}
              </Button>
            </h3>
            <div id={panelId} hidden={!isOpen}>
              {faq.answer}
            </div>
          </div>
        );
      })}
    </>
  );
};
```

Each trigger is a real `<button>` (inside an `<h3>` here — match the surrounding heading hierarchy), with its own `aria-expanded` and `aria-controls`. Single-open (shown above) versus allowing several panels open at once is a design choice — for multi-open, track a `Set` of open ids instead of one. Don't confuse this with tabs: an accordion is independent show/hide (zero or more panels open, content stacks in the flow); tabs are mutually-exclusive selection of one panel from a set (see `patterns/tabs.md`).

For a button that opens a dialog, don't add `aria-expanded` — the dialog wrapper handles its own state semantics (see `components/dialog.md`).

## Toggle buttons — `aria-pressed`

For a button that represents an independent on/off state for a single feature (mute / unmute, follow / unfollow, favorite / unfavorite), use `aria-pressed` with an explicit value. **Keep the visible label stable** — the pressed state, not the label, carries the on/off meaning:

```tsx
<Button
  onClick={() => setMuted((m) => !m)}
  aria-pressed={muted}
>
  Mute
</Button>
```

A screen reader announces this as "Mute, toggle button, pressed" / "Mute, toggle button, not pressed" — the label says *what the button does* and `aria-pressed` says *whether it's currently on*.

Do **not** combine `aria-pressed` with a label that also changes (`{muted ? 'Unmute' : 'Mute'}`). The WAI-ARIA APG is explicit that these are mutually exclusive: a changing label and the pressed state both encode the same boolean, producing a contradictory announcement like "Unmute, toggle button, pressed." Pick one — a stable label with `aria-pressed`, or a changing label with no `aria-pressed` (the changed accessible name alone conveys the state):

```tsx
// Also valid: changing label, no aria-pressed
<Button onClick={() => setMuted((m) => !m)}>
  {muted ? 'Unmute' : 'Mute'}
</Button>
```

Use `aria-pressed` only when the state is genuinely toggleable for a single thing. It is NOT the right attribute for:

- **Tabs** (mutually-exclusive selection among a group) — see `patterns/tabs.md`.
- **Switches** (a visually slider-like binary control) — use a checkbox with `role="switch"`, see `patterns/custom-inputs.md`.
- **Selection within a group** (one option selected from many) — use radios or a tab pattern.

## Current state on navigation — `aria-current`

For a button or link that represents the user's current location or position within a set, use `aria-current` with an explicit value rather than `aria-pressed` or `aria-selected`. Common values:

- `aria-current="page"` — the current page in a navigation menu.
- `aria-current="step"` — the current step in a multi-step process.
- `aria-current="true"` — for cases not covered by the more specific values.

```tsx
<nav aria-label="Sim phases">
  {phases.map((phase) => (
    <Button
      key={phase.id}
      onClick={() => navigate(phase.path)}
      aria-current={phase.id === currentPhase ? 'step' : undefined}
    >
      {phase.label}
    </Button>
  ))}
</nav>
```

If each phase is a route (the URL changes), these should be `NavLink`s (see `components/link.md`) — they set `aria-current` for you, and a button that calls `navigate()` loses the link's right-click / ⌘-click affordances and "link" announcement. Reach for a `<Button>` with `aria-current` here only when switching phases is an in-app state change that does **not** change the URL.

`aria-current` is for navigation and location semantics. Don't use it for tab state — tabs control which content panel is shown, which is a different semantic from navigation, and screen readers announce them differently.

## Loading and pending state

When a button triggers async work (form submission, API call, etc.), the user needs to know the action is in progress and that the button shouldn't be re-pressed. Two patterns, depending on what the design and the action call for:

**Disabled while loading, with a changed label.** Best for actions where re-pressing would cause real problems (duplicate submissions, charges, irreversible state changes). The label change does double duty: a visible signal for sighted users, and a screen-reader announcement when the user re-focuses the button.

```tsx
const SaveButton = () => {
  const mutation = useMutation({ mutationFn: savePrice });

  return (
    <Button onClick={() => mutation.mutate()} disabled={mutation.isPending}>
      {mutation.isPending ? 'Saving…' : 'Save'}
    </Button>
  );
};
```

**Loading affordance without changing the label.** Best for actions that resolve quickly, where the label change would feel jumpy, or where the action might run more than once intentionally (e.g., a refresh button). Use a `role="status"` live region elsewhere on the page to announce the state change (see `patterns/live-regions.md`):

```tsx
const RefreshButton = () => {
  const mutation = useMutation({ mutationFn: refreshData });

  return (
    <>
      <Button onClick={() => mutation.mutate()} disabled={mutation.isPending}>
        Refresh
        {mutation.isPending && <Spinner aria-hidden="true" />}
      </Button>
      <div role="status">
        {mutation.isPending ? 'Refreshing data…' : ''}
      </div>
    </>
  );
};
```

The spinner is decorative (`aria-hidden="true"`); the `role="status"` region carries the announcement.

**Don't disable a button silently with no other affordance.** A button that just becomes unresponsive for half a second — no spinner, no label change, no announcement — leaves users (especially screen-reader users) wondering whether their click registered.

## Tooltip and "i" buttons

When the design calls for an information button that reveals helper content on activation, the trigger must be a real `<button>` — not a `<span>` with `tabIndex={0}` and a click handler, not a styled icon that "looks like" a button:

```tsx
<Button variant="ghost" size="sm" aria-label="More information about pricing">
  <InfoIcon aria-hidden="true" />
</Button>
```

The button handles keyboard activation, focus indicator, and screen-reader announcement as a button automatically. Whatever opens — popover, dialog, expanded section — follows its own pattern (`patterns/live-regions.md` for inline disclosures, `components/dialog.md` for modal info).

Tooltips themselves are generally discouraged (see `patterns/tooltips.md` for the rationale and the accessible pattern); when one is unavoidable, the same rule about a real `<button>` trigger applies.

## Sortable headers

Sortable table headers contain a button. The pattern lives in `components/table.md` under "Sortable headers" — including the `aria-sort` placement, the icon decoration rules, and the active-vs-inactive sort state.

## Buttons inside table rows

A repeated button across table rows ("View", "Edit", "Delete") needs row-specific context in its accessible name. See `components/table.md` under "Cells with a button" for the sr-only suffix pattern.

## Buttons inside dialogs

`DialogTrigger` and `DialogClose` from the dialog wrapper compose with `Button` via `asChild`. See `components/dialog.md` for the correct pattern — particularly the `asChild` requirement to avoid nested `<button>` elements.

## Common mistakes

1. **Using a `<div>` or `<span>` with `onClick` instead of a `<button>`.** Loses keyboard activation, focus behavior, screen-reader announcement as a button, and disabled handling. Native `<button>` is almost always the right starting point.
2. **Icon-only button with no accessible name.** The button is announced as "button" with no purpose. Add an `aria-label` or sr-only text content.
3. **Using a button to navigate between routes** (or a link to trigger an in-page action). Buttons and links have different keyboard behavior, different right-click affordances, and different screen-reader announcements. Pick by what the element does, not what it looks like.
4. **`aria-pressed` or `aria-expanded` without an explicit value.** Set `true` or `false`; don't omit. Implicit-true behavior in some renderers is brittle and worse for code review.
5. **Disabled button with no other affordance during loading.** Users (especially screen-reader users) can't tell whether their click did anything. Pair `disabled` with a label change or a `role="status"` live region.
6. **The icon inside an icon-only button announcing its own content.** If the icon has an `aria-label` or implicit role announcement, it competes with the button's accessible name. Mark the icon `aria-hidden="true"`.
7. **Adding `role="button"` to a native `<button>`.** Redundant; the role is implicit. Adding it explicitly does nothing useful and produces noise in code review.

## Testing checklist

In addition to the universal checklist in SKILL.md:

- [ ] Tab to the button. Is there a clearly visible focus indicator?
- [ ] Press Enter and Space. Does each activate the button?
- [ ] With a screen reader: does the button announce its accessible name and role ("button")?
- [ ] For icon-only buttons: is the name announced (from `aria-label` or sr-only text)? Is the icon NOT separately announced?
- [ ] For disclosure buttons: does `aria-expanded` reflect the current state? Does the value update when the button is activated?
- [ ] For loading state: when the button is pressed and async work starts, can the user tell something is happening (label change, spinner with status region, or both)?
- [ ] For disabled buttons: is the `disabled` attribute set (not just CSS styling)? Does Tab skip the button?
