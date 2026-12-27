"""insert.py: the edited game files, from the unpacked dump, script/ and tools/engine/. Used by tools/build.py.

build(mode) -> {file name: bytes}. It writes build/<name>.writes.txt (every EXE write with the bytes it replaced, for
romdiff.py --writes) and build/<name>.strings.lua (where each string went, for the debug tool). Modes: "en" (the English in script/, else the Japanese), "marker" (tools/marker.py)."""
import bisect
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/engine")]
import engine  # noqa: E402
import fit  # noqa: E402
import gametext  # noqa: E402
import gfx  # noqa: E402
import joins  # noqa: E402
import mit  # noqa: E402

BASE = gametext.BASE
TREE = ROOT / "work/disc/tree"
SMALL_FONT = 0x12998  # SYSTEM.DAT: the kana sheet the name lists use (docs/re/font.md)
DICT_FILE = ROOT / "tools/engine/dict.txt"
MOVABLE = ("data", "main", "short")  # ranges whose strings can move


# The memory card title is joined from these at 80051df0 and must stay full-width; the load list (800942e4) cuts the
# date and time out of it by offset, so every piece keeps its length.
# The build uses these where script/ has no English. (0b93c8 is the title's buffer: overwritten before every save.)
CARD_TITLE = {0x5174: "Noir: File ", 0x119F18: " ", 0x119F1C: ", ", 0x119F24: "/", 0x119F28: "  ", 0x119F30: ":",
              0x119F34: "   "}
# The two lines of the load list, which the date (from byte 1, see engine.install) and the time (from byte 6) overwrite.
LIST_DATE, LIST_TIME = 0xD810, 0xD828
LIST_LINES = {LIST_DATE: "Year ", LIST_TIME: "Time: "}
CAPTURE = {0x11A038: "Get"}  # its position is set for exactly 3 sprites


def full_width(text):
    return "".join("\u3000" if c == " " else chr(ord(c) + 0xFEE0) for c in text).encode("cp932")


class Writes:
    """Every EXE write goes through put(): it logs the bytes it replaced and refuses to write twice."""

    def __init__(self, orig):
        self.orig, self.new, self.log, self.done = orig, bytearray(orig), [], []

    def put(self, off, data, why):
        if not data:
            return
        i = bisect.bisect_right(self.done, (off, 1 << 30))
        for o, n, w in self.done[max(0, i - 1):i + 1]:
            assert o + n <= off or off + len(data) <= o, f"{why} at {off:#x} overwrites {w} at {o:#x}"
        self.done.insert(i, (off, len(data), why))
        self.log.append((off, len(data), why))
        self.new[off:off + len(data)] = data

    def text(self):
        return "".join(f"{o:X} {self.orig[o:o + n].hex()} {bytes(self.new[o:o + n]).hex()} {why.replace(' ', '_')}\n"
                       for o, n, why in sorted(self.log))


class Pool:
    """Free EXE ranges, best fit."""

    def __init__(self, spans):
        self.free = []
        for a, b in sorted(spans):
            if self.free and a <= self.free[-1][1]:
                self.free[-1][1] = max(b, self.free[-1][1])
            else:
                self.free.append([a, b])

    def take(self, size, lo=0, hi=1 << 32, align=1):
        best = None
        for s in self.free:
            a = max(s[0], lo)
            a = (a + align - 1) // align * align
            if a + size <= min(s[1], hi) and (best is None or s[1] - s[0] < best[1][1] - best[1][0]):
                best = (a, s)
        if best is None:
            return None
        a, s = best
        i = self.free.index(s)
        self.free[i:i + 1] = [x for x in ([s[0], a], [a + size, s[1]]) if x[0] < x[1]]
        return a

    def left(self):
        return sum(b - a for a, b in self.free)


# one byte each in every build: LIST_DATE, then pieces of messages ("part") longer than the Japanese they replace
NEEDED = ["Year ", " silver", "Found ", "Take a letter to ", "This is: ","Victory points", "Handkerchiefs ",
          '." Yes, indeed!']
EMPTY = "[]"  # script/ English of a piece that must draw nothing


def dictionary(entries=None):
    if entries is None:
        entries = DICT_FILE.read_text(encoding="utf-8").splitlines() if DICT_FILE.exists() else []
        entries = [x.replace("_", " ") for x in entries if x]
    return engine.Dictionary([*NEEDED, *(x for x in entries if x not in NEEDED)])


def to_engine(text):
    """script/ text to the engine's plain form: [n] is the line break."""
    return text.replace("[n]", "\n").replace(EMPTY, "")


def page(exe, slot):
    """RAM window the lui of an li: slot reaches without changing it."""
    hi, lo = (int(x, 16) for x in slot[3:].split("/"))
    top = (gametext.u32(exe, hi) & 0xFFFF) << 16
    return (top - 0x8000, top + 0x8000) if gametext.u32(exe, lo) >> 26 == 9 else (top, top + 0x10000)


def insert_text(w, encoded, tables, original):
    """Place the tables and every string of encoded ({offset: bytes without NUL}), and repoint what refers to them.
    original: {offset: (jp bytes, slots)} for all strings. Returns (addresses of the tables, stats)."""
    exe = w.orig
    ranges = {o for name in MOVABLE for o in range(*gametext.RANGES[name], 4)}
    spans, fixed = [], []
    for o, (jp, slots) in original.items():
        if o in ranges and slots and not any(s.startswith("load") for s in slots):
            spans.append((o, o + (len(jp) + 4) // 4 * 4))
        else:
            fixed.append(o)
    pool = Pool(spans)
    room = pool.left()
    at = {"POOL_CODE": pool.take(engine.POOL_CODE, align=4) + BASE}
    for name, blob in sorted(tables.items(), key=lambda x: -len(x[1])):
        a = pool.take(len(blob), align=2)
        assert a is not None, f"no room for {name}"
        w.put(a, blob, f"table {name}")
        at[name] = a + BASE
    for o in fixed:
        jp = original[o][0]
        raw = encoded.get(o, jp)
        if raw != jp:
            assert len(raw) <= len(jp), f"{o:06x}: {len(raw)} bytes, only {len(jp)} fit (its bytes are copied by value)"
            w.put(o, raw + bytes(len(jp) - len(raw)), "text kept in place")

    moved = [o for o in original if o not in fixed]
    windows = {}
    for o in moved:
        ps = [page(exe, s) for s in original[o][1] if s.startswith("li")]
        if ps:
            windows[o] = (max(p[0] for p in ps) - BASE, min(p[1] for p in ps) - BASE)
    # narrowest choice first: strings tied to one page, then the longest
    shared, placed = {}, {}
    for o in sorted(moved, key=lambda o: (o not in windows, -len(encoded.get(o, original[o][0])), o)):
        raw = encoded.get(o, original[o][0]) + b"\0"
        lo, hi = windows.get(o, (0, 1 << 32))
        a = shared.get(raw)
        if a is None or not lo <= a < hi:
            a = pool.take(len(raw), lo, hi)
            assert a is not None, f"text does not fit: {o:06x}, {len(raw)} bytes, {pool.left()} left"
            w.put(a, raw, "text")
            shared.setdefault(raw, a)
        placed[o] = a
        for s in original[o][1]:
            if s.startswith("w:"):
                slot = int(s[2:], 16)
                assert gametext.u32(exe, slot) == o + BASE, f"slot {s} does not point at {o:06x}"
                w.put(slot, struct.pack("<I", a + BASE), "text pointer")
            elif s.startswith("li:"):
                slot = int(s.split("/")[1], 16)
                w.put(slot, struct.pack("<H", a + BASE & 0xFFFF), "text address in code")
            else:
                raise AssertionError(f"{o:06x}: slot {s} has no relocation")
    for a, b in pool.free:
        w.put(a, bytes(b - a), "free")
    return at, {"room": room, "left": pool.left(), "moved": {o: placed.get(o, o) for o in original}}


def small_font_block(data, small):
    """SYSTEM.DAT with the name-list font redrawn. The block must fit where it was: the next one follows it."""
    size = struct.unpack_from("<I", data, SMALL_FONT + 4)[0]
    raw = bytearray(mit.decompress(data, SMALL_FONT))
    pixels = 8 + struct.unpack_from("<I", raw, 8)[0] + 12
    width = 256
    sheet = [[raw[pixels + y * 128 + x // 2] >> 4 * (x & 1) & 15 for x in range(width)] for y in range(80)]
    small.draw(sheet)
    for y, row in enumerate(sheet):
        for x in range(0, width, 2):
            raw[pixels + y * 128 + x // 2] = row[x] | row[x + 1] << 4
    block = mit.compress(bytes(raw), size)
    assert mit.decompress(block) == raw
    assert len(block) == size, f"small font: {len(block)} bytes compressed, {size} fit"
    out = bytearray(data)
    out[SMALL_FONT:SMALL_FONT + size] = block
    return bytes(out)


# the strings the small font draws: pointer tables (address, stride, entries), single strings. Widths: docs/boxes.tsv.
# This is every caller of 800634a8 and 80063848. popup: attacks, effects on a unit, results.
SMALL_TEXT = {"monster": ([(0x800C5578, 0x2C, 143)], ()), "spell": ([(0x800C6E0C, 0x18, 87)], ()),
              "command": ([(0x800F38B4, 4, 7)], ()),
              "popup": ([(0x800C7634, 8, 12), (0x800C77F4, 8, 19)],
                        (0x530C, 0x5318, 0x5324, 0x5330, 0x11A058, 0x11A060, 0x11A068)),
              "capture": ([], (0x11A038,))}  # over a monster that can be caught: 3 sprites
MONSTER_FIELD = 16  # bytes a party member's name has


def small_names(entries, exe):
    """{offset: kind} of every string the small font draws; a string used twice gets its first kind."""
    out = {}
    for kind, (tables, single) in SMALL_TEXT.items():
        at = [gametext.u32(exe, a - BASE + i * stride) - BASE for a, stride, n in tables for i in range(n)]
        for o in (*at, *single):
            if o in entries:  # some monsters have no name
                out.setdefault(o, kind)
    return out


def script_english(entries):
    """{offset: the English of script/ in the engine's plain form}"""
    return {o: to_engine(e["en"]) for o, e in entries.items() if e["en"]}


def encode_all(words, english):
    """{offset: the game's bytes, NUL not included}"""
    return {o: full_width(t) if o in CARD_TITLE else words.encode(t, plain=o == LIST_TIME) for o, t in english.items()}


def expected(entries):
    """{offset: the bytes every reference to the string must reach in the English build, NUL not included}"""
    english = {**CARD_TITLE, **LIST_LINES, **CAPTURE, **script_english(entries)}
    return {**{o: gametext.encode(e["jp"]) for o, e in entries.items()}, **encode_all(dictionary(), english)}


def build(mode="en", lines=(), name="noir_en"):
    exe = (TREE / "SLPS_014.50").read_bytes()
    entries = {int(e["id"], 16): e for es in gametext.read_script().values() for e in es}
    original = {o: (gametext.encode(e["jp"]), e["slots"]) for o, e in entries.items()}
    font = engine.Font()
    names = small_names(entries, exe)
    fixed = {**CARD_TITLE, **LIST_LINES, **CAPTURE}
    if mode == "marker":
        import marker
        words, english = marker.make(entries, names, fixed, font)
    else:
        words, english = dictionary(), script_english(entries)
    bad = fit.problems(english, {o: words.encode(t) for o, t in english.items()},
                       {o: jp for o, (jp, _) in original.items()}, font)
    if mode == "en":  # the marker's "[id] ..." lines are no real joins
        bad += joins.problems(english, words, font, exe)
    assert not bad, "text does not fit (tools/fit.py):\n" + "\n".join(bad[:20])
    for o, text in dict(lines).items():
        assert o in entries, f"--line: no string {o:06x}"
        english[o] = to_engine(text)
    english = {**fixed, **english}
    encoded = encode_all(words, english)
    for o in CARD_TITLE:
        assert len(encoded[o]) == len(original[o][0]), f"{o:06x}: the card title needs {len(original[o][0]) // 2} letters"
    assert (len(encoded[LIST_DATE]), len(encoded[LIST_TIME])) == (1, 6), "the load list's lines moved: see LIST_LINES"
    small, box = engine.SmallFont(font, [english.get(o, "") for o in names]), fit.boxes()
    for o, kind in names.items():
        px, most = small.px(english.get(o, "")), box[kind][0]
        assert px <= most, f"{kind} name {o:06x}: {px} px, {most} fit: {english[o]}"
        assert kind != "capture" or len(english.get(o, "")) == 3, f"{o:06x}: the capture label has 3 letters"
        if kind == "monster":
            assert len(encoded.get(o, b"")) <= MONSTER_FIELD, f"monster name {o:06x} is over {MONSTER_FIELD} bytes"
    w = Writes(exe)
    tables = {**font.tables(), **words.tables(), **small.tables(), **engine.grid_table(),
              **engine.subtitle_tables(font, words)}
    at, stats = insert_text(w, encoded, tables, original)
    symbols = engine.install(exe, w.put, at)
    files = {"SYSTEM.DAT": small_font_block((TREE / "SYSTEM.DAT").read_bytes(), small)}
    if mode == "en":
        files, patches = gfx.build(files)
        for off, data in patches.items():
            w.put(off, data, "graphics table")
        for off, who in gametext.speaker_fixes(exe).items():
            w.put(off, bytes([who]), "right name plate")
    out = ROOT / "build"
    out.mkdir(exist_ok=True)
    (out / f"{name}.writes.txt").write_text(w.text(), encoding="ascii")
    (out / f"{name}.strings.lua").write_text("-- original address = address in this build (tools/debug/warp.lua)\nreturn {\n"
                                             + "".join(f"[{o + BASE:#x}]={a + BASE:#x},\n"
                                                       for o, a in stats["moved"].items()) + "}\n", encoding="ascii")
    (out / f"{name}.symbols.lua").write_text("-- the engine's routines in this build (tools/debug/tour.lua)\nreturn {\n"
                                             + "".join(f"{k}={v:#x},\n" for k, v in sorted(symbols.items())
                                                       if k.isidentifier()) + "}\n", encoding="ascii")
    if mode == "en":  # for the QA gate (tools/phase8.py): where each string is, and what it says
        (out / "strings.tsv").write_text("".join(f"{o:06x}\t{a + BASE:x}\n" for o, a in stats["moved"].items()
                                                 if o in entries), encoding="ascii")
        rows = [(f"{o:06x}", e["jp"], e["en"]) for o, e in sorted(entries.items())]
        group = dict(r.split("\t") for r in (ROOT / "tbl/groups.tsv").read_text(encoding="utf-8").splitlines()[1:])
        (out / "text.tsv").write_text("id\tgroup\tjp\ten\n" + "".join(
            f"{i}\t{group[i]}\t{jp}\t{en}\n" for i, jp, en in rows), encoding="utf-8")
    print(f"text: {len(english)} of {len(entries)} strings in English, {stats['room'] - stats['left']} of {stats['room']} "
          f"bytes used, {len(small.pairs)} letter pairs in the small font")
    return {"SLPS_014.50": bytes(w.new), **files}, {**at, **symbols}
