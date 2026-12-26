# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build, not started (phases 0-4 are done). Last build: unedited repack
  (2026-12-26). `tools/build.py --identity` must keep passing: never edit `work/disc/tree/`, write edited files
  elsewhere and point a copy of `layout.xml` at them.
- **Extract (phase 4):** `tools/gametext.py dump` writes `script/` (6153 strings; `docs/re/text.md` §Extraction),
  `tests/test_text.py` is the roundtrip and coverage check. `[n]` in `jp`/`en` is the line break ↓. Batch tooling
  (`tools/batches.py` from the skill, `NEWLINE`/`FREE` = `[n]`) is for phase 6.
- **Done:** repo wired, tools fetched, `tools/build.py` repacks the disc byte-identical (`tests/test_identity.py`), the
  game boots to its title menu headless through `tools/run_emu.py`. Recon (`docs/re/`): all script is Shift-JIS in
  `SLPS_014.50` behind plain pointers, own 11-row font, `MIT` compression read by `tools/mit.py`, graphics text listed.
  Debug tool (`tools/debug/`, `docs/re/events.md`): warp to all 173 story events and the menus, towns, shops,
  minigames, dungeons, battle and credits from a cold boot; string viewer; save editor with boot-checked stress saves.
- **Next:** phase 5: analyse the glyph draw routine (near 0x80052bd8, `docs/re/font.md`), decide the English font/VWF,
  then the marker build and the width gate. Start with the 48 `load:` strings in mind: they are copied by value, so
  they cannot grow without a code patch.
- **Later:** name-entry grid needs a Latin version (0xe7bf0); messages are concatenated at run time; MIT compressor
  needed for graphics; `BG5.DAT`, `DUNDAT.DAT` and the opening movie not yet surveyed. Debug tool gaps: monster rename,
  game over, long item lists (save editor lacks inventory).
- **Open bugs:** none in the build. The original game needs `tools/lua/seekfix.lua` to boot in PCSX-Redux.
- **Not checked:** keyboard input in the emulator's window (unattended session). Scripted pad input passes `--selfcheck`.
- **Waiting on the user:** nothing.
