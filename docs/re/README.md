# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `events.md` | story event table, locations, screen entry points, the debug warp | event and location tables verified by the warp; script opcodes partly |
| `boot.md` | black boot in PCSX-Redux and its fix, file loader, libcd addresses, disc rebuild | verified, cause of the drop guessed |
| `text.md` | encoding, line breaks, pointers, text ranges, speakers, extraction, free space | encoding, pointers, ranges, extraction verified; free space partly guessed |
| `font.md` | the two fonts, their drawing code, and the English text engine that replaces it | verified |
| `compression.md` | `\x01MIT` blocks (`tools/mit.py`) | both directions verified |
| `graphics.md` | every Japanese graphics element (`tools/tim.py`, `tools/mdec.py`), its English and the tables that place it | TIMs, `BG5.DAT` and the movie surveyed; `DUNDAT.DAT` not |
