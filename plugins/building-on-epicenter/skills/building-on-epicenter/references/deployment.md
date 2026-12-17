# Deployment

Deploy early and often. The model only executes on the platform, so until you've deployed, nothing about the model is verified — no amount of local typechecking substitutes.

Verify the scripts in `package.json` against what's described here before relying on them.

## What the scaffold's deploy does

The scaffold ships a small deploy CLI under `cli/`, wired up as npm scripts:

| Script | What it does |
| --- | --- |
| `npm run deploy` | Builds, then runs both deploys below |
| `npm run deploy:public` | Pushes local `public/` (the Vite build output) → the project's `static/` directory |
| `npm run deploy:model` | Pushes local `model/` → the project's `model/` directory |

So the frontend and the model both deploy from the repo. There is no need to hand-upload `model.py` through the Epicenter UI — put the model files in `model/` and let the CLI ship them.

Under the hood each deploy logs in as an admin, **empties the target directory on the server**, uploads a zip, and explodes it. Two consequences:

- It is destructive. Anything in the project's `static/` or `model/` that isn't in your local build is gone. Don't rely on files that live only on the server.
- A deploy that fails midway can leave the target empty. If the app goes blank after a failed deploy, re-run it rather than debugging the app.

After deploying, the sim is served at `https://forio.com/app/<account>/<project>/`.

## Credentials — the part you don't do

The CLI reads `cli/config.json` and prompts **only for keys that are missing**, then merges and saves. That behavior is the whole setup strategy:

**Before handing over the first deploy, write `cli/config.json` yourself with the three non-secret keys filled:**

```json
{
  "SERVER": "https://forio.com",
  "ACCOUNT_SHORT_NAME": "<their account>",
  "PROJECT_SHORT_NAME": "<their project>"
}
```

You already have all three — the account and project from the opening questions, and `SERVER` is `https://forio.com` (scheme included) unless the person volunteered a different host unprompted, same rule as `.env`. Never copy `cli/config.example.json` into place: it ships placeholder example credentials that would make every deploy fail with a confusing auth error.

With those three written, the person's first `npm run deploy` asks exactly two things — admin handle, then password (masked) — instead of five terse all-caps prompts, several of which (`SERVER` especially) they have no way to answer. **Do not collect, type, or write the admin password yourself.** Hand them one self-contained command with an absolute path, since they'll likely click "run" rather than use their own terminal:

```bash
cd /absolute/path/to/project && npm run deploy
```

Phrase it plainly: "run this — it'll ask for your Epicenter admin login the first time, and nothing else." The CLI masks the password field, so it won't show up in the session. After that first run the config persists and you can deploy freely without them.

`cli/config.json` is gitignored — confirm that's still true before it exists, and never commit it.

Note this needs an **admin** account on the project — not a facilitator user from the group. If the person only has facilitator credentials, they'll need someone with project admin access, and that's worth surfacing early rather than at first deploy.

## Re-deploying after model changes

**Existing runs keep executing the old model code.** Uploading new model files does not update runs that already exist.

So after any model change: deploy, then **start a new episode**. Tell the person this explicitly, because the symptom otherwise looks like the deploy silently failed — the code is new, the behavior is old. If the sim has a facilitator "Reset Game" button that creates a fresh episode, that's the fastest path.

This is the single most confusing thing about iterating on Epicenter models. Say it out loud every time you ask them to re-test after a model fix.

## Local development

`npm run dev` serves on `localhost:8888`. In local mode the app reads account and project from `.env`, because the browser URL doesn't contain them. In production the whole local-mode block is skipped and both are read from the serving URL — which is why you should not need to set an API host for a normal `forio.com` project.

See the "Inherited values" section in SKILL.md before writing `.env`. The committed file contains another project's values and a sandbox host.

## Epicenter project and group settings — the complete list

These are the platform-side switches a sim needs. They are set in the Epicenter project UI by the person (or via the API with author privilege) — the frontend and model cannot set them, and a missing one usually fails silently or looks like a bug elsewhere. Don't research these per-build; this is the list. (Field names verified against the Epicenter 6.1.0 project contract.)

| Setting | Level | When it matters | Contract field |
| --- | --- | --- | --- |
| Push channel enabled | Project | Every sim with real-time updates — effectively all of them. Off = pushes silently never arrive. | `channelEnabled` |
| Channel on for new groups by default | Project | Set once so every new group gets channel access without per-group fixes. | `allowChannelGroupDefault` (else set `allowChannel` per group) |
| Multiplayer enabled | Project | Any sim with worlds. | `multiPlayerEnabled` |
| Allow access to all URLs by default | Project | Required for each new deployment. The UI label doesn't map one-to-one onto a contract field — it relates to `accessType` (`public` / `private` / `authenticated`) and `structure.enforceFilePermissions` ("Restrict file downloads"), so have the person turn it on from the project settings screen rather than setting fields by name. | see note |
| Default persona (role `player`, min 0, max ≥ expected players) | Project → personae | Any world assignment — without one, `editAssignments` with the default objective silently assigns zero users. | — |
| Group exists with facilitator + participant users, sized to the sim | Group | Before multi-user testing. | group members |
| Admin (author) access to the project | Account | Before the first `npm run deploy` — a facilitator login can't deploy. | project `members`, role `author` |
| World self-assignment | Project | Only for sims where participants form their own games (`multiplayer-dynamic-self-assign`). Leave off otherwise — it is *not* needed for facilitator-driven assignment. | `allowWorldSelfAssign` |

Surface each of these to the person just-in-time (the table in SKILL.md says when), not as an up-front checklist — but *know* them from here rather than going looking.

## Deployment checklist

Before telling anyone the sim is ready:

- [ ] `npm run typecheck` and `npm run lint` clean
- [ ] `npm run build` succeeds (it typechecks first)
- [ ] Model files are in `model/`, including the context file — model filename with its extension **replaced** by `.ctx2` (`model.xlsx` → `model.ctx2`), never appended
- [ ] Deployed, and a **new episode** started since the last model change
- [ ] Push Channel enabled on the project; group has `allowChannel`
- [ ] For multiplayer: a default persona exists at project level
- [ ] Facilitator and participant users exist in the group
- [ ] A real multi-user session has been played through end to end
