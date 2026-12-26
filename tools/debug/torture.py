"""torture.py: a test build whose first dialogue lines hold every glyph and the awkward cases, shown in the game's box.

    python -X utf8 tools/debug/torture.py     # build/torture.bin, then work/qa/torture/sheet.png

Read the sheet: every character present and unclipped, double spaces kept, no word split, nothing past the frame."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/engine")]
import engine  # noqa: E402
import gametext  # noqa: E402

ASCII = "".join(map(chr, range(0x21, 0x7F)))
LINES = [
    "A",  # the first box is paged on before it has finished typing
    " ".join(ASCII[i:i + 16] for i in range(0, len(ASCII), 16)),
    "“Quotes” ‘single’ wait… dash—dash café ♥ ♪ ★ ○ × → ● △ □ a・b",
    "Two  spaces,   three   spaces.[n]  Indented line.[n]Ends in blanks   ",
    "Kept Japanese: 黒い瞳のノア (ノア) and Ｆｕｌｌ　Ｗｉｄｔｈ １２３！？",
    "Unbreakableunbreakableunbreakableunbreakableunbreakable word.",
    "WWWWWWWWWWWWWWWW MMMMMMMMMMMMMMMMM WWWWWWWWWWWWWWWWWW MMMMMMMMMMMMMMMMM",
    "iiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiiii",
    "Line one[n][n]Line three, after an empty one",
    "AV To. Yes, Wave fjord office Jazzy quilt lawyers' (they're) \"typed\"",
]


def main():
    dialogue = [int(e["id"], 16) for es in gametext.read_script().values() for e in es if e["box"] == "dialogue"]
    ids = sorted(dialogue)[:len(LINES)]
    lines = [x for o, t in zip(ids, LINES) for x in ("--line", f"{o:06x}={t}")]
    py = [sys.executable, "-X", "utf8"]
    if subprocess.run([*py, "tools/build.py", "--marker", "--name", "torture", *lines], cwd=ROOT).returncode:
        return 1
    out = ROOT / "work/qa/torture"
    for old in out.glob("*.png"):
        old.unlink()
    if subprocess.run([*py, "tools/debug/warp.py", "view", *(hex(o + gametext.BASE) for o in ids), "--rom",
                       "build/torture.cue", "--out", str(out)], cwd=ROOT).returncode:
        return 1
    return subprocess.run([*py, "tools/skill.py", "sheet.py", str(out), "--from", "5000", "--changed", "0.01", "--crop",
                           "10,150,310,66", "--zoom", "2", "--cols", "2", "--max", "24", "--out", str(out / "sheet.png")],
                          cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main())
