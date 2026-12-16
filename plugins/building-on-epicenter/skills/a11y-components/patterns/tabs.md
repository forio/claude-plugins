# Tabs

Pattern for switching between mutually-exclusive content panels (e.g., multiple chart views, alternative breakdowns of the same data, sections of a settings UI). Implements the WAI-ARIA Authoring Practices tabs pattern using native HTML elements.

## When to use this pattern

The user is choosing one of several pre-defined content views, where exactly one is visible at a time and the choice doesn't represent navigation to a different URL or step in a process. Common cases:

- Multiple chart views over the same data ("Revenue", "Profit", "Margin")
- Alternative groupings of the same content ("By team", "By round", "By role")
- Sections within a results or settings panel

## When NOT to use this pattern

- **Navigation between routes.** Use real links (`<a>` or the project's `Link` component) styled as tabs. Each "tab" navigates to a URL; the browser handles which one is active. The `aria-current="page"` attribute on the active link communicates state. This isn't tabs in the ARIA sense — it's navigation.
- **Steps in a wizard or process** where the user is meant to move forward through them. Use a stepper or wizard pattern with `aria-current="step"`; the steps aren't independent panels the user freely switches between.
- **Independent toggleable content** where more than one piece can be visible at once. That's disclosures (see `components/button.md`) or checkboxes.

## The core pattern

A tablist holds the tab buttons; each tab is associated with a panel. The selected tab has `aria-selected="true"` and `tabIndex={0}`; all other tabs have `aria-selected="false"` and `tabIndex={-1}`. Arrow keys move focus between tabs; the example below uses **automatic activation**, where focus and selection change together (see "Automatic vs manual activation" below).

```tsx
import { useState, useRef, useId, KeyboardEvent } from 'react';
import styles from './chart-tabs.module.scss';

type ChartView = 'revenue' | 'profit' | 'margin';

const tabs: { value: ChartView; label: string }[] = [
  { value: 'revenue', label: 'Revenue' },
  { value: 'profit', label: 'Profit' },
  { value: 'margin', label: 'Margin' },
];

const ChartTabs = () => {
  const [selected, setSelected] = useState<ChartView>('revenue');
  const tabRefs = useRef<Record<ChartView, HTMLButtonElement | null>>({
    revenue: null,
    profit: null,
    margin: null,
  });
  const baseId = useId();

  const handleKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    const currentIndex = tabs.findIndex((t) => t.value === selected);
    let newIndex: number | null = null;

    if (event.key === 'ArrowRight') {
      newIndex = (currentIndex + 1) % tabs.length;
    } else if (event.key === 'ArrowLeft') {
      newIndex = (currentIndex - 1 + tabs.length) % tabs.length;
    } else if (event.key === 'Home') {
      newIndex = 0;
    } else if (event.key === 'End') {
      newIndex = tabs.length - 1;
    }

    if (newIndex !== null) {
      event.preventDefault();
      const newTab = tabs[newIndex].value;
      setSelected(newTab);
      tabRefs.current[newTab]?.focus();
    }
  };

  return (
    <>
      <div role="tablist" aria-label="Chart views" className={styles.tablist}>
        {tabs.map((tab) => {
          const isSelected = tab.value === selected;
          return (
            <button
              key={tab.value}
              ref={(el) => { tabRefs.current[tab.value] = el; }}
              role="tab"
              type="button"
              id={`${baseId}-tab-${tab.value}`}
              aria-selected={isSelected}
              aria-controls={`${baseId}-panel-${tab.value}`}
              tabIndex={isSelected ? 0 : -1}
              onClick={() => setSelected(tab.value)}
              onKeyDown={handleKeyDown}
              className={styles.tab}
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      {tabs.map((tab) => (
        <div
          key={tab.value}
          role="tabpanel"
          id={`${baseId}-panel-${tab.value}`}
          aria-labelledby={`${baseId}-tab-${tab.value}`}
          hidden={tab.value !== selected}
          className={styles.tabpanel}
        >
          {/* …chart for tab.value… */}
        </div>
      ))}
    </>
  );
};
```

What this gives you:

- **`role="tablist"` with `aria-label`** establishes the group of tabs as a navigation unit with a purpose.
- **`role="tab"` on each button** identifies them as tabs to assistive tech. Screen readers announce "Revenue, tab, 1 of 3".
- **`aria-selected={true|false}`** communicates the selection state. Set explicitly on every tab — both the active one and the inactive ones.
- **`aria-controls`** points at the panel each tab controls.
- **`tabIndex={isSelected ? 0 : -1}`** is critical: only one tab is in the page's tab order at a time. Tabbing out of the tablist and back in returns focus to the selected tab. Without this, users would tab through every single tab one at a time.
- **`role="tabpanel"` with `aria-labelledby`** associates the panel with its tab. Whether the panel itself needs `tabIndex={0}` depends on its content — see "Should the panel be focusable?" below. The chart panels here contain focusable elements, so they don't get it.
- **`hidden` on inactive panels** removes them from the accessibility tree. Using `display: none` via CSS works too, but the `hidden` attribute keeps the intent in the markup.

### Should the panel be focusable?

Add `tabIndex={0}` to a `tabpanel` **only when its first content element isn't focusable** — a static chart image, a heading, or body text. That puts the panel container in the tab order so a keyboard or screen-reader user can Tab from the active tab straight into the panel. If the panel's content is already focusable (a link, a button, a data-table control, an interactive chart with `accessibilityLayer`), do **not** add `tabIndex={0}` — focus reaches that element directly, and a tabbable panel would just create a redundant empty tab stop that announces the panel name with no action. Per the APG, apply this consistently across the set: if any panel leads with non-focusable content, make all panels focusable; if every panel leads with focusable content, none should be.

## Vertical tabs

The only functional difference between horizontal and vertical tabs is which arrow keys navigate. For vertical tabs, replace `ArrowRight`/`ArrowLeft` with `ArrowDown`/`ArrowUp` in the keyboard handler. Optionally add `aria-orientation="vertical"` to the tablist — screen readers may announce the orientation, but it's not strictly required.

## Automatic vs manual activation

There are two valid activation models for tabs; the example above implements the first.

**Automatic activation**: arrow keys move focus *and* change the selected tab in the same gesture. Activating a tab happens immediately as the user navigates through them.

**Manual activation**: arrow keys move focus between tabs without changing selection. The user must press Enter or Space to activate the focused tab.

To convert the example to manual activation: in the keyboard handler, focus the new tab without calling `setSelected`. Add a Space/Enter handler that activates the focused tab. The visible focus indicator on the tab (separate from the selected styling) becomes important here, so the user can see which tab they'd be activating.

Pick whichever fits the project — typically driven by whether activating a tab is cheap (just swapping visible content) or expensive (triggers a data load, animation, or other side effect), and by the UI designer's intent.

## Common mistakes

1. **Using `aria-pressed` for tab state.** `aria-pressed` is for independent toggle buttons (a single feature being on or off). Tabs are mutually-exclusive selection; the right attribute is `aria-selected` on a `role="tab"` element.
2. **Using `aria-current` for tab state.** `aria-current` is for expressing "this is the current one of many" in navigation or step-based contexts — current page in a nav, current step in a wizard. Tabs aren't navigation; use `aria-selected`.
3. **All tabs having `tabIndex={0}`.** Forces keyboard users to tab through every tab one at a time, defeating the arrow-key navigation. Only the selected tab should be in the tab order.
4. **No arrow-key handler.** Tabbing through tabs one at a time is not the expected pattern — screen-reader users in particular expect arrow keys to navigate within the tablist and Tab to exit it.
5. **Tab buttons that aren't `<button>` elements.** A `<div role="tab">` loses the native button keyboard behavior (Enter and Space activation come for free with `<button>`). Always use `<button type="button">` as the tab element.
6. **Panel without `role="tabpanel"` or `aria-labelledby`.** Breaks the association between tab and panel. Screen-reader users navigating to the panel hear generic "region" or no context at all, with no indication of which tab's content they're looking at.
7. **Inactive panels still in the accessibility tree.** Hide them with `hidden` (or `display: none`) — not just visually with `opacity: 0` or `visibility: hidden`. Otherwise screen-reader users encounter content from every tab while reading the page linearly.
8. **Missing `aria-label` or `aria-labelledby` on the tablist.** Screen readers announce "tablist" with no indication of what the tabs control. Always name the tablist.

## Testing checklist

In addition to the universal checklist in SKILL.md:

- [ ] With a screen reader, navigate to the tablist. Is its name announced? Is the count of tabs announced ("tab 1 of 3")?
- [ ] On each tab: is the role announced as "tab"? Is the selected state announced?
- [ ] Tab into the tablist. Does focus land on the selected tab (not the first tab)? Press Tab again — does focus move into the active panel or out of the tablist entirely (whichever is appropriate)?
- [ ] With arrow keys, navigate between tabs. Does focus move? Does selection update?
- [ ] Press Home and End. Does focus jump to the first and last tab respectively?
- [ ] Inspect the DOM. Is exactly one tab marked `aria-selected="true"`? Is it the only tab with `tabIndex={0}`?
- [ ] On the active tabpanel: does it have `aria-labelledby` pointing at the active tab's `id`?
- [ ] Are inactive panels truly hidden from the accessibility tree (not just visually invisible)?
