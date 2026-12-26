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
| `font.md` | the 11-row 1bpp font and its character list | table verified, drawing code not analysed |
| `compression.md` | `\x01MIT` blocks (`tools/mit.py`) | decompression verified, no compressor |
| `graphics.md` | every Japanese graphics element (`tools/tim.py`) | TIMs surveyed; `BG5.DAT`, `DUNDAT.DAT` not |
