"""joins.py: the messages the game puts together at run time, checked whole. Run by tools/fit.py and the build.

A message of the group "part" is several strings, names and numbers appended into one buffer (800760d8, 8007611c, or
by value in the minigames). Each piece fitting its own bytes says nothing about the whole, so every join is listed here
as the code makes it, with its buffer, and checked with every name it can draw and the longest numbers:
  - the bytes and the NUL fit the buffer (stack buffers: from the buffer's offset to the next thing the function keeps);
  - a dialogue message wraps to 3 lines at most, the third short of the page cursor; a popup is one line.
Addresses in the comments are the code that joins."""
import itertools
import struct

import gametext

WRAP, LINES, FOX = 266, 3, 256
LABEL = 120  # popups drawn by 80097374 (docs/boxes.tsv: label)
STACK = 128  # the usual buffer: sp+0x10 up to sp+0x90
# parts no join draws: 「 』 brackets the code only compares with (043938), and the bracket path the engine patched out
UNJOINED = {0x119F44, 0x119F48, 0x11A1AC}

ITEMS, ITEM_COUNT = 0x800C834C, 77  # 24 bytes a row; name at +0, the unidentified name at +16
MONSTERS = 0x800C5578  # 44 bytes a row
SPELLS = 0x800C6E0C  # 24 bytes a row
TOWNS = 0x800F782C  # 24 bytes a row; long name at +4, short at +8
HUNTS, HUNT_COUNT = 0x800F75D8, 16  # 16 bytes a row: monster number (s16), ..., place name at +8


def alt(*choices):
    """one of several piece lists"""
    return ("alt", choices)


def num(digits):
    return ("num", digits)


DAYS, MONTH_DAY, MONEY, COUNT = num(3), num(2), num(5), num(3)
DATE = (0x005C2C, 0x11A21C, 0x11A220)  # "N days (by M/D): "


def date(head, mid, tail):
    """the deadline that starts a request: 80075544 and the like"""
    return alt([DAYS, head, MONTH_DAY, mid, MONTH_DAY, tail], [0x005C3C], [0x005C48])


def reward(a, b, none):
    """a minigame's pay, or nothing"""
    return alt([a, MONEY, b], [none])


ERRAND_PAY = 0x0069BC
JOINS = [  # (name, buffer bytes, "message" or "label", pieces)
    ("spell learnt 8004fc68", STACK, "message", ["spell", 0x0050BC]),
    ("item found 8005a0bc", STACK, "message", [alt(["item"], ["unknown"]), 0x0051C8]),
    ("monster caught 8005a1d4", STACK, "message", ["monster", 0x0051C8]),
    ("money found 8005a238", STACK, "message", [0x119F70, MONEY, 0x0051D8]),
    ("chest 8006d458", 120, "message",
     [0x11A088, alt(["unknown"], [0x11A08C, MONEY, 0x11A094], ["spell"]), 0x005840]),
    ("job pay 80076d24", STACK, "message", [0x00618C, MONEY, 0x0061A8]),
    ("day's work pay 8007816c", STACK, "message", [0x11A2D0, MONEY, 0x0062F0]),
    ("shop item 8007a27c", STACK, "message", [0x00634C, "item", alt([0x006358], [0x006364], [])]),
    ("arena points won 8007cff4", STACK, "message", [0x00686C, COUNT, 0x00687C]),
    ("arena points popup 8007d148", 24, "label", [0x0068A4, MONEY, 0x11A39C]),
    ("Jean's rare item 8007d42c", STACK, "message", [0x0068B4, "item", 0x0068D4]),
    ("Jean's pay 8007d4b0", STACK, "message", [0x11A3A0, MONEY, 0x0068E0]),
    ("Mylene's errand 8007d97c", STACK, "message",
     [0x11A3C8, DAYS, 0x006950, MONTH_DAY, 0x11A3CC, MONTH_DAY, 0x11A3D0, "item", 0x006960, "town", 0x006978]),
    ("errand done 8007dbe0", STACK, "message", [0x006998, MONEY, ERRAND_PAY]),
    ("errand late 8007dc28", STACK, "message", [0x0069DC, MONEY, ERRAND_PAY]),
    ("money popup 8007e630", STACK, "label", [0x11A3D8, MONEY, 0x11A3E0]),
    ("money popup 8007ee40", STACK, "label", [0x11A3E4, MONEY, 0x11A3EC]),
    ("days left 8007f47c", STACK, "message", [0x006D9C, DAYS, 0x006DA8]),
    ("monster joins 8009aa1c", STACK, "message", ["name", 0x00DEBC]),
    # requests, 800754f8 (callers' buffers: 128 bytes each); the two shown from the list add the town
    ("letter request 800755dc", STACK, "message", [date(*DATE), 0x11A228, "town_short", 0x005C58, 0x005C68]),
    ("escort request 80075748", STACK, "message",
     [date(*DATE), alt([0x11A230], [0x11A238], [0x11A240], [0x11A248]), "town_short", 0x005C74, 0x005C68]),
    ("hunt request 80075848", STACK, "message",
     [date(0x005C88, 0x11A21C, 0x11A250), alt(["town_short", 0x11A258], []), "hunt_place", 0x11A258, "hunt_monster",
      0x005C94]),
    ("story request 80075910", STACK, "message",
     [alt([date(0x005C88, 0x11A21C, 0x11A250), alt([0x005CA8], [0x005CEC], [0x005D5C])], [0x005D24], [0x005DA4])]),
    ("buying request 80075a34", STACK, "message", [date(*DATE), "town", 0x005E08, "item", 0x005E18]),
    ("work requests 80075a9c", STACK, "message", [alt([0x005E38], [0x005E60], [0x005E80], [0x005E9C], [0x005E54])]),
    # the minigames copy their pieces by value (8009cd20...), with full-width digits
    ("button mashing 8009cd20", STACK, "message",
     [0x03CE54, COUNT, 0x03CE60, reward(0x03CE6C, 0x03CE7C, 0x03CE90)]),
    ("order taking 8009e548", STACK, "message",
     [0x03CEA8, COUNT, 0x03CEB8, COUNT, 0x11AC80, 0x11AC84, reward(0x03CEC8, 0x03CED8, 0x03CEEC)]),
    ("chickens 8009fcbc", STACK, "message", [0x03CF24, COUNT, 0x11AC88, reward(0x03CF3C, 0x03CF4C, 0x03CF60)]),
    ("vegetables 800a2114", STACK, "message",
     [0x03CF8C, COUNT, 0x03CF98, COUNT, 0x03CFA8, COUNT, 0x11AC90, reward(0x03CFB8, 0x03CFC8, 0x03CFDC)]),
    ("laundry 800a3a6c", STACK, "message",
     [0x03CFF4, COUNT, 0x03D000, COUNT, 0x03D00C, COUNT, 0x03D01C, COUNT, 0x11AC98,
      reward(0x03D028, 0x03D038, 0x03D04C)]),
    ("fishing 800a5fd4", STACK, "message",
     [0x03D064, COUNT, 0x11ACAC, COUNT, 0x03D078, COUNT, 0x11ACB4, COUNT, 0x03D088,
      reward(0x03D094, 0x03D0A4, 0x03D0B8)]),
]


def pieces_of(pieces):
    """every string id the piece lists name"""
    for p in pieces:
        if isinstance(p, int):
            yield p
        elif isinstance(p, tuple) and p[0] == "alt":
            for choice in p[1]:
                yield from pieces_of(choice)


def expand(pieces):
    """the piece lists with no alt left"""
    if not pieces:
        yield []
        return
    head, rest = pieces[0], pieces[1:]
    if isinstance(head, tuple) and head[0] == "alt":
        for choice in head[1]:
            yield from expand([*choice, *rest])
    else:
        for tail in expand(rest):
            yield [head, *tail]


def names(exe, english):
    """{variable: [English it can stand for]}"""
    def column(table, stride, rows, at):
        out = []
        for i in range(rows):
            o = gametext.u32(exe, table - gametext.BASE + i * stride + at) - gametext.BASE
            if english.get(o):
                out.append(english[o])
        assert out, f"no names at {table:08x}+{at}"
        return list(dict.fromkeys(out))
    hunted = [struct.unpack_from("<h", exe, HUNTS - gametext.BASE + 16 * i)[0] for i in range(HUNT_COUNT)]
    monster_names = [english.get(gametext.u32(exe, MONSTERS - gametext.BASE + 44 * i) - gametext.BASE) for i in hunted]
    return {"item": column(ITEMS, 24, ITEM_COUNT, 0), "unknown": column(ITEMS, 24, ITEM_COUNT, 16),
            "monster": column(MONSTERS, 44, 143, 0), "spell": column(SPELLS, 24, 87, 0),
            "town": column(TOWNS, 24, 8, 4), "town_short": column(TOWNS, 24, 8, 8),
            "hunt_place": column(HUNTS, 16, HUNT_COUNT, 8),
            "hunt_monster": list(dict.fromkeys(n for n in monster_names if n)),
            "name": ["W" * 9]}  # a monster the player named: 9 letters, the widest one


def problems(english, words, font, exe):
    """english: {offset: text, "\\n" for a line break}; words: the build's dictionary."""
    out, values = [], names(exe, english)
    digit = max("0123456789", key=font.px)  # the engine draws the game's full-width digits proportionally
    size = {}  # text -> (bytes as the game appends it)

    def length(text):
        if text not in size:
            size[text] = len(words.encode(text))
        return size[text]
    for join, room, kind, pieces in JOINS:
        most_bytes, bad_width = (0, ""), None
        for flat in expand(pieces):
            slots = []  # [(text, bytes)] per piece
            for p in flat:
                if isinstance(p, int):
                    slots.append([(english.get(p, ""), length(english.get(p, "")))])
                elif isinstance(p, tuple):  # a number: full-width digits from the game, 2 bytes each
                    slots.append([(digit * p[1], 2 * p[1])])
                else:
                    slots.append([(t, length(t)) for t in values[p]])
            total = sum(max(n for _, n in s) for s in slots) + 1
            if total > most_bytes[0]:
                most_bytes = (total, "".join(max(s, key=lambda x: x[1])[0] for s in slots))
            if bad_width:
                continue
            for combo in itertools.product(*([t for t, _ in s] for s in slots)):
                text = "".join(combo)
                if kind == "label":
                    if "\n" in text or font.px(text) > LABEL:
                        bad_width = f"{font.px(text)} px, one line of {LABEL} fits: {text!r}"
                        break
                    continue
                lines = font.wrap(text, WRAP)
                if len(lines) > LINES:
                    bad_width = f"{len(lines)} lines, {LINES} fit: {text!r}"
                    break
                if len(lines) == LINES and font.px(lines[-1]) > FOX:
                    bad_width = f"the last line runs into the page cursor ({font.px(lines[-1])} px): {text!r}"
                    break
        if most_bytes[0] > room:
            out.append(f"{join}: {most_bytes[0]} bytes, the buffer has {room}: {most_bytes[1]!r}")
        if bad_width:
            out.append(f"{join}: {bad_width}")
    return out
