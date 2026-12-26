"""Phase 7: the messages put together at run time (tools/joins.py) fit their buffers and their box."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/engine")]
import build  # noqa: E402
import engine  # noqa: E402
import fit  # noqa: E402
import gametext  # noqa: E402
import insert  # noqa: E402
import joins  # noqa: E402


@pytest.fixture(scope="module")
def game():
    """(original EXE, {offset: English as the engine takes it})"""
    if not build.CUE.exists():
        pytest.skip("no dump in rom/")
    build.unpack()
    english = {int(e["id"], 16): insert.to_engine(e["en"])
               for es in gametext.read_script().values() for e in es if e["en"]}
    return gametext.EXE.read_bytes(), english


def test_every_part_is_in_a_join():
    used = {p for join in joins.JOINS for p in joins.pieces_of(join[3])}
    parts = {o for o, g in fit.groups().items() if g == "part"}
    assert parts - used - joins.UNJOINED == set()


def test_joins_fit(game):
    exe, english = game
    assert joins.problems(english, insert.dictionary(), engine.Font(), exe) == []


def test_numbers_measure_the_widest_digit(game, monkeypatch):
    """a label that fits with "888" after it and is one px too wide with "444" fails"""
    exe, english = game
    font = engine.Font()
    wide = max(font.px(d) for d in "0123456789")
    assert wide > font.px("8")
    over = "i"
    while font.px(over) + 3 * wide <= joins.LABEL:
        over += "i"
    assert font.px(over) + 3 * font.px("8") <= joins.LABEL, "pick a head that only the widest digit pushes over"
    monkeypatch.setattr(joins, "JOINS", [("edge", joins.STACK, "label", [0x11A3D8, joins.num(3)])])
    words = insert.dictionary()
    assert joins.problems({**english, 0x11A3D8: over[:-1]}, words, font, exe) == []
    assert joins.problems({**english, 0x11A3D8: over}, words, font, exe)


def test_a_longer_piece_fails(game):
    exe, english = game
    words, font = insert.dictionary(), engine.Font()
    broken = joins.problems({**english, 0x0069DC: "\n\n\n" + english[0x0069DC]}, words, font, exe)
    assert any(x.startswith("errand late") and "lines" in x for x in broken)
    broken = joins.problems({**english, 0x00634C: english[0x00634C] + "Qz" * 60}, words, font, exe)
    assert any(x.startswith("shop item") and "buffer" in x for x in broken)
