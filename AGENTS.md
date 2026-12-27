# Kuroi Hitomi no Noir: Cielgris Fantasm (PS1, Gust, 1999) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: read the SKILL.md in the folder `python tools/skill.py` prints). Read it before ROM, text or QA work. Run a skill script with `python -X utf8 tools/skill.py NAME.py ARGS`.

## Commands (run from repo root; once per clone: `git config core.hooksPath tools/hooks`)
- Build:    `python -X utf8 tools/build.py`  -> build/noir_en.bin/.cue (checks the dump against `rom.sha1`, unpacks to `work/disc/` if missing; `--identity` = no edits, must equal the dump)
- Marker:   `python -X utf8 tools/build.py --marker`  -> build/marker.cue (every string shows its id; `--line ID=TEXT` sets one). Tour: `python -X utf8 tools/debug/warp.py regen --rom build/marker.cue --out work/qa/marker --jobs 10` (~30 min)
- Width gate: `python -X utf8 tools/fit.py`  (docs/boxes.tsv; `--marker` rebuilds the marker ROM and retakes each box's shot first, ~1 min)
- Extract:  `python -X utf8 tools/gametext.py dump`  -> `script/*.json` (keeps the English already there)
- Graphics: `python -X utf8 tools/gfx.py`  -> previews of the redrawn images in `work/gfx/en/` (drawn by `tools/gfx_draw.py`; the build puts them in)
- Reviews:  `python -X utf8 tools/review.py batch bNNN...|story CHAPTER.txt...` (codex); all text checks: `python -X utf8 tools/phase6.py`
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Smoke:    `python -X utf8 tools/run_emu.py build/noir_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Human QA: `python -X utf8 tools/skill.py humanqa.py serve --orca --rom build/noir_en.cue --play-arg=--strings=build/strings.tsv --play-arg=--hook=tools/lua/seekfix.lua --play-arg=--hook=tools/lua/humanqa_text.lua` (background; plus `humanqa.py watch`): the user plays, Page Down files a report
- QA tour:  `python -X utf8 tools/tour.py run|check|sheets [SCENE...]` (~8 min in the background; skips what is up to date), then `tools/phase8.py init`, the skill's `vqa.py codex work/qa/chunks/*.txt ...`, and `tools/phase8.py` (the whole phase 8 check)
- Release:  `python -X utf8 tools/release.py --version 1.0`  (not written yet: phase 9; patch + verify, never publish without the user)
- Clean:    `python -X utf8 tools/clean.py`  (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Warp:     `python -X utf8 tools/debug/warp.py ev100|<screen>`, `... view <string addr>...`, `... regen --jobs 6` (all scenes, states in work/states/; docs/re/events.md). Never ask the user to play to a scene.

## Paths
- Original disc: `rom/` .cue + 2 .bin tracks (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Unpacked: `work/disc/tree/` + `layout.xml`. Main EXE: `SLPS_014.50`.
- Emulator: this repo's own PCSX-Redux QA fork in `tools/pcsx/` (qa-3, https://github.com/mtlgames/pcsx-redux/releases/tag/qa-3; `python tools/skill.py fetch_emu.py pcsx`). BIOS: `tools/bios/scph5500.bin`. Both gitignored.
- Other tools (gitignored, same fetch command): `tools/mkpsxiso/` v2.30, `tools/armips/` v0.11.0, `tools/xdelta3/` v3.1.0. Compiler for the text engine (`tools/engine/`): `python -m pip install --target tools/zig ziglang==0.15.1`.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- **Run the emulator through `tools/run_emu.py`, not emu.py:** without `tools/lua/seekfix.lua` the game, original disc included, boots to a black screen in PCSX-Redux (`docs/re/boot.md`). Skill scripts that start emu.py themselves need `--script tools/lua/seekfix.lua`.
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:TYPE` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
