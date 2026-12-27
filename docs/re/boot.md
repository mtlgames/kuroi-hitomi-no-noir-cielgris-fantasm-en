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

## Opening picture and its voice

**verified** (disassembly, shots, CD position in savestates): 0x800a6e48 runs it. 255 frames of fade in, 1620 of picture, 255 of
fade out, one per vblank; 0x800a7414 draws a frame. In frame 63 0x80081ca8(0) starts the voice, `XA2.DAT` (channel 0,
33 s of speech, record at 0x800f8710), and keeps the vblank count of the start at 0x80129c30 and 1 at 0x80129c34. Circle,
Cross or Start (0x824) skips.

The subtitles: `v_start` (`tools/engine/text.c`) replaces the call at 0x800a7424, so its sprites are added first and lie
over the picture and the fade. The line is picked by vblanks since the start of the voice, so it cannot drift. The sector
being read matches that clock to 0.01 s in the emulator; hardware seek time is not known. Lines and times:
`tbl/voice_subs.tsv`, track `open` (seconds into the track; transcript agreed by three speech models).
## Other voice on the disc

**The endings** (verified): 0x800a9524(n) starts a track with 0x80081a44 and Noir reads a letter over the picture, about
62-74 s of a 147 s track; the staff roll then runs over the music. Record of track t (channel, 0, first sector u16,
sectors u16): 0x800f876e + 6t; the one playing is kept at 0x8012a54c.

| n | Track | Voice |
|---|---|---|
| 0 | 59 | to her father, traveling with Destin |
| 1 | 5a-5f | to the friend who likes her best (0x8012a99a + 1..6): Bernard, Durand, Celiena, Lucia, Coppe, Geno |
| 2 | 60 | to Destin, after dying for him |
| 3, 4 | 61, 62 | to her father: Destin recovering; crossing the sea alone |
| 5-10 | 63-68 | to the one who died in her place, in the order of 5a-5f |
| 11 | 69 | to her father, before the last battle |
| 12, 13 | - | bad endings, music only |

59-60 are channels 0-7 of the first half of `L000.XA8`, 61-68 of the second half, 69 is `L016.XA8`. Words: speech
recognition, two models plus a word-timed pass for the doubtful cuts (69: one model and the timed pass); nobody who speaks
Japanese has listened to them. The game stands still in VSync(n) while a letter is read, so `v_wait` draws frames there
instead; the waits last as long as before. `tour.py run ending59` ... `ending69` shows them.

**On screen already**, by transcribing every channel and comparing with the script: `O000.X16` (event lines),
`N000.X16` (town introductions), `M000.X16` (spell names), `S000.X16` (monster names), `B000.X16` (short shouts). Only a
battle cry, "Ei! Ei! Oh!" (`B000.X16` channel 10), has no text; it is not subtitled.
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
