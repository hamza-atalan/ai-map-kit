# Changelog

## 0.2.0
- The plugin and repository name is `ai-map-kit` (owner `hamza-atalan`), with a new description line. Anyone who
  installed it under the earlier name installs it again. Not affiliated with Anthropic or Unity (noted in the README).
- Everything but the README is in English: cards, script messages, options, file and output names.
  Old to new: `tas_haritasi.py` → `stone_map.py`, `derzden_kirik.py` → `break_wall.py`, `denetim.py` → `check_break.py`,
  `onizleme.py` → `preview.py`, `tara.py` → `scan.py`, `sahne.py` → `scene_io.py`, `sina_tara.py` → `test_scan.py`,
  `govde.*` → `capsule.*`, `degme.c` → `contact.c`, `KURALLAR.md` → `RULES.md`. Rubble parts are `rubble_` / `crumb_`.
  Maps and models written by 0.1.0 scripts have other key names: make them again.
- New: write guard (`templates/claude-guard/`), rules for tool scripts (`templates/rules/`).
- New Unity tools: preview player, walk path check, top-down layout overlay, scene export, FPS lab; settings in
  `map_tools.json`.
- New: `CONTRIBUTING.md`, this file.

## 0.1.0
- Six skills (map workflow, breaks and ruins, joins and weathering, rock and terrain, props and light, check and
  delivery), shared rules and memory file templates, example pictures.
