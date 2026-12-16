# Navigation menu with dropdowns

Pattern for sim navigation with dropdown sub-sections — the visually-menu-shaped navigation in a top bar with expandable sections like "Simulation Setup" or "Reports", where each top-level item reveals links to sub-pages within that section.

This pattern implements the [WAI-ARIA APG Disclosure Navigation pattern](https://www.w3.org/WAI/ARIA/apg/patterns/disclosure/examples/disclosure-navigation/) — NOT the menu/menubar pattern. The distinction is important; see "Why not `role=menu`" below.

## When to use this pattern

A navigation region where top-level items act as triggers for groups of related links. For example, a sim's primary nav with sections like "Simulation Setup", "Reports", and "Facilitator Materials", each expanding to reveal links to sub-pages within that section.

## When NOT to use this pattern

- **A simple list of navigation links, no dropdowns.** Use a plain `<nav>` with a `<ul>` of `<NavLink>`s — no disclosure buttons needed.
- **An application menu with commands, submenus, and keyboard shortcuts** (like a desktop app's File/Edit menu). That's the menu/menubar pattern, which has different semantics and isn't what we build for sim navigation.
- **Switching between content panels in the same route.** That's tabs. See `patterns/tabs.md`.

## Why not `role="menu"`

ARIA roles `menu`, `menubar`, and `menuitem` are specifically designed for application-style menus — they invoke screen reader "interaction mode" (also called "forms mode" or "focus mode" depending on the reader), which intercepts arrow keys, Tab, Enter, Space, and other keys and routes them as menu commands. This makes sense for a true command menu where the user is choosing an action; it actively works against a navigation menu where the user is expecting to Tab through links and have keys like arrows behave normally.

The disclosure-navigation pattern uses native semantic HTML (`<nav>`, `<ul>`, `<li>`, `<button>`, `<a>`) with `aria-expanded` and `aria-controls` to communicate the show/hide behavior, and skips the menu roles entirely. Screen readers announce it as a list of buttons and links inside a navigation landmark — exactly the right semantics for navigation.

## The core pattern

A `<nav>` landmark wraps a list. Each top-level item contains a disclosure button and a nested list of links. The submenu's visibility is controlled by `aria-expanded` on the button, with CSS hiding it when collapsed.

```tsx
import { useState, useId, FocusEvent } from 'react';
import { NavLink } from 'react-router';
import styles from './primary-nav.module.scss';

type NavSection = {
  id: string;
  label: string;
  links: { to: string; label: string }[];
};

const sections: NavSection[] = [
  {
    id: 'setup',
    label: 'Simulation Setup',
    links: [
      { to: '/setup/configuration', label: 'Configuration' },
      { to: '/setup/teams', label: 'Teams' },
      { to: '/setup/schedule', label: 'Schedule' },
    ],
  },
  {
    id: 'reports',
    label: 'Reports',
    links: [
      { to: '/reports/round-results', label: 'Round results' },
      { to: '/reports/performance', label: 'Performance summary' },
    ],
  },
  {
    id: 'facilitator',
    label: 'Facilitator Materials',
    links: [
      { to: '/facilitator/slides', label: 'Slides' },
      { to: '/facilitator/debrief', label: 'Debrief notes' },
    ],
  },
];

const PrimaryNav = () => {
  const [openId, setOpenId] = useState<string | null>(null);
  const baseId = useId();

  const handleSectionBlur = (event: FocusEvent<HTMLLIElement>, sectionId: string) => {
    // Close this submenu if focus moved outside this section's container.
    if (!event.currentTarget.contains(event.relatedTarget as Node | null)) {
      if (openId === sectionId) {
        setOpenId(null);
      }
    }
  };

  const handleKeyDown = (event: React.KeyboardEvent, sectionId: string) => {
    if (event.key === 'Escape' && openId === sectionId) {
      setOpenId(null);
      // Return focus to the section's button.
      const button = document.getElementById(`${baseId}-button-${sectionId}`);
      button?.focus();
    }
  };

  return (
    <nav aria-label="Main">
      <ul className={styles.topLevel}>
        {sections.map((section) => {
          const isOpen = openId === section.id;
          const buttonId = `${baseId}-button-${section.id}`;
          const submenuId = `${baseId}-submenu-${section.id}`;

          return (
            <li
              key={section.id}
              onBlur={(event) => handleSectionBlur(event, section.id)}
              onKeyDown={(event) => handleKeyDown(event, section.id)}
            >
              <button
                type="button"
                id={buttonId}
                aria-expanded={isOpen}
                aria-controls={submenuId}
                onClick={() => setOpenId(isOpen ? null : section.id)}
                className={styles.sectionButton}
              >
                {section.label}
              </button>
              <ul
                id={submenuId}
                hidden={!isOpen}
                className={styles.submenu}
              >
                {section.links.map((link) => (
                  <li key={link.to}>
                    <NavLink to={link.to} className={styles.link}>
                      {link.label}
                    </NavLink>
                  </li>
                ))}
              </ul>
            </li>
          );
        })}
      </ul>
    </nav>
  );
};
```

What this gives you:

- **`<nav aria-label="Main">`** establishes the navigation landmark with a name that distinguishes it from other navs on the page.
- **Semantic `<ul>`/`<li>` structure** communicates the hierarchy to screen readers: a list of three top-level items, each containing a button and a nested list of links.
- **`aria-expanded` on the button** announces the open/closed state. `aria-controls` points at the submenu's `id`.
- **`hidden` on the submenu** removes it from the accessibility tree when collapsed. Using the `hidden` attribute (rather than `display: none` via CSS) keeps the intent visible in the markup; CSS can still override `hidden` to handle animations if needed.
- **`NavLink`** automatically applies `aria-current="page"` when its `to` matches the current route — no manual wiring needed. See `components/link.md` for the broader link patterns.
- **Tab and Shift+Tab move normally** through buttons and links — no focus trap. This is what screen readers expect for navigation; the menu pattern would override Tab and that's wrong here.

### Submenu closes when focus leaves its container

The `onBlur` handler on each `<li>` checks whether focus moved outside that section's container. If so, that submenu closes:

- Tabbing past the last link in an open submenu → focus moves to the next top-level button → this submenu's `<li>` loses focus → its submenu closes.
- Shift-Tabbing from inside an open submenu past the top-level button → same outcome.
- Clicking anywhere outside the nav → submenu closes.

This relies on React's `onBlur` bubbling from focusable descendants. React's synthetic blur is actually a `focusout` underneath, which DOES bubble, so `onBlur` on a non-focusable parent like `<li>` correctly fires when any descendant loses focus.

### Escape closes the submenu and returns focus to the button

The `onKeyDown` handler watches for Escape when a submenu is open. Pressing Escape closes the submenu and returns focus to the section's button — so the user knows where they are and can re-open or Tab onward.

## Top-level links variant

If the top-level item itself should be a link (not just a disclosure button) — i.e., each section has its own landing page in addition to a dropdown of sub-pages — use the [APG hybrid pattern](https://www.w3.org/WAI/ARIA/apg/patterns/disclosure/examples/disclosure-navigation-hybrid/). The structure becomes: each `<li>` contains a `<NavLink>` to the section page AND a disclosure button to toggle the submenu, side by side.

```tsx
<li>
  <NavLink to={`/${section.id}`}>{section.label}</NavLink>
  <button
    type="button"
    aria-expanded={isOpen}
    aria-controls={submenuId}
    aria-label={`Show ${section.label} submenu`}
    onClick={() => setOpenId(isOpen ? null : section.id)}
  >
    <CaretIcon aria-hidden="true" />
  </button>
  <ul id={submenuId} hidden={!isOpen}>
    {/* …links… */}
  </ul>
</li>
```

The disclosure button is icon-only in this variant (the section's name is already on the adjacent link), so it needs an explicit `aria-label`. Everything else from the core pattern still applies.

## Common mistakes

1. **Using `role="menu"`, `role="menubar"`, or `role="menuitem"`.** These roles invoke screen-reader interaction mode, which intercepts Tab and arrow keys and routes them as menu commands. That's wrong for navigation. Use semantic HTML (`<nav>`, `<ul>`, `<li>`, `<button>`, `<a>`) with `aria-expanded` instead.
2. **No `aria-label` on the `<nav>`.** Pages with multiple `<nav>` elements need each one named to be distinguishable in the screen reader's landmark list. Even with one nav, the label helps.
3. **Missing `aria-expanded` on the disclosure button.** The open/closed state isn't communicated to screen readers. Set explicitly to `true` or `false` — never omit.
4. **Missing `aria-controls`.** Without it, the relationship between button and submenu isn't programmatic. Provide an explicit `id` on the submenu and reference it.
5. **Using `display: none` only via CSS without `hidden` or `aria-hidden`.** Works for visibility, but mixing CSS-only hiding with `aria-expanded` semantics is harder to reason about. The `hidden` attribute is the cleanest way to keep DOM state and accessibility tree state aligned.
6. **No way to close the submenu except clicking the button again.** Escape should close. Moving focus out of the section should close. Without either, an open submenu lingers and gets in the way.
7. **Focus trap inside the open submenu.** Navigation should not trap focus — Tab moves on, Shift+Tab moves back. A focus trap is appropriate for dialogs (see `components/dialog.md`), not navigation.
8. **Submenu links that aren't real `<a>` elements** (e.g., `<button>` styled as a link, or `<div onClick>`). Loses navigation semantics, right-click menu, Cmd/Ctrl+click. Use `Link` or `NavLink` from react-router.
9. **Forgetting `aria-current` on the active page link.** Screen-reader users navigating the menu have no indication of where they currently are. `NavLink` provides this automatically; if rolling manually, set it explicitly.
10. **Icon-only disclosure button (in the hybrid variant) with no `aria-label`.** The button has no accessible name. Always provide a descriptive `aria-label` for the toggle.

## Testing checklist

In addition to the universal checklist in SKILL.md:

- [ ] Inspect the DOM. Is the navigation wrapped in `<nav aria-label="...">`?
- [ ] Are top-level items in a `<ul>` with each section in an `<li>`? Are submenus nested `<ul>`s inside the same `<li>`?
- [ ] On each disclosure button: is `aria-expanded` set explicitly to `true` or `false`? Does it toggle when the button is activated? Is `aria-controls` set to the submenu's `id`?
- [ ] With a screen reader, navigate to the nav region. Is it announced as "Main, navigation" (or whatever the label says)?
- [ ] On each disclosure button: does the screen reader announce "[Section] button, collapsed" / "expanded"?
- [ ] Open a submenu. Tab through its links. After the last link, does focus move to the next top-level button? Does the previous submenu close?
- [ ] Shift+Tab from inside an open submenu past the top-level button. Does the submenu close?
- [ ] With an open submenu, press Escape. Does the submenu close? Does focus return to the disclosure button?
- [ ] On the link matching the current route: does it have `aria-current="page"`? Is the visible active state communicated by something other than color alone?
- [ ] Inspect rendered HTML — confirm no `role="menu"`, `role="menuitem"`, or other menu-pattern attributes.
