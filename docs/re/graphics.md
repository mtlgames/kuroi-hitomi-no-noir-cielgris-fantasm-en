# Graphics text

Survey of every TIM on the disc: `python -X utf8 tools/tim.py` (915 images, 709 distinct, sheets and `index.tsv` in
`work/gfx/sweep/`), read by two review agents, 2026-12-26. Names are `FILE_offset[_offset in the MIT block]`.
Pictures in the PS1's video format (MDEC) are not TIMs: `python -X utf8 tools/mdec.py movie|stills`.

The English is drawn by `tools/gfx_draw.py` (one function per image, letters from the pixel font or `fonts/`), and
`tools/gfx.py` puts it into the build: `python -X utf8 tools/gfx.py` writes every redrawn image to `work/gfx/en/`.
No original art is in the repo. States: **redrawn**, **kept** (with the reason), **to redraw**. `tools/phase6.py` fails
while a row says "to redraw" or an image named "redrawn" has no function.

## Japanese drawn as graphics (all in scope, decision D4)

| Image | Text | What it is | English | State |
|---|---|---|---|---|
| SYSTEM.DAT_000000_00000 | 黒い瞳のノア / Cielgris Fantasm | title screen logo | - | kept (logo, D4) |
| SYSTEM.DAT_06d000_00000 | same | logo on black | - | kept (logo, D4) |
| SYSTEM.DAT_0119dc_00000 | same | small grey logo in the menu sheet | - | kept (logo, D4) |
| BG5B.DAT_d8c000 | same | brush logo beside the characters | - | kept (logo, D4) |
| EV.DAT_61c000 | same | outlined logo on black | - | kept (logo, D4) |
| MOVIE.DAT | same; "GUST PRESENTS" | opening movie: the logo forms and lands on the title art | - | kept (logo, D4) |
| BG5.DAT, picture 103 | same | grey brush logo beside the characters | - | kept (logo, D4) |
| SYSTEM.DAT_00fde0_00000 | はじめから / つづきから | title menu | New Game / Continue | redrawn |
| SYSTEM.DAT_029800_00000 | 称号 | award screen heading | Titles | redrawn |
| SYSTEM.DAT_02ad84_00000 | ドラゴンバスター, ダンジョンマスター, ダンジョンウオーカー, アリーナマスター, チキン, チキンマスター | award titles | Dragon Buster, Dungeon Master, Dungeon Walker, Arena Master, Chicken, Chicken Master | redrawn |
| SYSTEM.DAT_030000_00000 | 勝利ポイント (with FIRST ... LAST BATTLE) | arena round banners | Victory points | redrawn |
| SYSTEM.DAT_05a800_00000 | あと ... ターン; logo on a card back | card minigame | Turns ...; the logo is kept (D4) | redrawn |
| SYSTEM.DAT_05e800_00000 | ココ | sign on the chicken pen (missed by the survey, found in a tour shot) | IN | redrawn |
| SYSTEM.DAT_073000_00000 | full staff roll | ending credits | all roles and names (D3) | redrawn |
| MAP2.DAT_027488_00000 | 17 place names, ここでいい？ / はい / いいえ | world map labels and confirm box | names of the glossary; Go here? / Yes / No | redrawn |
| SYSTEM.DAT_010200_00000 | 年目, 月, 日, 銀貨, 枚, slanted and upright | glyph sheet of the date and money panel | Year, /, days, Silver | redrawn |
| EV.DAT_63e000, EV.DAT_660000 | two full screens of narration | bad-ending cards | translated | redrawn |
| MEV.DAT_0b4000, MEV.DAT_0c6000 | フラッシュバック1 / 3 | placeholder cards, not seen in the game | Flashback 1 / 3 | redrawn |
| SYSTEM.DAT_061000_00000 | none: the plates say ORDER and MISS | minigame icons | - | kept (already English) |
| SYSTEM.DAT_024000_00000 | smudges where a drawn map has names | parchment map | - | kept (unreadable in the original: part of the drawing) |
| MEV.DAT_051000, MEV.DAT_05a000 | invented signs on two paper bags | event pictures | - | kept (no real letters) |

D4: the Japanese logo stays because the game has no official English version. "Cielgris Fantasm" is in Latin letters in
the logo already.

## Tables that place the pieces of a sheet (EXE)

| Address | Layout | Used for |
|---|---|---|
| 0x800f6ad8 | 20 rows of 6 s16: x, y on the map, u, v, w, h | world map labels (rows 15-18 are the same place) |
| 0x800f7168 | rows of u, v, w, h (u8), tpage, clut (u16) | world map panels; row 32 is 日 after the days of a trip |
| 0x800f807c, 0x800f8090 | 9 x, y (u8); 9 u, v, w, h (u8) | labels of the date and money panel (8007fd60); its digits are placed by `addiu`s in 8007f800 |
| 0x801107a8 | 51 rows: y (u16), x, u, v, w (u8), all 14 high | staff roll (800a99cc); "Fin" is drawn from fixed u, v 0x50, 0xb0 |

`SYSTEM.DAT_012998_00000` is a kana + Latin bitmap font used by some screens (not the EXE font).

## Video format pictures

- `MOVIE.DAT`: one STR movie, 320x216, 544 frames, with sound (18.5 s). A sheet of every 18th frame shows no text but
  "GUST PRESENTS" and the logo. Nobody has listened to it for speech yet.
- `BG5.DAT`: 103 stills, each on a sector boundary (header: size, 0x3800, quantiser, version 2 or 3). All were looked at
  240 px wide: scenery without Japanese, except the last one (the logo).
- `XA2.DAT`, `*.X16`, `*.XA8` hold audio (no STR video headers).

## Not yet covered

- `DUNDAT.DAT` (256 KB, not TIM, format unknown): not swept. Treat any Japanese art that shows up in a tour and is not
  in this table as a missed row, and add it here.
- Text drawn at run time from the EXE font (menus, battle) is script text, not listed here.
