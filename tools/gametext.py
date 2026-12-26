"""gametext.py: the game's text (docs/re/text.md): codec, strings, references, and the dump to script/.

    python -X utf8 tools/gametext.py dump    write script/ from the unpacked dump; English already there is kept

All text is in SLPS_014.50. Strings are NUL-terminated Shift-JIS; the line break ↓ is written "[n]", and any byte that
would not come back unchanged is written "[XX]" (none of the game's strings needs it)."""
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "work/disc/tree/SLPS_014.50"
SCRIPT = ROOT / "script"

BASE = 0x8000F800  # RAM address of file offset 0
GP = 0x801294A4  # set by the entry code (lui gp at 0x9a7dc); the short strings are reached through it
CODE = (0x3D204, 0xB5E00)
EVENTS, EVENT_COUNT = 0x800FC55C, 173  # {setup, script, message table, extra}; docs/re/events.md
SPEAKERS = 0x800F72A0  # name pointer per speaker id (low byte of a message's command word), id 1 up to 82
SPEAKER_COUNT = 83
# lines the game shows under the wrong name (docs/decisions.md D19): who really says them. The build corrects them.
SPOKEN_BY = {0x01A870: "ベルナール", 0x032134: "ベルナール", 0x020D50: "バロン", 0x02E95C: "カレン",
             **dict.fromkeys((0x01BA98, 0x01B9FC, 0x02288C, 0x0227D8, 0x01D690, 0x02C954), "ノア")}
TALKS = (0xEB9F0, 0xEC9A8)  # {command, string pointer} pairs like the events': what people say outside events
# choice lists reached by script op 0x50 (its argument indexes 0x800fd0c4), not by the event's own list: list -> event
SHARED_CHOICES = {0x800FD09C: 64, 0x800FD0A4: 68, 0x800FD0AC: 106, 0x800FD0B4: 106, 0x800FD0BC: 109}
CODE_CHOICES = {0xDE84: 32, 0xDE94: 32, 0xDEAC: 32}  # string -> event: the list 0x8009ade0 builds, how to save Waz
RANGES = {"data": (0x800, 0x5338), "main": (0x5840, 0x3D204), "save": (0xB93C8, 0xB940C),
          "short": (0x119CAC, 0x11ACCE)}
GRID, GRID_ROWS, GRID_SIZE = 0xE7BF0, 10, 41  # name-entry character grid: fixed-size records
NEWLINE = "↓".encode("cp932")


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def is_pointer(w):
    return 0x80010000 <= w < 0x80200000


def decode(raw):
    out, i = [], 0
    while i < len(raw):
        b = raw[i]
        if (0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC) and i + 1 < len(raw):
            pair = raw[i:i + 2]
            if pair == NEWLINE:
                out.append("[n]")
                i += 2
                continue
            try:
                c = pair.decode("cp932")
            except UnicodeDecodeError:
                c = ""
            if c and c.encode("cp932") == pair and not "" <= c <= "":
                out.append(c)
                i += 2
                continue
        out.append(chr(b) if 0x20 <= b < 0x7F and chr(b) not in "[]" else f"[{b:02X}]")
        i += 1
    return "".join(out)


def encode(text):
    out = bytearray()
    for token in re.findall(r"\[n\]|\[[0-9A-F]{2}\]|[^\[\]]|[\[\]]", text):
        if token == "[n]":
            out += NEWLINE
        elif len(token) == 4:
            out.append(int(token[1:3], 16))
        elif token in "[]↓":
            raise ValueError(f"write {token!r} as [n] or [XX]: {text!r}")
        else:
            out += token.encode("cp932")
    return bytes(out)


def is_text(raw):
    """Shift-JIS with at least one full-width character and nothing escaped: not binary data, a path or a format."""
    s = decode(raw).replace("[n]", "↓")
    return "[" not in s and any(ord(c) > 0x7F for c in s)


def string_at(d, o):
    return d[o:d.index(0, o)]


def strings(d):
    """{file offset: bytes} of every text string, by range. Strings start on 4 bytes; a pointer table can run straight
    into the next string with no NUL, so pointer words are stepped over."""
    out = {}
    for name, (a, b) in RANGES.items():
        found, i = {}, a
        while i < b:
            if is_pointer(u32(d, i)):
                i += 4
                continue
            end = d.index(0, i)
            if end > i and is_text(d[i:end]):
                found[i] = d[i:end]
            i = (end // 4 + 1) * 4
        out[name] = found
    out["grid"] = {o: string_at(d, o) for o in range(GRID, GRID + GRID_ROWS * GRID_SIZE, GRID_SIZE)}
    return out


def references(d, spans):
    """{string offset: [slot]} for the offsets in spans ({offset: length}). Slots:
    w:OFF       a pointer word at file offset OFF
    li:HI/LO    lui at HI + addiu/ori at LO building the address
    gp:OFF      addiu rt, gp, imm at OFF
    load:OFF    a load instruction at OFF reading the string's bytes (a copy by value: the string cannot move or grow
                without patching that code)"""
    refs = {o: [] for o in spans}
    inside = {b: o for o, n in spans.items() for b in range(o, o + n + 1)}
    for o in range(0x800, len(d) - 3, 4):
        t = u32(d, o) - BASE
        if t in refs:
            refs[t].append(f"w:{o:06x}")

    regs = {28: (GP, None)}  # register -> (value, lui offset) for values known from lui or gp
    pending = None  # registers to forget once the delay slot has run
    for o in range(*CODE, 4):
        w = u32(d, o)
        op, rs, rt, rd, funct = w >> 26, w >> 21 & 31, w >> 16 & 31, w >> 11 & 31, w & 63
        simm = (w & 0xFFFF) - (0x10000 if w & 0x8000 else 0)
        drop, pending = pending, None
        dest, value = None, None
        if op == 15:
            dest, value = rt, ((w & 0xFFFF) << 16, o)
        elif op in (9, 13):
            dest = rt
            if rs in regs:
                full = (regs[rs][0] + simm) & 0xFFFFFFFF if op == 9 else regs[rs][0] | (w & 0xFFFF)
                hi = regs[rs][1]
                value = (full, None)
                if full - BASE in refs and (rs == 28 or hi is not None):
                    refs[full - BASE].append(f"gp:{o:06x}" if rs == 28 else f"li:{hi:06x}/{o:06x}")
        elif 32 <= op <= 38:
            dest = rt
            if rs in regs and (regs[rs][0] + simm - BASE) in inside:
                refs[inside[regs[rs][0] + simm - BASE]].append(f"load:{o:06x}")
        elif op in (8, 10, 11, 12, 14):
            dest = rt
        elif op == 0:
            if funct in (0x21, 0x25) and rt == 0 and rs in regs:  # move
                dest, value = rd, regs[rs]
            elif funct not in (8, 0x0C, 0x0D, 0x11, 0x13, 0x18, 0x19, 0x1A, 0x1B):
                dest = rd
        elif op in (16, 18) and rs in (0, 2):
            dest = rt
        if dest and dest != 28:
            if value is None:
                regs.pop(dest, None)
            else:
                regs[dest] = value
        if drop:
            for r in drop:
                regs.pop(r, None)
        if op == 3 or (op == 0 and funct == 9):  # call: caller-saved registers are lost
            pending = [*range(1, 16), 24, 25, 31]
        elif op == 0 and funct == 8 and rs == 31:  # return: end of the function
            pending = [r for r in range(1, 32) if r != 28]
    return refs


def messages(d):
    """Per event, [(string offset, speaker id)] of its message table: {command, string pointer} pairs."""
    for n in range(EVENT_COUNT):
        o = u32(d, EVENTS - BASE + 16 * n + 8) - BASE
        table = []
        while is_pointer(u32(d, o + 4)):
            table.append((u32(d, o + 4) - BASE, u32(d, o) & 0xFF))
            o += 8
        yield n, table


def talks(d):
    """{string offset: [speaker id]} of the talk table; two shopkeepers can share a line."""
    out = {}
    for o in range(*TALKS, 8):
        if is_pointer(u32(d, o + 4)):
            ids = out.setdefault(u32(d, o + 4) - BASE, [])
            if (who := u32(d, o) & 0xFF) not in ids:
                ids.append(who)
    return out


def choices(d):
    """{string offset: event number} of the choices an event offers (4th word of its entry in the event table)."""
    lists = [(u32(d, EVENTS - BASE + 16 * n + 12), n) for n in range(EVENT_COUNT)]
    out = dict(CODE_CHOICES)
    for start, n in [*lists, *SHARED_CHOICES.items()]:
        o = start - BASE
        for _ in range(2 if start in SHARED_CHOICES else 8 if start else 0):
            if not is_pointer(u32(d, o)):
                break
            out.setdefault(u32(d, o) - BASE, n)
            o += 4
    return out


def speaker_slots(d):
    """[(speaker id, name string offset)]"""
    return [(i, u32(d, SPEAKERS - BASE + 4 * i) - BASE) for i in range(1, SPEAKER_COUNT)]


def speaker_fixes(d):
    """{file offset of a message's speaker byte: right speaker id}, for SPOKEN_BY"""
    used = {who for _, table in messages(d) for _, who in table}  # ノア is in the list twice: the messages use 3, not 2
    names = {decode(d[o:d.index(0, o)]): i for i, o in speaker_slots(d) if i in used}
    out = {}
    for n in range(EVENT_COUNT):
        o = u32(d, EVENTS - BASE + 16 * n + 8) - BASE
        while is_pointer(u32(d, o + 4)):
            if name := SPOKEN_BY.get(u32(d, o + 4) - BASE):
                out[o] = names[name]
            o += 8
    return out


def extract(d):
    """{path under script/: [entry]}. Every string is listed once: speaker names first, then each event's lines in
    story order, then the rest by range: with its speaker when it is in the talk table, with its event when it is a
    choice an event offers."""
    found = strings(d)
    every = {o: s for group in found.values() for o, s in group.items()}
    refs = references(d, {o: len(s) for o, s in every.items()})
    names = {i: decode(every[o]) for i, o in speaker_slots(d)}
    files, taken = {}, set()
    talk = {o: " / ".join(dict.fromkeys(names[i] for i in ids if i in names)) for o, ids in talks(d).items()}
    choice = choices(d)

    def add(path, box, offset, speaker="", event=None):
        if offset in taken or offset not in every:
            return
        taken.add(offset)
        e = {"id": f"{offset:06x}", "jp": decode(every[offset]), "en": "", "box": box}
        if speaker:
            e["speaker"] = speaker
        if event is not None:
            e["event"] = f"ev{event:03d}"
        e["slots"] = refs[offset]
        files.setdefault(path, []).append(e)

    for _, o in speaker_slots(d):
        add("speakers.json", "speaker", o)
    for n, table in messages(d):
        for o, who in table:
            add(f"events/ev{n:03d}.json", "dialogue", o, SPOKEN_BY.get(o) or names.get(who, ""))
    for name, box in (("main", "system"), ("data", "data"), ("short", "short"), ("grid", "grid"), ("save", "save")):
        path = {"main": "system.json", "data": "data.json", "short": "short.json", "grid": "grid.json",
                "save": "save.json"}[name]
        for o in found[name]:
            add(path, box, o, talk.get(o, ""), choice.get(o))
    return files


def read_script():
    """{path under script/: [entry]} as committed."""
    return {p.relative_to(SCRIPT).as_posix(): json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(SCRIPT.rglob("*.json"))}


def dump():
    d = EXE.read_bytes()
    old = {e["id"]: e for es in read_script().values() for e in es}
    files = extract(d)
    for es in files.values():
        for e in es:
            prev = old.pop(e["id"], None)
            if prev:
                if prev["en"] and prev["jp"] != e["jp"]:
                    sys.exit(f"{e['id']}: the Japanese changed under existing English, not writing")
                e["en"] = prev["en"]
    lost = [i for i, e in old.items() if e["en"]]
    if lost:
        sys.exit(f"English for ids the dump no longer has, not writing: {lost[:10]}")
    for path in set(read_script()) - set(files):
        (SCRIPT / path).unlink()
    for path, es in files.items():
        out = SCRIPT / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(es, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{sum(map(len, files.values()))} strings in {len(files)} files under script/")


if __name__ == "__main__":
    if sys.argv[1:] != ["dump"]:
        sys.exit(__doc__)
    dump()
