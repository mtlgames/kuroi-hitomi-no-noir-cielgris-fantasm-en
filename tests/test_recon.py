"""Phase 1: the facts docs/re/ records, re-checked against the unpacked dump."""
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import mit  # noqa: E402

TREE = ROOT / "work/disc/tree"
BASE = 0x8000F800
pytestmark = pytest.mark.skipif(not build.CUE.exists(), reason="no dump in rom/")


@pytest.fixture(scope="module", autouse=True)
def unpacked():
    build.unpack()


@pytest.fixture(scope="module")
def exe():
    return (TREE / "SLPS_014.50").read_bytes()


def refs(d):
    """File offsets referenced by a pointer word or a lui + addiu/ori pair."""
    out, hi = set(), {}
    for i, (w,) in enumerate(struct.iter_unpack("<I", d[:len(d) // 4 * 4])):
        out.add(w - BASE)
        op, rs, rt, imm = w >> 26, (w >> 21) & 31, (w >> 16) & 31, w & 0xFFFF
        if op == 15:
            hi[rt] = (imm << 16, i)
        elif op in (9, 13) and rs in hi and i - hi[rs][1] < 16:
            if op == 9 and imm & 0x8000:
                imm -= 0x10000
            out.add(((hi[rs][0] + imm) & 0xFFFFFFFF) - BASE)
    return out


def japanese(d, a, b):
    """(offset, text) of the NUL-terminated Shift-JIS strings with kana or kanji in d[a:b]."""
    i = a
    while i < b:
        if not d[i]:
            i += 1
            continue
        j = d.index(0, i)
        try:
            t = d[i:j].decode("cp932")
        except UnicodeDecodeError:
            t = ""
        if re.search("[぀-鿿]", t):
            yield i, t
        i = j + 1


@pytest.mark.parametrize("a,b,count,referenced", [
    (0x800, 0x5338, 552, 552),
    (0x5840, 0x3D204, 5091, 5089),
    (0xE7BF0, 0xE7D89, 10, 1),
    (0x119CAC, 0x11ACCE, 348, 348),
])
def test_text_ranges(exe, a, b, count, referenced):
    r = refs(exe)
    strings = list(japanese(exe, a, b))
    assert (len(strings), sum(o in r for o, _ in strings)) == (count, referenced)


def test_font(exe):
    chars = exe[0xC1CDC:exe.index(0, 0xC1CDC)].decode("cp932")
    assert chars.startswith("パーティアイム")
    # the first glyph (パ) has ink and the table ends where the character list begins
    assert any(exe[0xB994C:0xB994C + 22])
    assert abs(0xB994C + 22 * len(chars) - 0xC1CDC) <= 22


def test_mit_blocks():
    found = 0
    for f in TREE.glob("*.DAT"):
        d = f.read_bytes()
        for o in mit.blocks(d):
            assert mit.decompress(d, o)[:4] == b"\x10\0\0\0", "%s %#x" % (f.name, o)
            found += 1
    assert found == 587


def test_graphics_survey_written():
    text = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8")
    assert "MAP2.DAT_027488_00000" in text and "SYSTEM.DAT_00fde0_00000" in text
