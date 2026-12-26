"""The story pass reads every line that tells the story: nothing is left out unseen, and an edit makes phase 6 fail."""
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import batches  # noqa: E402
import phase6  # noqa: E402

SYNOPSIS = ROOT / "docs/synopsis.md"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """a copy of what the chapters are made from, with tools/batches.py working in it"""
    shutil.copytree(ROOT / "script", tmp_path / "script")
    for name in ("tbl/story.tsv", "docs/synopsis.md"):
        (tmp_path / name).parent.mkdir(exist_ok=True)
        shutil.copy(ROOT / name, tmp_path / name)
    batches.game()  # before ROOT moves
    monkeypatch.setattr(batches, "ROOT", tmp_path)
    monkeypatch.setattr(batches, "SCRIPT", tmp_path / "script")
    return tmp_path


def write(repo, out="out"):
    return batches.chapters(repo / "docs/synopsis.md", repo / out), "".join(
        p.read_text(encoding="utf-8") for p in sorted((repo / out).glob("*.txt")))


def drop(path, start):
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    kept = [x for x in lines if not x.startswith(start)]
    assert len(kept) < len(lines)
    path.write_text("".join(kept), encoding="utf-8", newline="\n")


def test_every_string_is_in_one_chapter_or_skipped(repo):
    code, text = write(repo)
    assert code == 0
    for i in ("008bbc", "00c998", "00c9e0", "00ca3c", "014b20", "00de2c"):  # talks at home, an event's choice, the ending's
        assert text.count(f">> {i} |") == 1


def test_nothing_somebody_says_is_skipped(repo):
    """a skipped string has no speaker, but for system messages, and is no event's choice"""
    said = {e["id"] for e in batches.index().values() if e.get("speaker") or "event" in e}
    assert not said & set(batches.shared()[1])


@pytest.mark.parametrize("name, start", [("tbl/story.tsv", "home\tsystem\t00c7dc"), ("docs/synopsis.md", "tables: home"),
                                         ("docs/synopsis.md", "scripts: events/ev016.json")])
def test_a_missing_line_fails(repo, name, start):
    drop(repo / name, start)
    assert write(repo)[0] == 1


def test_phase6_sees_edits_and_missing_files(repo, monkeypatch):
    def run(args):
        return batches.chapters(repo / "docs/synopsis.md", Path(args[-1])), "output"
    monkeypatch.setattr(phase6, "run", run)
    story = repo / "story"
    assert write(repo, "story/chapters")[0] == 0
    files = sorted((story / "chapters").glob("*.txt"))
    (story / "manifest.tsv").write_text("".join(f"{p.stem}\t{p}\t0\t0\n" for p in files), encoding="utf-8")
    assert phase6.stale_chapters(story) == []

    system = repo / "script/system.json"
    entries = json.loads(system.read_text(encoding="utf-8"))
    next(e for e in entries if e["id"] == "00ca3c")["en"] = "Changed after the review."
    system.write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
    assert [x.split(":")[1] for x in phase6.stale_chapters(story)] == [" the script changed after the review"]
    shutil.copy(ROOT / "script/system.json", system)

    drop(story / "manifest.tsv", files[0].stem)
    files[1].unlink()
    (story / "chapters/99_old.txt").write_text("", encoding="utf-8")
    assert sorted(x.split(": ")[1] for x in phase6.stale_chapters(story)) == [
        "no chapter of today's script", "not among the reviewed files", "not in the manifest"]
    drop(repo / "tbl/story.tsv", "home\tsystem\t00c7dc")
    assert phase6.stale_chapters(story)[0].startswith("batches.py chapters failed")
