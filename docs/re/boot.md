# Boot and file loading

EXE `SLPS_014.50`: load address 0x80010000, entry 0x800a9f5c, size 0x11a800. RAM address = file offset + 0x8000f800.

## Black boot in PCSX-Redux

**verified** (qa-3 fork, SCPH-5500 BIOS, `tools/lua/cdtrace.lua` and `seekfix.lua`):
- The loader at 0x80081f7c looks up a file's LBA, sends `CdlSeekL` (0x15) at 0x8008205c without waiting for it, and
  returns. 0x80082084 then calls `CdRead`, sets a busy word at gp+0x794, and 0x800820d8 waits for the read callback
  (0x8008211c) to clear it.
- On PCSX-Redux the first such load (`SOUND2.DAT` entry 0, LBA 11450, 115 sectors) never finishes: the callback never
  runs and the screen stays black. OpenBIOS stays black too.
- Changing the two `addiu a0, zero, 0x15` (0x80082054, 0x80082068) to 2 (`CdlSetloc`) in RAM boots to the title.
  `tools/run_emu.py` does this for every run.

**guess:** the emulator drops a read issued while a seek is pending. Not tested on hardware or another emulator.

## Boot timeline (no input, with the fix)

Sepia still from about frame 1200, "GUST PRESENTS" 3300, title menu (はじめから / つづきから) by 4200.

## Resource table

**verified** (table bytes and the loader's code): 0x800f8b18 holds 12-byte entries {name pointer, LBA, sector count}.
A name pointer of 0 means "same file as the entry before, right after it"; LBAs are 0 in the EXE and filled in at run
time, by `CdSearchFile` for a named entry and by adding the previous sector counts for the rest. Moving or growing a
`.DAT` file is therefore fine as long as each entry's sector count here is kept in step. File names start at
0x800166b8. **guess:** all the `.DAT` files named there go through this one table; only its first 24 entries were read.

## libcd / libetc entry points

**guess**, named from how the callers use them and what the trace shows; not matched against PsyQ signatures:
0x800b6c88 VSync, 0x800b7c74 CdControl, 0x800b7c2c CdSync, 0x800baa28 CdRead, 0x800bacc8 CdReadCallback,
0x800b99b8 CdSearchFile. main() is at 0x8004d4b4.

## Disc

**verified:** mkpsxiso 2.30 rebuilds the unpacked disc byte-identical (`tests/test_identity.py`). It writes one .bin
holding both tracks. Track 2 is `DAMMY.DA` (audio).
