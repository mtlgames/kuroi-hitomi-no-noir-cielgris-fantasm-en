# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate, not started (phases 0-5 are done). `tools/build.py` now makes the English build from
  `script/*.json` (`en`; an empty one keeps its Japanese). `--identity` must keep passing: never edit `work/disc/tree/`.
- **Engine (phase 5, `docs/re/font.md`):** `tools/engine/text.c` replaces the game's text drawing: proportional font,
  word wrap at 266 px, one byte per letter plus a dictionary, letter pairs in the small battle font, Latin name entry,
  English save title and load list. `tests/test_engine.py` runs the compiled code in a CPU emulator.
- **Width gate:** `tbl/groups.tsv` (box of each string), `docs/boxes.tsv` (what fits, with a shot), `tools/fit.py`; the
  build refuses a line that does not fit. Keep the third line of a message to 256 px: a fox sits at its end.
- **Marker tour (2026-12-26):** 244 of 245 scenes reached at once, `town5` after its route was given more time. It found
  a freeze in town 4 (the game asks for the layout of no text) and an attack-name table missing from the small font
  list; both fixed. The full tour ran just before the attack-name fix; after it, 29 scenes and the pointer test were
  run again. The only Japanese left on screen is graphics: logo, title menu, date and money panel, credits.
- **Next:** phase 6. Batch tooling (`tools/batches.py` from the skill, `NEWLINE`/`FREE` = `[n]`; the engine wraps
  messages itself, so `[n]` is only for forced breaks), the glossary, then the script and the graphics rows of
  `docs/re/graphics.md`. Rules for translators:
  - group `part` strings are glued together at run time and may use no more bytes than the Japanese;
  - group `digit` strings stay Japanese; monster, spell, command and popup names have narrow boxes;
  - the text pool holds 247 KB; the marker, with every box full, uses 134 KB, so length is limited by boxes only.
- **Later:** `BG5.DAT`, `DUNDAT.DAT` and the opening movie not yet surveyed for graphics text. Debug tool gaps: monster
  rename (it shares the name-entry code, not seen in game yet), game over, long item lists.
- **Open bugs:** none known. The original game needs `tools/lua/seekfix.lua` to boot in PCSX-Redux.
- **Not checked:** keyboard input in the emulator's window (unattended session), and real hardware or other emulators.
- **Waiting on the user:** nothing.
