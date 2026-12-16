# Tooltips and content on hover/focus

Forio's default position: **avoid tooltips.** They hide information behind a hover, don't work on touch, are easy to miss, and have inconsistent screen-reader support. Most "put it in a tooltip" cases are better served by text that's simply visible, or by `aria-describedby`-linked helper text (see `components/text-input.md`). This file exists for the two cases that remain: explaining *why* to push back, and building an accessible tooltip when the design genuinely requires one.

## Prefer the alternatives first

Before building a tooltip, ask:

- **Can the content just be visible?** A short hint under a field, a caption beside an icon, a sentence near the control. Visible text serves everyone — touch users, low-vision users zoomed in, and people who never hover.
- **Is it describing a form field?** Use visible helper text wired with `aria-describedby` (`components/text-input.md`). That's announced on focus, no hover required.
- **Does it contain interactive content** (links, buttons)? Then it isn't a tooltip — it's a popover or a disclosure. A tooltip's content must be non-interactive (see "Tooltip vs toggletip vs popover" below).

## If a tooltip is unavoidable

Three requirements come straight from WCAG 2.2 SC 1.4.13 (Content on Hover or Focus), plus the usual name and keyboard rules:

1. **Triggered by focus as well as hover.** The trigger must be a real focusable element — a `<button>` (see `components/button.md`), never a `<span>` with a hover handler. The tooltip appears on both `focus` and `mouseenter`.
2. **Dismissable without moving the pointer or focus.** Pressing `Escape` hides it while the trigger keeps focus.
3. **Hoverable and persistent.** It stays visible while the pointer is over *either* the trigger or the tooltip (so the user can move into it), and it doesn't auto-dismiss on a timer. It hides on blur / `mouseleave` of both.

Wire the tooltip's text to the trigger with `aria-describedby` so it's announced as the trigger's description:

```tsx
const InfoTooltip = ({ label, description }: { label: string; description: string }) => {
  const [open, setOpen] = useState(false);
  const tooltipId = useId();

  return (
    <span
      className={styles.tooltipWrapper}
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
    >
      <Button
        variant="ghost"
        size="icon"
        aria-label={label}
        aria-describedby={open ? tooltipId : undefined}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={(e) => { if (e.key === 'Escape') setOpen(false); }}
      >
        <InfoIcon aria-hidden="true" />
      </Button>
      {/* Always rendered so the association is stable; visibility is CSS via `hidden`. */}
      <span role="tooltip" id={tooltipId} hidden={!open} className={styles.tooltip}>
        {description}
      </span>
    </span>
  );
};
```

Notes:

- The trigger is an icon-only `<button>` with its own accessible name (`aria-label`), independent of the tooltip — so it's never nameless even when the tooltip is closed.
- `aria-describedby` references the tooltip only while it's open; the `role="tooltip"` element carries the description text.
- `Escape` closes it; hovering the wrapper keeps it open while the pointer travels from trigger to tooltip (the 1.4.13 "hoverable" requirement).
- For robust positioning, a hover bridge, and collision handling, a vetted primitive (e.g. Radix Tooltip) implements these behaviors — but verify its `Escape`, focus, and touch behavior against real assistive tech before trusting it. Surfacing the library choice to the developer is part of the job.

### Tooltip vs toggletip vs popover

- **Tooltip** — a short, *non-interactive* description of its trigger. `role="tooltip"`, surfaced via `aria-describedby`, shown on hover/focus. No focusable content inside.
- **Toggletip** — content the user *clicks to reveal* (often the "i" button). The trigger is a normal `<button>`; on click, render the content into a `role="status"` live region so it's announced (see `patterns/live-regions.md`). Use this when content should appear on click rather than hover.
- **Popover** — contains interactive content (links, form controls). That's not a tooltip; manage it as a disclosure (`components/button.md`) or, if modal, a dialog (`components/dialog.md`). Never put focusable content inside a `role="tooltip"`.

## Common mistakes

1. **Tooltip on a non-focusable trigger** (a `<span>`, a bare icon). Keyboard users never reach it. Use a real `<button>`.
2. **Hover-only, no focus trigger.** Keyboard and screen-reader users never see it. Trigger on `focus` too.
3. **No `Escape` to dismiss, or not hoverable.** Fails WCAG 1.4.13. The tooltip must be dismissable with `Escape` and must survive the pointer moving onto it.
4. **Interactive content inside `role="tooltip"`.** Links and buttons in a tooltip are unreachable and semantically wrong — that's a popover or disclosure.
5. **Essential information only in a tooltip.** Touch users and many others never see it. If it matters, make it visible.
6. **Auto-dismiss on a timer.** Yanks the content away before a slow reader finishes. Keep it until blur / leave / `Escape`.
7. **Tooltip text as the control's only accessible name.** Give the trigger its own `aria-label` or text; use the tooltip for *description*, not *name*.

## Testing checklist

In addition to the universal checklist in SKILL.md:

- [ ] Tab to the trigger with the keyboard alone. Does the tooltip appear on focus (not just on hover)?
- [ ] With the tooltip open, press `Escape`. Does it close while the trigger keeps focus?
- [ ] Hover the trigger, then move the pointer onto the tooltip. Does it stay open?
- [ ] With a screen reader, focus the trigger. Is the trigger's name announced, then the tooltip text as its description?
- [ ] On a touch device, can the user get the information at all? (If not, it shouldn't be tooltip-only.)
- [ ] Is the trigger's accessible name present even when the tooltip is closed?
