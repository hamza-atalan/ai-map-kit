# Write guard

**Problem** An agent writes into a folder it should not touch, or deletes and reverts without asking.
**Fix** Copy into the project: `settings.json` to `.claude/settings.json` (merge if there is one), `guard_files.py` and
`guard.json` to `.claude/hooks/`. Put your own folders in `guard.json`. Needs `python` on the PATH.
Edit/Write outside those folders is blocked; delete, move, revert and push commands ask first.
**Not covered** Writes made by shell commands or MCP tools; command rules match the start of a command only. It is a
guard against mistakes, not a security boundary.
**Test** In the project: `'{"tool_input":{"file_path":"Packages/x.txt"}}' | python .claude/hooks/guard_files.py` must end
with code 2; a path inside a writable folder with code 0.
