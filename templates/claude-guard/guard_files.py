"""PreToolUse hook for Edit/Write/MultiEdit: Claude writes only to the folders listed in guard.json.

guard.json sits next to this file:
  writable_dirs   folders inside the project, e.g. ["Assets/Game/", "Docs/"]
  writable_files  single files inside the project
  blocked_ext     file types never edited as text, anywhere

Without a readable guard.json every write is blocked. This is a guardrail against mistakes, not a security boundary:
it only sees file-writing tools. Deletes, moves and reverts in a shell are covered by the "ask" rules in settings.json.
Exit code 2 = block; stderr is shown to Claude.
"""
import json
import os
import sys


def block(msg):
    print(f"Blocked: {msg} Ask the user to make this change.", file=sys.stderr)
    sys.exit(2)


here = os.path.dirname(os.path.abspath(__file__))
try:
    with open(os.path.join(here, "guard.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    data = json.load(sys.stdin)
except (OSError, ValueError) as e:
    block(f"the guard cannot read its input ({e}).")

raw = data.get("tool_input", {}).get("file_path", "")
project = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()

# Resolve relative paths and "..": compare real locations, not strings.
full = os.path.normcase(os.path.realpath(os.path.join(project, raw)))
root = os.path.normcase(os.path.realpath(project))


def norm(p):
    return p.replace("\\", "/").lower()


if full.lower().endswith(tuple(e.lower() for e in cfg.get("blocked_ext", []))):
    block("this file type is not edited as text (use the editor or a script).")

try:
    rel = norm(os.path.relpath(full, root))
except ValueError:  # different drive on Windows
    block("path is outside the project.")

if rel.startswith("../") or rel == "..":
    block("path is outside the project.")

dirs = tuple(norm(d).rstrip("/") + "/" for d in cfg.get("writable_dirs", []) if d.strip())
files = [norm(f) for f in cfg.get("writable_files", [])]
if rel in files or rel.startswith(dirs):
    sys.exit(0)

block(f"'{rel}' is not writable. Allowed: {', '.join(cfg.get('writable_dirs', []) + cfg.get('writable_files', [])) or 'nothing'}.")
