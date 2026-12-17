# Link (react-router)

Reference for using `Link` and `NavLink` from `react-router` correctly. Our sims typically use these for in-app navigation; `<a>` is used for external destinations. Both render an underlying `<a>` element and inherit its built-in keyboard, focus, and screen-reader behavior — but they still need an accessible name, the right `href`, and a visual treatment that doesn't rely on color alone.

## When to use this component

Anywhere the user is navigating to a different route, anchor, or external destination. The defining property: the user expects URL state to change and the browser back/forward buttons to work as a result.

## When NOT to use this component

- **In-page actions that don't navigate** — toggling a panel, opening a dialog, submitting a form, switching between content views in the same route. Use a `<button>` (see `components/button.md`). Buttons and links have different keyboard behavior, different right-click affordances, and different screen-reader announcements; pick by what the element does, not what it looks like.
- **As the tab elements within a tablist.** Tabs swap visible content within a single route; they're not navigation. See `patterns/tabs.md`.

## Imports

```tsx
import { Link, NavLink } from 'react-router';
```

`Link` is the basic navigation primitive. `NavLink` adds awareness of whether the link matches the current route and automatically sets `aria-current="page"` (and an active class) when it does. Use `NavLink` for any link that represents a navigation target where "current location" matters — primary nav, breadcrumbs, in-page nav between sim phases. Use `Link` for everything else.

## The minimum correct link

A link needs visible text content and an `href` (provided to `NavLink` / `Link` via the `to` prop):

```tsx
<Link to="/results">View results</Link>
```

The native `<a>` underneath handles keyboard activation (Enter), focus, and screen-reader announcement as "link" automatically. Nothing else is required for the basic case.

## Visual treatment — never color alone

Links inside paragraphs or other text must be distinguishable from the surrounding text by something other than color. The standard solution is to underline them. WCAG 1.4.1 (Use of Color) is satisfied if links have 3:1 contrast with the surrounding text *and* a distinct visual treatment on hover and focus — but underlining is simpler and reads as "link" universally, so default to it for inline links.

Links inside navigation lists, buttons-styled-as-links in toolbars, or other contexts where the surrounding visual structure already communicates "this is interactive" don't strictly need an underline. The rule is about distinguishing the link from text, not about an absolute underline mandate.

The focus indicator on links must be visible and have at least 3:1 contrast against the background — same rule as for any interactive element. Don't strip the default focus outline without providing a replacement.

```scss
.link {
  color: var(--accent-9);
  text-decoration: underline;

  &:focus-visible {
    outline: 2px solid var(--accent-9);
    outline-offset: 2px;
  }
}
```

## Active state — `aria-current="page"`

When a link points to the user's current page, mark it with `aria-current="page"`. `NavLink` does this automatically when the `to` prop matches the current route:

```tsx
<NavLink to="/results" className={styles.navLink}>
  Results
</NavLink>
```

By default `NavLink` matches **partially** — `<NavLink to="/results">` is active (and emits `aria-current="page"`) not only on `/results` but also on `/results/123`, `/results/123/detail`, and so on. So a parent nav link stays "current" while the user is on a child route, and more than one link can carry `aria-current="page"` at once — which violates the "only one per group" rule above. When only the leaf link should be current, add the `end` prop for an exact match:

```tsx
<NavLink to="/results" end className={styles.navLink}>
  Results
</NavLink>
```

(`to="/"` is a special case that always behaves as if `end` were set, matching only the root.)

For a manually-managed case (not using `NavLink`), derive it from react-router's `useLocation()` hook and set it explicitly:

```tsx
import { Link, useLocation } from 'react-router';

const ResultsLink = () => {
  const location = useLocation();
  return (
    <Link
      to="/results"
      aria-current={location.pathname === '/results' ? 'page' : undefined}
    >
      Results
    </Link>
  );
};
```

`location` must come from `useLocation()` — not the global `window.location`, which isn't reactive and would leave `aria-current` stale after client-side navigation. For the common case, prefer `NavLink` (with `end` where needed) over hand-managing this.

Other valid `aria-current` values for different contexts: `"step"` for the current step in a multi-step process, `"location"` for the current location within an environment or context (e.g., the highlighted node in a flow chart or map), `"date"` / `"time"` for the current date or time in a calendar or schedule, and `"true"` for general "this is the current one" semantics. For breadcrumbs — and any "current page in a set of pages" case — use `"page"`. Only one element should have `aria-current` set within a given group.

Don't rely on `aria-current` alone for the visible active state — pair it with a CSS treatment (bold weight, background color, left border, etc.) that doesn't depend on color alone. The CSS selector `[aria-current]` makes this easy.

## Icon-only links

When the visible content is just an icon, the link needs an explicit accessible name. Same two patterns as for buttons (see `components/button.md`): `aria-label`, or sr-only text inside the link. Pick consistently with whichever the project uses for icon-only buttons.

```tsx
<Link to="/help" aria-label="Help">
  <HelpIcon aria-hidden="true" />
</Link>
```

```tsx
<Link to="/help">
  <HelpIcon aria-hidden="true" />
  <span className={styles.srOnly}>Help</span>
</Link>
```

In both cases the icon is `aria-hidden="true"` so the screen reader doesn't announce its own content on top of the accessible name.

See `patterns/accessible-hiding.md` for the broader framework.

## Repeated links in lists or tables

When the same link text appears multiple times in a page — "View" buttons in every row of a table, "Read more" links at the end of every blog teaser — each link needs row-specific context for screen-reader users who navigate by link list:

```tsx
<Link to={`/results/${row.id}`}>
  View results
  <span className={styles.srOnly}> for {row.name}</span>
</Link>
```

The visible text stays concise; the sr-only suffix disambiguates the link in a screen reader's link-list view. See `components/table.md` under "Cells with a button" for the equivalent button pattern.

## External links and new windows

When a link points to an external site or opens in a new window, communicate this to the user — both visually (icon) and to assistive tech (sr-only text):

```tsx
<a
  href="https://docs.example.com"
  target="_blank"
  rel="noopener noreferrer"
  className={styles.link}
>
  Documentation
  <ExternalLinkIcon aria-hidden="true" />
  <span className={styles.srOnly}>(opens in new window)</span>
</a>
```

A few details:

- **Use `<a>`, not `Link` or `NavLink`**, for external destinations. The router primitives are for in-app routing and use client-side navigation; an external URL should be a plain `<a>`.
- **`rel="noopener noreferrer"`** is recommended with `target="_blank"` to prevent the opened page from accessing `window.opener` and to suppress the referrer header. Modern browsers (Safari 2018+, Firefox/Chromium 2020+) imply `noopener` for `target="_blank"` automatically, but set it explicitly for older browsers and clarity. Not an accessibility rule, but it's the right default.
- **The "opens in new window" text** is sr-only because the icon communicates the same information visually. If the icon is missing for some reason, the sr-only text alone is announced.

## Disabled links

Links don't have a native `disabled` attribute. Disabling one requires three things together: `aria-disabled="true"`, removing the `href`, and adding explicit `role="link"` so screen readers still announce it as a link. The native `<a>` element loses its implicit link role when it has no `href`, so the explicit role is what keeps the screen-reader semantics consistent:

```tsx
<a
  role="link"
  aria-disabled="true"
  className={styles.linkDisabled}
  tabIndex={0}
  onClick={(event) => event.preventDefault()}
>
  Submit results
</a>
```

```scss
.linkDisabled {
  color: var(--text-disabled);
  cursor: not-allowed;
  text-decoration: none;
  pointer-events: none; // belt-and-suspenders; aria-disabled + no href is the real fix
}
```

A few details:

- **`tabIndex={0}`** keeps the link reachable by keyboard, so a user can land on it and hear it announced as "Submit results, link, dimmed" before realizing it's not currently usable. Without `tabIndex={0}`, an `<a>` without `href` is not focusable.
- **`onClick` with `preventDefault`** is defensive — `aria-disabled` doesn't prevent click events on its own. If something else attaches an `onClick` to this link later, the no-op default-prevent prevents accidental activation.
- **Disabled links are appropriate when their presence communicates "this navigation exists but isn't currently available"** — e.g., "Submit results" when not all rounds are complete. If the unavailable navigation shouldn't be visible to the user at all, hide the link entirely or replace it with explanatory text rather than rendering a disabled one.

The same pattern applies if you're using `Link` or `NavLink` and need to render a disabled variant — render the underlying `<a>` directly instead.

## Common mistakes

1. **Using `<a>` (or `Link`) for in-page actions.** A "Show more" toggle, a "Cancel" action, or a "Submit" action is a button, not a link. The semantic difference matters to assistive tech.
2. **Using a `<button>` for navigation.** Loses right-click affordances ("Open in new tab"), `Cmd/Ctrl+click` behavior, and the screen-reader announcement as a link.
3. **`<a>` without an `href`.** Removes the implicit link role; the element is no longer announced as a link, no longer focusable, and no longer activates with Enter. If the element is genuinely a link, give it an `href`. If it's not, use a `<button>`.
4. **Color-only differentiation from surrounding text.** Inline links must have an additional visual attribute (typically an underline). WCAG 1.4.1.
5. **Removing `:focus-visible` styling without a replacement.** A link with no visible focus indicator is unreachable to keyboard users in practice.
6. **Identical "View" / "Read more" / "Learn more" links repeated throughout the page.** Each link needs disambiguating context (sr-only suffix) when its visible text is the same as other links elsewhere on the page.
7. **Manually setting `aria-current` on a `NavLink`.** `NavLink` already handles this. Setting it manually risks conflict if the value doesn't match what NavLink computes.
8. **External link without `rel="noopener noreferrer"`** when using `target="_blank"`. Security concern, not strictly a11y, but standard practice.
9. **Disabling a link with CSS only (`pointer-events: none`).** The link remains in the tab order with no announced disabled state. Use the full `aria-disabled` + no-href + `role="link"` pattern.
10. **Mismatched link text and destination.** A link reading "click here" or "more info" tells screen-reader users nothing in a link-list view. Use descriptive link text.

## Testing checklist

In addition to the universal checklist in SKILL.md:

- [ ] Tab to the link. Is there a clearly visible focus indicator with at least 3:1 contrast?
- [ ] Press Enter. Does the link activate?
- [ ] Inspect the rendered element. Is it an `<a>` with an `href` attribute?
- [ ] With a screen reader: does the link announce its accessible name and role ("link")?
- [ ] For inline links inside paragraphs: is there a non-color visual attribute distinguishing them from surrounding text?
- [ ] For the active route's nav link: does the rendered element have `aria-current="page"`? Is the visible active state communicated by something other than color alone?
- [ ] For icon-only links: is the accessible name announced? Is the icon NOT separately announced?
- [ ] For repeated links (tables, lists): does each link have row-specific context in its accessible name?
- [ ] For external links: is the "opens in new window" status communicated to screen readers?
- [ ] For disabled links: is the disabled state announced ("dimmed" / "unavailable")? Is the link still focusable so the user can land on it and know?
