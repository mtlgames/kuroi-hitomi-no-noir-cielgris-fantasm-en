# Text

All script text is in `SLPS_014.50` (file offsets below; RAM = offset + 0x8000f800). The `.DAT` files hold images and
sound only (`compression.md`, `graphics.md`). Re-checked by `tests/test_recon.py`.

## Encoding

**verified** (decoded strings match the screen; pointer test below):
- Shift-JIS, NUL-terminated, 4-byte aligned C string literals.
- `↓` (81 AB) is the line break. Dialogue has 1-3 lines, up to about 18 full-width characters each.
- No printf codes and no inline control bytes. The one exception seen is a leading 0x01 byte on `お姉さん` at 0x594b
  (the speaker-name list around 0x594c), meaning unknown.
- The engine drew the `「」` around dialogue itself (they are not in the strings), and wrapped at 19 characters.
- Messages are also built from parts at run time (append 0x800760d8, number-to-text 0x8007617c, callers around
  0x80075500, e.g. `…を見つけました`). English word order will need care there.

## Inserting English (`tools/insert.py`)

- The whole script (0x5840-0x3d204) is one pool: the build repacks it in English and redirects every `w:` and `li:`
  slot. `build/NAME.writes.txt` logs every byte changed, `build/NAME.strings.lua` maps old string addresses to new.
- `tbl/groups.tsv` says which box draws each string, `docs/boxes.tsv` what fits there; `tools/fit.py` is the gate and
  the build runs it too. Group `part` = pieces copied into fixed buffers: no more bytes than the Japanese.
- Kept as they are (text to the extractor, data to the code): the ten full-width digits behind the table 0x80110480
  and the minus sign 0x11ac78, which 8009bca0 copies 2 bytes at a time for the minigame results; and the title buffer
  0x0b93c8, overwritten before each save.
- Memory card title: put together at 80051df0 from full-width pieces (`CARD_TITLE`); the load list (800942e4) cuts the
  date and time out of it by position, so its pieces have fixed lengths (`LIST_LINES`). Read the comments in
  `insert.py` before changing one.
- `CAPTURE` ("Get") must stay 3 letters: its position is set for 3 sprites.

## Pointers

**verified**: plain 32-bit little-endian RAM addresses, in data tables (0xeb940-0x101000 for the script) or built in
code by `lui` + `addiu`. Redirecting the 5099 table words that point into 0x5840-0x3d204 to one other string changed
the dialogue on screen to that string (`ptrall` run, New Game).

Script tables are {u32 command, u32 string pointer} pairs, e.g. at 0xf265c. **verified** (names match what the lines
say): the command's low byte is the speaker id, an index into the name pointers at file 0xe7aa0 (RAM 0x800f72a0, ids
1-82; 1 = ？？？, 3 = ノア). **guess:** the next byte picks the window.

The short strings (0x119cac) sit among variables in the small-data area (`$gp` = 0x801294a4, set at file 0x9a7dc);
no string address is built from `$gp`. 214 strings have no pointer word: code reaches them by `lui` + `addiu`. The two
closing brackets 」 ） at 0x119f44/8 are not drawn from there: code at 0x43938 compares characters with them
(the old line-end handling; the new engine does not use it).

## Extraction (`tools/gametext.py dump` -> `script/`, `tests/test_text.py`)

**verified** (every entry encodes back to the dump's bytes; no run of two kana is left outside the list). 6153
strings: event lines in `script/events/evNNN.json` in story order with their speaker, speaker names, system messages,
names and descriptions (`data.json`), short strings, the name grid and the memory card title. A string used by several
events is listed once, under the first. Shift-JIS needs no table: `[n]` is ↓.

What people say outside events is in `system.json`. **verified:** the table 0xeb9f0-0xec9a8 has the events' format, so
these lines carry their `speaker`. An event's choices sit in lists of their own (4th word of its entry in the event
table; script op 0x50 picks one of the five lists at 0xed8c4); those outside the event files carry its `event`.
`tbl/story.tsv` says which of the other strings the story review reads and why the rest are left out.

`slots` says how each string is reached: `w:` pointer word, `li:` `lui` + `addiu`, `gp:` `$gp` relative, `load:`
**its bytes are loaded by value** (the code copies the literal with `lw`/`lwl`, a fixed number of bytes). A `load:`
string cannot be moved or made longer without patching that code: about 50 strings, mostly the save screen and the
minigame result messages. **guess:** the `li:`/`load:` scan is a linear register tracker, so it can miss a reference
whose `lui` is in another branch; the marker build (phase 5) is the check.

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
- The Japanese font and character list (0xb994c-0xc28d2) stay: kept Japanese strings are drawn with them. The marker
  build fills every box and uses 134 of the pool's 247 KB, so the room is not needed.
- **guess:** more room by growing the EXE past BSS. The entry code at 0x800a9f5c zeroes 0x8012a4d8-0x80159c58 and the
  heap starts after that; the EXE image ends at 0x8012a800. Appended data would need the heap start moved up.
- Not free: the large zero run 0x0c28d2-0x0e40a8 has 327 references (run-time buffers).

No earlier fan translation was found (web search, 2026-12-26).
