# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator: not started (phases 0-7 are done). `tools/build.py` makes the English build from
  `script/*.json` and redraws the graphics; `--identity` must keep passing: never edit `work/disc/tree/`.
- **Check (phase 7):** `python -X utf8 tools/check.py` = `batches.py lint` + tests + `tools/fit.py`. It fails on an EXE
  write or changed byte outside ranges derived from the original (`tests/exe_ranges.py`: a new hook or table goes there),
  on code that still jumps into a hook (`engine.hook_entries`), on Japanese the built EXE can still show
  (`tools/leftover.py`, exceptions in `tbl/jp_known.tsv`: each names the only references that may reach it), on a script
  reference in the built EXE that does not reach its string's exact bytes, on a redrawn image that does not decode to its drawing, and on
  a run-time joined message over its buffer or box (`tools/joins.py`: a new `part` string goes into a join there).
  `docs/polish.md` is fully ticked. Both phase 7 reviews' Important findings are fixed, and the second's two tooling
  Minors (widest digit in `joins.py`, minigame code addresses) (2026-12-26). One Minor is left open: Durand's warning
  03c358 (`script/events/ev172.json`) sounds certain of "might be too late"; a reword means that chapter's story review
  again.
- **Translation (phase 6):** 6,127 of 6,153 strings are English; the rest are digits, name-entry grid rows and strings the
  engine writes itself. Every batch (b001-b035, and b036-b042 for names, items, spells and menus) was reviewed by codex
  and its Critical and Important findings fixed or ruled on (D17); all 18 chapters passed the story review: 13 of events
  and their choices, 5 of what people say outside events (home, palace, taverns, shops, item notes). `tbl/story.tsv`
  maps those and lists what is skipped, with the reason. Check: `python -X utf8 tools/phase6.py`; it also fails when a
  string is in no chapter. b036-b042 are review-only groups: they list text already merged, so they have no
  `.out.tsv` and `batches.py check bNNN` does not apply; plain `batches.py check` covers their text. After any edit to a line of a chapter, that chapter must be written again and re-reviewed: `tools/batches.py chapters`, `qa_gate.py init`, `tools/review.py story FILE`,
  `qa_gate.py verdict` (the calls are in the skill's `references/translation.md`, Story pass).
- **Graphics (phase 6):** `tools/gfx_draw.py` draws 13 images, `tools/gfx.py` puts them in; `docs/re/graphics.md` lists every
  row. The logo stays Japanese (D4, D14). `BG5.DAT` and the opening movie are now surveyed (`tools/mdec.py`).
- **Engine (phase 5, `docs/re/font.md`):** `tools/engine/text.c` replaces the game's text drawing: proportional font,
  word wrap at 266 px, one byte per letter plus a dictionary (`tools/makedict.py` picks it again after large text
  changes), letter pairs in the small battle font, Latin name entry, English save title and load list.
- **Width gate:** `tbl/groups.tsv` (box of each string), `docs/boxes.tsv` (what fits, with a shot), `tools/fit.py`; the
  build refuses a line that does not fit. Keep the third line of a message to 256 px: a fox sits at its end. Group
  `part` strings are glued together at run time and may use no more bytes than the Japanese.
- **Run in the emulator on the English build:** all 76 screen scenes of `scenes.tsv` (no crash, one thumbnail each looked
  at, not a visual QA) and a few of the 172 events. **Not yet seen in the game:** Noir's "(...Only N days left...)" at home and Mylene's errand line (both joined from pieces, reworded last), the award screen, the card minigame's plate, the map's "Go here?" box, "Victory points", the second
  bad-ending card, nine of the ten corrected name plates (only 032134 was), and the lines reworded in phase 7 (the
  shop's quoted item name 00634c/006358/006364 is joined from pieces: look at it).
- **Next:** phase 8: the full tour on the English build (`warp.py regen --rom build/noir_en.cue`; the events were never
  toured on it), `qa_gate.py` manifest and visual-QA verdicts. To look at the map itself use `worldmap_en`: English has
  fewer pages before it, so a long `worldmap` run walks back into the village.
- **Unsettled:** Namama Nut (003628, 003694): note says 30 MP, effect says 40 MP, in Japanese too; the real number was
  not found in the code. Using one in the game would settle it.
- **Later:** `DUNDAT.DAT` not surveyed for graphics text; nobody has listened to the opening movie for speech. Debug tool
  gaps: monster rename (it shares the name-entry code, not seen in game yet), game over, long item lists.
- **Open bugs:** none known. The original game needs `tools/lua/seekfix.lua` to boot in PCSX-Redux.
- **Not checked:** keyboard input in the emulator's window (unattended session), and real hardware or other emulators.
- **Waiting on the user** (nothing here stops the work):
  - The staff names in the credits are the usual readings of the kanji; only Tadanobu Inoue was backed by a source (D15).
    Corrections welcome.
  - The logo is left in Japanese by D4. If an English logo ("Noir of the Black Eyes") is wanted after all, drafts exist
    for the still pictures, not for the movie (D14).
