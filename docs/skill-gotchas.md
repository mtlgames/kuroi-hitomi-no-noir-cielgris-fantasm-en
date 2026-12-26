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
- `unicorn` (MIPS): 0x80000000 addresses run from physical 0, so `mem_map`/`mem_write` at 0; on Windows, Python's faulthandler prints a harmless "access violation" on `mem_map`.
