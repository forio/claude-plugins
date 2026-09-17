#!/usr/bin/env python3
"""
Audit a dev-base-build checkout and report what is actually true about it.

Replaces reading package.json / .env / vite.config.ts / main.tsx / query modules
by hand. Everything here is deterministic, so prefer this over asserting from
memory or from a skill's prose -- the checkout is the authority.

Usage:
    python3 scripts/audit_scaffold.py [path-to-project-root]

Read-only. Never prints credential values.
"""

import json
import os
import re
import subprocess
import sys

# Values committed to the scaffold's .env that belong to another project.
# Inheriting any of these fails silently, so they are called out by name.
INHERITED_ENV = {
    "VITE_DEV_ACCOUNT_SHORT_NAME": "replace with this sim's account",
    "VITE_DEV_PROJECT_SHORT_NAME": "replace with this sim's project",
    "VITE_DEV_API_HOST": "REMOVE unless the person named a non-default host",
    "VITE_PROJECT_NAME": "replace or remove (display name)",
}

TRACKED_DEPS = [
    "react", "react-router", "vite", "epicenter-libs",
    "@tanstack/react-query", "jotai", "i18next",
    "class-variance-authority", "sass",
]


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def line(label, value, flag=""):
    mark = {"warn": "  <-- ", "ok": "", "info": "  "}.get(flag, "")
    print(f"  {label:<26} {value}{mark}")


def section(title):
    print(f"\n{title}")
    print("-" * len(title))


def git_info(root):
    def run(*args):
        try:
            out = subprocess.run(
                ["git", "-C", root, *args],
                capture_output=True, text=True, timeout=10,
            )
            return out.stdout.strip() if out.returncode == 0 else None
        except (OSError, subprocess.SubprocessError):
            return None

    section("Checkout")
    line("branch", run("rev-parse", "--abbrev-ref", "HEAD") or "unknown")
    line("commit", (run("rev-parse", "--short", "HEAD") or "unknown"))
    remote = run("config", "--get", "remote.origin.url")
    line("remote", remote or "none")
    if remote and "dev-base-build" in remote:
        print("      -> still attached to the scaffold's git identity: record the")
        print("         branch + commit above, then delete .git (see SKILL.md,")
        print("         'The scaffold repository'). Don't offer commits against it.")
    nvmrc = read(os.path.join(root, ".nvmrc"))
    line("node (.nvmrc)", nvmrc.strip() if nvmrc else "not pinned")


def audit_package(root):
    raw = read(os.path.join(root, "package.json"))
    if not raw:
        section("package.json")
        print("  MISSING -- is this a scaffold checkout?")
        return {}
    try:
        pkg = json.loads(raw)
    except json.JSONDecodeError as exc:
        section("package.json")
        print(f"  unparseable: {exc}")
        return {}

    scripts = pkg.get("scripts", {})
    section("Scripts (these are the real ones -- use these names)")
    for name in sorted(scripts):
        print(f"  npm run {name:<16} {scripts[name]}")

    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
    section("Stack versions")
    for dep in TRACKED_DEPS:
        if dep in deps:
            line(dep, deps[dep])
    return scripts


def audit_vite(root):
    src = read(os.path.join(root, "vite.config.ts")) or ""
    section("Build config")
    out = re.search(r"outDir:\s*['\"]([^'\"]+)", src)
    port = re.search(r"port:\s*(\d+)", src)
    base = re.search(r"base:\s*['\"]([^'\"]+)", src)
    line("build output dir", out.group(1) if out else "default (dist)",
         "warn" if out and out.group(1) != "dist" else "")
    line("dev server port", port.group(1) if port else "default (5173)")
    line("base path", base.group(1) if base else "default (/)")
    if out and out.group(1) != "dist":
        print(f"  NOTE: deploy the '{out.group(1)}' directory, not dist/")


def audit_env(root):
    section(".env (inherited values -- every one of these needs a decision)")
    raw = read(os.path.join(root, ".env"))
    if raw is None:
        print("  no .env present -- you will need to create one")
        return
    present = {}
    for ln in raw.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("#") or "=" not in ln:
            continue
        key, _, val = ln.partition("=")
        present[key.strip()] = val.strip()

    for key, advice in INHERITED_ENV.items():
        if key in present:
            shown = present[key] or "(empty)"
            print(f"  {key} = {shown}")
            print(f"      -> {advice}")
    extra = sorted(set(present) - set(INHERITED_ENV))
    if extra:
        print(f"  other keys: {', '.join(extra)}")


def audit_known_issues(root):
    """Check each known trouble spot against this checkout.

    Anything reported FIXED needs no action -- do not go looking for a
    workaround that is no longer there.
    """
    section("Known trouble spots (verified against this checkout)")

    main_tsx = read(os.path.join(root, "src/main.tsx")) or ""
    if "apiHost" in main_tsx:
        guarded = re.search(
            r"if\s*\(\s*import\.meta\.env\.VITE_DEV_API_HOST\s*\)", main_tsx)
        line("main.tsx apiHost",
             "guarded (ok)" if guarded else "UNGUARDED -- assigns undefined",
             "" if guarded else "warn")
    else:
        line("main.tsx apiHost", "not assigned")

    card = read(os.path.join(root, "src/components/ui/card/card.module.scss")) or ""
    if card:
        bg = re.search(r"background:\s*([^;]+);", card)
        hard = bool(bg)
        line("Card background",
             bg.group(1).strip() if hard else "not set",
             "warn" if hard else "")
        if hard:
            print("      -> restyle the primitive if the sim has colored panels")

    play_scss = read(os.path.join(root, "src/routes/play/play.module.scss")) or ""
    m = re.search(r"\.main\s*\{[^}]*overflow-y:\s*(\w+)", play_scss, re.S)
    if m:
        clips = m.group(1) == "hidden"
        line(".main overflow-y", m.group(1), "warn" if clips else "")
        if clips:
            print("      -> set to auto if the sim has scrollable content")

    # The old creator-quoting workaround. If absent, there is nothing to remove.
    src_dir = os.path.join(root, "src")
    quoted = False
    for dirpath, _, files in os.walk(src_dir):
        for fn in files:
            if not fn.endswith((".ts", ".tsx")):
                continue
            body = read(os.path.join(dirpath, fn)) or ""
            if re.search(r"creator:\s*`\"\$\{", body) or "quoted(" in body:
                quoted = True
    line("creator-quoting workaround",
         "PRESENT -- remove the quotes" if quoted else "absent (already fixed)",
         "warn" if quoted else "")

    run_ts = read(os.path.join(root, "src/query/run.ts")) or ""
    model = re.search(r"MODEL\s*=\s*['\"]([^'\"]+)", run_ts)
    if model:
        name = model.group(1)
        ext = os.path.splitext(name)[1].lower()
        MODEL_TYPES = {
            ".py": "Python", ".xlsx": "Excel", ".xlsm": "Excel (macro-enabled)",
            ".mdl": "Vensim", ".vmfx": "Vensim", ".stmx": "Stella",
            ".itmx": "Stella", ".sip": "Powersim", ".r": "R",
        }
        kind = MODEL_TYPES.get(ext, "unrecognized type")
        line("run query MODEL", f"{name} ({kind})")
        print("      -> confirm this matches the sim's actual model file;")
        print("         format policy is in references/model-contract.md")

    # A null push (from an operation returning nothing) blanks the cache here.
    play_tsx = read(os.path.join(root, "src/routes/play/play.tsx")) or ""
    if "setQueryData" in play_tsx:
        guarded = re.search(r"(variables\s*!=\s*null|variables\s*&&|if\s*\(\s*variables\s*\))",
                            play_tsx)
        line("run-channel null check",
             "present (ok)" if guarded else "MISSING -- null push blanks the cache",
             "" if guarded else "warn")
        if not guarded:
            print("      -> guard setQueryData; see references/frontend.md")

    stale = 0
    for dirpath, _, files in os.walk(os.path.join(root, "src/query")):
        for fn in files:
            stale += (read(os.path.join(dirpath, fn)) or "").count("staleTime: Infinity")
    if stale:
        line("staleTime: Infinity", f"{stale} occurrence(s)")
        print("      -> every mutation must invalidateQueries explicitly")


def audit_i18n(root):
    section("i18n (use this -- do not hardcode display strings)")
    lang_root = os.path.join(root, "src/assets/lang")
    if not os.path.isdir(lang_root):
        print("  no src/assets/lang -- confirm whether this branch has i18n")
        return
    for lang in sorted(os.listdir(lang_root)):
        d = os.path.join(lang_root, lang)
        if os.path.isdir(d):
            ns = sorted(f[:-5] for f in os.listdir(d) if f.endswith(".json"))
            line(f"{lang}/", ", ".join(ns) or "(no namespaces)")
    print("  add your sim's strings as a new namespace, not into common")


def audit_deploy(root):
    section("Deploy readiness")
    cfg = os.path.join(root, "cli/config.json")
    # Existence only. Never read or print this file: it holds an admin password.
    line("cli/config.json", "present" if os.path.exists(cfg)
         else "absent -- person must run npm run deploy once to create it")
    gi = read(os.path.join(root, ".gitignore")) or ""
    ignored = "cli/config.json" in gi
    line("config.json gitignored", "yes" if ignored else "NO -- do not commit it",
         "" if ignored else "warn")

    model_dir = os.path.join(root, "model")
    if os.path.isdir(model_dir):
        files = sorted(f for f in os.listdir(model_dir) if not f.startswith("."))
        line("model/ contents", ", ".join(files) if files else "empty")
        model_files = [f for f in files if os.path.splitext(f)[1].lower() in
                       (".py", ".xlsx", ".xlsm", ".mdl", ".vmfx", ".stmx", ".itmx", ".sip", ".r")]
        ctx_files = [f for f in files if f.endswith(".ctx2")]
        for mf in model_files:
            expected = os.path.splitext(mf)[0] + ".ctx2"
            if expected in files:
                line(f"context file for {mf}", f"{expected} (ok)")
            else:
                line(f"context file for {mf}", f"MISSING {expected}", "warn")
                wrong = [c for c in ctx_files if c.startswith(mf)]
                if wrong:
                    print(f"      -> {wrong[0]} will be IGNORED: the context file must be")
                    print("         the model's basename + .ctx2, and an ignored context file")
                    print("         silently drops every persistence/guard declaration")
                else:
                    print("      -> no context file: the platform runs on a DEFAULT context")
                    print("         (no persistence, no guards) with no error -- real sims")
                    print("         need one; see references/model-contract.md")
    else:
        line("model/", "absent -- create it for npm run deploy:model")


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    if not os.path.isdir(root):
        print(f"Not a directory: {root}")
        return 1

    print(f"Scaffold audit: {root}")
    git_info(root)
    audit_package(root)
    audit_vite(root)
    audit_env(root)
    audit_known_issues(root)
    audit_i18n(root)
    audit_deploy(root)

    print("\nAnything marked '<--' needs a decision before you author code.")
    print("Items reported fixed/absent need no action.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
