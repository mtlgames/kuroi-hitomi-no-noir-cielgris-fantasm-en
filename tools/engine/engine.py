"""engine.py: the English text engine (docs/re/font.md): fonts, dictionary, and text.c compiled into the EXE.

    python -X utf8 tools/engine/engine.py preview "Some text"     draw a line with both fonts to work/engine/preview.png

tools/build.py calls Font(), Dictionary() and install(). The compiler is zig's clang, fetched once per clone:
    python -m pip install --target tools/zig ziglang==0.15.1"""
import hashlib
import re
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
ZIG = ROOT / "tools/zig/ziglang" / ("zig.exe" if sys.platform == "win32" else "zig")
WORK = ROOT / "work/engine"
BASE = 0x8000F800

# glyph codes 0x7f-0x91: the names font_main.txt uses, and the Shift-JIS character that stands for each in the script
SPECIAL = dict(zip("“”‘’…—é♥♪★○×→●△□・", range(0x80, 0x91)))
SJIS = {"“": 0x8167, "”": 0x8168, "‘": 0x8165, "’": 0x8166, "…": 0x8163, "—": 0x815C, "♪": 0x81F4, "★": 0x819A,
        "○": 0x819B, "×": 0x817E, "→": 0x81A8, "●": 0x819C, "△": 0x81A2, "□": 0x81A0, "・": 0x8145,
        # cp932 has neither: two unused codes stand in (the encoder below knows them)
        "é": 0x81AD, "♥": 0x81AE}
# full-width characters the game's own code or a kept string uses, drawn with the plain glyph
FULLWIDTH = {0x8140: " ", 0x81AB: "\n", 0x8149: "!", 0x8148: "?", 0x8144: ".", 0x8143: ",", 0x8146: ":", 0x8169: "(",
             0x816A: ")", 0x817C: "-", 0x8193: "%", 0x817B: "+", 0x815E: "/", 0x8160: "~"}
GLYPHS = 0x71 + 1  # codes 0x20-0x90
WRAP, NEWLINE = 266, 10
DICT_CODES = [*range(1, 10), *range(11, 0x20), *range(0xA0, 0xE0)]  # one byte each; 0x80-0x9f, 0xe0-0xff lead Shift-JIS

# free after the old routines are gone: section -> (address, size)
REGIONS = {".text": (0x80052870, 0x8005344C - 0x80052870), ".text.b": (0x800534A4, 0x800535C0 - 0x800534A4),
           ".text.s": (0x800634A8, 380), ".text.c": (0x80097A98, 512), ".text.d": (0x80097DE8, 276),
           ".text.e": (0x80074480, 1420), ".text.f": (0x800740D4, 940)}
POOL_CODE = 3600  # bytes of code (.text.p) that go into the text pool instead
GAME = {"LoadImage": 0x800BDA00, "DrawSync": 0x800BD754, "AddPrim": 0x800C05C8, "SetSprt": 0x800C0728,
        "Malloc": 0x80050974, "SetMode": 0x8005344C, "Animate": 0x800975B0, "DrawWindow": 0x80072C9C,
        "DrawCursor": 0x80082780, "SetSmall": 0x80064000, "EntryOpen": 0x80073E18, "Config": 0x800507AC,
        "Sound": 0x80080BAC, "Hand": 0x80082A08, "Free": 0x80050994,
        "StartFrame": 0x8005E824, "VSync": 0x800B6C88, "ClearOTag": 0x800BDB78, "GameFrame": 0x8005E6F0,
        "RollFrame": 0x800A99CC}
REPLACED = {0x80052870: "t_register", 0x80052A74: "t_layout", 0x80053004: "t_reset", 0x8005306C: "t_unregister",
            0x800530A4: "t_draw", 0x80053268: "t_reveal", 0x800534A4: "t_columns", 0x80097A98: "n_open",
            0x80097DE8: "n_draw", 0x800634A8: "s_text", 0x800760D8: "t_append", 0x800740D4: "e_draw",
            0x8007611C: "t_append",  # the game's: up to the first full-width blank, two bytes at a time
            0x80074480: "e_run"}
CODE = (0x3D204, 0xB5E00)


# ---- fonts ----

def read_font(path, rows):
    """{character: [row strings]}"""
    out, lines = {}, [x for x in path.read_text(encoding="utf-8").splitlines() if x and not x.startswith("; ")]
    for i in range(0, len(lines), rows + 1):
        assert lines[i].startswith("= "), (path.name, lines[i])
        names = lines[i][2:].split()
        grid = [x.split() for x in lines[i + 1:i + 1 + rows]]
        for k, name in enumerate(names):
            glyph = [r[k] for r in grid]
            assert len({len(r) for r in glyph}) == 1 and all(len(r) == len(names) for r in grid), (path.name, name)
            out[{"sp": " ", "DEL": "\x7f"}.get(name, name)] = glyph
    return out


class Font:
    def __init__(self):
        self.main = read_font(HERE / "font_main.txt", 11)
        self.small = read_font(HERE / "font_small.txt", 9)
        self.rows, self.adv = [], []
        for code in range(0x20, 0x91):
            name = next((n for n, c in SPECIAL.items() if c == code), chr(code))
            g = self.main[name]
            assert len(g[0]) <= 8, name
            self.rows.append(bytes(int(r.replace(".", "0").replace("#", "1").ljust(8, "0"), 2) for r in g))
            self.adv.append(len(g[0]) + 1)
        self.width = {(next((n for n, c in SPECIAL.items() if c == 0x20 + i), chr(0x20 + i))): a
                      for i, a in enumerate(self.adv)}

    def px(self, text):
        """Width of one line of plain text in the main font (12 px for a character it does not have)."""
        return sum(self.width.get(c, 12) for c in text)

    def wrap(self, text, width=WRAP):
        """The lines the engine draws ("\\n" = line break)."""
        lines, blank = [], self.width[" "]
        for part in text.split("\n"):
            words = part.split(" ")
            line, x = words[0], self.px(words[0])
            for word in words[1:]:
                w = self.px(word)
                if x and x + blank + w > width:
                    lines.append(line)
                    line, x = word, w
                else:
                    line, x = line + " " + word, x + blank + w
            lines.append(line)
        return lines

    def tables(self):
        full = sorted([(c, NEWLINE if ch == "\n" else ord(ch)) for c, ch in FULLWIDTH.items()]
                      + [(c, SPECIAL[ch]) for ch, c in SJIS.items()])
        return {"FONT": b"".join(self.rows), "ADV": bytes(self.adv),
                "FULL": b"".join(struct.pack("<HH", *x) for x in full) + bytes(4)}


# ---- text encoding ----

class Dictionary:
    """Common letter runs, one byte each. entries: list of plain strings, in DICT_CODES order."""

    def __init__(self, entries=()):
        assert len(entries) <= len(DICT_CODES)
        self.entries = list(entries)
        self.code = {e: c for e, c in zip(self.entries, DICT_CODES)}
        self.starting = {}
        for e in self.entries:
            self.starting.setdefault(e[:1], []).append(e)
        self.known = {}

    def encode(self, text, plain=False):
        """English text ("\\n" = line break) to the engine's bytes, NUL not included. Fewest bytes first."""
        if (text, plain) not in self.known:
            self.known[text, plain] = self.shortest(text, plain)
        return self.known[text, plain]

    def shortest(self, text, plain):
        n = len(text)
        best = [0] * (n + 1)
        pick = [None] * n
        for i in range(n - 1, -1, -1):
            c = text[i]
            raw = (bytes([NEWLINE]) if c == "\n" else struct.pack(">H", SJIS[c]) if c in SJIS
                   else c.encode("cp932"))
            best[i], pick[i] = best[i + 1] + len(raw), (1, raw)
            if not plain:
                for e in self.starting.get(c, ()):
                    k = len(e)
                    if text.startswith(e, i) and best[i + k] + 1 < best[i]:
                        best[i], pick[i] = best[i + k] + 1, (k, bytes([self.code[e]]))
        out, i = bytearray(), 0
        while i < n:
            k, raw = pick[i]
            out += raw
            i += k
        return bytes(out)

    def decode(self, raw):
        back = {c: e for e, c in self.code.items()}
        special = {v: k for k, v in SJIS.items()}
        out, i = [], 0
        while i < len(raw):
            b = raw[i]
            if 0x81 <= b < 0xA0 or b >= 0xE0:
                code = b << 8 | raw[i + 1]
                out.append(special.get(code) or raw[i:i + 2].decode("cp932"))
                i += 2
                continue
            out.append("\n" if b == NEWLINE else back[b] if b in back else chr(b))
            i += 1
        return "".join(out)

    def tables(self):
        """DICT (NUL-ended glyph runs) and DICT_AT, indexed by code < 0x20 or code - 0x80."""
        blob, at = bytearray(b"\0"), [0] * 0x60
        for e, c in zip(self.entries, DICT_CODES):
            at[c if c < 0x20 else c - 0x80] = len(blob)
            blob += bytes(ord(x) for x in e) + b"\0"
        return {"DICT": bytes(blob), "DICT_AT": struct.pack("<96H", *at)}


# ---- the small font: texture and pairs ----

SMALL_V, SMALL_ROWS, SMALL_MAX = 0xB0, 7, 9


class SmallFont:
    """names: every string the small font draws; letter pairs are picked so each fits SMALL_MAX sprites."""

    def __init__(self, font, names):
        self.font = font.small
        self.pairs = {}
        self.pick_pairs(sorted({n for n in names if len(n) > SMALL_MAX}))
        self.pack()

    def sprites(self, name):
        """The glyph runs s_text (text.c) makes of a name."""
        name = "".join(c if c in self.font else "?" for c in name.rstrip(" "))
        out, i, left = [], 0, len(name)
        while i < len(name):
            if left > SMALL_MAX and name[i:i + 2] in self.pairs:
                out.append(name[i:i + 2])
                i += 2
                left -= 1
            else:
                out.append(name[i])
                i += 1
        return out

    def px(self, name):
        return sum(sum(len(self.font[c][0]) + 1 for c in run) for run in self.sprites(name)) + 1

    def pick_pairs(self, names):
        while True:
            count = {}
            for n in names:
                s = self.sprites(n)
                if len(s) <= SMALL_MAX:
                    continue
                for a, b in zip(s, s[1:]):
                    if len(a) == len(b) == 1:
                        count[a + b] = count.get(a + b, 0) + 1
            if not count:
                break
            best = max(sorted(count), key=count.get)
            self.pairs[best] = None
        late = [n for n in names if len(self.sprites(n)) > SMALL_MAX]
        assert not late, f"too long for {SMALL_MAX} sprites: {late}"

    def pack(self):
        """Place every glyph and pair in the texture's 7 rows, past the digits the game draws its numbers with."""
        self.at = {}
        cursor = [0x60] + [0] * (SMALL_ROWS - 1)
        for run in [*self.font, *self.pairs]:
            w = sum(len(self.font[c][0]) + 1 for c in run) + 1
            row = next((r for r in range(SMALL_ROWS) if cursor[r] + w <= 256), None)
            assert row is not None, "the small font's texture is full: fewer letter pairs"
            self.at[run] = (cursor[row], row, w)
            cursor[row] += w

    def draw(self, texture):
        """Draw into the 256x80 4-bit sheet (list of rows of pixel values: 0 clear, 1 outline, 2 ink)."""
        for y in range(SMALL_ROWS * 11):
            texture[y][0x60 if y < 11 else 0:256] = [0] * (160 if y < 11 else 256)
        for run, (u, row, w) in self.at.items():
            ink, x = set(), 1
            for c in run:
                g = self.font[c]
                ink |= {(x + i, y + 1) for y, r in enumerate(g) for i, p in enumerate(r) if p == "#"}
                x += len(g[0]) + 1
            for x in range(w):
                for y in range(11):
                    near = any((x + i, y + j) in ink for i in (-1, 0, 1) for j in (-1, 0, 1))
                    texture[row * 11 + y][u + x] = 2 if (x, y) in ink else 1 if near else 0

    def tables(self):
        fallback = self.at["?"]
        single = b"".join(bytes(self.at.get(chr(c), fallback)) for c in range(0x20, 0x80))
        pairs = b"".join(p.encode("ascii") + bytes(self.at[p]) for p in self.pairs)
        return {"SMALL": single, "PAIRS": pairs + bytes(5)}


# ---- compiling ----

def zig(folder, *args):
    if not ZIG.exists():
        sys.exit("zig not found: python -m pip install --target tools/zig ziglang==0.15.1")
    r = subprocess.run([str(ZIG), *map(str, args)], cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit(f"zig {args[0]} failed:\n{r.stderr[-3000:]}")


def sections(elf):
    """({section: (address, bytes)}, {symbol: address}) of a linked 32-bit ELF."""
    shoff, = struct.unpack_from("<I", elf, 0x20)
    size, count, names = struct.unpack_from("<HHH", elf, 0x2E)
    heads = [struct.unpack_from("<10I", elf, shoff + size * i) for i in range(count)]

    def text(table, o):
        a = heads[table][4] + o
        return elf[a:elf.index(0, a)].decode()
    out, symbols = {}, {}
    for h in heads:
        if h[1] == 1 and h[2] & 2 and h[5]:
            out[text(names, h[0])] = (h[3], elf[h[4]:h[4] + h[5]])
        if h[1] == 2:
            for o in range(h[4], h[4] + h[5], 16):
                name, value = struct.unpack_from("<II", elf, o)
                symbols[text(h[6], name)] = value
    return out, symbols


def check_load_delays(name, addr, code):
    """MIPS-I: the instruction after a load must not read the loaded register, and a load must not sit in a branch
    delay slot whose target reads it (either way)."""
    words = struct.unpack(f"<{len(code) // 4}I", code)

    def reads(w):
        op, rs, rt = w >> 26, w >> 21 & 31, w >> 16 & 31
        if op == 0:
            return {rs, rt}
        if op in (2, 3, 15):
            return set()
        if op in (4, 5) or op >= 40:
            return {rs, rt}
        if op in (34, 38):  # lwl/lwr merge the pending value: allowed by the hardware
            return {rs}
        return {rs}

    def loaded(w):
        return w >> 16 & 31 if 32 <= w >> 26 <= 38 else 0
    for i, w in enumerate(words[:-1]):
        if w and w >> 26 not in (2, 3, 15) and w >> 21 & 31 == 28:
            sys.exit(f"$gp used in {name} at {addr + 4 * i:08x}")
        r = loaded(w)
        if not r:
            continue
        after = [i + 1]
        prev = words[i - 1] if i else 0
        if prev >> 26 == 0 and prev & 63 in (8, 9):  # jr/jalr: the code it lands on is not known here
            sys.exit(f"load in the delay slot of a jump register in {name} at {addr + 4 * i:08x}")
        op = prev >> 26
        if op in (1, 4, 5, 6, 7):
            off = (prev & 0xFFFF) - (0x10000 if prev & 0x8000 else 0)
            after.append(i + off)
        elif op in (2, 3):
            after = [((prev & 0x3FFFFFF) << 2 | 0x80000000) - addr >> 2]
        for k in after:
            if 0 <= k < len(words) and r in reads(words[k]):
                sys.exit(f"load delay hazard in {name} at {addr + 4 * i:08x}")


def compile_c(symbols):
    """Link text.c over the old routines. symbols: name -> address of the tables. -> ([(address, bytes)], {name: addr})"""
    WORK.mkdir(parents=True, exist_ok=True)
    source = (HERE / "text.c").read_bytes()
    regions = {**REGIONS, ".text.p": (symbols["POOL_CODE"], POOL_CODE)}
    memory = "\n".join(f"  R{i} (rx) : ORIGIN = {a:#x}, LENGTH = {n}" for i, (a, n) in enumerate(regions.values()))
    outs = "\n".join(f"  {'.code' + str(i)} : {{ *({s}) *({s}.2) }} > R{i}" for i, s in enumerate(regions))
    defs = "\n".join(f"{k} = {v:#x};" for k, v in {**GAME, **symbols}.items())
    drop = " ".join(f"*({s})" for s in (".comment", ".reginfo", ".pdr", ".mdebug*", ".MIPS.*", ".gnu.*", ".note*", ".eh_frame*", ".got*", ".data", ".bss"))
    script = f"MEMORY {{\n{memory}\n}}\n{defs}\nSECTIONS {{\n{outs}\n  /DISCARD/ : {{ {drop} }}\n}}\n"
    key = hashlib.sha1(source + script.encode() + Path(__file__).read_bytes()).hexdigest()
    here = WORK / key[:16]  # one folder per input: two builds at once must not share files
    done = here / "done"
    if not done.exists():
        here.mkdir(exist_ok=True)
        (here / "text.ld").write_text(script, encoding="utf-8")
        zig(here, "cc", "-target", "mipsel-freestanding-none", "-mcpu=mips1", "-Os", "-G0", "-fno-pic", "-mno-abicalls",
            "-ffreestanding", "-fno-builtin", "-fno-stack-protector", "-fno-sanitize=all", "-fomit-frame-pointer",
            "-Wall", "-Wno-unused-parameter", "-c", HERE / "text.c", "-o", "text.o")
        zig(here, "ld.lld", "-m", "elf32ltsmip", "--no-gc-sections", "-T", "text.ld", "text.o", "-o", "text.elf")
        done.write_text(key)
    parts, names = sections((here / "text.elf").read_bytes())
    out = []
    for i, (section, (addr, room)) in enumerate(regions.items()):
        at, code = parts[f".code{i}"]
        assert at == addr and len(code) <= room, (section, hex(at), len(code), room)
        check_load_delays(section, addr, code)
        used = f"{used}, {section} {len(code)}/{room}" if i else f"{section} {len(code)}/{room}"
        out.append((addr, code.ljust(room, b"\0") if section == ".text.p" else code))
    print(f"engine code: {used} bytes")
    extra = set(parts) - {f".code{i}" for i in range(len(regions))}
    assert not extra, f"unplaced sections: {extra}"
    return out, names


# ---- patching ----

def jal(a):
    return 0x0C000000 | a >> 2 & 0x3FFFFFF


def j(a):
    return 0x08000000 | a >> 2 & 0x3FFFFFF


NOP = 0
NAME_PLACES = 7  # calls of 0x800640cc that place a name from s_text; the others place numbers and stay as they are

# name entry: 10 rows of 13 characters, rows 6-9 end in a label (actions fixed in e_run, text.c)
GRID = ["ABCDEFGHIJKLM", "NOPQRSTUVWXYZ", "", "abcdefghijklm", "nopqrstuvwxyz", "", "0123456789", "-'.,!?&", "", ""]
GRID_LABELS = ["Next", "Back", "Reset", "Done"]


def grid_table():
    return {"GRID": b"".join((r.ljust(17) + (GRID_LABELS[i - 6] if i > 5 else "")).encode().ljust(26, b"\0")
                             for i, r in enumerate(GRID))}


# ---- subtitles of voice whose words are not on screen (subtitle in text.c) ----

SUB_FILE = ROOT / "tbl/voice_subs.tsv"  # track, start, end (seconds into the track), jp, en
SUB_SPRITES, SUB_COPIES, SUB_WIDTH = 40, 5, 256  # text.c has the same two counts
# track -> address of its record {channel, 0, first sector, sectors}: the opening, and 0x59-0x69 of the endings
SUB_TRACKS = {"open": 0x800F8710, **{f"{n:x}": 0x800F876E + 6 * n for n in range(0x59, 0x6A)}}


def subtitles():
    """{track: [(first vblank, last vblank, English with "\\n")]}"""
    out = {}
    for x in SUB_FILE.read_text(encoding="utf-8").splitlines()[1:]:
        assert x.count("\t") == 4, f"voice_subs.tsv: 5 columns: {x}"
        track, a, b, _, en = x.split("\t")
        assert track in SUB_TRACKS, f"voice_subs.tsv: no track {track}"
        out.setdefault(track, []).append((round(float(a) * 60), round(float(b) * 60), en.replace("[n]", "\n")))
    return out


def subtitle_tables(font, words, subs=None):
    subs = subtitles() if subs is None else subs
    at = 4 * (len(subs) + 1)
    text_at = at + sum(6 * (len(lines) + 1) for lines in subs.values())
    head, cues, blob, known = b"", b"", b"", {}
    for track, lines in subs.items():
        head += struct.pack("<HH", SUB_TRACKS[track] & 0xFFFF, at + len(cues))
        last = 0
        for a, b, text in lines:
            rows = text.split("\n")
            assert last <= a < b < 1 << 16, f"track {track}: subtitle times out of order: {text}"
            assert len(rows) <= 2 and all(font.px(x) <= SUB_WIDTH for x in rows), f"track {track}: too long: {text}"
            assert sum(-(-font.px(x) // 16) for x in rows) <= SUB_SPRITES, f"track {track}: too many sprites: {text}"
            if text not in known:
                known[text] = text_at + len(blob)
                blob += words.encode(text) + b"\0"
            cues += struct.pack("<3H", a, b, known[text])
            last = b
        cues += bytes(6)
    table = head + bytes(4) + cues + blob
    assert len(table) < 1 << 16, f"voice subtitles: {len(table)} bytes, 65535 can be addressed"
    return {"SUBS": table, "SUB_PRIMS": bytes(8 + 2 * (12 + 20 * SUB_COPIES * SUB_SPRITES))}


def target(a, w):
    """Where the MIPS branch or jump w at address a goes; None for any other instruction (jr/jalr included: their
    target is in a register)."""
    op, rs, rt = w >> 26, w >> 21 & 31, w >> 16 & 31
    if op in (2, 3):
        return (a + 4) & 0xF0000000 | (w & 0x3FFFFFF) << 2
    if op in (4, 5, 6, 7) or (op == 1 and rt in (0, 1, 16, 17)) or (op in (16, 17, 18) and rs == 8):
        return a + 4 + ((w & 0xFFFF) - (w << 1 & 0x10000)) * 4
    return None


# the original code a hook's jump leaves behind: nothing may enter it, so its own branches back into the hook never run.
# 80096130-80096327: the priced list's per-sprite loop, skipped by the `j 80096328` at 80096128 (80096320 branches back)
DEAD = [(0x80096130, 0x80096328)]


def hook_entries(exe, hooks, regions, redirected, dead=DEAD):
    """Branches and jumps of the original code that still land where it was replaced. exe: the original bytes; hooks:
    addresses of the replaced instructions; regions: [(start, end)] rewritten whole; redirected: addresses of the calls
    the engine repoints. A hook may only be entered at its first instruction, a region only by a repointed call, dead
    code not at all. Sources inside what was replaced or is dead no longer run."""
    spans = []
    for a in sorted(hooks):
        if spans and a == spans[-1][1]:
            spans[-1][1] = a + 4
        else:
            spans.append([a, a + 4])
    gone = [*regions, *dead]

    def inside(a, ranges):
        return any(lo <= a < hi for lo, hi in ranges)
    errors = []
    for o in range(*CODE, 4):
        a = o + BASE
        if inside(a, gone):
            continue
        to = target(a, struct.unpack_from("<I", exe, o)[0])
        if to is None or a in redirected:
            continue
        for lo, hi in spans:
            if lo < to < hi and not lo <= a < hi:
                errors.append(f"{a:08x} enters the hook {lo:08x}-{hi:08x} at {to:08x}")
        if inside(to, gone):
            errors.append(f"{a:08x} enters replaced code at {to:08x}")
    for o in range(0, len(exe) - 3, 4):  # a jump table or function pointer into code that is gone
        to = struct.unpack_from("<I", exe, o)[0]
        if inside(to, dead) and not inside(o + BASE, gone):
            errors.append(f"the word at {o + BASE:08x} points into dead code at {to:08x}")
    return errors


def install(exe, put, symbols):
    """Write the engine and its hooks. exe: the original bytes; put(offset, bytes, why): the build's one write
    function; symbols: table addresses. Returns the engine's symbol addresses."""
    code, names = compile_c(symbols)

    def word(a):
        return struct.unpack_from("<I", exe, a - BASE)[0]

    hooks, redirected = [], set()

    def patch(a, old, new, why):
        assert word(a) == old, f"{why}: {word(a):08x} at {a:08x}, expected {old:08x}"
        put(a - BASE, struct.pack("<I", new), why)
        hooks.append(a)

    for addr, blob in code:
        put(addr - BASE, blob, "engine code")
    inside = [(a, a + n) for a, n in REGIONS.values()]
    calls = {jal(old): jal(names[new]) for old, new in REPLACED.items()}
    dead = {jal(a): a for a in (0x80052BD8, 0x800534D0)}
    placed = 0
    last = None
    for o in range(*CODE, 4):
        a, w = o + BASE, struct.unpack_from("<I", exe, o)[0]
        if any(lo <= a < hi for lo, hi in inside):
            continue
        assert w not in dead, f"{a:08x} still calls {dead[w]:08x}"
        if w in calls:
            put(o, struct.pack("<I", calls[w]), "engine call")
            redirected.add(a)
            last = a if w == jal(0x800634A8) else last
        elif w == jal(0x800640CC) and last and a - last < 0xA0:
            put(o, struct.pack("<I", jal(names["s_place"])), "name position")
            placed += 1
            last = None
    assert placed == NAME_PLACES, f"{placed} name positions patched"

    patch(0x80061EE0, jal(0x800640CC), jal(names["s_place"]), "capture label position")

    # dialogue: no 「」 around the line, and its copy moves to a bigger buffer at the end of a bigger block
    patch(0x80073904, 0x24041000, 0x24041000 + 0x140, "dialogue block size")
    patch(0x80073A2C, 0x12600017, 0x10000017, "no dialogue brackets")
    patch(0x80073A30, 0x24500F84, 0x24501000, "dialogue buffer")
    patch(0x80073AE0, 0x24840F84, 0x24841000, "dialogue buffer")
    patch(0x80073AEC, 0x24620F84, 0x24621000, "dialogue buffer")

    # priced list: the row routine replaces the inner loop that placed the sprites by a fixed pitch
    for i, (old, new) in enumerate(((0x02A03021, 0x02402021), (0x02608021, jal(names["l_row"])), (0x24140008, NOP),
                                    (0x02112021, j(0x80096328)), (0x3C038013, NOP))):
        patch(0x8009611C + 4 * i, old, new, "priced list row")

    # spell names flying apart: after the original loop set delays and heights, set proportional positions
    patch(0x800639CC, j(0x800639EC), j(names["s_spread_stub"]), "spell name spread")

    # name entry: room for the name's own sprites at the end of its block
    patch(0x80073E1C, 0x2404253C, 0x2404253C + 2 * SMALL_MAX * 20, "name entry block size")
    # load list: the date from the card title goes one byte further, after the "Year " of its line
    for a in range(0x800944E8, 0x80094518, 4):
        w = word(a)
        if w >> 26 in (40, 42, 46):
            assert 0x11A0 <= w & 0xFFFF <= 0x11B1
            patch(a, w, w + 1, "load list date")
    # subtitles: the opening's frame routine, the staff roll's, and the usual one
    for a in (0x800A7424, 0x800A9A00):
        patch(a, jal(GAME["StartFrame"]), jal(names["v_start"]), "voice subtitles")
    patch(0x8005E758, jal(GAME["ClearOTag"]), jal(names["v_clear"]), "voice subtitles")
    # the ending stands still in VSync(n) while its letter is read: draw frames instead. After the roll its own routine
    # does, so its block is not freed (the ending never returns: it starts the EXE again)
    for a in (0x800A97CC, 0x800A97F0, 0x800A9834, 0x800A985C):
        patch(a, jal(GAME["VSync"]), jal(names["v_wait"]), "voice subtitles")
    patch(0x800A9930, jal(GAME["VSync"]), jal(names["v_roll_wait"]), "voice subtitles")
    patch(0x800A9EAC, jal(GAME["Free"]), NOP, "voice subtitles")
    # monster names are padded to 16 bytes: with 1-byte blanks
    patch(0x8004E89C, 0x24034081, 0x24032020, "monster name padding")
    bad = hook_entries(exe, hooks, inside, redirected)
    assert not bad, "code still jumps into what the engine replaced:\n" + "\n".join(bad[:20])
    return names


if __name__ == "__main__":
    from PIL import Image
    if len(sys.argv) != 3 or sys.argv[1] != "preview":
        sys.exit(__doc__)
    f = Font()
    lines = f.wrap(sys.argv[2])
    img = Image.new("L", (280, 13 * len(lines) + 24), 90)
    for n, text in enumerate(lines):
        x = 4
        for c in text:
            for y, r in enumerate(f.main.get(c, f.main["?"])):
                for i, p in enumerate(r):
                    if p == "#":
                        img.putpixel((x + i, 4 + 13 * n + y), 255)
            x += f.width.get(c, 12)
    x = 4
    for c in sys.argv[2][:60]:
        g = f.small.get(c, f.small["?"])
        for y, r in enumerate(g):
            for i, p in enumerate(r):
                if p == "#" and x + i < 280:
                    img.putpixel((x + i, 13 * len(lines) + 10 + y), 255)
        x += len(g[0]) + 1
    WORK.mkdir(parents=True, exist_ok=True)
    img.resize((img.width * 3, img.height * 3)).save(WORK / "preview.png")
    print("widths", [f.px(t) for t in lines])
