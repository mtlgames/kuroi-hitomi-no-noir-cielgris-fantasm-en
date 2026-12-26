"""Phase 7: the English build writes only where it means to. Builds its own files from the dump and script/.

The EXE: every changed byte comes from a logged write that found the bytes it expected (tools/romdiff.py). The data
files keep their length (so the disc keeps its layout; the identity test covers the packing), and differ only inside
the small font's block and the blocks of the images tools/gfx_draw.py redraws, each of which did change."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/engine")]
import build  # noqa: E402
import gfx  # noqa: E402
import gfx_draw  # noqa: E402
import insert  # noqa: E402
import romdiff  # noqa: E402

EXE = "SLPS_014.50"


@pytest.fixture(scope="module")
def files():
    if not list((ROOT / "rom").glob("*.cue")):
        pytest.skip("no dump in rom/")
    build.unpack()
    return insert.build("en", name="check")[0]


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


def test_exe_writes(files):
    orig = (insert.TREE / EXE).read_bytes()
    assert len(files[EXE]) == len(orig)
    writes = romdiff.load_writes(ROOT / "build/check.writes.txt")
    errors, changed = romdiff.check(orig, files[EXE], [], writes)
    assert not errors, "\n".join(errors[:20])
    assert changed


def test_data_files(files):
    names = list(gfx_draw.IMAGES)
    assert {gfx.parse(n)[0] for n in names} | {"SYSTEM.DAT"} == set(files) - {EXE}
    for file, new in files.items():
        if file == EXE:
            continue
        orig = (insert.TREE / file).read_bytes()
        assert len(new) == len(orig), file
        spans = {n: image_span(orig, n) for n in names if gfx.parse(n)[0] == file}
        for name, (a, b) in spans.items():
            assert new[a:b] != orig[a:b], f"{name} is not redrawn in the build"
        if file == "SYSTEM.DAT":
            size = struct.unpack_from("<I", orig, insert.SMALL_FONT + 4)[0]
            spans["small font"] = (insert.SMALL_FONT, insert.SMALL_FONT + size)
        errors, _ = romdiff.check(orig, new, [range(a, b) for a, b in spans.values()], [])
        assert not errors, f"{file}:\n" + "\n".join(errors[:20])
