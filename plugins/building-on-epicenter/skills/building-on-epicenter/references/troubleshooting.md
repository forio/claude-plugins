# Troubleshooting

Organized by symptom, because that's what you have when something breaks.

**These are things to check, not facts to trust.** The scaffold is actively maintained, and several entries here describe problems that may already be fixed on the branch you cloned. Hunting for a workaround that no longer exists wastes as much time as the original bug.

Run the audit script first — `scripts/audit_scaffold.py`, resolved against this skill's own directory:

```bash
python3 <skill-dir>/scripts/audit_scaffold.py <project-root>
```

It checks the scaffold-specific entries below against your actual checkout and tells you which are live and which are already fixed. Use this file for the ones it can't check — anything involving platform behavior, the API, or your own code.

## Contents

- [The app points at the wrong server](#the-app-points-at-the-wrong-server)
- [NameError on load](#nameerror-when-the-run-initializes)
- [Model changes have no effect](#model-changes-have-no-effect)
- [The UI looks frozen](#the-ui-looks-frozen-after-an-action)
- [State goes blank or null](#state-goes-blank-or-null)
- [Nobody is assigned to the game](#nobody-can-see-the-game)
- [Participant errors before any facilitator has logged in](#a-participant-who-logs-in-first-sees-an-error)
- [Facilitator dashboard shows zeros/NaN](#the-facilitator-dashboard-shows-zeros-or-nan)
- [Excel sim starts at the wrong step or year](#the-sim-starts-at-the-wrong-step-or-year-excel)
- [Vault reads 404](#vault-reads-404)
- [Push updates never arrive](#push-updates-never-arrive)
- [Role checks never match](#role-checks-never-match)
- [Login fails with valid credentials](#login-fails-with-valid-credentials)
- [Styling fights you](#styling-fights-you)
- [Scrolling is clipped](#content-is-clipped-instead-of-scrolling)

## The app points at the wrong server

Symptoms look like auth or permission failures: login rejects valid credentials, or the project appears empty.

The committed `.env` carries another project's values, including a sandbox API host. Remove the API host line unless the person explicitly named a non-default host, and replace the account and project slugs. Then check `src/main.tsx` — if the local-mode block assigns `config.apiHost` unconditionally, an absent variable sets it to `undefined` and breaks local dev. Guard it:

```ts
if (import.meta.env.VITE_DEV_API_HOST) {
  config.apiHost = import.meta.env.VITE_DEV_API_HOST;
}
```

In production the block is skipped entirely and the host resolves from the serving URL.

## NameError when the run initializes

`NameError: name 'state' is not defined`, or the same for `creator`.

Every variable Epicenter reads or sets must exist as a module-level global in `model.py`. See `references/model-contract.md`.

## Model changes have no effect

You deployed new model code, the behavior is unchanged.

Existing runs execute the model code they were created with. Start a **new episode** after deploying model changes. This is the most common false "the deploy failed" report — see `references/deployment.md`.

## The UI looks frozen after an action

An operation succeeds but nothing updates.

`staleTime: Infinity` is used throughout the scaffold, so nothing refetches on its own. Every mutation must `invalidateQueries` explicitly. Check the mutation hook you added most recently.

## State goes blank or null

Values render empty, or a consumer crashes reading a property of null.

Two likely causes:

1. **An operation returned nothing.** Epicenter pushes `null` to channel subscribers, and a handler doing `setQueryData(key, { state: variables })` without a null check blanks the cache. Fix both ends: return state from every operation, and null-check before writing to the cache.
2. **Pickled state reaching the client.** If the model ships `jsonpickle`-encoded state for the frontend to decode, reference de-duplication (`py/id`, `py/ref`) makes fields silently blank. Serialize to plain JSON in the model.

## Nobody can see the game

The facilitator initializes, participants see nothing.

`worldAdapter.editAssignments` with the default `objective: 'MINIMUM'` assigns **zero** users when worlds have no personae defined. Either add a default persona at project level (role `player`, min 0, max ≥ player count) or pass `objective: 'MAXIMUM'`.

Persona definition at project level is required for any world assignment. The separate "allow users to self-assign to worlds" setting is unrelated and not needed for facilitator-driven assignment.

## The facilitator dashboard shows zeros or NaN

Real values exist in the game, but the facilitator's aggregate view reports `0` or `NaN`.

This one deserves extra suspicion because it fails *plausibly*: a dashboard of zeros looks like a game that hasn't started, not like a broken read, so a facilitator mid-session won't know the numbers are wrong. First establish scope — **are the player views correct at the same moment?** If players are also wrong, it's a model serialization problem, not a facilitator-read problem.

If only the facilitator is wrong, check in order:

1. **The variable was never persisted.** The facilitator reads across cold runs via `REANIMATE`, which only sees persisted variables — `Epicenter.record()` in Python, context-file declarations for other model types. An unpersisted variable doesn't error; it reads as nothing, and downstream arithmetic turns nothing into `0` or `NaN`.
2. **Wrong ritual** — `REVIVE` against cold runs, or `REANIMATE` against a variable that isn't persisted.
3. **Field path doesn't match the payload.** The TypeScript type is a guess that resolves `undefined` at runtime; `undefined` in arithmetic is `NaN`. Check against a real payload from a deployed run, not against the type.
4. **Aggregating over uninitialized runs.** Sums and averages across participants where some runs exist but were never initialized get dragged to zero silently — filter to initialized runs first.
5. **A `?? 0` in the wrong place.** A fallback that papers over one of the above turns a detectable failure into a confident wrong number. Fallbacks belong at render, not in the aggregation.

## A participant who logs in first sees an error

On a fresh group, no episode exists until a facilitator's first login creates one. A participant logging in before that gets a deliberate `Fault` 404 from `EpisodeQuery.current` — if the player shell doesn't handle it, it surfaces as a broken-looking error page.

This is a missing state, not a bug in the platform: render a "session hasn't started" view on that 404 and recover via the group channel. Full pattern in `references/patterns.md` ("First run"). Don't auto-create episodes from the participant side.

## The sim starts at the wrong step or year (Excel)

A stepped Excel sim opens at the wrong point in its history — the step counter, year, or history length doesn't match the workbook.

Check in order:

1. **The context file's name.** The platform derives it by replacing the model file's extension: `model.xlsx` → `model.ctx2`. A file named `model.xlsx.ctx2` or anything else is never probed — the sim silently runs on a default context with no persistence at all, which makes this the first check, not the last. The platform's own check: `POST .../context/verify` reads every declared variable on an ephemeral run.
2. **`Step`/`Time` (or the workbook's equivalents) are declared with `save: true`** in the context file. An undeclared range isn't persisted across steps and reads back empty, which downstream code turns into a default.
3. **The range actually exists in the workbook** under exactly that name — inspect the defined names read-only and compare against the integration manifest.

This is the wrong-step sibling of the facilitator-zeros entry: persistence mistakes on this platform don't error, they produce plausible wrong values.

## Vault reads 404

On a fresh episode the vault doesn't exist until something writes to it, so the first read fails.

Wrap vault reads in try/catch and return defaults on 404 — pattern in `references/patterns.md`.

Also check you're using the right accessor: `withScope()` takes `scopeBoundary` + `scopeKey` (UUIDs); `byName()` takes name strings. Swapping them 404s silently.

## Push updates never arrive

Real-time updates don't propagate; everything works on refresh.

Check in order:

1. Push Channel enabled on the project (`channelEnabled`).
2. The group has `allowChannel: true`. The project setting `allowChannelGroupDefault: true` makes new groups get it; existing groups may not. (The complete settings list lives in `references/deployment.md`.)
3. The subscription is mounted in the shell, not in a component that unmounts on navigation.
4. Scope matches the sim shape: WORLD for multiplayer runs, EPISODE for single-player, GROUP for episode/assignment pushes.
5. The operation returns something — a `null` return pushes nothing useful.

## Role checks never match

A filter on role returns empty even though members have that role.

Role values arrive from the API lowercase (`'participant'`) despite the enum declaring them uppercase. Compare with `.toUpperCase()`.

## Login fails with valid credentials

`authAdapter.login` expects `handle` — not `userName`, not `email`.

If login returns `multipleGroups: true`, that isn't a failure: the user belongs to several groups and you must fetch the list, let them pick, and re-submit with a `groupKey`.

If sessions drop mid-play, check that you haven't added retry logic competing with the scaffold's `errorManager` handler for `AUTHENTICATION_EXPIRED` / `AUTHENTICATION_INVALIDATED`.

## Styling fights you

Panels come out white when they should be colored.

`Card` and similar primitives hardcode a light background token. Restyle the primitive or use plain elements at the route level rather than scattering overrides through views.

If you're adding variants, use `cva` with structural CSS in the base class and visual state in variants. Don't introduce a second styling system.

## Content is clipped instead of scrolling

Check the player shell's `.main` style for `overflow-y`. Recent versions set `auto`; older ones set `hidden` for a fixed-layout sim. Confirm which you have before changing it.

## Type errors you can't resolve

`epicenter-libs` types occasionally lag the runtime — `presets` on `ExecutionContext` and some adapter return shapes especially. Read `node_modules/epicenter-libs/dist/types/adapters/*.d.ts` for the real shape. If you need `@ts-expect-error`, comment why.

## Python module imports fail on the platform

Legacy models importing flat (`from team import setup_teams`) or loading files by relative path depend on a working directory that differs at runtime. Handle it in the wrapper with `sys.path` / `os.chdir`, and test by importing `model.py` from a different working directory.

## Nothing here matches

Get the actual error text. `runAdapter.operation` rejects with a `Fault` carrying `status`, `message`, and `information.code`; for model-side failures the Python error comes through in `message`. Surface it rather than swallowing it.

Check the real contract for the endpoint involved with the Encyclopedia tools (`encyclopedia_services`, then `encyclopedia_operations`, then `encyclopedia_read`) rather than guessing at shapes, and read what the client actually sends with `library_grep` / `library_read`. Only if they're unavailable, fall back to the `epicenter-libs` types above.
