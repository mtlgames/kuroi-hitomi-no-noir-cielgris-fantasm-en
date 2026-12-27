# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release: done; all phases pass. v1.0, with subtitles for the opening and the endings, was published on
  2026-12-27 (D28): https://github.com/mtlgames/kuroi-hitomi-no-noir-cielgris-fantasm-en/releases/tag/v1.0
  `tools/build.py` makes the English build from `script/*.json` and redraws the graphics; `--identity` must keep
  passing: never edit `work/disc/tree/`.
- **Check (phase 9):** `python -X utf8 tools/release.py --version 1.0 --force` = build, check, smoke, leftover scan, QA
  verdicts, screenshots, text coverage, width, `docs/polish.md` and `docs/bugs.md` ticked, patch of Track 1, re-apply,
  patch audit. Writes `release/Kuroi_Hitomi_no_Noir_EN_v1.0.zip` (patch + `docs/release/README.md`; gitignored).
  Nine agent playtesters played cold boot to Cel, scenes of every story chapter and the ending, towns, shops, menus and
  battles; findings in `docs/bugs.md`. The zip was applied by hand to a clean dump and booted with its own `.cue`.
- **Check (phase 8):** `python -X utf8 tools/phase8.py` = smoke + `tour.py check` + `textcover.py` + `inkbox.py` on the
  centred cards + `qa_gate.py check`. It reads the last tour in `work/qa/` (not in the repo) and fails when that is older
  than the build. After a change to text, engine or graphics: build, `tools/tour.py run`, `check`, `sheets`, `phase8.py init`, `phase8.py again`, the skill's
  `vqa.py codex work/qa/chunks/recheck*.txt --verdicts work/qa/verdicts --brief docs/visual-qa-brief.md --glossary
  glossary.md`, `phase8.py`. A sheet whose pixels did not change keeps its verdict, so only a few come back.
- **What phase 8 covered:** every event played to its end on both builds, 8,000 lines compared pixel by pixel with the
  script, 6,133 of 6,153 strings seen on screen (`docs/text_unshown.tsv` says why the other 20 are not), about 770
  sheets judged by codex, screens and lists twice. Screens no event sets up are forced by calling the game's own routines
  (`tools/tour_calls.py`, `docs/re/events.md` "QA tour"). It does not cover: anything only a real playthrough reaches
  (phase 9's agent playtest), the four redrawn images the game never loads (`docs/re/graphics.md`).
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
- **Next:** player reports (GitHub issues). A fix needs the phase 8 steps above, then `release.py` with a new version
  number; publishing it is the owner's call.
- **After the clean-up of 2026-12-27** `build/`, the emulator, armips, xdelta3 and most of `work/` are gone: fetch the
  tools (`python tools/skill.py fetch_emu.py pcsx`, `armips`, `xdelta3`), then `tools/build.py` unpacks and builds again. The QA
  tour must run once more before the phase 8 and phase 9 checks can pass.
- **Not a bug:** "(...Only N days left..." (006d9c/006da8) never says "1 days": 8007f2f8 shows it only from 2 days up.
- **Human QA (2026-12-27):** the tab was tried, no session played yet. Phase 8 was run again on the subtitled build: 389
  runs, 8,016 lines, 0 findings; the 161 sheets that changed passed.
- **Voice (2026-12-27):** the 17 letters read aloud in the endings are subtitled too (`tbl/voice_subs.tsv`); no other
  voice lacks its words on screen (`docs/re/boot.md`). A listener who knows Japanese should check the transcripts.
- **Unsettled:** Namama Nut (003628, 003694): note says 30 MP, effect says 40 MP, in Japanese too; the real number was
  not found in the code. Using one in the game would settle it.
- **Later:** `DUNDAT.DAT` not surveyed for graphics text. The logo movie has no speech (transcribed 2026-12-27).
- **Open bugs:** none open; one waived for v1.0: a save made on the Japanese game shows 年目/月/日 in the load list
  until saved over (D25). The original game needs `tools/lua/seekfix.lua` to boot in PCSX-Redux.
- **Not checked:** keyboard input in the emulator's window (unattended session), and real hardware or other emulators.
- **Waiting on the user** (nothing here stops the work):
  - The staff names in the credits are the usual readings of the kanji; only Tadanobu Inoue was backed by a source (D15).
    Corrections welcome.
  - The logo is left in Japanese by D4. If an English logo ("Noir of the Black Eyes") is wanted after all, drafts exist
    for the still pictures, not for the movie (D14).
