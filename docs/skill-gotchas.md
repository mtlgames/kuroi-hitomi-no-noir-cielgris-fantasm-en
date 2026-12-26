# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `references/emulator-qa.md` §PCSX-Redux: a game that stays black on the real BIOS too may send `CdlSeekL` and then `CdRead` without waiting; the read never completes. Swap the 0x15 for 2 (`CdlSetloc`) in RAM from Lua (here `tools/lua/seekfix.lua`).
- `references/emulator-qa.md` §PCSX-Redux: pc sampled at a frame boundary always sits in `VSync()`. Log the return addresses on the stack to see what a stuck game waits for (here `tools/lua/pcsample.lua`).
- `references/emulator-qa.md` §PCSX-Redux: with `--state-in`, a RAM patch made once from `L.on_frame` can be overwritten by the state load; re-apply it every frame.
- `scripts/scene_states.py`: save-case runs (`--sav-cases`) pass no `--var` and load the warp script only with `--sav-flag`, so a game that needs a RAM fix to boot (seekfix) needs the flag and a warp script that sets itself up (here `work/warp_loader.lua`).
- `scripts/emu.py`: `--var` refuses driver globals (`ROOT`, `KEYS`); name a warp script's own variables differently.
- `references/pipeline.md` §Identity: an unattended harness can run a check with an invalid stdin handle; any `subprocess` call that captures output then raises WinError 6 unless it passes `stdin=subprocess.DEVNULL` (here `tools/build.py`).
- `references/emulator-qa.md` §Debug tool: an event warp without the map's background and fade-in shows a black screen for short events; a stub at the call site does both before the event.
- `references/pipeline.md` §Marker: a replaced text routine must accept every argument the game passes, NULL included. Here one scene of 245 passed NULL and froze; only the full marker tour found it. Test the compiled code with `unicorn` too (`tests/test_engine.py`).
- `references/pipeline.md` §Marker: number routines may copy digit strings from a pointer table with a fixed step. Look for tables of one-character strings and keep them.
- `references/platform-ps1.md`: zig's clang builds MIPS I code for the PS1 (`-target mipsel-freestanding-none -mcpu=mips1 -G0`), but check load delays in the linked code yourself.
- `references/graphics.md` §Edit and re-import: a decompressor may stop at the compressed size and find the next image right behind the block. Zero padding is then decoded as pixels past the buffer (crash seconds later). Fill the block with longer encodings of the same data instead.
- `references/graphics.md` §Survey: a TIM sweep misses MDEC pictures. ffmpeg's `psxstr` reads both STR movies (put the 16 sync and header bytes of each 2352-byte sector back) and single stills (wrap each in the sectors of a one-frame movie): `tools/mdec.py`.
- `references/translation.md` §Review: a batch reviewer without the synopsis can "correct" a line into a contradiction the story pass then finds ("older sisters" when one is younger). Give the batch reviewer the who-is-who too.
- `assets/batches.py`: punctuation-only lines count as "no English needed", so `lint` passes while they are drawn in the Japanese font's full-width marks. List entries with an empty `en` once by hand.
- `references/pipeline.md` §Checks: a write log cannot authorize its own addresses. Derive the allowed ranges per kind of write from the original (here `tests/exe_ranges.py`), then check the log for overlap and bytes.
- `scripts/jp_left.py`: with an engine that packs text into one-byte codes, `--kanji-runs` reads it (and full-width letters) out of step; walk each pointed string in the engine's steps instead (here `tools/leftover.py`).
- `unicorn` (MIPS): 0x80000000 addresses run from physical 0, so `mem_map`/`mem_write` at 0; on Windows, Python's faulthandler prints a harmless "access violation" on `mem_map`.
- `assets/batches.py` `chapters`: it exits 1 for strings in no chapter, but names and menus always are, so a project learns to ignore the exit code and story lines in shared tables (talks at home, event choices) go unreviewed. Give the leftovers an explicit list, chapter or `skip` with a reason (here `tbl/story.tsv`), and look for speaker ids beside those strings too.
- `assets/batches.py` `story`: `split` and `chapters` both read it. A project that puts reviewer notes among its entries must drop them in `split` too; `--selftest` has no synopsis, so it does not see the crash.
- `references/emulator-qa.md` §Debug tool: for states no event sets up (full bag, every spell, a caught monster), have Lua call the game's own routines with poked memory, one after another as each returns (here `tools/debug/calls.lua`, scenes in `tools/tour_calls.py`). 40 scenes took an afternoon's worth of menus to seconds, and the same calls run on the original for the EN|JP pairs.
- `references/emulator-qa.md` §Visual QA: with a known font, compare every dialogue shot with the script pixel by pixel in code (`tools/tour.py check`: 8,000 lines in 30 s); it also catches a line that closes before the typewriter ends, and scenes where the two builds go different ways.
- `references/graphics.md` §Edit and re-import: a glyph sheet can have a second user with its own table of pieces (here the price panel, "Silv 2160er"). Search the EXE for the u, v bytes of every piece whose place or size changes, not only for the table already known.
- `references/pipeline.md` §Marker: a second append routine that copies two bytes at a time until a full-width blank passes the marker build (its ids are short); it only fails on a name in a padded buffer followed by one-byte text.
- `scripts/vqa.py` waits for a whole chunk before it writes a verdict file; watch `work/qa/vqa_raw/` for progress.
- PCSX-Redux Lua: key presses queued by two loops run one after the other, so a walk through a list and a separate "wait, then press" cannot overlap. Put both in one list of keys.
