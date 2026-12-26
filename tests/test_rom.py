"""Phase 7: the English build writes only where it means to, and what it wrote is right. Builds its own files from the
dump and script/.

The EXE: every byte that changed, and every write of the log, lies in a range derived from the original game
(tests/exe_ranges.py); every write found the bytes it expected and no two overlap (tools/romdiff.py); no code still
jumps into what was replaced; no Japanese is left to show (tools/leftover.py). The data files keep their length (so the
disc keeps its layout; the identity test covers the packing), differ only inside the small font's block and the blocks of
the images tools/gfx_draw.py redraws, and those blocks decode to the redrawn pictures."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/engine"), str(ROOT / "tests")]
import build  # noqa: E402
import engine  # noqa: E402
import exe_ranges  # noqa: E402
import gametext  # noqa: E402
import gfx  # noqa: E402
import gfx_draw  # noqa: E402
import insert  # noqa: E402
import leftover  # noqa: E402
import mit  # noqa: E402
import romdiff  # noqa: E402

EXE = "SLPS_014.50"


@pytest.fixture(scope="module")
def files():
    if not build.CUE.exists():
        pytest.skip("no dump in rom/")
    build.unpack()
    return insert.build("en", name="check")[0]


@pytest.fixture(scope="module")
def orig(files):
    return (insert.TREE / EXE).read_bytes()


@pytest.fixture(scope="module")
def redrawn(files):
    """({image: Tim}, {EXE offset: bytes}) drawn afresh, not read from the build's cache"""
    return gfx.draw()


def image_span(data, name):
    """[start, end) an image may be written in: its TIM, or its compressed block and the zeros left in its last sector"""
    _, off, packed = gfx.parse(name)
    u32 = lambda o: struct.unpack_from("<I", data, o)[0]  # noqa: E731
    if packed:
        end = off + u32(off + 4)
        sector = -(-end // 2048) * 2048
        return off, sector if not any(data[end + 4:sector]) else end
    end = off + 8
    for _ in range(2 if u32(off + 4) & 8 else 1):  # the palette block, then the pixels
        end += u32(end)
    return off, end


def test_exe_writes(files, orig):
    new = files[EXE]
    assert len(new) == len(orig)
    ranges = exe_ranges.allowed(orig)
    writes = romdiff.load_writes(ROOT / "build/check.writes.txt")
    errors = exe_ranges.outside(writes, ranges)
    assert not errors, "\n".join(errors[:20])
    errors, changed = romdiff.check(orig, new, exe_ranges.every_range(ranges), [])  # the diff alone
    assert not errors, "\n".join(errors[:20])
    assert changed
    errors, _ = romdiff.check(orig, new, [], writes)  # the log: expected bytes, no overlap, nothing unlogged
    assert not errors, "\n".join(errors[:20])


def test_a_misaddressed_write_fails(orig):
    """a graphics table write to the EXE header, logged with the right old byte, is caught by the ranges"""
    ranges = exe_ranges.allowed(orig)
    write = [(0, orig[:1], bytes([orig[0] ^ 1]), "graphics_table")]
    assert exe_ranges.outside(write, ranges)
    new = write[0][2] + orig[1:]
    assert romdiff.check(orig, new, exe_ranges.every_range(ranges), [])[0]


def test_no_code_enters_what_was_replaced(orig):
    regions = [(a, a + n) for a, n in engine.REGIONS.values()]
    redirected = {o + gametext.BASE for o in range(*engine.CODE, 4)
                  if gametext.u32(orig, o) in {engine.jal(a) for a in engine.REPLACED}}
    hook = [0x8009611C + 4 * i for i in range(5)]
    assert engine.hook_entries(orig, hook, regions, redirected) == []
    # the loop's back edge is excused only as dead code, and a live branch into a hook is reported
    assert "80096320 enters the hook" in engine.hook_entries(orig, hook, regions, redirected, dead=[])[0]
    a = 0x80096000
    jumped = bytearray(orig)
    struct.pack_into("<I", jumped, a - gametext.BASE, engine.j(0x80096124))
    assert any(e.startswith(f"{a:08x} enters") for e in engine.hook_entries(bytes(jumped), hook, regions, redirected))


def test_no_japanese_left(files, tmp_path):
    exe = tmp_path / EXE
    exe.write_bytes(files[EXE])
    failed, out = leftover.scan(exe, tmp_path)
    assert not failed, out


def test_leftover_scan_sees_japanese(files, tmp_path):
    """one message left Japanese where its pointer goes is reported, kanji only or not"""
    entry = next(e for es in gametext.read_script().values() for e in es if e["slots"][0].startswith("w:"))
    new = bytearray(files[EXE])
    at = gametext.u32(new, int(entry["slots"][0][2:], 16)) - gametext.BASE
    for text in ("はい", "王国"):
        new[at:at + 5] = text.encode("cp932") + b"\0"
        exe = tmp_path / EXE
        exe.write_bytes(new)
        failed, out = leftover.scan(exe, tmp_path)
        assert failed and text in out


def test_every_reference_reaches_its_english(files):
    """each live pointer word and address built in code of the English EXE, and the grid's indexed records"""
    new = files[EXE]
    entries = {int(e["id"], 16): e for es in gametext.read_script().values() for e in es}
    refs = leftover.references(new, entries.values())
    assert len(refs) > 6000
    assert leftover.wrong_targets(new, refs, insert.expected(entries)) == []


@pytest.mark.parametrize("target", [gametext.GRID, gametext.RANGES["save"][0], gametext.GRID + 3, 0x300000, -16,
                                    "another line"])
def test_a_redirected_dialogue_pointer_fails(files, tmp_path, target):
    """Durand's line 03c358 sent into the name grid, the save title (Japanese there is excused only for their own
    readers), out of the file, or to other English"""
    entries = {e["id"]: e for es in gametext.read_script().values() for e in es}
    slot = int(entries["03c358"]["slots"][0].removeprefix("w:"), 16)
    new = bytearray(files[EXE])
    if target == "another line":
        target = gametext.u32(new, int(entries["119cac"]["slots"][0].removeprefix("w:"), 16)) - gametext.BASE
    struct.pack_into("<I", new, slot, target + gametext.BASE)
    exe = tmp_path / EXE
    exe.write_bytes(new)
    failed, out = leftover.scan(exe, tmp_path)
    assert failed and f"0x{slot:06X} -> " in out, out
    if target in (gametext.GRID, gametext.RANGES["save"][0], gametext.GRID + 3):
        assert "not one of its readers" in out


def test_a_redirected_address_in_code_fails(files):
    """the same for an address a lui/addiu pair builds"""
    entries = {int(e["id"], 16): e for es in gametext.read_script().values() for e in es}
    new = bytearray(files[EXE])
    refs = leftover.references(new, entries.values())
    o, slot = next((o, int(s.split("/")[1], 16)) for o, e in entries.items() for s in e["slots"]
                   if s.startswith("li:") and any(r[:2] == (o, int(s.split("/")[1], 16)) for r in refs))
    new[slot] ^= 4
    bad = leftover.wrong_targets(new, leftover.references(new, entries.values()), insert.expected(entries))
    assert any(x.startswith(f"0x{slot:06X} ") and x.endswith(f"{o:06x}") for x in bad), bad


def test_data_files(files, redrawn):
    names = list(gfx_draw.IMAGES)
    assert {gfx.parse(n)[0] for n in names} | {"SYSTEM.DAT"} == set(files) - {EXE}
    for file, new in files.items():
        if file == EXE:
            continue
        orig = (insert.TREE / file).read_bytes()
        assert len(new) == len(orig), file
        spans = {n: image_span(orig, n) for n in names if gfx.parse(n)[0] == file}
        if file == "SYSTEM.DAT":
            size = struct.unpack_from("<I", orig, insert.SMALL_FONT + 4)[0]
            spans["small font"] = (insert.SMALL_FONT, insert.SMALL_FONT + size)
        errors, _ = romdiff.check(orig, new, [range(a, b) for a, b in spans.values()], [])
        assert not errors, f"{file}:\n" + "\n".join(errors[:20])


def test_redraws_decode(files, orig, redrawn):
    images, patches = redrawn
    assert set(images) == set(gfx_draw.IMAGES)
    for name, tim in images.items():
        file, off, packed = gfx.parse(name)
        want = tim.bytes()
        got = mit.decompress(files[file], off) if packed else files[file][off:off + len(want)]
        assert got == want, f"{name} does not decode to the redrawn picture"
        assert want != gfx.load(name).bytes(), f"{name} is not redrawn"
    for off, data in patches.items():
        assert files[EXE][off:off + len(data)] == data != orig[off:off + len(data)], f"graphics table {off:#x}"
