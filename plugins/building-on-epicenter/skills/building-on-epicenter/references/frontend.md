# The frontend

You own all of this. The person you're building for should never have to make a decision from this file.

**Use the Frontend Design skill for visual work.** If it isn't active in this session, invoke it; if it isn't installed, install it. It governs layout, typography, and visual quality. This file covers structure only.

## Contents

- [What the scaffold gives you](#what-the-scaffold-gives-you)
- [Verify before you author](#verify-before-you-author)
- [File layout](#file-layout)
- [Query patterns](#query-patterns)
- [Real-time push](#real-time-push)
- [Auth and sessions](#auth-and-sessions)
- [Theming](#theming)
- [Internationalization](#internationalization)

## What the scaffold gives you

The scaffold is `https://github.com/forio/dev-base-build` — same repo for every sim, branch chosen per sim shape (see SKILL.md).

Read `package.json` for the authoritative stack list — versions move. As of this writing the scaffold is built on:

- **React 19** + **Vite 7** (`@vitejs/plugin-react-swc`), TypeScript
- **react-router 7** with `createHashRouter` — hash routing, because the app is served from a project subpath
- **TanStack Query 5** for all reads and mutations
- **Jotai** for client state, with a shared `store`
- **epicenter-libs v3** — the adapter layer over the REST API
- **Radix UI primitives** + **class-variance-authority** (`cva`) + **CSS Modules / Sass** for components
- **i18next** + **react-i18next** with a build-time loader
- **recharts** for charts, **lucide-react** for icons
- Node version pinned in `.nvmrc`

Two things worth knowing because they surprise people:

- The dev server runs on **port 8888**, not Vite's default.
- `npm run build` outputs to **`public/`**, not `dist/`, and `base` is `'./'` so the bundle works from a project subpath. Don't "fix" either.

Don't swap out stack pieces without a strong reason. In particular, don't add a second styling system alongside CSS Modules + `cva`.

## Verify before you author

Before writing components, run `npm run typecheck` (`tsc -b`) and `npm run lint` and get them clean. A read-through is not a substitute — type errors, broken imports, and readonly-vs-mutable mismatches are exactly what reading misses, every time. Re-run after changes.

Then read these, because they encode conventions you should follow rather than reinvent:

- `src/main.tsx` — router tree, error handlers, i18n init, local-mode config
- `src/query/` — the existing query modules, especially `auth`, `episode`, `run`, `channel`
- `src/components/ui/` — the component primitives and how `cva` variants are declared

## File layout

```
src/
├── assets/lang/<lang>/<namespace>.json   # translation strings
├── components/
│   └── ui/                # primitives: Card, Button, Dialog… (Radix + cva)
├── layouts/               # route guards, error boundary
├── query/
│   ├── run.ts             # MODEL filename + Variables type
│   ├── <domain>.ts        # one mutation hook per model operation
│   └── channel.ts         # useChannel / useChannelEffect
├── routes/
│   ├── login/
│   ├── logout/
│   ├── facilitator/       # reads participant runs + manages Vaults
│   └── play/
│       ├── play.tsx       # PlayerShell: channel subscriptions live here
│       ├── index/         # phase/tab switcher
│       └── views/         # one component per phase
├── styles/tokens.scss     # palette and design tokens
└── types/                 # TS types mirroring model state exactly
```

Keep your additions in this shape. Types mirror the model's serialized state exactly — if the model emits `{"teams": [...]}`, so does the type.

## Query patterns

**Reads.** `queryOptions` objects returned from per-domain modules, consumed with `useQuery` / `useSuspenseQuery`. Two rules the scaffold follows and you should too:

1. Every variable the `queryFn` depends on goes in the `queryKey`. Otherwise a change in a dependency silently reuses a stale cache entry.
2. Order key parts broad → narrow (`['run', 'per-user', episodeKey, userKey]`) so you can invalidate coarse slices without evicting unrelated children.

**`staleTime: Infinity` is used throughout.** Nothing refetches on its own. Every mutation that changes data must `invalidateQueries` explicitly — verify this in any new hook you add, because forgetting it produces a UI that looks frozen with no error.

**Mutations.** Factory pattern: one base hook per operation shape, then typed wrappers.

```ts
const useOperation = <TArgs extends unknown[]>(name: string) => {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ runKey, args }: { runKey: string; args: TArgs }) =>
      runAdapter.operation(runKey, name, args),
    onSuccess: (_, { runKey }) =>
      qc.invalidateQueries(RunQuery.variables({ runKey })),
  });
};
```

**Conditional queries.** `queryOptions` evaluate eagerly even with `enabled: false`, so a query depending on possibly-undefined data must be built conditionally:

```ts
const q = condition ? RealQuery({ data: data! }) : null;
useQuery({ ...q, enabled: !!q, queryKey: q?.queryKey ?? ['none'] });
```

## Real-time push

Subscribe in the shell, never in leaf components — channels are expensive to set up and tear down, and a subscription in a component that unmounts on tab change will thrash.

| Channel | Scope | Fires on |
| --- | --- | --- |
| `PUSH_CATEGORY.RUN` | WORLD (multiplayer) or EPISODE (single-player) | any operation completing anywhere in the run |
| `PUSH_CATEGORY.GROUP` | GROUP | episode changes, assignment changes — use for "facilitator reset the game" |
| `PUSH_CATEGORY.CHAT` | WORLD | every chat message; narrow invalidation by inspecting `room` / `chatKey` |

Where to mount: the player shell's outer layout has the session but not the world; the inner component has the world. Subscribe world-scoped channels (RUN, CHAT) where world is available, group-scoped channels in the outer layout. Single-player sims without worlds subscribe the run channel in the outer layout using episode scope.

**Always null-check pushed variables before writing to the cache.** A `null` push — from an operation that returned nothing — will otherwise blank the cache and crash consumers:

```ts
if (variables != null) {
  queryClient.setQueryData(queryKey, { state: variables });
}
```

Group channels require `allowChannel: true` on the group. The project setting `allowChannelGroupDefault: true` makes new groups get it automatically; otherwise it has to be set per group. Push Channel must also be enabled at the project level.

## Auth and sessions

`authAdapter.login` takes **`handle`** as the identifier — not `userName`, not `email`.

Login can return `multipleGroups: true`, meaning the user belongs to several groups and you must fetch the list, let them choose, and re-submit with a `groupKey`. The scaffold implements this; don't strip it.

The scaffold also handles session expiry: `AUTHENTICATION_EXPIRED` and `AUTHENTICATION_INVALIDATED` are caught by an `errorManager` handler that regenerates the session and transparently retries the failed query. Don't rebuild this, and don't add competing retry logic that fights it.

Role values come back from the API **lowercase** (`'participant'`, `'facilitator'`) even though the enum declares them uppercase. Always compare case-insensitively:

```ts
members.filter((m) => m.role?.toUpperCase() === 'PARTICIPANT');
```

## Theming

**Visual direction comes from `references/visual-design.md`** — the Forio house style, or the client's brand when supplied. The scaffold's shipped look is a placeholder, not a choice; replacing the tokens is part of the build.

Palette and tokens live in `src/styles/tokens.scss` as CSS custom properties. Reference them from module SCSS; don't hardcode hex values in components.

Component variants use `cva`. Keep *layout* (flex, grid) in the base class and reserve variants for visual state (intent, size, emphasis). If a component accepts `asChild`, forward `className` to `Slot`.

Be aware that `Card` and similar primitives ship with light backgrounds hardcoded to a token (`--color-white`). If your sim has colored panels, either restyle the primitive or use plain elements at the route level — don't fight it with overrides scattered across views.

## Internationalization

The scaffold has a working i18n setup, and bypassing it is a real cost: hardcoded strings can't be themed per client, can't be handed to a translator, and break the pattern every other view follows.

Strings live in `src/assets/lang/<language>/<namespace>.json`, loaded at build time. Namespaces resolve from the relative path, and `common` is the default.

Use the `Lang` component in JSX:

```tsx
import { Lang } from '~/components/lang';

<Lang>sim_title</Lang>                        // default namespace
<Lang ns="error">not_found</Lang>             // explicit namespace
<Lang ns="password-reset" d={{ handle }}>     // interpolation
  no_account
</Lang>
```

Props: `children` is the key, `ns` the namespace, `d` an interpolation dictionary, `kp` a key prefix for nested keys. For strings containing markup, use `Trans` from `react-i18next` with a `components` map.

Add your sim's strings as a new namespace rather than dumping everything into `common`.

## Charts

Use **recharts** — it ships with the scaffold. Never add a second charting library alongside it. The `consensus` branch is the working example (`src/routes/play/index/report-chart/`); lift structure from there, with the interpolation caveat below.

### When to chart at all

A chart earns its place when the *shape* of the data matters — a trend, a comparison, a distribution. Don't chart:

- a single current value — render a large number with a label
- exact figures a facilitator will read aloud or compare precisely — use a table
- fewer than three data points — there's no shape yet (but see the empty state below once rounds will accumulate)

### Which chart for which sim data

| Data | Chart |
| --- | --- |
| One value over rounds (score, price, inventory) | Line |
| Several teams' values over rounds | Multi-series line, one token color per team; beyond ~5 series, switch to small multiples (one mini-chart per team — see `small-multiples.tsx` on `consensus`) |
| Snapshot across teams, current round | Bar |
| Composition or share of a total | Stacked bar — prefer it over a pie |
| Distribution of a decision across participants | Histogram (bar) |
| Cumulative anything | Line |

Rounds and time go on the x-axis, always.

### Conventions (the `consensus` branch demonstrates all of these)

- **Straight segments: `type="linear"`.** Never `monotone`, `natural`, or `basis`. A round is a discrete event; spline smoothing draws values between rounds that never existed, which on a facilitator dashboard misreports what happened. This is the one place *not* to copy `consensus` — its charts use `monotone`; take the wiring, change the interpolation. (recharts docs and most tutorials also use `monotone`, so it's the default you'll reach for unprompted.)
- **One entity → color map, defined once.** A team keeps the same token color in every chart, the legend, and anywhere else it appears. Scattered per-chart color choices are how Team Red ends up blue on the next screen.
- **Colors from design tokens** (`var(--...)`), never recharts defaults. The series palette itself is defined in `references/visual-design.md`.
- **`isAnimationActive={false}` on any chart fed by push updates.** Live dashboards re-animate on every push, which reads as flicker.
- **`ResponsiveContainer` gets an explicit height** (`height={320}`). With a percentage height in an unsized parent it silently renders zero-height — a "missing" chart with no error.
- **Axis labels, units, and legend text go through i18n** like every other string.
- **Before the first round completes, render axes with no data** — an empty chart with labeled axes tells the facilitator the dashboard works; a blank panel or spinner tells them nothing.

### Placement

A chart used by one view is colocated with its route, which is the scaffold's own convention. A chart both the facilitator and players render goes in `src/components/charts/` and takes its data as props — the facilitator aggregating across runs and a player showing their own run should differ in the query, not in the chart.

## Type friction

TypeScript types in `epicenter-libs` sometimes lag the runtime — `presets` on `ExecutionContext` and a few adapter return shapes are the usual offenders. Expect one or two `@ts-expect-error` comments. Always say why in a comment; a bare suppression is indistinguishable from a mistake six months later.

When a type is unclear, read `node_modules/epicenter-libs/dist/types/adapters/*.d.ts` rather than guessing.
