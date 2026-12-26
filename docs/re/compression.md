# Compression: `\x01MIT` blocks

**verified:** `tools/mit.py` decompresses all 587 blocks on the disc (SYSTEM, STAND2, DUN2, SD4, MAP2 `.DAT`) to the
size in their header, and every one is a TIM image (`tests/test_recon.py`). Transcribed from the EXE routine at
0x8004d634, called from 0x8004dab0 (which mallocs the output).

Header: `01 4D 49 54`, u32 block size (header included), u32 decompressed size, 7 code bytes c0..c6. Then the stream;
any byte that is not one of the codes is a literal.

| Code | Arguments | Meaning |
|---|---|---|
| c0 | x | literal x |
| c1 | a n | a repeated n+4 times |
| c2 | a b n | pair repeated n+3 times |
| c3 | a b c n | triple repeated n+2 times |
| c4 | a b c d n | four bytes repeated n+2 times |
| c5 | d n | copy n+4 bytes from d+4 back |
| c6 | lo hi n | copy n+5 bytes from (lo + hi*256)+5 back |

`mit.compress()` writes blocks the game reads (the small font in `SYSTEM.DAT` is one; roundtrip in
`tests/test_engine.py`). **verified** (0x8004dab0, 0x8004d634): the routine decodes every byte the header counts, never
looking at the decompressed size, and returns the address behind the block, rounded up to 4; the next block of a
container is read from there. So a changed block keeps its exact size. Padding it with zeros inside the header's size
writes past the end of the output buffer and crashes the game some seconds later; a smaller size loses the next image.
`mit.compress(raw, size)` fills a block to its size with escaped literals.
