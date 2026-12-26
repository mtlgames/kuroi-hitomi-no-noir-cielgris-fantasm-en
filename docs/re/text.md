# Text

All script text is in `SLPS_014.50` (file offsets below; RAM = offset + 0x8000f800). The `.DAT` files hold images and
sound only (`compression.md`, `graphics.md`). Re-checked by `tests/test_recon.py`.

## Encoding

**verified** (decoded strings match the screen; pointer test below):
- Shift-JIS, NUL-terminated, 4-byte aligned C string literals.
- `↓` (81 AB) is the line break. Dialogue has 1-3 lines, up to about 18 full-width characters each.
- No printf codes and no inline control bytes. The one exception seen is a leading 0x01 byte on `お姉さん` at 0x594b
  (the speaker-name list around 0x594c), meaning unknown.
- The engine draws the `「」` around dialogue itself (seen on screen; they are not in the strings). **guess**

**guess:**
- Some strings longer than a line have no `↓` (up to ~50 characters on one "line"), so at least one window wraps by
  character count. Find the drawing routine before choosing English line widths (phase 5).
- Messages are also built from parts at run time (strcat 0x800760d8 and number-to-text 0x8007617c, caller around
  0x80075500, e.g. `…を見つけました`). English word order will need care there.

## Pointers

**verified**: plain 32-bit little-endian RAM addresses, in data tables (0xeb940-0x101000 for the script) or built in
code by `lui` + `addiu`. Redirecting the 5099 table words that point into 0x5840-0x3d204 to one other string changed
the dialogue on screen to that string (`ptrall` run, New Game).

Script tables are {u32 command, u32 string pointer} pairs, e.g. at 0xf265c. **guess:** command low byte = opcode,
next byte = speaker or portrait.

## Text ranges

Strings with at least one kana or kanji; "ref" = found by a pointer word or a `lui`/`addiu` pair.

| File range | Strings | Ref | Content |
|---|---|---|---|
| 0x000800-0x005338 | 552 | 552 | monster, item, skill names and descriptions |
| 0x005840-0x03d204 | 5091 | 5089 | dialogue and event script, system messages (unref: 0x594b, one table false hit) |
| 0x0e7bf0-0x0e7d89 | 10 | 1 (table base) | name-entry character grid, 9 rows plus labels すすむ / もどる / やめた |
| 0x119cac-0x11acce | 348 | 348 | short strings: choices, enemy and place names, one-word reactions |

The name-entry screen means the English build needs a Latin grid there.

0x0c1cdc-0x0c28d2 decodes as text but is the font's character list (`font.md`), not script.

## Free space

- **verified** (pointer test): a string can move anywhere in loaded RAM, so the two script ranges above (about 230 KB
  with padding) can be repacked as one pool. 1-byte English would fit about twice the characters of the Japanese.
- **guess:** the font table and character list (0xb994c-0xc28d2, about 37 KB) become free once an English font
  replaces them.
- **guess:** more room by growing the EXE past BSS. The entry code at 0x800a9f5c zeroes 0x8012a4d8-0x80159c58 and the
  heap starts after that; the EXE image ends at 0x8012a800. Appended data would need the heap start moved up.
- Not free: the large zero run 0x0c28d2-0x0e40a8 has 327 references (run-time buffers).

No earlier fan translation was found (web search, 2026-12-26).
