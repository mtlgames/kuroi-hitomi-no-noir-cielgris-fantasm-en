"""Phase 4: script/ holds every string of the original game, and each one encodes back to its bytes."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT / "tests"))
import build  # noqa: E402
import gametext as g  # noqa: E402
from test_recon import refs  # noqa: E402  (phase 1's own reference scan, independent of gametext's)

FONT_LIST = (0xC1CDC, 0xC28D3)  # the font's character list decodes as text (docs/re/font.md)
BINARY = (0x101665, 0x101A35)  # two data tables whose bytes happen to decode as kana


def test_codec():
    for raw in (b"\x01\x82\xa0", "はい↓[x]".encode("cp932"), b"\xff\x82", b"a\n\x07", "①髙".encode("cp932")):
        assert g.encode(g.decode(raw)) == raw
    assert g.decode("あ↓い".encode("cp932")) == "あ[n]い"
    with pytest.raises(ValueError):
        g.encode("a]")


@pytest.fixture(scope="module")
def exe():
    if not build.CUE.exists():
        pytest.skip("no dump in rom/")
    build.unpack()
    return g.EXE.read_bytes()


@pytest.fixture(scope="module")
def script():
    return g.read_script()


@pytest.fixture(scope="module")
def entries(script):
    return [e for es in script.values() for e in es]


def spans(entries):
    return sorted((int(e["id"], 16), int(e["id"], 16) + len(g.encode(e["jp"]))) for e in entries)


def test_script_matches_dump(exe, script):
    keys = ("id", "jp", "box", "speaker", "slots")
    strip = lambda files: {p: [[e.get(k) for k in keys] for e in es] for p, es in files.items()}
    assert strip(script) == strip(g.extract(exe))


def test_speaker_fixes(exe):
    """every line of SPOKEN_BY is in one message table, under another name in the original"""
    right = g.speaker_fixes(exe)
    assert sorted(g.u32(exe, o + 4) - g.BASE for o in right) == sorted(g.SPOKEN_BY)
    names = {i: g.decode(exe[o:exe.index(0, o)]) for i, o in g.speaker_slots(exe)}
    for o, who in right.items():
        assert names[who] == g.SPOKEN_BY[g.u32(exe, o + 4) - g.BASE] != names[exe[o]]


def test_roundtrip(exe, entries):
    for e in entries:
        o, raw = int(e["id"], 16), g.encode(e["jp"])
        assert exe[o:o + len(raw) + 1] == raw + b"\0", e["id"]


def test_no_string_listed_twice_or_overlapping(entries):
    s = spans(entries)
    assert len(s) == len({a for a, _ in s}) == 6153
    assert all(end < next_start for (_, end), (next_start, _) in zip(s, s[1:]))


def test_no_japanese_left_outside_script(exe, entries):
    """Every run of two kana anywhere in the EXE lies in a string of script/."""
    kana = rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96])"
    inside = set()
    for a, b in spans(entries):
        inside.update(range(a, b))
    missed = [hex(m.start()) for m in re.finditer(kana + kana, exe)
              if m.start() not in inside and not FONT_LIST[0] <= m.start() < FONT_LIST[1]
              and not any(t - 16 <= m.start() < t + 256 for t in BINARY)]
    assert missed == []


def test_every_referenced_string_is_listed(exe, entries):
    """Kanji-only and punctuation-only strings too: whatever a pointer or lui pair names inside a text range."""
    inside = set()
    for a, b in spans(entries):
        inside.update(range(a, b))  # a word that happens to equal an address in the middle of a string is chance
    missed = [hex(o) for o in refs(exe)
              if any(a <= o < b for a, b in g.RANGES.values()) and o % 4 == 0 and exe[o]
              and g.is_text(g.string_at(exe, o)) and o not in inside]
    assert missed == []


def test_every_string_has_a_reference(entries):
    assert [e["id"] for e in entries if not e["slots"] and e["box"] != "grid"] == []
