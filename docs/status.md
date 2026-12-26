# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started (phases 0 setup and 1 recon are done). Last build: unedited repack (2026-12-26).
- **Done:** repo wired, tools fetched, `tools/build.py` repacks the disc byte-identical (`tests/test_identity.py`), the
  game boots to its title menu headless through `tools/run_emu.py`. Recon (`docs/re/`): all script is Shift-JIS in
  `SLPS_014.50` behind plain pointers, own 11-row font, `MIT` compression read by `tools/mit.py`, graphics text listed.
- **Next:** phase 2. A warp to any scene from a cold boot. Leads: the script tables of {command, string pointer} pairs
  at 0xeb940-0x101000 (`docs/re/text.md`); the font's character list starts with what looks like debug-menu labels
  (デバッ...), unchecked, so look for a leftover debug menu. New Game reaches dialogue headless with
  `--route-str "4400 -;6 circle;800 -" --mash 90 --mash-key circle`.
- **Later:** name-entry grid needs a Latin version (0xe7bf0); messages are concatenated at run time; MIT compressor
  needed for graphics; `BG5.DAT`, `DUNDAT.DAT` and the opening movie not yet surveyed.
- **Open bugs:** none in the build. The original game needs `tools/lua/seekfix.lua` to boot in PCSX-Redux.
- **Not checked:** keyboard input in the emulator's window (unattended session). Scripted pad input passes `--selfcheck`.
- **Waiting on the user:** nothing.
