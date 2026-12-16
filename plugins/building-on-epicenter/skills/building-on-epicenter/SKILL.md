---
name: building-on-epicenter
description: End-to-end playbook for building multiplayer or single-player simulations and serious games on the Forio Epicenter platform. Covers sim architecture decisions (worlds, episodes, runs, vaults, channels, rituals), the Python model contract, the React/TypeScript/Vite scaffold, facilitator and player UIs, real-time push, chat, leaderboards, deployment, and end-of-game flows. Use this whenever someone wants to build, scaffold, or create an Epicenter simulation or learning game, turn a Python or Excel model into a multiplayer web app, set up a facilitator dashboard, wire run/group/chat channels, deploy a sim to a project, or work through a full build from model to playtest — even if they only describe the gameplay ("teams trade coffee beans over five rounds") and never mention the technology.
---

# Building Simulations on Forio Epicenter

You are reading this because someone wants a working simulation on Forio Epicenter. Usually they are not a developer. They describe the sim; you make every technical decision and surface only the things a human has to do, at the moment they have to do it.

## The one rule that prevents most failures

**Read the code you are working in before you trust anything about it — including this skill.**

The scaffold moves. Branches differ from each other. Advice that was true six months ago is now wrong in specific, silent ways. This skill tells you *what to look for and why it matters*; the checkout in front of you is the authority on *what is currently there*.

Concretely: after cloning, run the audit script bundled with this skill. It lives at `scripts/audit_scaffold.py` **relative to this SKILL.md file**, not relative to the project you're working in — resolve it against the skill's own directory, since installed skills are served from a cache path.

```bash
python3 <skill-dir>/scripts/audit_scaffold.py <path-to-project-root>
```

It reports the real branch and script names, the actual stack versions, where the build output goes, every inherited `.env` value, and each known trouble spot checked against *this* checkout — including which ones are already fixed. Read-only, stdlib-only, no install step.

Prefer it over reading the files yourself: it is deterministic, it costs a fraction of the context, and it tells you when a workaround is unnecessary. Anything it marks `<--` needs a decision before you author code. Anything it reports as fixed or absent needs no action — do not go hunting for a workaround that isn't there.

Read source directly when the script surfaces something it can't resolve, or when you need a convention it doesn't cover (`src/query/` for query shape, `src/components/ui/` for how `cva` variants are declared).

**Epicenter API questions go to the Encyclopedia first.** This plugin ships Forio's Epicenter Developer Reference MCP server (`epicenter-developer-reference`, no sign-in), whose tools serve the REST contracts Epicenter publishes on forio.com and the source of `epicenter-libs`. Use them for any question about API shapes, privileges, or behavior — before reading `epicenter-libs` types, and instead of guessing. They reflect the published platform; this skill does not.

- **What does an endpoint accept or return?** `encyclopedia_services` to find the service for the API version, `encyclopedia_operations` to find the exact `METHOD path`, then `encyclopedia_read` on that entry for parameters, request body, responses, and required privileges. For a field defined through a `$ref`, look in the result's `refs` or read that pointer.
- **What does an `epicenter-libs` call actually send?** `library_grep` to find the adapter method, `library_read` to read its implementation. Pin to the release in the project's `package.json`; if you start from `latest`, use the returned `source.commit` for follow-up reads.

If a list result is incomplete, follow `next` and check `omitted` before concluding something doesn't exist. If an `epicenter-developer-reference` skill is also present, follow it for the details.

The same tools may also be in the session from the Forio Epicenter Developer Reference connector or a separately installed `epicenter-developer-reference` plugin, under a different prefix. Any copy is fine — pick one and don't query the same thing twice.

If the tools aren't in the session at all (for example, this skill was uploaded to claude.ai without the connector), or the server can't be reached, don't block on it: fall back to `epicenter-libs` types in `node_modules/epicenter-libs/dist/types/adapters/*.d.ts` and the docs at https://docs.forio.com/epicenter, and treat what you find there as less certain than a published contract.

## Working with the person

### Which folder — never assume

Before any other work, establish where this sim lives. Two rules:

- **Never build inside or on top of an existing sim without being told to.** If the working directory is — or sits next to — a directory that looks like a sim project (an `epicenter-libs` dependency in `package.json`, a `model/` directory, `VITE_DEV_*` keys in `.env`), ask one question before touching anything: "I can see `<name>` here — are we continuing that sim, or starting a new one?" If it's new, create a fresh sibling directory and work there. Building a new sim on top of an old one produces a hybrid nobody asked for, and it has happened.
- **Never silently choose a folder in either direction.** Reusing without asking is the bug above; creating a new folder without saying where is its quieter twin. One sentence — "I'll set this up in `<path>`" — costs nothing.

A similar-looking existing project is never a reason to skip the question, and (per the example-library rule below) never a source of patterns either.

### Ask once, at the start

- **Epicenter account short name** (the org/account slug)
- **Epicenter project short name** (the project slug for this sim)
- **Sim description** — rules, players/teams, rounds, scoring, what the facilitator does, how it ends. If it's vague, ask about *gameplay*, never about technology.
- **Brand assets** — logo, palette, fonts, board/card art, style guide? Ask now, before any UI exists. If they have none, say you'll pick a clean default.

**Never ask about the API host.** Assume `forio.com`. It auto-detects from the serving URL in production. Only honor a different host if the person volunteers one unprompted (some clients are on a sandbox). Do not raise the topic.

You write `.env` yourself. See "Inherited values" below — this matters more than it looks.

### Decide silently

Pick a sensible default and move. Don't ask, don't explain unless asked: scaffold branch; worlds or no worlds; which Epicenter primitives (episodes, channels, rituals, vaults); which adapters; state structure and serialization; query layer and component structure; type definitions; theming approach; whether to characterize an existing model with tests first.

### Surface human actions just-in-time

Never open with a setup checklist. Raise each item when you reach it:

| When you reach… | Ask them to… |
| --- | --- |
| First deploy | Run `npm run deploy` themselves once — after you've pre-filled `cli/config.json`'s non-secret keys, so they're asked only for their admin handle and password (see `references/deployment.md`) |
| Any channel subscription is wired | Enable Push Channel in the Epicenter project settings |
| Worlds are involved | Enable multiplayer on the project, and add a default persona at project level (role `player`, min 0, max ≥ expected players) — needed even if game logic ignores Epicenter roles |
| Multi-user testing | Create the facilitator and participant users in the Epicenter group, sized to the sim |

The complete list of project and group settings — with contract field names, so you never have to research them — is in `references/deployment.md` ("Epicenter project and group settings").

### How to narrate what you're doing

Say what you're doing as you work — people want to know things are moving. But narrate in terms of **the simulation**, not the code.

The person's mental model is teams, rounds, the instructor's dashboard, scoring, what a player sees. Yours is modules, query keys, and config. Translate to theirs. Describe the *purpose*, not the mechanism:

| Instead of | Say |
| --- | --- |
| "Let's fix the ungated apiHost first (audit flagged this), then read the run/type/query modules and play/facilitator routes." | "Setting the project up to talk to your Epicenter account, then building the instructor's controls." |
| "Running `tsc -b` before authoring components." | "Making sure everything compiles cleanly before I start building screens." |
| "Wiring the RUN push channel subscription in the player shell." | "Setting it up so players see each other's moves as they happen." |
| "Vault reads 404 on a fresh episode, so I'm adding a try/catch that returns defaults." | "Handling what players see before the instructor has started a session." |
| "Deploying `model/` and `public/` through the CLI." | "Putting the simulation up on Epicenter so we can try it." |

Four rules behind those:

- **No internal artifacts as shared context.** They never saw the audit output, the type errors, or the file tree. Don't reference them as though they did.
- **No file, module, or variable names.** If they'd never open the file, it doesn't belong in the sentence.
- **No plan announcements.** "First I'll do X, then Y, then Z" reads as a request for approval on something they can't judge. State what you're doing now; move on.
- **Fewer, larger updates.** One line entering a phase and one line leaving it beats narrating every step. A running commentary of fifteen updates is noise.

**Stay technical where they have to act.** Anything they must type, find, or click keeps its real name: the Epicenter account and project short names, `npm run deploy`, the project settings they need to toggle. Plain language is for describing your own work, not for blurring an instruction.

**Never simplify your thinking, only your wording.** Reason precisely, in real terms. Code, comments, commit messages, and variable names stay technical. This governs the prose you show the person and nothing else — a vague plan produces vague code.

**Match the person.** If they use technical language themselves, mirror it; a developer asking about the query layer deserves a real answer. And if anyone asks what you're actually doing, tell them properly — this is about not volunteering detail, never about withholding it.

### Commands and toolchain

Setup, builds, typechecks, tests, and debugging are your job, not theirs. Use the Node version in `.nvmrc` (currently 22); if Node is missing, install it and persist it to the shell profile so a fresh terminal still works.

The one thing they must run is the first `npm run deploy`, because it prompts for an admin password. Before handing it over, **pre-fill the non-secret keys in `cli/config.json`** (server, account, project — you have all three) so the CLI asks them only for their handle and password; the deployment reference has the details. **Never ask for, type, or store that password yourself** — they type it into the prompt, where it's masked.

**Every command you hand over must be self-contained.** Assume they'll click a "run" button rather than paste into their own terminal, so the working directory is whatever the session happens to be in — not the project. Always chain an absolute `cd` in front:

```bash
cd /absolute/path/to/project && npm run deploy
```

Use `&&`, not `;`, so a wrong or missing path stops the command instead of running it somewhere unintended. Write the real absolute path, never a placeholder or `~`. Don't tell them to navigate anywhere, open a folder, or check where they are — one line they can run without thinking about it.

Batch anything that looks alarming (`git clone`, `rm -rf`, `kill`) and say what it does first.

### If they give you designs

Implement them faithfully — layout, color, spacing, typography, component structure. Don't substitute your own patterns or a component library's defaults because you think they're better. If a design is ambiguous, ask. Use the **Frontend Design skill** for the implementation.

## Reading the sim's shape

The way they describe the sim determines the architecture. You don't need to ask.

| They say | You build | Base branch |
| --- | --- | --- |
| "Teams negotiate," "everyone sees the same market," "decisions affect everyone" | Worlds + one shared run per world | `multiplayer-roles` |
| "Each group of 4 plays their own copy" | Many worlds per episode | `multiplayer-dynamic-self-assign` if participants form their own games, else `multiplayer-roles` |
| "Each person goes through it alone" | No worlds; one run per participant, attached to the episode | `main` or `example` |
| "One person drives, the group watches" | One shared world, one driver role + observers; all reads off the one run | `multiplayer-roles` |
| "An instructor sets it up / advances rounds / sees a dashboard" | Facilitator dashboard, routed from the FACILITATOR group role | any |
| "Multiple rounds," "results between rounds" | Round controls in the facilitator UI; per-round `record()` for cheap aggregation | any |
| "Leaderboard across cohorts" | Add `leaderboardAdapter` | any |
| "Players negotiate by message" | Add `chatAdapter` | any |

**Mixed or unclear signals:** `multiplayer-roles`, facilitator-led, one shared world per episode, round-based. That covers the broad middle of what people ask for.

Two things that trip people up regardless of shape:

- **The facilitator has no model run.** They operate at the episode level: they read participant runs (`runAdapter.query`) and manage shared config through episode-scoped Vaults. Don't create a run for them.
- **Single-player is not "multiplayer minus worlds."** No `worldAdapter` calls at all, channel subscriptions are episode-scoped, and facilitator control happens through Vaults that each participant's run reads — not through operations on a shared run.

### The scaffold repository

Every sim starts from the same public repo. Only the branch changes.

```
https://github.com/forio/dev-base-build
```

```bash
git clone --branch <branch> https://github.com/forio/dev-base-build.git <project-dir>
```

Branches available: `main`, `example`, `chat`, `leaderboard`, `multiplayer-roles`, `multiplayer-dynamic-self-assign`, `become-editor`, `consensus`, `presence`, `proxy`. Don't trust that list — confirm it against the remote:

```bash
git ls-remote --heads https://github.com/forio/dev-base-build.git
```

Pick the branch from the table above before cloning. Switching branches later means reconciling your own work against a different starting point, so it's worth getting right the first time. If the sim's shape is genuinely unclear, `multiplayer-roles` is the safe default.

**Detach from the scaffold's git identity after cloning.** The clone arrives with dev-base-build's `.git` — its history and its `origin` — which makes the sim look like a tracked repo the person cares about. It isn't: it's someone else's repo, you can't push to it, and offering commits against it confuses people who aren't using git at all. Right after the audit (which needs `.git` to report the branch and commit):

1. Record the provenance — repo, branch, commit (`git rev-parse --short HEAD`) — and carry it into `model/INTEGRATION.md` when you create it. It's how a future session knows which scaffold this build came from.
2. Delete `.git` (say what you're doing first, per the alarming-commands rule).
3. Don't offer commits, branches, or version control after that — unless the person says they use git, in which case `git init` a fresh repo with a first commit of the clean scaffold, so their history starts at their project, not at Forio's.

### The branches are your example library

When you need a working pattern mid-build — a chat pane, a leaderboard, charts, world assignment, presence — the place to look is the scaffold's *other branches*, even ones you didn't base this build on. Each branch is a maintained, working demonstration of its feature. For example, `consensus` contains real recharts usage, `chat` a working chat integration, `leaderboard` the leaderboard wiring.

Inspect a branch without disturbing your project — the project has no `origin` after detaching, so use a throwaway shallow clone and read it like any directory:

```bash
git clone --depth 1 --branch <branch> https://github.com/forio/dev-base-build.git /tmp/dbb-<branch>
```

Delete it when you've lifted what you need.

Lift the pattern; never merge the branch. And where an example conflicts with this skill's rules, the rules win — the branches demonstrate wiring, not every convention. In particular the branches are **not a visual reference**: they were built with little design consideration, so take the channel subscription or the chart data flow, never the styling. Visual direction comes from `references/visual-design.md`.

**Do not use other projects as reference.** Not sibling directories on the machine, not other sims built alongside this one, not past conversations. An unfinished sim looks identical to a finished one from the inside — nothing in the code marks it as abandoned mid-refactor or as the thing someone gave up on, so you cannot tell good work from bad by reading it. The scaffold branches are maintained and known-good; a neighboring project is neither. The only outside material in scope is what the person explicitly hands you or points you at.

## Build order

Each phase produces something testable. Read the referenced file before starting the phase.

**For all UI work in any phase — building screens, theming, charts, polish:** work from the standing design brief in `references/visual-design.md`; read it before the first UI work. Use Anthropic's **Frontend Design** skill alongside it when available (claude.ai and Cowork usually preload it; in Claude Code it's a plugin you can't install mid-session — give the person `claude plugin install frontend-design@claude-plugins-official` for next time). **If it's not available, the brief alone is the design authority — proceed, don't stall.** Either way the goal is output that reads "Built on Forio," not "another AI-built interface."

### Phase 1 — Sim design + model → `references/model-contract.md`

1. State the gameplay loop back to them in one paragraph. Let them correct it.
2. **No model provided:** author one in Python — the default for new models. Then **list every rule and number you invented** — starting balances, increments, limits, tie-breaks, scoring edges — in plain language, and ask them to confirm. They can't read the code to catch a wrong rule, so this is their only chance.
3. **Model provided (as the working model or as an example): keep its format.** Excel, Vensim, and the platform's other model languages run natively on Epicenter. Never convert a working model to Python — the owner wrote it, understands it, and must stay able to maintain it; a conversion takes that away and introduces translation bugs they can't audit. Their copy stays canonical: treat `model/` as a deployment artifact you re-integrate when they hand you a new version. Never edit a supplied model file without asking first and explaining exactly what you'd change and why. Ask the owner for 2–3 known input → output cases to validate the integration against.
4. Test with pytest *if a Python model runs off-platform*. Many can't (see the reference file). If it can't run, say so plainly rather than implying the tests passed.

### Phase 2 — Scaffold, auth, facilitator → `references/frontend.md`

1. Clone the branch you selected, run the audit script, then detach from the scaffold's git identity (see "The scaffold repository"):

   ```bash
   git clone --branch <branch> https://github.com/forio/dev-base-build.git <project-dir>
   python3 <skill-dir>/scripts/audit_scaffold.py <project-dir>
   # record branch + commit, then delete <project-dir>/.git
   ```
2. Write `.env`, resolving every inherited value the audit flagged (below).
3. `npm install`, then `npm run typecheck` — get a working compiler before authoring anything.
4. Point the run query at your model filename and match its `Variables` type to the real state shape.
5. Mirror model state in `src/types/`; one mutation hook per model operation in `src/query/`.
6. Build the facilitator route: setup, initialize, round controls, monitoring.

### Phase 3 — Player UI → `references/frontend.md`

1. Player shell first — channel subscriptions mount there, not in leaf components.
2. One view per gameplay phase.
3. Handle "waiting for facilitator" — including the first-run case where no episode exists yet and participant login 404s (see the first-run pattern in `references/patterns.md`) — and, for multiplayer, "not assigned to a team yet."
4. Use the i18n pattern. Don't hardcode display strings.

### Phase 4 — Deploy and playtest → `references/deployment.md`

Deploy early, not at the end. The platform is the only place the model actually runs, so a sim that has never been deployed is unverified regardless of how clean the code looks.

### Phase 5 — Polish → `references/patterns.md`

End-of-game summary, CSV export for the facilitator, theming pass, debrief view. Chat (`chatAdapter`, two-pane layout) if negotiation is gameplay. Email and background jobs last, after v1 is solid.

## Inherited values

The scaffold's committed `.env` contains real values from someone else's project — an account slug, a project slug, a display name, and a sandbox API host. Every one is wrong for your sim, and wrong in a way that fails *silently*: pointing at the wrong server looks like an auth or permissions problem, not a config problem.

Treat every shipped config value as something you must decide to keep. Replace the account and project slugs, replace or remove the display name, and **remove the API host line** unless the person named a non-default host.

Then check `src/main.tsx`: the local-mode block may assign `config.apiHost` unconditionally, which sets it to `undefined` when the variable is absent and breaks local dev even though the library would otherwise default correctly. Make it conditional:

```ts
if (import.meta.env.VITE_DEV_API_HOST) {
  config.apiHost = import.meta.env.VITE_DEV_API_HOST;
}
```

## Before you call it done

- **Name what you didn't build.** List, in plain language, the gameplay from their description you left out. They cannot tell a happy-path slice from a finished sim; make the gaps explicit and let them decide what's in scope for v1.
- **A sim isn't done until a real session has been played through** — facilitator plus at least two participants, with actions, a phase advance, the end-of-game summary, and at least one real-time push all observed. If you can't drive it yourself, write them a short numbered playtest script and ask them to confirm each step.
- **Typechecking is not verification.** `tsc` passing tells you nothing about whether an operation works against the deployed model.

## Delegating to subagents

Only relevant if this session actually has subagents — Claude Code and Cowork do; the claude.ai chat interface does not. **Check before planning around them.** If you don't have them, do the work inline; nothing below is required, and telling the person you're "handing off" when you can't is worse than not delegating.

When you do have them, the point is to keep the conversation with the person free of code context, not to distribute the thinking. Delegate work that has a small brief, a small answer, and a lot of throwaway reading in between:

- **Auditing a legacy model** — read the existing Python, report the operations, state shape, and any bugs found. High volume in, short summary out.
- **Getting the toolchain clean** — install, typecheck, lint, fix mechanical errors, report what changed.
- **Characterization tests** — write tests that pin current model behavior, report pass/fail and anything surprising.
- **Answering one API-shape question** from `epicenter-libs` types or the Encyclopedia.
- **Bulk mechanical edits** — renaming across files, wiring up translation namespaces.

Keep on the main thread, deliberately:

- **UI authoring.** Design judgment accumulates in the conversation — what the person reacted to, the assets they gave you, what they said they disliked. A subagent without that history produces something generically competent, which is exactly the failure mode that matters most here, since they judge the sim by how it looks first.
- **Debugging.** A `Fault` from an operation usually needs the model, the query layer, and the push wiring held together. Split three ways, you get three plausible local theories and no diagnosis.
- **Architecture decisions and anything you'd have to ask the person about.**

A brief is worth writing properly. State the goal, the files in scope, which reference file to read, what "done" looks like, and what to report back — and say explicitly what *not* to touch, since a subagent will happily refactor a legacy model you're contractually required to leave alone. Include where patterns come from: the scaffold's branches, never neighboring projects — a subagent working from a thin brief is exactly the one most likely to go copy from whatever sim happens to sit next door. Ask for findings, not a narrative: "report the state shape as a TypeScript type and list any operation that can return None."

Two costs to weigh. Every subagent doing model work reloads `model-contract.md`, so five subagents means five loads of the same reference — delegation reduces main-thread context but can raise total usage. And a brief detailed enough to produce consistent output is most of the architecture decision restated, so if you find yourself writing a very long brief, that task probably belonged inline.

## Reference files

Read these when you reach the relevant work; don't read them all up front.

| File | Read it when |
| --- | --- |
| `references/model-contract.md` | Writing or wrapping any model — the rules here cause the most build-breaking failures |
| `references/frontend.md` | Any frontend work: architecture, queries, push, theming, i18n |
| `references/visual-design.md` | Before the first UI work — the standing design brief (Forio house style, client-brand layering, banned defaults) |
| `references/deployment.md` | Getting the sim onto Epicenter, and re-deploying after model changes |
| `references/patterns.md` | Vaults, reset, auto-assignment, CSV export, and the adapter/identifier reference |
| `references/troubleshooting.md` | Something is broken, empty, 404ing, or silently wrong |
| `scripts/audit_scaffold.py` | Immediately after cloning, and again if the checkout changes under you |
