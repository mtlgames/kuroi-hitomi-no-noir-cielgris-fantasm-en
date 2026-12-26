# Story events and the debug warp

Addresses are RAM (file offset + 0x8000f800).

## Event table (verified: `tools/debug/warp.py regen`, 173 scenes)

- 0x800fc55c: 173 entries of 16 bytes: {setup conditions, script, message table, list of choices or 0}.
- `0x80099628(a0 = n)` runs event n. main() calls it with 1 and 2 after New Game (call site 0x8004d604).
- The message table is {u32 command, u32 string} pairs, ending at the first word that is not a string pointer.
  The 173 tables cover 4448 of the 5073 strings in the two script ranges (`text.md`); the rest are system and place
  messages.
- Scripts are u16 opcodes (jump table 0x8001d778, 0x58 ops, 0x58 ends one). A leading 0x4d is a prefix. Ops
  0x2b-0x39, 0x4c, 0x50, 0x51 have variable length (**guess**: branches).

Events expect the map location to have drawn a background (0x8005e97c, id from the location table) and faded in
(0x80052728). Without both, a short event plays on a black screen.

## Locations

- Location table 0x800f782c, 0x18 bytes each: entries 0-7 are ニーケ, バスター, シャムール, ヒルヒラ, セル, ソレイラント,
  エーファン, アルディナ; byte 0x14 = background id.
- Current location: u16 at 0x8012a644, and its index in bits 17-23 of the same word. Writing both right after New Game
  (with the two opening events skipped) starts in that town. Without the write New Game starts in the home village,
  which is not in this table.
- World map: the village menu's last entry. Its place table is at 0x800f6998 (16 bytes each, x/y first).

## Other entry points (verified by the screen scenes)

- `0x8009b3c4()` the minigame menu (six games; launcher 0x8009c60c, event op 0x52).
- `0x80068a38(a0 = k)` enters dungeon k (ids at 0x800f7100); the world map handler is 0x80071390.
- `0x80074480(a0 = 0x8009a858, a1 = name buffer)` name entry, after 0x80073ba4. Name buffers from 0x8012a9b0.
- Event 68 is the ending narration and credits (op 0x4f, 0x800a9524).

## Warp

`tools/debug/warp.py` is the one entry point (`warp.lua` does the work, `screens.lua` defines the non-event screens,
`scenes.tsv` lists every scene). An event scene passes when the game reads a line of that event's own message table; a
screen scene when it reads the string, or runs the function, named in its definition. A proof flag says the code ran,
not that the picture is right: look at the shots (`work/states/<scene>.png`) after changing a route.

`warp.py view <string addresses>` is the string viewer: it puts those strings into the opening event's lines.

On a build with moved text the scenes still name the original's string addresses: `warp.py` passes the build's
`strings.lua` along as `MAP`. `--var TRACE=N` logs, from frame N, where a frozen game stands (pc, return addresses) and
the text cache. `tools/debug/shots.py` runs several scenes at once and lays out a sheet; with `--boxes` it takes the
measured shots `docs/boxes.tsv` names. `tools/debug/torture.py` shows the engine's hard cases.

## QA tour (`tools/tour.py`)

Plays every event to its end on both builds (`tools/debug/tour.lua` presses the buttons, once per entry of a choice
list), puts the lines no event showed into the viewer, and runs the screens. `tools/tour_calls.py` holds the states no
event sets up: `tools/debug/calls.lua` lets the game call its own routines with the arguments and memory given there.
The most useful ones, all verified by a shot:

| Address | What |
|---|---|
| 0x800738d8 (speaker, text), 0x80073c24 (tick), 0x80073ba4 | say a line, wait for the button, close the box |
| 0x80095844 (list, n) | choice list |
| 0x80097374 (slot, text, x, y), 0x8009754c (slot) | small label, and off |
| 0x800599cc (record, 1, 100) | battle: 6 pairs monster, level (ff ff = none), +0xc silver, +0xe item (4e = none), +0xf appraised, +0x11 background: must be 0 |
| 0x8004e480 (place, id, level, 0) | new party monster; the party is 64 x 44 bytes at 0x8012a9ae, name at +2 |
| 0x8008e288 (1), 0x8004eba0 | pause menu; "throw an item away" |
| 0x8007a3e0, 0x8007959c, 0x8007ade0, 0x8007ca80, 0x8007dcf0, 0x8007de6c | item shop, magic shop, academy, arena desk, manor, market stand |
| 0x8006e240, 0x800718e0, 0x800525dc (8006f020, -1, 0), 0x8006f9cc | the world map at the place in 0x8012a644; places open by flags 0x17-0x2b |
| 0x800a9524 (12 or 13) | the two bad endings |
| 0x80098abc (0-4) | arena banner |

Memory: bag 0x8012a846 (50 pairs item, appraised), spells 0x8012b864 (a bit each), requests 0x8012b86c (32 x 14 bytes),
silver by 0x80050874 (n), story flags 0x8012a668 (a bit each), hero 0x8012b4ae.

## Saves (verified: edited cards load, `warp.py regen`)

The save is the card's first data block: from +0x200 a u32 1, then the state struct (RAM 0x8012a640) as in memory,
with no checksum. `tools/debug/save.py` edits money, town, member names and HP (layout in its source; inventory not
mapped yet). `regen` has the game write a base card in the home village (`work/saves/village.mcd`, once), rebuilds
`work/saves/stress_*.mcd` from it and checks that each loads through つづきから.

There is no game-over screen: a lost battle costs a day (scene `battle_lost`), and the bad endings are 0x800a9524.
