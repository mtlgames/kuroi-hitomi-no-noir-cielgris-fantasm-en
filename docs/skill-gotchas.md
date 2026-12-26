# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `references/emulator-qa.md` §PCSX-Redux: a game that stays black on the real BIOS too may send `CdlSeekL` and then `CdRead` without waiting; the read never completes. Swap the 0x15 for 2 (`CdlSetloc`) in RAM from Lua (here `tools/lua/seekfix.lua`).
- `references/emulator-qa.md` §PCSX-Redux: pc sampled at a frame boundary always sits in `VSync()`. Log the return addresses on the stack to see what a stuck game waits for (here `tools/lua/pcsample.lua`).
- `references/emulator-qa.md` §PCSX-Redux: with `--state-in`, a RAM patch made once from `L.on_frame` can be overwritten by the state load; re-apply it every frame.
