#!/usr/bin/env python3
"""
Reset personal data -- return this folder to a clean, deliverable state.

Removes everything that identifies a specific deployment (your token, your
chat id, cached messages, logs), so the exact same package can be handed to a
client or moved to another VPS and behave identically once its own .env is
filled in.

What it removes:
    .env                 (Telegram token + chat id)
    .lang_cache.json     (per-deployment message/language cache)
    *.log                (runtime logs)
    __pycache__/         (compiled bytecode)

What it keeps:
    all source code, .env.example, README, .gitignore

Usage:
    python reset_personal_data.py          # asks for confirmation
    python reset_personal_data.py --force  # no prompt (for scripts)
    python reset_personal_data.py --fresh  # also recreate an empty .env from .env.example
"""
import os, sys, glob

HERE = os.path.dirname(os.path.abspath(__file__))

TARGET_FILES = [".env", ".lang_cache.json", ".lang_cache.json.tmp"]
TARGET_GLOBS = ["*.log"]
TARGET_DIRS = ["__pycache__"]

def _collect():
    hits = []
    for f in TARGET_FILES:
        p = os.path.join(HERE, f)
        if os.path.isfile(p):
            hits.append(p)
    for g in TARGET_GLOBS:
        hits.extend(glob.glob(os.path.join(HERE, g)))
    for d in TARGET_DIRS:
        p = os.path.join(HERE, d)
        if os.path.isdir(p):
            hits.append(p)
    return hits

def main():
    force = "--force" in sys.argv
    fresh = "--fresh" in sys.argv

    hits = _collect()
    if not hits:
        print("Already clean -- no personal data found.")
    else:
        print("The following personal-data items will be removed:")
        for h in hits:
            kind = "dir " if os.path.isdir(h) else "file"
            print(f"  [{kind}] {os.path.relpath(h, HERE)}")
        if not force:
            ans = input("\nProceed? type 'yes' to confirm: ").strip().lower()
            if ans != "yes":
                print("Aborted. Nothing was removed.")
                return
        for h in hits:
            try:
                if os.path.isdir(h):
                    import shutil
                    shutil.rmtree(h, ignore_errors=True)
                else:
                    os.remove(h)
                print("  removed:", os.path.relpath(h, HERE))
            except Exception as e:
                print("  FAILED :", os.path.relpath(h, HERE), "->", e)
        print("\nDone. Folder is now a clean deliverable.")

    if fresh:
        ex = os.path.join(HERE, ".env.example")
        env = os.path.join(HERE, ".env")
        if os.path.isfile(ex) and not os.path.isfile(env):
            with open(ex, encoding="utf-8") as f:
                content = f.read()
            with open(env, "w", encoding="utf-8") as f:
                f.write(content)
            print("Created a fresh .env from .env.example (fill it in before running).")

if __name__ == "__main__":
    main()
