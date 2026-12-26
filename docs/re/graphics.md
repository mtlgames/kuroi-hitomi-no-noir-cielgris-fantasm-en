# Graphics text

Survey of every TIM on the disc: `python -X utf8 tools/tim.py` (915 images, 709 distinct, sheets and `index.tsv` in
`work/gfx/sweep/`), read by two review agents, 2026-12-26. Names are `FILE_offset[_offset in the MIT block]`.

## Japanese drawn as graphics (all in scope, decision D4)

| Image | Text | What it is | State |
|---|---|---|---|
| SYSTEM.DAT_000000_00000, _0119dc_00000, _06d000_00000 | 黒い瞳のノア / Cielgris Fantasm | title logo, three versions | see below |
| BG5B.DAT_d8c000, EV.DAT_61c000 | same | logo with art, logo on black | see below |
| SYSTEM.DAT_00fde0_00000 | はじめから / つづきから | title menu | to redraw |
| SYSTEM.DAT_029800_00000 | 称号 | award screen heading | to redraw |
| SYSTEM.DAT_02ad84_00000 | ドラゴンバスター, ダンジョンマスター, ダンジョンウオーカー, アリーナマスター, チキン, チキンマスター | award titles | to redraw |
| SYSTEM.DAT_030000_00000 | 勝利ポイント (with FIRST ... LAST BATTLE) | arena round banners | to redraw |
| SYSTEM.DAT_05a800_00000 | ...ターン (first characters unread) | minigame counter | to redraw, zoom first |
| SYSTEM.DAT_061000_00000 | small icons that may hold kanji | minigame icons | check in game |
| SYSTEM.DAT_073000_00000 | full staff roll | ending credits | to redraw in English (D3); check names zoomed |
| MAP2.DAT_027488_00000 | 17 place names, ここでいい？ / はい / いいえ | world map labels and confirm box | to redraw |
| SYSTEM.DAT_024000_00000 | small labels on the map picture | world map | check in game |
| SYSTEM.DAT_010200_00000 | 年目, 月, 日, 銀貨, 枚 (seen in game) | HUD glyph sheet: the date and money panel in every town | to redraw; check the sheet with other palettes for more |
| EV.DAT_63e000, EV.DAT_660000 | two full screens of narration | bad-ending cards | to redraw |
| MEV.DAT_051000, MEV.DAT_05a000 | small label and bag lettering | event pictures | check zoomed |
| MEV.DAT_0b4000, MEV.DAT_0c6000 | フラッシュバック1 / 3 | placeholder-looking cards | check whether shown |

The logo already carries the English name "Cielgris Fantasm"; D4 keeps a Japanese logo only if there is no official
English version. No official English release of this game exists, so under D4 the 黒い瞳のノア lettering is redrawn
in English too; the wording is chosen with the glossary (phase 6).

`SYSTEM.DAT_012998_00000` is a kana + Latin bitmap font used by some screens (not the EXE font).

## Video

`MOVIE.DAT` is one STR movie (320x216, 544 frames). Its frames have not been checked for text or speech: play it on
a build with the debug tool (phase 2). `XA2.DAT`, `*.X16`, `*.XA8` hold audio (no STR video headers).

## Not yet covered

- `BG5.DAT` (3.6 MB, not TIM, format unknown) and `DUNDAT.DAT`: not swept. Treat any Japanese art that shows up in
  the phase 5 marker tour and is not in this table as coming from there, and add it here.
- Text drawn at run time from the EXE font (menus, battle) is script text, not listed here.
