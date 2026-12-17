# Charts

Pattern for making data visualizations accessible. The approach depends on whether the charting library provides built-in keyboard navigation of the data. Recharts (which is what our base build uses) does — via its `accessibilityLayer` prop. When a library doesn't have this, the "hide and replace" pattern still applies. Both are covered below.

## When to use this pattern

Any chart that conveys information: line charts of round-over-round results, bar charts comparing teams, gauges showing a metric, sparklines, scatter plots. If the visual carries data a user needs to understand the sim, it needs an accessible alternative.

## When NOT to use this pattern

- **Purely decorative visuals.** A stylized graphic with no data behind it can be `aria-hidden="true"` and treated as decoration. No alternative needed.
- **Charts that are themselves the alternative for something else.** If a sparkline visually summarizes data that's already presented in an adjacent table, the sparkline is the decoration; the table is the source of truth.

## Two access paths

When the library has built-in keyboard navigation, the pattern is two complementary access paths:

1. **The chart itself is reachable by assistive tech.** The library's keyboard navigation moves through data points; a live-region-wired tooltip announces values as the user lands on each point.
2. **A visually-hidden equivalent table sits alongside the chart** as a sibling element. Screen-reader users can navigate cell-by-cell, comparing values spatially, or use it to scan an overview.

Both paths exist because they suit different user needs. Arrow-key-through-the-chart is great for following the shape of the data; cell-by-cell-in-the-table is great for jumping between specific points or comparing values across series. Neither is sufficient on its own.

## The core pattern

```tsx
const RevenueChart = ({ data }: { data: ChartDatum[] }) => {
  const id = useId();

  return (
    <>
      <h3 id={`${id}-title`}>Revenue by round</h3>

      <figure aria-labelledby={`${id}-title`}>
        <p id={`${id}-help`} className={styles.srOnly}>
          Interactive chart. Press the Left and Right arrow keys to move between
          data points; each point's values are announced. Using VoiceOver on a
          Mac, turn QuickNav off first (press the Left and Right arrow keys
          together) so the arrow keys reach the chart. The same data is in the
          table that follows.
        </p>

        <LineChart
          accessibilityLayer       // library-specific — enables keyboard nav
          data={data}
          aria-label="Revenue by round"
          aria-describedby={`${id}-help`}
        >
          {/* …axes, lines, custom tooltip (see below)… */}
        </LineChart>
      </figure>

      <table className={styles.srOnlyTable} aria-labelledby={`${id}-title`}>
        <thead>
          <tr>
            <th scope="col">Round</th>
            <th scope="col">Revenue</th>
          </tr>
        </thead>
        <tbody>
          {data.map((d) => (
            <tr key={d.round}>
              <th scope="row">Round {d.round}</th>
              <td>${d.revenue.toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
};
```

```scss
.srOnlyTable {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  clip-path: inset(50%); // modern equivalent; `clip` is deprecated but kept for legacy support
  white-space: nowrap;
  border: 0;
}
```

What this gives you:

- **`<h3>` outside the `<figure>`** is the visible heading. The figure references it via `aria-labelledby` so the chart inherits the same name without duplicating the announcement.
- **`<figure>` wraps the chart** — but the chart container itself is NOT `aria-hidden`. The library's keyboard navigation needs to be reachable.
- **`accessibilityLayer`** (Recharts-specific; other libraries have different APIs or none at all) enables keyboard navigation of data points. Without it the chart's SVG is just visual noise to assistive tech.
- **The visually-hidden instruction**, wired to the chart with `aria-describedby`, tells VoiceOver users to turn QuickNav off so the arrow keys actually reach the chart — they get no automatic mode switch the way JAWS and NVDA do. See "Tell VoiceOver users to turn QuickNav off" below for why this is necessary and where it's documented.
- **The equivalent table is a sibling**, not a child. Same `aria-labelledby` so it shares the chart's name and a screen reader knows the two are related.
- **The table follows all the rules in `components/table.md`**: `scope="col"` on column headers, `scope="row"` on the row-label column, proper `<thead>`/`<tbody>`. The only difference from a visible table is the CSS that hides it.

**Version note:** `accessibilityLayer` is `false` by default in Recharts 2.x and `true` by default in 3.0 and later. On a 2.x base build you must set the prop explicitly, as the example does — and in 2.x it only works for charts with a **horizontal layout** (vertical-layout support landed in 3.0). Check which version your base build pins before assuming the prop is doing anything; on 3.0+ it's already on, so you'd pass `accessibilityLayer={false}` only to opt out.

### What `accessibilityLayer` does to screen-reader mode

`accessibilityLayer` renders the Recharts wrapper with `role="application"` and `tabIndex={0}`, so the chart is a **single tab stop** navigated with Left/Right arrow keys (not Tab), and `role="application"` deliberately suppresses the screen reader's normal browse/virtual cursor inside the chart and routes keystrokes to Recharts' handler. Two consequences worth knowing when you test:

- **macOS VoiceOver:** QuickNav must be **off** for the arrow keys to reach the chart (toggle by pressing Left + Right arrow together). With QuickNav on — the default — VoiceOver consumes the arrows and the data navigation looks broken even though it works.
- **NVDA / JAWS (Windows):** `role="application"` auto-engages forms/focus mode inside the chart, so keydown reaches Recharts; expect surrounding-content reading to behave like focus mode while focus is in the chart region.

This `role="application"` behavior comes from the library, not from you — don't add or remove it by hand.

### Tell VoiceOver users to turn QuickNav off

The QuickNav requirement above isn't just a tester's footnote — it's a real obstacle for VoiceOver users, and unlike JAWS and NVDA they get no automatic help. `role="application"` makes JAWS and NVDA switch into forms/focus mode on their own, so their arrow keys reach the chart with no action from the user. VoiceOver has no equivalent: it keeps consuming the arrow keys until the user manually turns QuickNav off, and nothing about the chart tells them that's what they need to do. Recharts' own maintainers acknowledge this and recommend telling users directly.

Surface that instruction as a visually-hidden note wired to the chart with `aria-describedby`, so VoiceOver announces it the moment focus lands on the chart region — exactly when the user needs it:

```tsx
<p id={`${id}-help`} className={styles.srOnly}>
  Interactive chart. Press the Left and Right arrow keys to move between data
  points; each point's values are announced. Using VoiceOver on a Mac, turn
  QuickNav off first (press the Left and Right arrow keys together) so the arrow
  keys reach the chart. The same data is in the table that follows.
</p>

<LineChart accessibilityLayer aria-label="Revenue by round" aria-describedby={`${id}-help`}>
  {/* … */}
</LineChart>
```

This note supplements the in-chart keyboard path — it does not replace the equivalent table. Some VoiceOver-and-browser combinations announce little or nothing from the chart even with QuickNav off, so the sibling table stays the guaranteed access path. That's why the instruction ends by pointing the user to "the table that follows" rather than promising the chart will read out every value.

Source: the Recharts accessibility wiki (`github.com/recharts/recharts/wiki/Recharts-and-accessibility`) and discussion #4662, both from the author of `accessibilityLayer`. They state: "If you're using VoiceOver on a Mac, you will need to turn QuickNav off in order to navigate our charts," and that because VoiceOver doesn't react to `role="application"` the way JAWS and NVDA do, "you'll need to provide documentation to your users to the effect of" that instruction.

## Custom tooltips: live region semantics

Recharts' default `<Tooltip>` includes built-in live-region semantics — as the user arrows through data points, the tooltip's content changes and is announced. When you replace it with a custom tooltip to match your design (passing your component via the `content` prop), you lose those semantics unless you wire them back. The custom tooltip will *render* the right text, but a screen reader won't announce updates.

The fix is to wrap the custom tooltip's container in a live region:

```tsx
import type { TooltipProps } from 'recharts';
import type { ValueType, NameType } from 'recharts/types/component/DefaultTooltipContent';

// Recharts injects `active`, `payload`, and `label` into the component you pass to the
// Tooltip `content` prop. (Recharts v3 renames this type to `TooltipContentProps`.)
const ChartTooltip = ({ active, payload, label }: TooltipProps<ValueType, NameType>) => (
  <div
    role="status"
    aria-live="assertive"
    className={active ? styles.tooltip : undefined}
  >
    {active && payload?.length && (
      <>
        <div className={styles.tooltipLabel}>{label}</div>
        <ul>
          {payload.map((entry) => (
            <li key={entry.dataKey}>
              {entry.name}: {entry.value}
            </li>
          ))}
        </ul>
      </>
    )}
  </div>
);
```

Then pass it to Recharts via the `content` prop:

```tsx
<Tooltip content={<ChartTooltip />} />
```

Two details that matter:

- **The live-region container is always rendered.** Only its children toggle with the `active` flag. This is the same principle from `patterns/live-regions.md` — the container must exist before the content changes so the screen reader is already watching it.
- **`aria-live="assertive"` rather than `role="status"`'s implicit polite.** Polite waits for a pause in announcements; assertive interrupts and announces immediately. For a tooltip whose update is triggered by the user's own arrow-key press, immediate is correct — each navigation should announce the new point's values without queuing behind previous ones.

The same principle — custom rendering may drop assistive-tech behavior built into a library's defaults — applies to custom legends. Recharts' legends are visual aids that duplicate information already in the equivalent table, so the custom legend's container can be `aria-hidden="true"`. Don't announce both.

## Color and series differentiation

Color is never the only signal distinguishing data series. Every series must have at least one additional differentiator — shape, dash pattern, position, direct labeling — so users with color vision deficiencies and users in grayscale modes can still tell the series apart.

For line charts (example uses Recharts; the same principle — combining color with at least one other visual attribute — applies to any chart library):

```tsx
<Line
  dataKey="teamA"
  stroke="var(--series-1)"
  strokeDasharray="0"             // solid
  dot={{ r: 4 }}                  // filled circle
/>
<Line
  dataKey="teamB"
  stroke="var(--series-2)"
  strokeDasharray="6 3"           // dashed
  dot={{ r: 4, fill: 'none' }}    // hollow circle
/>
<Line
  dataKey="teamC"
  stroke="var(--series-3)"
  strokeDasharray="2 2"           // dotted
  dot={<CustomSquareDot />}       // square
/>
```

For bar charts: pair color with a fill pattern (diagonal stripes, dots) or direct value labels on the bars. For scatter plots: pair color with shape (circle, triangle, square).

Test in grayscale (DevTools → Rendering → Emulate vision deficiency → Achromatopsia) — if every series is still distinguishable, the chart passes WCAG 1.4.1.

The legend should also reflect the secondary differentiator. A legend with only colored swatches doesn't help a grayscale user; a legend with colored swatches that match the line's dash pattern and dot shape does. (This applies whether the legend is visible to assistive tech or `aria-hidden="true"` — the principle is about sighted users in grayscale or with color vision deficiencies.)

## When the table is overkill — trend summaries

For charts where the *trend* matters more than exact values — gauges, sparklines, single-metric indicators — a full data table can be more than the user needs. A brief screen-reader-only summary sentence is often better:

```tsx
<>
  <h3 id={`${id}-title`}>Profit margin trend</h3>
  <figure aria-labelledby={`${id}-title`}>
    {/* …sparkline rendering… */}
  </figure>
  <p className={styles.srOnly}>
    Profit margin increased steadily from 8% in round 1 to 23% in round 5.
  </p>
</>
```

When data updates dynamically, the summary text should update too. For values that change frequently, see `patterns/live-regions.md` — the same threshold-and-debounce rules from the timer example apply (don't announce on every update; announce when the value crosses a meaningful boundary or when the user explicitly requests a refresh).

Use the trend-summary variant when:

- The chart's purpose is to show direction, not values.
- A full table would be longer than the visual it's replacing.
- The data points themselves aren't individually meaningful (a sparkline of 50 micro-bars).

Use a full table when:

- Users need to read specific values, not just the shape of the trend.
- The data has multiple series and the comparison between them matters.
- The chart represents a finite, manageable number of data points (rounds in a sim, teams, categories).

When in doubt, default to the table. A small overhead in reading time is better than missing data.

## Interactive chart controls

If the chart has interactive controls — a date-range selector, a filter, a series toggle — they live alongside the figure, not inside it:

```tsx
<>
  <h3 id={`${id}-title`}>Revenue by round</h3>

  <div className={styles.controls}>
    <Label htmlFor={`${id}-range`}>
      Date range
      <select id={`${id}-range`} value={range} onChange={handleRangeChange}>
        <option value="all">All rounds</option>
        <option value="recent">Recent 3 rounds</option>
      </select>
    </Label>
  </div>

  <figure aria-labelledby={`${id}-title`}>
    {/* …chart rendering driven by `range`… */}
  </figure>

  <table className={styles.srOnlyTable} aria-labelledby={`${id}-title`}>
    {/* …table rendering driven by `range`… */}
  </table>
</>
```

The controls update the same data source both the chart and the table render from. Screen-reader users see the filtered table just like sighted users see the filtered chart.

If the chart itself is meant to be interactive beyond data navigation (clicking a bar drills down, hovering shows additional context), those interactions cannot be the only way to access that information. The drill-down target needs a non-chart route (a link, a button, a table row); the contextual details need a non-hover route (the table, or a separate accessible disclosure). The chart's interactions are an enhancement for sighted users, not the primary access mechanism.

## Fallback: when the library has no keyboard navigation

If the charting library doesn't provide keyboard navigation of data points — and the SVG itself is just visual markup with no semantic structure — the two-paths approach doesn't work. There's no point exposing the SVG to assistive tech if it produces verbose, fragmented output instead of useful data.

In that case, fall back to the alternative pattern: `aria-hidden="true"` on the chart container, and rely entirely on the sr-only table for screen-reader access.

```tsx
<>
  <h3 id={`${id}-title`}>Revenue by round</h3>

  <figure aria-labelledby={`${id}-title`}>
    <div aria-hidden="true">
      {/* …chart rendering, no keyboard support available… */}
    </div>
  </figure>

  <table className={styles.srOnlyTable} aria-labelledby={`${id}-title`}>
    {/* …data… */}
  </table>
</>
```

When deciding which path applies: check the library's docs for keyboard-navigation or accessibility features. If present and they actually work (test with a screen reader before trusting marketing claims), use the two-paths approach. If absent, use the fallback. Patching `role` and `aria-label` onto raw SVG elements yourself almost never produces output worth the effort.

The composing-techniques framework for these hiding patterns is documented in `patterns/accessible-hiding.md`.

## Common mistakes

1. **Custom tooltip without live-region semantics.** Visual updates work; screen-reader announcements don't. Wrap the custom tooltip's container in `role="status"` with `aria-live="assertive"`, and keep the container mounted even when inactive.
2. **Putting the equivalent table inside the `<figure>`.** Causes NVDA in particular to read the entire figure contents at once. Keep the table as a sibling of the figure.
3. **`aria-hidden="true"` on a chart that has keyboard navigation.** Removes the working access path. Only hide the chart when the library has no keyboard support.
4. **Patching `role` and `aria-label` onto SVG elements by hand.** Produces verbose, fragmented screen-reader output. Either use the library's built-in accessibility features or hide the SVG and rely on the table.
5. **Using `display: none` or `visibility: hidden` to hide the equivalent table.** Both hide from screen readers too. Use the `clip` + `position: absolute` CSS pattern.
6. **Putting the alternative in an `alt` attribute or `aria-label`.** "Line chart showing revenue from $50k to $120k" is a description, not navigable data. Use a real table.
7. **Distinguishing series by color alone.** Add a secondary differentiator (dash pattern, shape, position).
8. **A legend that only uses color** when the legend is visible to assistive tech. Even when `aria-hidden="true"`, the visual legend should match the chart's secondary differentiators for sighted grayscale users.
9. **Tooltips as the only way to see exact values for screen-reader users.** When the tooltip isn't wired as a live region, the table is the only access path; make sure all values are in it.
10. **Generating the equivalent table only on demand** (e.g., clicking a "view as table" toggle). The table must be in the DOM at all times for screen readers to find it. A toggle to *visually* reveal the same table for sighted users is fine.
11. **Forgetting to update the equivalent when the chart updates.** If a control filters the chart, the table must filter too. Drive both from the same data source.
12. **A chart without an accessible name.** Either a `<figcaption>` inside the figure, an external heading referenced via `aria-labelledby`, or an `aria-label` directly on the figure. Some name must exist.
13. **Assuming VoiceOver users can navigate the chart without being told.** JAWS and NVDA switch modes automatically on `role="application"`; VoiceOver doesn't, so the user must turn QuickNav off themselves and has no way to know that. Add a visually-hidden, `aria-describedby`-wired instruction — and keep the equivalent table as the guaranteed access path.

## Testing checklist

In addition to the universal checklist in SKILL.md:

- [ ] With a screen reader, navigate to the chart's heading. Is it announced clearly?
- [ ] If the library has keyboard navigation: tab to the chart (a single stop), then arrow-key through its data points. **On macOS, turn VoiceOver QuickNav off first** (Left + Right arrow together) or the arrows won't reach the chart. Does a live-region announcement fire on each move? Are values announced for the current point?
- [ ] With VoiceOver, when focus lands on the chart, is the usage instruction (turn QuickNav off, use arrow keys) announced as part of the chart's description? It should arrive before the user starts pressing keys, not after they've given up.
- [ ] Navigate past the chart figure. Does the equivalent table follow as a separate, navigable region?
- [ ] In the equivalent table: are column headers announced? Are row headers (first column with `scope="row"`) announced? Can a user understand each data point's full context?
- [ ] In DevTools → Rendering → Emulate vision deficiency → Achromatopsia, can you still distinguish every series? Does the legend remain useful?
- [ ] If the chart has interactive controls: are they reachable by keyboard? Do they update the equivalent table alongside the chart?
- [ ] If the chart updates dynamically: does the equivalent update with it? For frequently-updating values, are announcements threshold-gated to avoid spam?
- [ ] If using a custom tooltip: is its container always rendered? Does the announcement actually fire when the value changes (test by arrow-keying with a screen reader on)?
- [ ] At 200% browser zoom, is the chart still legible? Is the heading still visible?
