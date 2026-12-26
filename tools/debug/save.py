"""save.py: edit a game-written PS1 memory card (stress saves and places the warp can't reach).

    python -X utf8 tools/debug/save.py BASE.mcd OUT.mcd [--money N] [--town 0-7] [--name SLOT=NAME].. [--hp SLOT=N]..
    python -X utf8 tools/debug/save.py work/saves/village.mcd --show

BASE is a card the game wrote (`warp.py regen` makes work/saves/village.mcd). Boot the result with emu.py --sav;
`warp.py regen` boot-checks the stress set (docs/re/events.md).

Layout (verified by loading edited saves): the save is the first block after the directory. From +0x200: u32 1, then
the game's state struct (RAM 0x8012a640) as it is in memory. No checksum over it."""
import argparse
import functools
import operator
import struct
import sys

BLOCK = 0x2000          # first data block
STATE = BLOCK + 0x204   # RAM 0x8012a640
LOCATION = STATE + 4    # u16 map id; bits 17-23 the town index
MONEY = STATE + 0x24    # u32
MEMBERS = STATE + 0xe70  # 0x2c bytes each: name (8 full-width chars, padded), then u16 HP, MP, max HP, max MP
SIZE, NAME_BYTES = 0x2c, 16
COUNT = 21


def member(slot):
    if not 0 <= slot < COUNT:
        sys.exit(f"member slot {slot}: 0-{COUNT - 1}")
    return MEMBERS + SIZE * slot


def pair(text):
    slot, value = text.split("=", 1)
    return int(slot), value


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("base")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--full", action="store_true", help="other games' saves in every free block")
    ap.add_argument("--money", type=int)
    ap.add_argument("--town", type=int)
    ap.add_argument("--name", action="append", default=[], type=pair)
    ap.add_argument("--hp", action="append", default=[], type=pair)
    a = ap.parse_args(argv)
    with open(a.base, "rb") as f:
        card = bytearray(f.read())
    if card[:2] != b"MC" or card[BLOCK:BLOCK + 2] != b"SC":
        sys.exit(f"{a.base}: not a card with a save in its first block")
    if a.money is not None:
        struct.pack_into("<I", card, MONEY, a.money)
    if a.town is not None:
        word, = struct.unpack_from("<I", card, LOCATION)
        struct.pack_into("<I", card, LOCATION, (word & 0xff010000) | a.town | a.town << 17)
    for slot, name in a.name:
        raw = name.encode("cp932")
        if len(raw) > NAME_BYTES:
            sys.exit(f"name {name!r}: over {NAME_BYTES} bytes")
        pad = "　".encode("cp932")  # as the game pads them
        card[member(slot):member(slot) + NAME_BYTES] = (raw + pad * NAME_BYTES)[:NAME_BYTES]
    for slot, value in a.hp:
        for offset in (0x12, 0x16):  # HP and its maximum
            struct.pack_into("<H", card, member(slot) + offset, int(value))
    if a.full:
        for block in range(1, 15):  # directory entry `block`, as a one-block save of another game
            entry = 0x80 * (block + 1)
            if card[entry] == 0x51 or card[entry] in (0x52, 0x53):
                continue
            frame = struct.pack("<IIH", 0x51, BLOCK, 0xFFFF) + f"BISLPS-00000FULL{block:02d}".encode()
            frame = frame.ljust(0x7F, b"\0")
            card[entry:entry + 0x80] = frame + bytes([functools.reduce(operator.xor, frame)])
            data = BLOCK * (block + 1)
            card[data:data + 4] = b"SC\x11\x01"
    if a.show:
        money, = struct.unpack_from("<I", card, MONEY)
        print(f"money {money}, location {struct.unpack_from('<I', card, LOCATION)[0]:08x}")
        for i in range(COUNT):
            m = member(i)
            name = card[m:m + NAME_BYTES].decode("cp932", "replace").rstrip("　\0")
            print(i, name, *struct.unpack_from("<4H", card, m + 0x12))
    if a.out:
        with open(a.out, "wb") as f:
            f.write(card)
    return 0


if __name__ == "__main__":
    sys.exit(main())
