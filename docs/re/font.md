# Font

The game draws text with its own font in the EXE; no BIOS `Krom2RawAdd` call exists. **verified** (stub search; a
render of the table gives the character list's characters in order).

- Glyphs: file 0x0b994c (RAM 0x800c914c), 22 bytes each: 11 rows of 16 bits, big-endian in the row, 1 bit per pixel.
- Character list: file 0x0c1cdc (RAM 0x800d14dc), Shift-JIS pairs in glyph order, about 1531 characters.
- Lookup: routine near 0x80052bd8 searches the list linearly (limit 0x640 entries) and computes glyph = base + 22 * n.
  A character not in the list is not drawn. **guess** for the "not drawn" part.

The list has few Latin letters, so English needs new glyphs and, most likely, a proportional renderer. Draw and
upload code (around 0x80052a00-0x80052bd4, 0x14-byte sprite primitives) is not yet analysed: phase 5.
