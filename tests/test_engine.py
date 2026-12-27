"""Phase 5: the English text engine, its encoders, and the edited EXE (tools/insert.py, tools/engine/)."""
import random
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/engine"), str(ROOT / "tests")]
import build  # noqa: E402
import engine  # noqa: E402
import fit  # noqa: E402
import gametext  # noqa: E402
import insert  # noqa: E402
import mit  # noqa: E402

BASE = gametext.BASE
RET = 0x8000F100  # where a called routine returns to (unused kernel RAM)
SAMPLE = "The “quick” brown fox — né ♥… jumps  over\nthe lazy dog. (黒い瞳) 100%"


def test_dictionary_roundtrip():
    words = insert.dictionary(["quick ", "the ", "qu", "ick", "lazy dog"])
    raw = words.encode(SAMPLE)
    assert words.decode(raw) == SAMPLE and b"\0" not in raw
    assert len(raw) < len(words.encode(SAMPLE, plain=True))
    assert words.encode("Year ") == bytes([engine.DICT_CODES[0]])


def test_mit_roundtrip():
    rng = random.Random(1)
    for raw in (b"", b"a", b"abcd" * 90 + bytes(700), bytes(rng.randrange(256) for _ in range(900)),
                bytes(rng.choice(b"\0\0\0\x11\x12") for _ in range(6000))):
        assert mit.decompress(mit.compress(raw)) == raw
    for more in (1, 7, 300):  # filled to a size: the game decodes all the bytes the header counts
        size = len(mit.compress(raw)) + more
        block = mit.compress(raw, size)
        assert len(block) == size and mit.decompress(block) == raw


@pytest.fixture(scope="module")
def marker():
    """(original EXE, marker EXE, symbols, its text, its dictionary)"""
    if not build.CUE.exists():
        pytest.skip("no dump in rom/")
    build.unpack()
    import marker as m
    seen = {}
    make = m.make

    def keep(*args):
        seen["words"], seen["text"] = make(*args)
        return seen["words"], seen["text"]
    m.make = keep
    try:
        files, symbols = insert.build("marker", name="test")
    finally:
        m.make = make
    return (insert.TREE / "SLPS_014.50").read_bytes(), files["SLPS_014.50"], symbols, seen["text"], seen["words"]


def test_every_pointer_finds_its_text(marker):
    exe, new, _, text, words = marker
    entries = {int(e["id"], 16): e for es in gametext.read_script().values() for e in es}
    checked = 0
    for o, want in text.items():
        for slot in entries[o]["slots"]:
            if slot.startswith("w:"):
                a = gametext.u32(new, int(slot[2:], 16))
            elif slot.startswith("li:"):
                hi, lo = (int(x, 16) for x in slot[3:].split("/"))
                low = gametext.u32(new, lo)
                imm = low & 0xFFFF
                a = (gametext.u32(new, hi) << 16 & 0xFFFFFFFF) + (imm - (imm >> 15 << 16) if low >> 26 == 9 else imm)
            else:
                continue
            at = a - BASE
            assert words.decode(new[at:new.index(b"\0", at)]) == want, (hex(o), slot)
            checked += 1
    assert checked > 6000


def test_writes_are_logged_and_in_range(marker):
    exe, new, *_ = marker
    log = [x.split() for x in (ROOT / "build/test.writes.txt").read_text(encoding="ascii").splitlines()]
    copy = bytearray(exe)
    for off, old, fresh, _ in log:
        o = int(off, 16)
        assert copy[o:o + len(old) // 2] == bytes.fromhex(old)
        copy[o:o + len(fresh) // 2] = bytes.fromhex(fresh)
    assert copy == new and len(new) == len(exe)
    assert new[:0x800] == exe[:0x800]  # the EXE header


@pytest.fixture(scope="module")
def cpu(marker):
    unicorn = pytest.importorskip("unicorn")
    from unicorn import mips_const as r
    _, new, symbols, *_ = marker
    mu = unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 | unicorn.UC_MODE_LITTLE_ENDIAN)
    mu.mem_map(0, 0x200000)  # unicorn maps 0x80000000 here, but its mem_read/mem_write do not

    class Ram:
        def mem_write(self, a, data):
            mu.mem_write(a & 0x1FFFFF, data)

        def mem_read(self, a, n):
            return bytes(mu.mem_read(a & 0x1FFFFF, n))
    ram = Ram()
    ram.mem_write(0x80010000, new[0x800:])
    for name in ("LoadImage", "DrawSync", "AddPrim"):  # graphics: return at once
        ram.mem_write(engine.GAME[name], struct.pack("<II", 0x03E00008, 0))

    def call(name, *args):
        for reg, value in zip((r.UC_MIPS_REG_A0, r.UC_MIPS_REG_A1, r.UC_MIPS_REG_A2, r.UC_MIPS_REG_A3), args):
            mu.reg_write(reg, value)
        mu.reg_write(r.UC_MIPS_REG_SP, 0x801FF000)
        mu.reg_write(r.UC_MIPS_REG_RA, RET)
        mu.emu_start(symbols[name], RET, count=5_000_000)
        assert mu.reg_read(r.UC_MIPS_REG_PC) == RET, f"{name} did not return"
        return mu.reg_read(r.UC_MIPS_REG_V0)
    return ram, call


def test_engine_wraps_like_the_width_gate(marker, cpu):
    """tools/fit.py measures with Font.wrap: the compiled engine must break the same lines at the same width."""
    mu, call = cpu
    *_, words = marker
    font, rng = engine.Font(), random.Random(5)
    vocabulary = (SAMPLE + " W illll Mm, wyvern's incomprehensibilities I a").replace("\n", " ").split(" ")
    texts = [SAMPLE, "", " ", "a", "W" * 33, "W" * 32 + " i", "x\n\ny"]
    texts += [" ".join(rng.choice(vocabulary) for _ in range(rng.randrange(1, 28))) for _ in range(300)]
    for text in texts:
        mu.mem_write(0x801F0000, words.encode(text) + b"\0")
        want = max(font.px(line.rstrip(" ")) for line in font.wrap(text))
        got = call("t_columns", 0x801F0000)
        assert abs(got - -(-want // 12)) <= (1 if text.endswith(" ") or "  " in text else 0), (text, got, want)


def test_engine_survives_no_text_and_a_full_cache(marker, cpu):
    """NULL means no text (the game passes it in town 4's arrival scene), and more strings than slots or cells fit."""
    mu, call = cpu
    *_, words = marker
    prims = 0x801E0000
    call("t_reset")
    assert call("t_layout", 0, prims) == 0 and call("t_columns", 0) == 0
    for i in range(120):
        at = 0x801F0000 + 0x100 * (i % 100)
        mu.mem_write(at, words.encode(f"{i} " + "the quick brown fox " * (i % 9)) + b"\0")
        call("t_register", at)
        if i % 7 == 0:
            call("t_unregister", at)
        assert call("t_layout", at, prims) > 0
        assert call("t_layout", 0, prims) == 0
        call("t_draw", 0, prims, 0x801D0000, 0)
    links = struct.unpack("<288H", mu.mem_read(0x8012DE30, 576))
    owned = set()
    for i in range(36):
        text, _, _, head = struct.unpack("<IIHH", mu.mem_read(0x8012E070 + 12 * i, 12))
        cell = head & 0x1FF
        while text and cell != 0x1FF:
            assert links[cell] & 0x8000 and cell not in owned
            owned.add(cell)
            cell = links[cell] & 0x1FF
    assert len(owned) == sum(x != 0 for x in links)  # no cell leaks


def test_voice_subtitles_follow_the_voice(marker, cpu):
    """Each line of tbl/voice_subs.tsv is drawn in its time on its own track, and nothing between lines, without the
    voice or on another track."""
    mu, call = cpu
    *_, symbols, _, words = marker
    subs = engine.subtitles()
    table = engine.subtitle_tables(engine.Font(), words, subs)["SUBS"]
    assert mu.mem_read(symbols["SUBS"], len(table)) == table
    # stubs, written once: unicorn keeps running the old code when code it ran is written again
    now, clock = 0x801F8000, 0x8012E220  # the vblank count the stub returns; the engine's count of strings drawn
    mu.mem_write(engine.GAME["VSync"], struct.pack("<4I", 0x3C028020, 0x8C428000, 0x03E00008, 0))  # v0 = *now
    for f in ("StartFrame", "ClearOTag"):
        mu.mem_write(engine.GAME[f], struct.pack("<II", 0x03E00008, 0))
    tick = struct.pack("<6I", 0x3C088020, 0x8D098000, 0x25290002, 0xAD098000, 0x03E00008, 0)  # a frame: *now += 2
    for f in ("GameFrame", "RollFrame"):
        mu.mem_write(engine.GAME[f], tick)

    def frame(track, t, voice=1, hook="v_start"):
        """the English drawn at vblank t of the track, None = nothing"""
        mu.mem_write(now, struct.pack("<I", 100 + t))
        mu.mem_write(0x80129C30, struct.pack("<IH", 100, voice))
        mu.mem_write(0x8012A54C, struct.pack("<I", track))
        before = mu.mem_read(clock, 4)
        call(hook)
        if mu.mem_read(clock, 4) == before:
            return None
        at, = struct.unpack("<H", mu.mem_read(symbols["SUB_PRIMS"] + 3 & ~3, 2))
        return table[at:table.index(b"\0", at)]
    call("t_reset")
    assert len(subs) == 18 and len(subs["open"]) == 6  # the opening and the 17 letters: no voice of either is left out
    for track, lines in subs.items():
        record = engine.SUB_TRACKS[track]
        for i, (a, b, text) in enumerate(lines):
            en = words.encode(text)
            joined = i and lines[i - 1][1] == a
            assert frame(record, a) == frame(record, b - 1, hook="v_clear") == en
            assert joined or frame(record, a - 1) is None
        assert frame(record, lines[-1][1]) is None and frame(record, lines[0][0], voice=0) is None
        assert frame(0x800F8716, lines[0][0]) is None
    for wait in ("v_wait", "v_roll_wait"):  # the still pictures last as long as before
        mu.mem_write(now, struct.pack("<I", 1000))
        call(wait, 0xB4)
        assert struct.unpack("<I", mu.mem_read(now, 4)) == (1000 + 0xB4,)


def test_append(marker, cpu):
    mu, call = cpu
    mu.mem_write(0x801F0000, b"Imp obtained\0")
    end = call("t_append", 0x801F1000, 0x801F0000)
    assert end == 0x801F1000 + 12 and mu.mem_read(0x801F1000, 13) == b"Imp obtained\0"


def test_fit_catches_overflow():
    font = engine.Font()
    group = fit.groups()
    line = next(o for o, g in group.items() if g == "message")
    item = next(o for o, g in group.items() if g == "item")
    part = next(o for o, g in group.items() if g == "part")
    digit = next(o for o, g in group.items() if g == "digit")
    ok = {line: "Short.", item: "Bread"}
    assert fit.problems(ok, {o: t.encode() for o, t in ok.items()}, {line: b"", item: b""}, font) == []
    bad = {line: "word " * 60, item: "W" * 40, part: "longer than it was", digit: "0"}
    got = fit.problems(bad, {o: t.encode() for o, t in bad.items()}, dict.fromkeys(bad, b"ab"), font)
    assert len(got) == 4, got
