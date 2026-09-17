# The model contract

The model is the one part of the system that runs on Epicenter's servers rather than in the browser. That asymmetry causes most of the pain: you often cannot execute it locally, and its failures surface as opaque errors in the frontend.

## Which format

**Authoring from scratch → Python.** It's the default for new models: operations map cleanly to gameplay actions, and the wrapper pattern below keeps everything tidy.

**The person supplied a working model → keep its format.** Excel, Vensim, Stella, SimLang, Powersim, and R all run natively on Epicenter. Never convert a working model to Python, even if Python would be more convenient for you:

- The owner wrote it, understands it, and must stay able to maintain it. A conversion takes that away.
- A working model embodies validated behavior. A port introduces translation bugs the owner can't audit.
- The convenience gained is yours; the cost is theirs.

**The owner's copy is canonical.** The file in `model/` is a deployment artifact. Assume the owner keeps editing their copy and will hand you new versions; your integration must be *repeatable*, not a one-time craft project. That's what the integration manifest below is for.

**Never edit a supplied model file without permission.** If integration genuinely requires touching the file, say exactly what you'd change and why, and get a yes first. Python never needs this (the wrapper handles it); Excel usually doesn't (existing named ranges usually suffice).

## The integration manifest

Whatever the format, write down the complete interface between the frontend and the model in one place — `model/INTEGRATION.md`:

- every variable name the frontend reads or writes, and what it means in gameplay terms
- every operation (Python) with its arguments
- anything you added to the model side (wrapper functions, an interface tab, context-file entries) and why
- the owner-provided test cases: known inputs → expected outputs
- the scaffold provenance — repo, branch, and commit the project was cloned from (captured before detaching `.git`; see SKILL.md)

When the owner hands over a new model version, this manifest is the re-integration checklist: verify every listed name still exists and the test cases still pass, then redeploy. The platform can check the declared interface itself: `POST /api/v3/{account}/{project}/context/verify` (author privilege) starts an ephemeral run and reads every variable declared in the context file, failing loudly on any that don't resolve — run it after every model swap. Ask the owner for those 2–3 known input → output cases during Phase 1 — they're the only format-independent way to prove an integration is wired correctly.

---

## Python models

These rules cause the most build-breaking failures. Breaking them produces errors that only surface on the platform.

### Every variable Epicenter reads must be a module-level global

`runAdapter.getVariables(['state'])` resolves `state` as a Python identifier at module level. No `state = ...` at the top of `model.py` means `NameError: name 'state' is not defined`. Same for run presets: `executionContext.presets.creator` requires `creator = ''` at module top level or run initialization fails.

```python
state = {}      # refreshed from your serialization helper after every operation
creator = ''    # used by the scaffold's run preset
```

This is the single most common cause of a sim that deploys cleanly and then dies on first load.

### State must be JSON-serializable end to end

Custom classes, sets, tuples, `datetime` objects, and circular references break channel push, `Epicenter.record()`, or both — sometimes only one, which is why it can appear to work until a second player joins. Convert before storing:

```python
def _refresh_state():
    global state
    state = _serialize_state()
    Epicenter.record('state', state)
    Epicenter.record('summary', _summary())  # for cross-run facilitator aggregation
    return state
```

### Never ship pickled state to the client

Do not let `jsonpickle`- or `pickle`-encoded state reach the frontend. Reference de-duplication (`py/id`, `py/ref`) and enum wrappers make client-side decoding fragile, and the failure mode is values that render blank during a live playtest. Serialize to plain JSON *in the model*. This is a code change, not a runtime dependency, so it applies even when you can't execute the model locally.

### Every operation must `return` something JSON-serializable

An operation that returns nothing pushes `null` to channel subscribers, and unguarded cache writes then blank the UI. Always return the current state shape — the return value is what gives every *other* connected client a free real-time update.

### Operations execute sequentially within a run

No locks needed. Simultaneous operations on the same run execute one after the other; write them to check preconditions rather than to coordinate.

### Wrapping — the Python advantage

A supplied Python model gets a facade: a clean `model.py` exposing JSON-safe, well-named operations over the legacy code, which stays untouched — bugs included. Known bugs stay unless the owner explicitly authorizes a change; write a characterization test that locks in the buggy behavior and tell them what you found.

Watch for: relative file loads (`open('scenarios.json')`) needing `sys.path` / `os.chdir` handling in the wrapper, and flat imports (`from team import setup_teams`) needing path help. Test by importing `model.py` from a different working directory.

### When the model can't run on your machine

Many Epicenter models import a platform-provided `epicenter` module that only exists on the server. **Do not `pip install` anything to force it to run** — you'll either fail or, worse, test against a fake. Still build the facade and still write the tests; say clearly that the tests are unrun. Then validate against reality: deploy, trigger one operation, and check the actual `state` payload the frontend receives against your reader and types.

---

## Excel models

Epicenter runs `.xlsx` workbooks natively: the frontend writes decision cells, the workbook recalculates, the frontend reads results. There are no operations in the Python sense — the interaction is `runAdapter.updateVariables()` → recalculation → `getVariables()`. Recalculation is governed by the run's `ExcelModelControl` (`autoRecalculate`), set at run creation.

### Named ranges are the interface

Variables are addressed by cell coordinates (`B2`, `A1:G10`) or by **named ranges — use named ranges**. Coordinates break the moment the owner inserts a row; names survive workbook edits, which matters doubly here because the owner keeps editing.

Work in this order:

1. **Inspect read-only first.** Enumerate the workbook's existing defined names and sheets locally (openpyxl in read-only mode is fine for *reading*), and use `runAdapter.introspect(model)` after deploying to see what the platform exposes.
2. **Prefer the owner's existing named ranges.** They named the things they consider the interface. Build against those wherever they cover what the sim needs.
3. **Ask before adding anything.** If the sim needs values that have no named range, ask the owner to add the names — it's their workbook and takes them minutes — or get explicit permission to add them yourself. An added "Epicenter" interface tab (cells with named ranges referencing the real model) is the pattern for heavier cases where many inputs/outputs need consolidating; it keeps all your additions in one visible, explainable place. It is still an edit to their file: permission and explanation first.

**Never programmatically rewrite the owner's workbook.** Library-based editing (openpyxl and kin) can silently drop charts, pivot tables, macros, and formatting. If names must be added and the owner isn't doing it, keep edits minimal, keep the original file untouched alongside, and confirm nothing was lost. When in doubt, the owner adds the names.

### One workbook, no external references

The model is a single `.xlsx`. Do not build a second workbook that references the owner's file — server-side recalculation across workbook links is not a supported pattern, and it fails quietly.

### Persistence and re-integration

Excel models don't call `Epicenter.record()` — variables to persist across steps are declared in the context file with `save: true` (see Model file layout for the syntax). Two silent failure modes to design against: a context file whose name doesn't match the model's basename is ignored wholesale, and a named range missing its `save: true` reads back empty rather than erroring. Both present as wrong-but-plausible values, not as failures.

Re-integration on a new workbook version is where Excel needs the most care: the owner may have renamed a sheet, deleted a row, or reworked a section without knowing your integration depends on it. The manifest makes this mechanical — a read-only script that opens the new file and verifies every named range in `model/INTEGRATION.md` still exists is cheap to write and catches almost everything. Run it, run the owner's known input → output cases against a fresh deploy, then swap the file in `model/`.

---

## Other formats (Vensim, Stella, SimLang, Powersim, R)

General guidance only — verify specifics against the Encyclopedia or docs.forio.com before wiring anything, and say so in the manifest when something is verified versus assumed.

- **These models usually need no editing at all.** The interface is variable names plus the model context file, both external to the model. That makes the no-edit rule easy to honor — there is rarely a reason to touch the supplied file.
- **Vensim and Stella are time-stepped.** Variables are arrays over time steps (Vensim reads can carry a time index), the run advances step by step, and `runAdapter.rewind(runKey, steps)` exists for going backward. Round-based sims map naturally onto steps, but confirm how stepping is triggered for this model type rather than assuming an operation exists for it.
- **Persistence is declared in the model context file**, as with Excel — not `record()`.
- **Discovery:** `runAdapter.introspect(model)` after deploying, plus asking the owner which variables constitute the intended interface. For a Vensim model the owner knows which variables are decisions and which are outcomes; that conversation is faster and more reliable than reverse-engineering the `.mdl`.

---

## Reading errors from a deployed model

The model only really runs on the platform, so you will diagnose it from the outside.

`runAdapter` calls reject with a `Fault` carrying `status`, `message`, and `information.code`. For a model-side failure, the underlying error — a Python traceback line, an Excel calculation error — comes through in `message`. Surface it instead of swallowing it: log the full `Fault` and, while iterating, show it in the UI rather than a generic "something went wrong."

When you need the person's help, ask for something specific: "trigger the round-advance button and paste whatever appears in the browser console." If the session has Epicenter API tooling (the Encyclopedia), check the real contract there before asking the person to hunt through the UI.

## Persisting variables for facilitator aggregation

The facilitator reads across many runs via the `REANIMATE` ritual, which only sees variables that were persisted — `Epicenter.record(name, value)` in Python, context-file declarations for everything else. Plan this up front: persist what a facilitator will aggregate, and nothing else. Getting this wrong does not error — it yields plausible zeros on the facilitator dashboard, which is worse (see the troubleshooting entry).

| Ritual | Use when |
| --- | --- |
| `REVIVE` | Active gameplay reads. The default for player views. |
| `REANIMATE` | Facilitator aggregating across many cold runs. Requires the variable to be persisted. |
| `NONE` / `EXORCISE` / `RESURRECT` | Specialized. Look them up when you need them. |

## Model file layout

The model lives in `model/` at the project root; the deploy CLI pushes it to the project's `model/` directory (see `references/deployment.md`). Include:

- the model file itself — `model.py`, the `.xlsx` workbook, the `.mdl`, etc.
- the context file — named by **replacing the model file's extension with `.ctx2`**: `model.py` → `model.ctx2`, `ebike_market.xlsx` → `ebike_market.ctx2`. The platform probes, in order, `<basename>.cfg` (legacy), `<basename>.ctx` (v1), `<basename>.ctx2` (current) and uses the first match. Any other name — in particular the full filename with `.ctx2` appended, like `model.xlsx.ctx2` — is **never probed**, and the platform then runs on a default context **without any error**: no persistence, no guards, no language selection. A misnamed context file is indistinguishable at runtime from an absent one. (Verified against Epicenter 6.1.0 via the Encyclopedia: `ModelContextShepherd.constructPath`, deployed commit `9ab57bd`.) Contents by language:
  - Python: `{"language": "python3"}`, plus optional `restorations` (snapshot variables restored on revive) and `protections.guards` (privilege rules on variables).
  - Excel: `{"variables": {"<NamedRange>": {"save": true}, ...}}` — every named range the sim reads across steps (including `Step`/`Time` for stepped sims) needs `save: true` here, or reads come back empty with no error. Role-based access is also declared here (`protections.guards` with a role regex per variable group). The full field set (`variables`, `operations`, `events`, `restorations`, `protections`, `modelLanguage`, `mappedFiles`, and more) is `V2ModelContext` — verified against the same deployment.
- `model/INTEGRATION.md` — the manifest
- any supporting modules or data files (Python)

Point the scaffold's run query (`MODEL` in `src/query/run.ts`) at the actual model filename. The `main` branch ships it as `model.xlsx`; whatever the format, make it match.
