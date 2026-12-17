# Table (base-build)

Reference for using `~/components/ui/table/table` correctly. The base-build wrapper is intentionally minimal — it's a styled `<table>` element with `cva` variants for `striped`, `compact`, `numeric`, and `hover`. Everything semantic (`<thead>`/`<tbody>`/`<tr>`/`<th>`/`<td>`, `scope`, captions, scroll wrapping) is the consumer's responsibility.

This file establishes the canonical patterns so all of that wiring stays consistent across projects.

**In this file:** When to use · The minimum correct table · Captions vs `aria-labelledby` · Complex headers (spanning, `colgroup`, `headers` attr, summary) · Scroll containment · Sortable headers · Interactive cells · Copy to clipboard · Tables as chart equivalents · Common mistakes · Testing checklist.

## When to use this component

- Tabular data: rows of records with the same shape (decision histories, leaderboards, results matrices, student lists, score breakdowns).
- Anything where the relationship between a value and its column/row header is meaningful information for the user.

## When NOT to use this component

- **Layout.** Don't use `<table>` for grid layout. Use CSS Grid or Flexbox.
- **Lists with one column.** Use a `<ul>` or `<ol>`. A one-column "table" carries no relational data.
- **Key-value pairs that aren't relational.** A profile card with "Name: Jane, Role: Manager, Email: …" is better as a `<dl>` (description list).

## Imports

```tsx
import { Table } from '~/components/ui/table/table';
```

The base-build wrapper only exports `Table`. Use raw HTML for everything inside (`<thead>`, `<tbody>`, `<tr>`, `<th>`, `<td>`, etc.).

## The minimum correct table

Every table needs three things the wrapper does NOT provide:

1. **An accessible name.** Either a `<caption>` (preferred but rarely possible given design constraints) or an `aria-labelledby` pointing at a visible heading. Don't ship a table without one.
2. **`scope="col"` on every column header.** Tells screen readers which column each `<th>` heads.
3. **A scrollable wrapper when the table can be wider than its container.** Common in our sims. Always check in the browser at 100% and 200% zoom whether the table fits — if it doesn't, the wrapper needs specific accessibility wiring (see "Scroll containment" below).

The simplest correct table:

```tsx
const ResultsTable = ({ rows }: { rows: Result[] }) => {
  return (
    <Table aria-labelledby="results-heading">
      <thead>
        <tr>
          <th scope="col">Team</th>
          <th scope="col">Round 1</th>
          <th scope="col">Round 2</th>
          <th scope="col">Total</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.teamId}>
            <th scope="row">{row.teamName}</th>
            <td>{row.round1}</td>
            <td>{row.round2}</td>
            <td>{row.total}</td>
          </tr>
        ))}
      </tbody>
    </Table>
  );
};
```

The `id="results-heading"` lives on whatever visible heading already names the table (often an `<h2>` or `<h3>` above it). If there is no visible heading, use `aria-label="Team results"` directly on `<Table>` instead.

The first cell of each row uses `<th scope="row">` because the team name is a row header — it's what the rest of the row's values are *about*. Use `<th scope="row">` whenever the first column functions as a label for its row. Skip it (use plain `<td>`) when the first column is just another data value with no labeling relationship to the rest.

## Captions vs. `aria-labelledby`

`<caption>` is the most semantic option — screen readers announce it as the table's accessible name when the user navigates to the table, and it has built-in association without ARIA. The downside is layout: `<caption>` is forced to render inside the `<table>` element (positioned above or below via `caption-side`), and its styling is constrained in ways designs rarely accommodate.

If the design allows it, use `<caption>`:

```tsx
<Table>
  <caption>Team results by round</caption>
  ...
</Table>
```

If not, use `aria-labelledby` pointing at the visible heading:

```tsx
<h2 id="results-heading">Team results</h2>
<Table aria-labelledby="results-heading">...</Table>
```

If there's no visible heading, use `aria-label` directly on the table:

```tsx
<Table aria-label="Team results by round">...</Table>
```

## Complex headers

When a table has headers spanning multiple columns or rows, or has more than two levels of headers, the simple `scope="col"` / `scope="row"` pattern isn't enough on its own. HTML provides additional attributes and elements for these cases, with varying levels of screen-reader support.

### Spanning headers — `scope="colgroup"` and `scope="rowgroup"`

When a `<th>` uses `colspan` to head a group of columns, mark it `scope="colgroup"`:

```tsx
<thead>
  <tr>
    <th scope="col" rowSpan={2}>Country</th>
    <th scope="colgroup" colSpan={3}>Scenario</th>
  </tr>
  <tr>
    <th scope="col">A</th>
    <th scope="col">B</th>
    <th scope="col">C</th>
  </tr>
</thead>
```

When a `<th>` uses `rowspan` to head a group of rows, mark it `scope="rowgroup"`. The row group itself should typically be a separate `<tbody>`:

```tsx
<tbody>
  <tr>
    <th scope="rowgroup" rowSpan={2}>Canada</th>
    <th scope="row">Purchase</th>
    <td>likely</td>
    <td>very unlikely</td>
    <td>n/a</td>
  </tr>
  <tr>
    <th scope="row">Rent</th>
    <td>unlikely</td>
    <td>very unlikely</td>
    <td>very unlikely</td>
  </tr>
</tbody>
<tbody>
  <tr>
    <th scope="rowgroup" rowSpan={2}>USA</th>
    {/* …USA rows… */}
  </tr>
</tbody>
```

Note that `scope="rowgroup"` has worse screen-reader support than `scope="colgroup"`.

### Column grouping — `<col>` and `<colgroup>`

`<col>` and `<colgroup>` provide explicit structure for the table's columns. They're optional but useful for tables with grouped columns. Two rules govern their nesting: a `<col>` is only valid **inside** a `<colgroup>` — never a direct child of `<table>` — and a `<colgroup span={n}>` must have **no** `<col>` children (declare `span` *or* list `<col>`s, not both). `<colgroup>`s are the first children of `<table>`, after any `<caption>` and before `<thead>`:

```tsx
<Table>
  {/* a colgroup wrapping the two ungrouped leading columns */}
  <colgroup>
    <col />
    <col />
  </colgroup>
  {/* a group of three consecutive columns; span and <col> children are mutually exclusive */}
  <colgroup span={3} />
  {/* …caption (first), thead, tbody… */}
</Table>
```

They don't change screen-reader announcements meaningfully on their own, but they make the table's structure explicit in the DOM, allow column-level CSS targeting, and can improve assistive-tech experience when paired with spanning headers.

### Three or more header levels — the `headers` attribute

When data cells relate to three or more headers (e.g., a column header, a column-group header, and a row header all describing the same cell), `scope` alone doesn't connect all three. The `headers` attribute on each `<td>` explicitly lists the `id`s of every header that applies:

```tsx
<table>
  <thead>
    <tr>
      <td id="blank">&nbsp;</td>
      <th id="can" scope="col">Canada</th>
      <th id="usa" scope="col">USA</th>
      <th id="uk" scope="col">UK</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <th id="org" scope="colgroup" colSpan={4}>Organic (1kg)</th>
    </tr>
    <tr>
      <th id="o-apples" headers="org">Apples</th>
      <td headers="org o-apples can">$3.62</td>
      <td headers="org o-apples usa">$4.87</td>
      <td headers="org o-apples uk">$2.69</td>
    </tr>
    {/* …more rows… */}
  </tbody>
</table>
```

Every cell needs a maintained list of header IDs, and missing or wrong IDs produce silent bugs. Screen-reader support for `headers` is uneven.

### Table summary for complex tables

When a table has spanning headers, repeating column headers partway down, or any structure a screen-reader user might find surprising while navigating, include a summary that mentions the structure. The simplest approach uses an `aria-describedby` association on the table:

```tsx
<>
  <h2 id="ownership-heading">Ownership scenarios, Canada vs USA</h2>
  <p id="ownership-summary">
    Each country has Purchase and Rent rows, compared across three scenarios.
  </p>
  <Table aria-labelledby="ownership-heading" aria-describedby="ownership-summary">
    {/* …table content… */}
  </Table>
</>
```

Because a `<table>` isn't a focusable element, support for announcing this summary on entry is uneven: NVDA is the most reliable at surfacing `aria-describedby` on a table, JAWS may require a manual command, and some screen readers (notably VoiceOver) don't announce it automatically. Treat the summary as a helpful enhancement rather than a guaranteed pre-navigation announcement, and for non-screen-reader users keep any essential structural note in a visible caption or heading too.

## Scroll containment

Check the table in the browser at 100% and 200% zoom. If it can exceed its container's width at either zoom level, wrap it. Without a wrapper, an overflowing table pushes the page-level scrollbar out or truncates content off-screen for keyboard-only users.

```tsx
<div
  role="region"
  aria-labelledby="results-heading"
  tabIndex={0}
  className={styles.tableScrollWrapper}
>
  <Table aria-labelledby="results-heading">
    ...
  </Table>
</div>
```

```scss
.tableScrollWrapper {
  overflow-x: auto;

  &:focus-visible {
    outline: 2px solid var(--focus-ring, currentColor);
    outline-offset: 2px;
  }
}
```

Three details that matter:

- **`tabIndex={0}`** makes the wrapper focusable so keyboard-only users can scroll it with arrow keys. Without it, a user with no mouse cannot reach the content past the viewport edge.
- **`role="region"` plus a label** makes the scroll container findable in the screen reader's landmark list. Without a role/label, a keyboard user tabs into a focusable region with no announced purpose and no idea why focus landed there. With `aria-labelledby` (typically the same value as the inner table's label), the screen reader announces "Team results, region" on focus.
- **A visible focus indicator on the wrapper.** Don't forget this. Focus may land here from a keyboard tab, and if the indicator is missing, the user has no idea where they are.

The wrapper goes around the `<Table>`, *not* on the `<Table>` itself — the table needs to keep its normal block-level behavior so the rendered table can extend past the wrapper's right edge and be scrolled into view.

## Sortable headers

Use `aria-sort` on the `<th>` and a real `<button>` inside:

```tsx
type SortDirection = 'ascending' | 'descending' | 'none';

interface SortableHeaderProps {
  label: string;
  sortKey: string;
  currentSort: { key: string; direction: 'ascending' | 'descending' } | null;
  onSort: (key: string) => void;
}

const SortableHeader = ({ label, sortKey, currentSort, onSort }: SortableHeaderProps) => {
  const isActive = currentSort?.key === sortKey;
  const direction: SortDirection = isActive ? currentSort.direction : 'none';

  return (
    <th scope="col" aria-sort={direction}>
      <button type="button" onClick={() => onSort(sortKey)} className={styles.sortButton}>
        {label}
        <SortIcon direction={direction} aria-hidden="true" />
      </button>
    </th>
  );
};
```

Three rules:

- **`aria-sort` goes on the `<th>`, not the `<button>`.** It describes the column's sort state, which is a property of the column header element. The button just triggers the change.
- **Only one column at a time can have `aria-sort` set to `ascending` or `descending`.** All other sortable columns get `aria-sort="none"`. Forgetting to reset the previous column's `aria-sort` when sorting by a new one is a common bug — screen-reader users hear "sorted ascending" on a column that isn't actually the active sort.
- **The icon is decorative.** Mark `aria-hidden="true"` on the icon. The state is already communicated by `aria-sort`; announcing the icon's content would duplicate.

When sort changes, focus stays on the button the user clicked (default browser behavior) — don't move it elsewhere. But **don't rely on `aria-sort` alone to announce the change**: whether activating a sort is spoken varies by screen reader. JAWS announces the new `aria-sort`; NVDA, macOS VoiceOver, and TalkBack typically stay silent until the user re-navigates onto the header. To make the change reliably perceivable, announce the result through a polite live region (`role="status"`) — e.g. "Sorted by Total, ascending." — the same mechanism shown in the Copy-to-clipboard section below and in `patterns/live-regions.md`.

## Interactive cells

A cell can contain a button, checkbox, link, or other interactive control. The cell stays a regular `<td>` — adding `role`s to mimic widget behavior is a recipe for bugs. The interactive element inside the cell handles its own accessibility.

### Cells with a checkbox for row selection

The checkbox needs an accessible name that identifies *which* row is being selected. Don't rely on visual proximity — a screen-reader user navigating cell by cell needs the checkbox's purpose to be self-contained:

```tsx
<tr>
  <td>
    <Checkbox
      checked={isSelected}
      onChange={toggleSelection}
      aria-label={`Select ${row.studentName}`}
    />
  </td>
  <th scope="row">{row.studentName}</th>
  <td>{row.score}</td>
</tr>
```

The first column stays a `<td>` (not `<th scope="row">`) because the checkbox is the cell's content, not a row label. The student name in the next column is the actual row header.

If the table has a "select all" checkbox in the header, it gets its own `<th scope="col">`:

```tsx
<thead>
  <tr>
    <th scope="col">
      <Checkbox
        checked={allSelected}
        indeterminate={someSelected && !allSelected}
        onChange={toggleAll}
        aria-label="Select all rows"
      />
    </th>
    <th scope="col">Student</th>
    <th scope="col">Score</th>
  </tr>
</thead>
```

### Cells with a button

Same pattern — the button needs an accessible name that's complete on its own:

```tsx
<td>
  <Button onClick={() => viewDetails(row.studentId)} variant="ghost" size="sm">
    View details
    <span className={styles.srOnly}> for {row.studentName}</span>
  </Button>
</td>
```

A "View details" button repeated 20 times for 20 rows is a known screen-reader frustration — every row reads "View details, View details, View details." The visually-hidden suffix gives each button a self-identifying label without changing the visual appearance.

## Copy to clipboard

When a table has a "Copy to clipboard" button, two pieces matter for accessibility:

**Exclude cells containing interactive controls from the copied data.** "Select for John Doe" or "View details" shouldn't end up in the user's clipboard. The implementation detail (a `data-no-copy` attribute, a className, a config-driven exclusion, etc.) is up to the project — what matters is that the copied content matches the meaningful data, not the rendered DOM verbatim.

**Announce the copy outcome.** Copy actions give no visible confirmation by default — sighted users at least notice the click, but screen-reader users have nothing. Use a `role="status"` live region (see `patterns/live-regions.md`), and clear the message after a few seconds so it doesn't linger:

```tsx
const CopyButton = () => {
  const [status, setStatus] = useState('');

  const handleCopy = async () => {
    try {
      await copyTableToClipboard();
      setStatus('Copied to clipboard.');
    } catch {
      setStatus('Could not copy. Try again.');
    }
    setTimeout(() => setStatus(''), 5000);
  };

  return (
    <div>
      <Button onClick={handleCopy}>Copy to clipboard</Button>
      <div role="status">{status}</div>
    </div>
  );
};
```

The `role="status"` container is always mounted; the message inside is what changes. Clearing the status to an empty string after the timeout removes the visible text from the page without re-announcing — screen readers don't announce empty content.

## Tables as accessible chart equivalents

A common use of tables in our sims is as the visually-hidden equivalent of a chart. The chart shows the visual; an off-screen table provides the same data in a navigable form for screen-reader users.

See `patterns/charts.md` for when to provide an equivalent table and how to associate it with the chart. The table itself follows all the rules above — the only difference from a visible table is the wrapping CSS (`sr-only` styles that move it off-screen).

The Dragon-compatible hiding constraint described in `patterns/accessible-hiding.md` does NOT apply here: the table is non-interactive (no form inputs, no buttons), so the standard `.sr-only` CSS pattern is safe.

## Common mistakes

1. **No accessible name on the table.** Add `<caption>`, `aria-labelledby`, or `aria-label`. Without one, screen readers announce "table, 4 columns, 25 rows" with no idea what the table is about.
2. **`<th>` without a `scope` attribute.** Without `scope`, the relationship between header and cells is implicit and inconsistent across screen readers. Every column header needs `scope="col"`; every row header needs `scope="row"`; headers spanning multiple columns or rows need `scope="colgroup"` or `scope="rowgroup"`.
3. **Forgetting `scope="row"` on the first column's `<th>` for label-style first columns.** The team name, student name, or whatever functions as the row's label should be a `<th scope="row">`, not a `<td>`. Without it, a screen-reader user reading "Round 1: 47" has no efficient way to know whose round 1 score is 47.
4. **Using `colspan` / `rowspan` on `<th>` without `scope="colgroup"` / `scope="rowgroup"`.** The spanning header has no programmatic relationship to the cells it covers. Set the appropriate group scope.
5. **Incomplete or mismatched `headers` attribute values.** Every cell must list the IDs of all applicable headers, with correct spelling. Missing IDs produce silent bugs — the cell still renders, but the association is broken and screen readers don't announce the related header.
6. **`tabIndex={0}` missing on a scrollable wrapper.** Keyboard-only users cannot scroll a container they can't focus. If the wrapper has `overflow-x: auto`, it needs `tabIndex={0}`.
7. **Scrollable wrapper missing `role="region"` and a label.** The wrapper becomes focusable but has no announced purpose. Add `role="region"` and `aria-labelledby` (typically the same label as the inner table).
8. **Repeated identical button labels across rows ("View" appearing 20 times).** Each interactive control needs a self-identifying name. Add a visually-hidden suffix like "for [row name]" inside the button.
9. **Reseting `aria-sort` on the previous sort column.** When sorting changes columns, both `aria-sort="ascending"` (or descending) on the new column AND `aria-sort="none"` on the previous column are required. Missing the second produces multiple "sorted" columns in the screen reader's view.
10. **Putting `aria-sort` on the sort button instead of the `<th>`.** It describes the column header's state. Wrong element produces inconsistent screen-reader behavior.
11. **Using `<table>` for layout.** Adds confusing semantics for screen readers (announces "table, X rows, Y columns" for visual structure that isn't data).
12. **Copy-to-clipboard that includes button text or checkbox states as cell data.** "Select for John Doe" doesn't belong in copied output. Exclude cells containing interactive controls from the copied data.

## Testing checklist

In addition to the universal checklist in SKILL.md:

- [ ] With a screen reader, navigate into the table. Is the table's name announced? Is the column count and row count announced?
- [ ] Navigate cell by cell. Does the screen reader announce column headers when crossing into a new column? Does it announce row headers (first-column `<th scope="row">`) when crossing into a new row?
- [ ] Inspect every `<th>`. Does it have a `scope` attribute? Is the value correct (`col`, `row`, `colgroup`, or `rowgroup`)?
- [ ] For tables with spanning or multi-level headers: with a screen reader, navigate cell-by-cell. Are all relevant headers announced for each cell, including spanning ones?
- [ ] If the table can overflow horizontally, is there a wrapper with `tabIndex={0}`, `role="region"`, and an accessible name? Does the wrapper have a visible focus indicator?
- [ ] Tab to the scroll wrapper with the keyboard. Can you scroll horizontally with arrow keys?
- [ ] At 200% browser zoom, does the table scroll inside its wrapper instead of pushing the page wider?
- [ ] For sortable headers: click a sort button. Does `aria-sort` update on the new column AND reset to `"none"` on any previously-sorted column?
- [ ] For sortable headers: with a screen reader, activate a sort. Is the new sort state announced (via `aria-sort` re-announce on focus)?
- [ ] For interactive cells: does each button or checkbox have a self-identifying accessible name? Tab through the table and listen — is every interactive control announced with its row context?
- [ ] Are interactive targets (sort buttons, row checkboxes, in-cell buttons) at least 24×24 CSS px, or covered by a WCAG 2.2 SC 2.5.8 exception?
- [ ] For copy-to-clipboard: trigger the copy. Is the result announced via a `role="status"` region? Does the copied content exclude interactive controls (button labels, checkbox states)?
