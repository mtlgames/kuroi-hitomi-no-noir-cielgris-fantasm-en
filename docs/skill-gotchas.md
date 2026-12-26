# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `references/emulator-qa.md` §PCSX-Redux: a game that stays black on the real BIOS too may send `CdlSeekL` and then `CdRead` without waiting; the read never completes. Swap the 0x15 for 2 (`CdlSetloc`) in RAM from Lua (here `tools/lua/seekfix.lua`).
- `references/emulator-qa.md` §PCSX-Redux: pc sampled at a frame boundary always sits in `VSync()`. Log the return addresses on the stack to see what a stuck game waits for (here `tools/lua/pcsample.lua`).
- `references/emulator-qa.md` §PCSX-Redux: with `--state-in`, a RAM patch made once from `L.on_frame` can be overwritten by the state load; re-apply it every frame.
- `scripts/scene_states.py`: save-case runs (`--sav-cases`) pass no `--var` and load the warp script only with `--sav-flag`, so a game that needs a RAM fix to boot (seekfix) needs the flag and a warp script that sets itself up (here `work/warp_loader.lua`).
- `scripts/emu.py`: `--var` refuses driver globals (`ROOT`, `KEYS`); name a warp script's own variables differently.
- `references/pipeline.md` §Identity: an unattended harness can run a check with an invalid stdin handle; any `subprocess` call that captures output then raises WinError 6 unless it passes `stdin=subprocess.DEVNULL` (here `tools/build.py`).
- `references/emulator-qa.md` §Debug tool: an event warp without the map's background and fade-in shows a black screen for short events; a stub at the call site does both before the event.
