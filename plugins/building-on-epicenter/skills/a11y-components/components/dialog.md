# Dialog (base-build)

Reference for using `~/components/ui/dialog/dialog` correctly. The wrapper is built on `@radix-ui/react-dialog`, which handles most of the accessibility heavy lifting — but there are still a handful of things consumers must do, and a handful of common mistakes the wrapper's API surface makes possible.

## When to use this component

- Modal confirmations (e.g., "Reset all decisions?", "Submit final answer?").
- Modal forms or wizards that the user needs to complete or cancel before continuing.
- Content overlays that need to take exclusive focus (rules, detailed views, settings).

## When NOT to use this component

- **Non-blocking notifications or toasts** — use a `role="status"` live region instead (see `patterns/live-regions.md`). A dialog steals focus and blocks interaction; toasts shouldn't.
- **Tooltips, popovers, and menus** — these have different ARIA semantics and shouldn't be a `role="dialog"`. (Tooltips are generally discouraged — see `patterns/tooltips.md` for why, and for the accessible pattern when one is genuinely unavoidable.)
- **Anything that should change the URL** — use a route. Dialogs are for transient overlay state; navigation belongs in the router.

## Imports

```tsx
import {
  Dialog,
  DialogTrigger,
  DialogContent,
  DialogTitle,
  DialogDescription,
  DialogHeader,
  DialogFooter,
  DialogClose,
} from '~/components/ui/dialog/dialog';
```

## The minimum correct dialog

```tsx
import { Button } from '~/components/ui/button/button';

const ResetDialog = ({ onReset }: { onReset: () => void }) => {
  return (
    <Dialog>
      <DialogTrigger asChild>
        <Button variant="secondary">Reset progress</Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Reset progress?</DialogTitle>
          <DialogDescription>
            This returns you to round 1 and clears all decisions you've made so far.
          </DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <DialogClose asChild>
            <Button variant="secondary">Cancel</Button>
          </DialogClose>
          <Button onClick={onReset} variant="primary">Reset</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};
```

## What the wrapper already handles

Don't add these — Radix takes care of them:

- `role="dialog"` and `aria-modal="true"` on the content
- `aria-labelledby` linking the content to the `DialogTitle`
- `aria-describedby` linking the content to the `DialogDescription` (when present)
- Focus trap (keyboard focus stays inside the dialog while open)
- Focus return (focus returns to the trigger when the dialog closes)
- Initial focus (first focusable element gets focus on open; the close button is the fallback)
- Escape key closes the dialog
- Outside click closes the dialog
- Body scroll lock while open
- The top-right close button with a built-in screen-reader-only "Close" label (no `aria-label` needed on it)

If you find yourself adding `role="dialog"`, `aria-modal`, or wiring up `aria-labelledby` by hand, you're duplicating work the wrapper already does — and probably about to cause a conflict.

## What you still need to do

### Always include a `DialogTitle`

The wrapper does NOT auto-inject one — it's your responsibility. Without a `DialogTitle`, the dialog has no accessible name, a screen reader announces "dialog" with no content when it opens, and WCAG 4.1.2 (Name, Role, Value) fails.

If the design doesn't show a visible title (e.g., a quick confirmation that's just a question), keep the `DialogTitle` but visually hide it with the project's `srOnly` class (or equivalent):

```tsx
<DialogContent>
  <DialogTitle className={styles.srOnly}>Confirm purchase</DialogTitle>
  <p>Buy these stocks for {formatDollar(price)}?</p>
  <DialogFooter>
    <DialogClose asChild>
      <Button variant="secondary">Cancel</Button>
    </DialogClose>
    <Button onClick={onBuy} variant="primary">Buy</Button>
  </DialogFooter>
</DialogContent>
```

The title is announced; it's just not painted. See `patterns/accessible-hiding.md` for the broader framework on when sr-only is the right technique.

### Include a `DialogDescription` for any non-obvious dialog

If the dialog's purpose isn't fully captured by the title, add a `DialogDescription`. Screen readers announce it after the title when the dialog opens, so the user has context immediately rather than having to navigate to find it.

`DialogDescription` is optional — skip it for trivial confirmations where the title says it all ("Discard changes?"). For anything with consequences, include one. Note that Radix wires `aria-describedby` to the description's id; if you omit `DialogDescription` entirely, Radix logs a development warning and (depending on version) can leave a dangling `aria-describedby` pointing at a missing id. To opt out cleanly, pass `aria-describedby={undefined}` to `DialogContent`.

### Wrap custom triggers with `asChild`

`DialogTrigger` renders a `<button>` by default. If you wrap a custom button without `asChild`, you get a `<button>` inside a `<button>` — invalid HTML, broken keyboard behavior, and the screen reader announces it twice:

```tsx
// ❌ Nested buttons
<DialogTrigger>
  <Button>Open settings</Button>
</DialogTrigger>

// ✅ asChild composes Trigger with your button
<DialogTrigger asChild>
  <Button>Open settings</Button>
</DialogTrigger>
```

Same rule applies to `DialogClose` when wrapping a custom button.

### Choosing what gets initial focus

By default Radix focuses the first focusable element inside the dialog. That's often what you want — for a confirmation dialog the user just opened, focusing the primary action lets them confirm by pressing Enter without having to tab.

For some dialogs you may want to override the default. One case where this matters: a confirmation for an irreversible action (deleting all data, leaving an in-progress sim, etc.) where you'd rather the user explicitly choose the destructive action than confirm it reflexively. In that case, move initial focus to the safe action with `onOpenAutoFocus`:

```tsx
const cancelButtonRef = useRef<HTMLButtonElement>(null);

<DialogContent
  onOpenAutoFocus={(event) => {
    event.preventDefault();
    cancelButtonRef.current?.focus();
  }}
>
  <DialogHeader>
    <DialogTitle>Delete all decisions?</DialogTitle>
    <DialogDescription>This cannot be undone.</DialogDescription>
  </DialogHeader>
  <DialogFooter>
    <Button onClick={handleDelete} variant="danger">Delete</Button>
    <DialogClose asChild>
      <Button ref={cancelButtonRef} variant="secondary">Cancel</Button>
    </DialogClose>
  </DialogFooter>
</DialogContent>
```

`event.preventDefault()` cancels Radix's default focus behavior so your explicit focus call takes effect.

This is a deliberate UX choice, not an accessibility rule — neither WCAG nor major screen-reader behavior prescribes which button gets initial focus. Decide based on the dialog's content and the consequences of an accidental confirmation.

### Use controlled state when you need to close programmatically

Uncontrolled dialogs (the default) close on Escape, outside click, the X button, and any wrapped `DialogClose`. If you need to close after async work — e.g., a form submission that should close the dialog *after* the request succeeds — switch to controlled state:

```tsx
const EditPriceDialog = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setIsSubmitting(true);
    try {
      await savePrice(/* … */);
      setIsOpen(false);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Dialog open={isOpen} onOpenChange={setIsOpen}>
      <DialogTrigger asChild>
        <Button>Edit price</Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Edit price</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit}>
          {/* …fields… */}
          <DialogFooter>
            <DialogClose asChild>
              <Button type="button" variant="secondary">Cancel</Button>
            </DialogClose>
            <Button type="submit" variant="primary" disabled={isSubmitting}>
              {isSubmitting ? 'Saving…' : 'Save'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
};
```

Pass `onOpenChange` directly to `setIsOpen` (not a custom handler) so all the wrapper's built-in close paths — Escape, outside click, the X — still work.

### Customize close behavior carefully

Sometimes a dialog shouldn't close on outside click (e.g., a long form mid-edit). You can prevent it:

```tsx
<DialogContent
  onPointerDownOutside={(event) => event.preventDefault()}
  onInteractOutside={(event) => event.preventDefault()}
>
  ...
</DialogContent>
```

**Do not prevent Escape unless the dialog is genuinely unavoidable.** `onEscapeKeyDown` exists, but blocking Escape removes the keyboard-only way to dismiss a dialog. Users with motor disabilities, screen-reader users, and anyone on a laptop without a mouse rely on it.

There is a legitimate case for blocking Escape: when the dialog represents a state the user cannot proceed past without choosing an action — e.g., an expired session with a single "Back to login" button, where dismissing would leave the user looking at a broken authenticated UI. In that case:

- Block both Escape and outside-click (otherwise the user can still escape via outside-click).
- Provide a clear, visible action button that resolves the state.
- Don't render an X close button.
- Make the consequence of the action obvious from the button label and dialog content.

```tsx
<DialogContent
  onEscapeKeyDown={(event) => event.preventDefault()}
  onPointerDownOutside={(event) => event.preventDefault()}
  onInteractOutside={(event) => event.preventDefault()}
  close={null}
>
  <DialogHeader>
    <DialogTitle>Your session has expired</DialogTitle>
    <DialogDescription>
      Sign in again to continue.
    </DialogDescription>
  </DialogHeader>
  <DialogFooter>
    <Button onClick={goToLogin} variant="primary">Back to login</Button>
  </DialogFooter>
</DialogContent>
```

For any other case — long forms, multi-step flows, anything where the user might reasonably want to step away — keep Escape working. If the concern is accidental data loss, prefer an inline confirmation step inside the dialog over disabling the dismiss mechanism.

### Replacing the built-in close button

`DialogContent` accepts a `close` prop. If you pass a custom node, your replacement must:

- Be (or wrap) a button
- Be wired to close the dialog — easiest is to wrap a custom button with `DialogClose` via `asChild`
- Have an accessible name — if it's icon-only, replicate the built-in pattern (icon plus a screen-reader-only "Close" span)

```tsx
<DialogContent
  close={
    <DialogClose asChild>
      <Button variant="ghost" size="icon">
        <CustomCloseIcon aria-hidden="true" />
        <span className={styles.srOnly}>Close</span>
      </Button>
    </DialogClose>
  }
>
  ...
</DialogContent>
```

If you pass `close={null}`, you remove the close button entirely. Users can still dismiss with Escape, outside click, or any in-content close button you provide — but the X is gone. Make sure there's at least one other clearly-labeled way to close the dialog visible on screen.

## Common mistakes

1. **Omitting `DialogTitle`.** The dialog has no accessible name; screen-reader users hear "dialog" and silence; WCAG 4.1.2 fails.
2. **Adding `role="dialog"` or `aria-modal` manually.** The wrapper already sets these. Duplicating them can produce conflicting ARIA or get overridden unpredictably.
3. **Adding `aria-label` to `DialogContent` instead of using `DialogTitle`.** Works for screen readers but loses the visible title (or duplicates it). Use `DialogTitle` — apply an sr-only class if the design has no visible title.
4. **Forgetting `asChild` when wrapping a custom trigger button.** Produces nested `<button>` elements — invalid HTML, broken keyboard activation, doubled screen-reader announcements.
5. **Blocking Escape from closing a dismissable dialog.** Removes the keyboard-only dismiss. Only block Escape when the dialog is genuinely unavoidable (e.g., expired session) — and in that case, block outside-click too and provide a clear resolving action.
6. **Removing the X without providing another visible close path.** `close={null}` is fine *if* there's a clearly-labeled Cancel/Close button in the content. Don't strand keyboard-only users with only "Escape" as a way out.
7. **Conditionally rendering `<Dialog>` based on state instead of controlling `open`.** The dialog only mounts when open, which means animations don't run on close and focus return can break. Always render `<Dialog>` and control via `open`/`onOpenChange`.
8. **Putting form submit logic inside `DialogClose`.** `DialogClose` closes the dialog immediately on click — async submit logic never gets a chance to run, or the dialog closes before the request resolves. Use controlled state and close manually after success.

## Testing checklist

In addition to the universal checklist in SKILL.md:

- [ ] Open the dialog with a keyboard alone. Did focus move into the dialog? Is the title (visible or hidden) announced by the screen reader?
- [ ] Press Tab repeatedly. Does focus cycle within the dialog without escaping to page content behind it?
- [ ] Press Escape. Did the dialog close and focus return to the trigger?
- [ ] Click outside the dialog. Did it close (or, if intentionally blocked, did it stay)?
- [ ] Click the X close button. Did it close and return focus to the trigger?
- [ ] Is the element that receives initial focus a deliberate choice? For irreversible actions, consider whether reflexive Enter on the primary action is a risk worth designing around.
- [ ] With a screen reader, open the dialog. Are both the title and description (if present) announced? Is there nothing redundant being announced?
- [ ] Inspect the DOM with the dialog open. Are there NOT manually-added `role="dialog"`, `aria-modal`, or `aria-labelledby` attributes alongside the wrapper's?
- [ ] If the dialog is customized with `close={null}` or `close={…}`: can a keyboard-only user clearly identify and reach a way to close it without Escape?
- [ ] At 200% browser zoom, does the dialog still fit on screen? Is its content scrollable if it overflows?
