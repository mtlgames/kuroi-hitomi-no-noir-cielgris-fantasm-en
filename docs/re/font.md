# Fonts and the text engine

Addresses are RAM (file offset + 0x8000f800). The game draws text with its own fonts; no BIOS `Krom2RawAdd` call exists.
**verified** unless marked: the routines were read in Ghidra (`tools/debug/ghidra/`), replaced, and the marker build
toured (`docs/status.md`); `tests/test_engine.py` runs the new code in a CPU emulator.

## The game's main font (dialogue, menus)

- Glyphs: 0x800c914c, 22 bytes each: 11 rows of 16 bits, big-endian in the row, 1 bit per pixel. Character list:
  0x800d14dc, Shift-JIS pairs in glyph order, 1531 characters; looked up linearly.
- Every distinct character on screen got one 16x13 cell (outlined, 4 bpp) in a 16x18 cell VRAM cache at (0x300, 0x100),
  and each character one sprite, moved by a fixed pitch. The routines, all replaced by `tools/engine/text.c`:
  register 80052870, layout 80052a74, reset 80053004, unregister 8005306c, draw 800530a4, reveal (typewriter) 80053268,
  width in columns 800534a4, narration 80097a98 / 80097de8, append 800760d8, name entry 80074480 / 800740d4.
- A second append, 8007611c, copies two bytes at a time up to a full-width blank and is used for names in padded buffers
  (a party member, the days left at home). It ran past one-byte English text; its callers now go to `t_append` too.
- The game calls layout with NULL for a box without text (town 4's arrival scene). The new code must return 0 there.

## The game's small font (battle names, spells, popups)

- 6x9 sprites from `SYSTEM.DAT` (block at 0x12998, MIT), placed by 800634a8 (window lists) and 80063848 (names and
  results that fly apart over a unit). Their callers are the only users: the pointer tables in `insert.SMALL_TEXT`.
- Flying text needs one sprite per character and has room for 9. Longer names use letter pairs drawn as one glyph.

## The English engine (`tools/engine/`)

- `text.c` is compiled with zig's clang (`tools/zig`, version in `engine.py`) and linked over the old routines; what
  does not fit goes into the text pool (`POOL_CODE`). The build prints how full each region is. The PS1's CPU has load
  delays and the compiler is told `mips1`; `check_load_delays` re-checks the linked code.
- A string is composed once, with proportional glyphs and word wrap at 266 px, into 16 px wide slices, one cache cell
  each. 288 cells, 36 strings; the string unused for longest is dropped. The sprites show the slices, so the callers'
  sprite buffers and the typewriter effect work as before (reveal counts pixels).
- `font_main.txt` (11 rows) and `font_small.txt` (9 rows) are the glyphs, as text. Preview:
  `python -X utf8 tools/engine/engine.py preview "Some text"`.
- Bytes: 0x20-0x7e ASCII, 0x0a line break, 0x01-0x1f and 0xa0-0xdf dictionary entries, 0x80-0x90 our specials
  (“ ” ‘ ’ … — é ♥ ♪ ★ ○ × → ● △ □ ・), which the script writes as themselves; any other Shift-JIS pair is drawn with
  the game's Japanese glyph. Full-width letters, digits and `FULLWIDTH` punctuation get the proportional glyph.
- The Japanese brackets 「」 around dialogue are no longer drawn.
- Name entry has a Latin grid (`engine.GRID`), 7 places.
- The page cursor (a fox) covers the end of a message's third line: keep that line to 256 px (`fit.FOX`).
