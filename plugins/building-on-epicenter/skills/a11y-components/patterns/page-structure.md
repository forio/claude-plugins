# Page structure

Pattern for laying out simulation pages so that screen-reader users can navigate them efficiently, keyboard users can skip past repeated content, and any user can orient themselves after a route or phase change.

## When to use this pattern

Any time you're working on a page-level layout — the top-level structure of a sim screen, a route, or a major panel. Triggers include adding a new route, restructuring a layout, adding a header or navigation, or implementing focus management for round transitions or wizard steps.

## When NOT to use this pattern

This pattern is about page-level structure. For component-level concerns (a single dialog, a single input, a chart), use the relevant component or pattern file. For the announcement mechanics of dynamic content (which interact with route changes), see `patterns/live-regions.md`.

## Landmark regions

Landmarks are the major sections of the page screen readers expose as a navigation menu. Every sim page should be structured using semantic HTML elements (which carry implicit landmark roles) rather than `<div>`-soup.

The HTML elements that carry implicit landmarks:

- `<header>` — the page or section header. It exposes `role="banner"` **unless** it's nested inside `<article>`, `<aside>`, `<main>`, `<nav>`, or `<section>` (where it's just a section header). Plain `<div>` wrappers do **not** remove the banner role — the common `<body><div id="root"><div class="layout"><header>` nesting still maps to `banner`.
- `<nav>` — primary or secondary navigation.
- `<main>` — the primary content of the page. There must be exactly one per page.
- `<aside>` — complementary content not essential to the main flow.
- `<footer>` — the page or section footer. It exposes `role="contentinfo"` **unless** it's nested inside `<article>`, `<aside>`, `<main>`, `<nav>`, or `<section>`. Plain `<div>` wrappers do **not** remove the contentinfo role.
- `<form>` (with an accessible name) and `<section>` (with an accessible name) — also exposed as landmarks when named.

A typical sim page:

```tsx
<>
  <header>
    {/* …branding, account menu… */}
  </header>
  <nav aria-label="Sim phases">
    {/* …phase navigation… */}
  </nav>
  <main>
    <h1>Round {currentRound}: Set your decisions</h1>
    {/* …main content… */}
  </main>
  <footer>
    {/* …status indicators, help link… */}
  </footer>
</>
```

A few rules:

- **One `<main>` per page.** Multiple `<main>` elements (or one nested inside another) defeat the purpose of the landmark.
- **Name multiple landmarks of the same type.** If a page has two `<nav>` elements (primary plus secondary), give each one a distinguishing `aria-label` (e.g., `aria-label="Sim phases"`, `aria-label="Help topics"`). Otherwise the screen reader's landmark menu lists "navigation, navigation" with no way to tell them apart.
- **Don't add `role` attributes to elements that already carry the implicit role.** `<main role="main">` is redundant; `<nav role="navigation">` is too. Stick to the native element.
- **Don't apply landmark roles to non-landmark elements** to bolt on "extra" navigation hooks. Use a `<nav>` element rather than `<div role="navigation">` — and if the same `<div>` is the wrong element semantically for its surroundings, the role conflicts with the visual structure.

## Heading hierarchy

Screen-reader users navigate by headings as often as (or more than) by landmarks. The hierarchy needs to be both meaningful and complete.

- **One `<h1>` per page**, naming the current content or current round.
- **Don't skip levels going down.** `<h1>` → `<h3>` skips `<h2>`. Going back up is fine — `<h3>` followed by `<h2>` is allowed when starting a new top-level section.
- **Headings reflect content structure, not visual styling.** A small subheading visually is still an `<h3>` if it's nested under an `<h2>`. Use CSS to style it small.
- **Don't use a heading as a visual style for a paragraph that isn't actually a section heading.** If the design uses heading-sized text decoratively, use a `<p>` with a styled class, not an `<h2>`. Screen-reader users navigating by heading will land on it expecting a section start and find nothing structured.

For a sim page, a typical hierarchy might be:

```tsx
<main>
  <h1>Round {currentRound}: Set your decisions</h1>

  <section aria-labelledby="market-heading">
    <h2 id="market-heading">Market overview</h2>
    {/* …content… */}

    <h3>Competitor pricing</h3>
    {/* …content… */}
  </section>

  <section aria-labelledby="decisions-heading">
    <h2 id="decisions-heading">Your decisions</h2>
    {/* …decision fields… */}
  </section>
</main>
```

Using `aria-labelledby` on the `<section>` pointing at the heading associates the two and makes the section exposable as a landmark — useful if the section is a major part of the page that benefits from being navigable independently.

## Skip links

A "Skip to main content" link is the keyboard-only mechanism for bypassing repeated content (header, navigation) and jumping straight to the page's primary content. It's the first focusable element on the page, visually hidden by default, and revealed when it receives keyboard focus.

```tsx
<>
  <a href="#main-content" className={styles.skipLink}>
    Skip to main content
  </a>
  <header>{/* … */}</header>
  <nav>{/* … */}</nav>
  <main id="main-content" tabIndex={-1}>
    {/* …content… */}
  </main>
</>
```

```scss
.skipLink {
  position: absolute;
  top: -100px;       // off-screen by default
  left: 0;
  background: var(--surface-1);
  color: var(--accent-9);
  padding: var(--space-2) var(--space-4);
  z-index: 100;

  &:focus {
    top: 0;          // visible whenever the link is focused, by any means
    outline: 2px solid var(--accent-9);
    outline-offset: 2px;
  }
}
```

A few details that matter:

- **`tabIndex={-1}` on the target element** lets `<main>` receive programmatic focus when the link is activated. Without it, focus moves visually but the screen reader may continue reading from where it was rather than the new location.
- **Reveal on `:focus`, not `:focus-visible`.** The link sits off-screen, so it can never receive a mouse click — there's no flash to suppress. More importantly, it must become visible *whenever* it's focused, including programmatic focus (e.g. a route-change focus reset); `:focus-visible` heuristics may not match those cases and would leave a focused-but-hidden link. (A deliberate exception to the skill's general preference for `:focus-visible`.)
- **Don't use `display: none` to hide the skip link.** It removes the link from the accessibility tree and the tab order. Use the off-screen pattern shown above.

If a page has long secondary navigation between the header and main content, consider a second skip link ("Skip past navigation") between them. Most sim pages don't need this.

## Route and phase changes

When the route changes in a single-page app — or when the sim transitions between major phases (round 1 → round 2, decision phase → results phase) — the page-level content changes without a full browser navigation. Screen-reader users don't get the automatic "new page" announcement they'd get from a normal navigation, so a few things need to happen manually.

The full announcement pattern for round transitions lives in `patterns/live-regions.md` (under "Round transitions") — including the `useAnnounce()` call and the `tabIndex={-1}` heading ref. The page-structure side of that pattern is:

- **Move focus to the new content's primary heading.** Typically the `<h1>` of the new route or phase. This puts a screen-reader user at the start of the new content and anchors a keyboard user's tab order at the top of what changed.
- **The heading should be a real `<h1>`**, not a styled `<p>` or `<div>`. The screen reader announces "heading level 1" when focus lands there, which is part of how the user knows they've arrived at new content.
- **Update the `<title>` of the document.** Most SPA routers handle this; verify it's actually happening. The new title is what gets announced if a screen-reader user uses a "where am I?" command.
- **Don't announce text that merely *duplicates* the heading focus lands on.** Moving focus to a heading often (but not always — it's screen-reader-dependent) makes the screen reader read that heading, so re-announcing the same words is redundant. But **do** move focus *and* additionally announce supplementary transition information the heading doesn't convey — which is the normal round-transition case in `patterns/live-regions.md` (focus the "Round 3" heading *and* announce "Round 3 has started"). See that file's "Round transitions" section as the canonical pattern.

For round transitions with new controls, see the full code example in `patterns/live-regions.md`.

## Forms and section structure

A `<form>` with an accessible name (via `aria-labelledby` pointing at its heading, or `aria-label`) becomes a landmark. Use this when a sim page has multiple forms that a screen-reader user might want to jump between (e.g., a decision form and a help-form).

A `<section>` only becomes a landmark when it has an accessible name. An unnamed `<section>` is just a generic container with no landmark exposure — fine for grouping content, but if the section is structurally important, name it via `aria-labelledby` pointing at its heading.

## Sticky headers and focus visibility

A sticky or fixed header, footer, or toolbar can cover the element that just received keyboard focus — the user tabs to a control, but it's scrolled under the sticky bar and they can't see it. WCAG 2.2 SC 2.4.11 (Focus Not Obscured, Minimum) requires that a focused element isn't *entirely* hidden by author-created content. When you have sticky UI, keep focused controls clear of it — the simplest fix is `scroll-margin-top` (or `scroll-padding-top` on the scroll container) equal to the sticky element's height, so programmatic and Tab-driven scrolling leaves room:

```scss
:focus {
  scroll-margin-top: 4rem; // ≥ the sticky header's height
}
```

This matters most on long sim pages with a persistent top bar or a sticky table header.

## Common mistakes

1. **`<div>`-soup with no landmark elements.** A screen-reader user has no efficient way to jump between major page sections. Use `<header>`, `<nav>`, `<main>`, `<aside>`, `<footer>` for the major sections.
2. **Multiple `<main>` elements.** Defeats the purpose of the landmark. One per page.
3. **Two `<nav>` elements without distinguishing labels.** Add `aria-label` to each so they can be told apart in the landmark menu.
4. **Skipping heading levels going down** (`<h1>` → `<h3>`). Communicates a missing intermediate section. Use the right level for the actual structure; restyle with CSS if the visual hierarchy doesn't match.
5. **Using heading elements for visual styling on non-heading content.** A paragraph that visually looks like an `<h2>` should be a styled `<p>`, not an actual `<h2>` — otherwise screen-reader heading navigation lands on it expecting a section start.
6. **No skip link on a page with substantial header / navigation content.** Forces keyboard users to tab through dozens of elements every time they enter the page.
7. **Skip link target without `tabIndex={-1}`.** Focus moves visually but screen-reader reading position may not, defeating most of the link's value.
8. **Route or phase changes that don't move focus or update the document title.** Screen-reader users don't realize the content has changed; they continue reading from wherever they were.
9. **Announcing text that just duplicates the heading focus moves to.** The heading move already reads the heading, so repeating those exact words is redundant. (Announcing *additional* transition info while moving focus is correct — see `patterns/live-regions.md` "Round transitions.")
10. **Adding ARIA landmark roles to elements that already have them implicitly.** `<main role="main">` is noise. Use the native element on its own.

## Testing checklist

In addition to the universal checklist in SKILL.md:

- [ ] Inspect the page in DevTools' accessibility tree. Are the landmarks (`banner`, `navigation`, `main`, `contentinfo`) present and labeled?
- [ ] With a screen reader, list landmarks (NVDA: `D`; VoiceOver: rotor → Landmarks). Are the major sections of the page listed with names that make sense?
- [ ] With a screen reader, list headings (NVDA: `H`; VoiceOver: rotor → Headings). Is the hierarchy logical? Does it skip any levels?
- [ ] Press Tab from the very top of the page. Is the first focusable element a "Skip to main content" link? Does activating it move focus into `<main>`?
- [ ] After a route change, does focus move to the new content's primary heading? Does the screen reader announce the heading? Does the document title update?
- [ ] After a phase change within the same route, does the same focus-move-and-announce pattern happen?
- [ ] With a sticky header or footer present, Tab through the page — is every focused control fully visible, not hidden under the sticky element (WCAG 2.2 SC 2.4.11)?
