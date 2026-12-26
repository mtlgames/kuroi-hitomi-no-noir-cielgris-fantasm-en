# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started (phase 0, setup, is done). Last build: unedited repack (2026-12-26).
- **Done:** repo wired, tools fetched, `tools/build.py` repacks the disc byte-identical (`tests/test_identity.py`), the
  game boots to its title menu headless through `tools/run_emu.py`.
- **Next:** phase 1. Find the text encoding, pointers, control codes and compression in `SLPS_014.50` and the `.DAT`
  files (`EV.DAT` and `MEV.DAT` look like event data by name; unchecked), look for earlier patches, survey graphics
  text. Boot and loader notes: `docs/re/boot.md`.
- **Open bugs:** none in the build. The original game needs `tools/lua/seekfix.lua` to boot in PCSX-Redux.
- **Not checked:** keyboard input in the emulator's window (unattended session). Scripted pad input passes `--selfcheck`.
- **Waiting on the user:** nothing.
