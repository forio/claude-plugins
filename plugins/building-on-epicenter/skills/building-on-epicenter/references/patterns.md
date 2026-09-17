# Architectural patterns and API reference

Reusable across sims. Adapt rather than copy verbatim — check adapter signatures against the installed `epicenter-libs` version.

## Contents

- [First run: participant before facilitator](#first-run-a-participant-logs-in-before-any-facilitator)
- [Shared state via Vaults](#shared-state-via-vaults)
- [Reset game](#reset-game)
- [Auto-assign participants on initialize](#auto-assign-participants-on-initialize)
- [CSV export](#csv-export)
- [Adapter reference](#adapter-reference)
- [Identifier glossary](#identifier-glossary)

## First run: a participant logs in before any facilitator

On a fresh group no episode exists until a facilitator's first login auto-creates one (`EpisodeQuery.current` does this for the FACILITATOR role). A participant who logs in first gets a deliberate `Fault` 404 ("No episode found", retries disabled) — and with no handling, that lands in the error boundary looking like a broken app. This *will* happen: to the builder testing with a participant account, and later to real students who click the link early.

Treat the 404 as a state, not an error:

```tsx
const episodeQ = useQuery(EpisodeQuery.current({ session }));
const noSessionYet =
  episodeQ.error instanceof Fault && episodeQ.error.status === 404;

if (noSessionYet) {
  return <WaitingForSession onCheckAgain={() => episodeQ.refetch()} />;
}
```

The waiting screen is a designed view, not an apology: sim-branded, i18n strings, one line of copy in the sim's vocabulary ("Your instructor hasn't opened the market yet"), and a "check again" button.

Recovery is automatic through the same group-channel wiring the Reset pattern uses — episode creation pushes on the group channel, so the handler just invalidates:

```ts
queryClient.invalidateQueries({ queryKey: ['episode', 'current'] });
```

When the facilitator logs in, waiting players land in the game without refreshing. The group channel is group-scoped, so this subscription works before any episode exists — mount it in the outer layout as usual.

Caveat: if the group lacks `allowChannel`, the push never arrives — which is why the waiting screen keeps the manual "check again" button rather than relying on the channel alone.

Don't "fix" this by auto-creating the episode on participant login: creation is role-gated, two early participants would race, and it steals the facilitator's chance to configure before players pour in.

## Shared state via Vaults

Vaults hold state that every user must see but that doesn't belong to any single model run: facilitator-controlled round locks, global config, progression gates, announcements.

**When to use a Vault instead of model state:**

- One shared run exists and the facilitator can call operations on it → model state is fine.
- Multiple independent runs exist (single-player, or many worlds) and the facilitator needs one setting to reach all of them → Vault. The facilitator writes it; each participant's frontend reads it to gate behavior.
- The facilitator has no run, which is the normal case → Vault is the only option.

**Write:**

```ts
await vaultAdapter.define({
  name: 'facilitator-config',
  scopeBoundary: SCOPE_BOUNDARY.EPISODE,
  scopeKey: episodeKey,
  data: { rounds_unlocked: 3, announcements: [] },
});
```

**Read** — with the 404 handling you will always need, because on a fresh episode the vault doesn't exist until something writes to it:

```ts
const readVault = async (name: string, scopeKey: string) => {
  try {
    return await vaultAdapter.withScope({
      name,
      scopeBoundary: SCOPE_BOUNDARY.EPISODE,
      scopeKey,
    });
  } catch (e) {
    if (e instanceof Fault && e.status === 404) {
      return { data: DEFAULT_VALUES };
    }
    throw e;
  }
};
```

Prefer `withScope()` over `byName()`: `withScope` takes the same `scopeBoundary` + `scopeKey` you passed to `define()`, while `byName` takes name strings. Mixing them 404s in a way that looks like missing data rather than a wrong call.

## Reset game

Facilitator clicks Reset → create a new episode (plus a new world for multiplayer) → the group channel push notifies every client → players see a modal and land on a fresh game.

```ts
const handleReset = async () => {
  const newEpisode = await EpisodeQuery.push(session.groupName!);
  // Multiplayer only:
  // await worldAdapter.create({
  //   groupName: session.groupName,
  //   episodeName: newEpisode.name,
  //   allowChannel: true,
  // });
  queryClient.invalidateQueries(EpisodeQuery.current({ session }));
  queryClient.invalidateQueries({ queryKey: ['world'] });
  queryClient.invalidateQueries({ queryKey: ['run'] });
};
```

On the player side, handle the `episode` push in the group-channel handler: open a "the facilitator reset the game" dialog and `removeQueries` on `['run']` and `['world']`.

This is also the mechanism for picking up new model code — see `references/deployment.md`.

## Auto-assign participants on initialize

Make the facilitator's setup one button. When they initialize, assign every active participant in the group to the world:

```ts
const participantUserKeys = members
  .filter((m) => m.role?.toUpperCase() === 'PARTICIPANT' && m.available !== false)
  .map((m) => m.user.userKey);

await worldAdapter.editAssignments(
  { [world.worldKey]: participantUserKeys.map((userKey) => ({ userKey })) },
  { groupName, episodeName, objective: 'MAXIMUM' },
);
```

Then call the model's initialize and assignment operations.

Worlds require the project's multiplayer setting to be on (`multiPlayerEnabled`) — check that before debugging assignment. Note `objective`. With the default `MINIMUM`, assignment silently assigns **zero** users when worlds have no personae defined. Either ensure a default persona exists at project level and keep the default, or pass `MAXIMUM` explicitly. Silent zero-assignment presents as "nobody can see the game," which is a miserable thing to debug during a live session.

## CSV export

Facilitators routinely want "download everything." Build it in the model so the data is authoritative:

```python
def export_data_csv(user_key):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(['col1', 'col2'])
    for row in data:
        writer.writerow([...])
    return buf.getvalue()
```

```ts
const csv = await exportCsv.mutateAsync({ runKey, userKey });
const blob = new Blob([csv], { type: 'text/csv' });
const url = URL.createObjectURL(blob);
const a = document.createElement('a');
a.href = url;
a.download = `export-${new Date().toISOString().slice(0, 10)}.csv`;
a.click();
URL.revokeObjectURL(url);
```

## Adapter reference

| Adapter | Purpose |
| --- | --- |
| `authAdapter` | Login, logout, session, regenerate, password reset |
| `groupAdapter` | Group and member lookup (`.get({ augment: 'MEMBERS' })`) |
| `episodeAdapter` | Episode CRUD; create a new one to reset |
| `worldAdapter` | World CRUD and assignment (`create`, `get`, `editAssignments`, `selfAssign`). Multiplayer only. |
| `runAdapter` | Operations and state reads (`operation`, `getVariables`, `retrieveFromWorld`, `query`, `create`) |
| `vaultAdapter` | Scoped key-value storage (`define`, `withScope`, `byName`) |
| `chatAdapter` | Group/world-scoped messaging |
| `leaderboardAdapter` | Cross-cohort rankings |
| `Channel` / `PUSH_CATEGORY` | Real-time push subscription |
| `config` | Account/project/host setup; `isLocal()` for dev detection |
| `errorManager` | Structured error handlers |
| `Fault` | Error class with `status`, `message`, `information.code` |
| `Router` | Low-level request builder, used by the deploy CLI |

Constants you'll reach for most:

```ts
import { PUSH_CATEGORY, SCOPE_BOUNDARY, ROLE } from 'epicenter-libs';
// PUSH_CATEGORY: RUN, GROUP, CHAT, …
// SCOPE_BOUNDARY: WORLD, EPISODE, GROUP, …
// ROLE: FACILITATOR, PARTICIPANT, … (compare API values via .toUpperCase())
```

### Chat permissions are role-based

`chatAdapter` permits are role-based, not per-user. `PARTICIPANT/PARTICIPANT` means any participant within the chat's scope can read and write any chat in it. The team-to-team privacy the UI implies is enforced only by your room-naming convention, not by the platform.

For most sims that's acceptable — say so rather than implying privacy you don't have. If the sim genuinely requires private negotiation, route messages through the model instead.

Also: `chatAdapter.create` races. If two participants create the same room simultaneously, one fails. Catch the `Fault` and re-query.

## Identifier glossary

Epicenter uses several identifiers for the same entities, and passing the wrong one usually produces a silent 404 rather than a type error.

| Identifier | What it is | Where you get it | Where it goes |
| --- | --- | --- | --- |
| `episodeKey` | Episode UUID | `episode.episodeKey` | `vaultAdapter.withScope({ scopeKey })`, run query filters |
| `episodeName` | Human-readable name | `episode.name` | `vaultAdapter.byName`, `worldAdapter.create` |
| `worldKey` | World UUID | `world.worldKey` | `worldAdapter.editAssignments`, channel scope |
| `runKey` | Run UUID | `run.runKey` | `runAdapter.operation`, `getVariables` |
| `userKey` | User UUID | `session.userKey`, `member.user.userKey` | run presets (`creator`), assignment calls |
| `groupName` | Human-readable group name | `session.groupName` | episode/world/group calls |
| `groupKey` | Group UUID | `session.groupKey` | group-scoped channels |
| `scopeKey` | Whichever UUID matches `scopeBoundary` | episode, world, or group key | `vaultAdapter.define` / `withScope` |

The recurring mistake is passing a UUID where a name string belongs, or the reverse. `withScope` takes keys; `byName` takes names. When in doubt, use `withScope`.
