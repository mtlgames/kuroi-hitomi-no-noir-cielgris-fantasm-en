"""phase8.py: the one-command check of phase 8 (QA in the emulator), on the results of the QA tour in work/qa.

    python -X utf8 tools/phase8.py          exit 0 only when every part passes
    python -X utf8 tools/phase8.py init     after `tools/tour.py all`: take the new sheets into the manifest and write the
                                            ones without a verdict to work/qa/chunks (reviewed with the skill's vqa.py)
    python -X utf8 tools/phase8.py again    chunks recheckN.txt (those, and the sheets with an issue) and secondN.txt

Parts: smoke boot of the build; `tour.py check` (every event ends, same lines as the original, every line pixel by pixel);
textcover (every string was on screen, or docs/text_unshown.tsv says why not); inkbox (the lines of the centred cards);
the redrawn images (each scene that shows one was run on this build); qa_gate (a verdict on every sheet)."""
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

QA, TOUR = ROOT / "work/qa", ROOT / "work/qa/tour/en"
MANIFEST, VERDICTS, CHUNKS = QA / "manifest.tsv", QA / "verdicts", QA / "chunks"
PY = [sys.executable, "-X", "utf8"]
CENTRED = [f"card{n}" for n in (0, 1, 3, 4, 5, 6, 7)] + ["narration2k"]
# files that cannot change what the build shows: a commit of one must not ask for a new tour
IGNORE = ["docs/**", "work/**", "tests/**", "*.md", ".*", ".*/**", "LICENSE", "tools/tour*.py", "tools/phase*.py",
          "tools/debug/**", "tools/hooks/**", "tools/check*.py", "tools/review.py", "tools/fit.py", "tools/release.py"]


def skill(name, *args):
    return [*PY, str(Path(SCRIPTS) / name), *args]


def init():
    made = subprocess.run(skill(
        "qa_gate.py", "init", str(MANIFEST), str(QA / "sheets"), "--glob", "*.png", "--build", "build/noir_en.bin",
        "--text-src", "script/**", "--export", "build/text.tsv", "--cover", str(TOUR), "--strings", "build/strings.tsv",
        "--ignore", *IGNORE), cwd=ROOT).returncode
    for old in CHUNKS.glob("chunk_*.txt"):
        old.unlink()
    VERDICTS.mkdir(parents=True, exist_ok=True)
    return made or subprocess.run(skill("qa_gate.py", "todo", str(MANIFEST), str(VERDICTS), "--out-dir", str(CHUNKS)),
                                  cwd=ROOT).returncode


def again():
    """chunks for another look: recheckN.txt, the sheets without a verdict or with an issue; secondN.txt, all other
    sheets of screens and lists (x*, w*), for a second opinion (N: the time)"""
    def rows(path):
        return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines() if line]
    sheets = {r[0]: r[1] for r in rows(MANIFEST)}
    verdict = {}
    for f in sorted(VERDICTS.glob("*.tsv"), key=lambda p: p.stat().st_mtime):
        verdict |= {r[0]: r[1] for r in rows(f)}
    waiting = {r[0] for f in CHUNKS.glob("chunk_*.txt") for r in rows(f)}
    recheck = [i for i in sheets if i in waiting or verdict.get(i) not in ("ok", "fixed")]
    second = [i for i in sheets if i.split("/")[1][0] in "xw" and i not in recheck]
    for old in (*CHUNKS.glob("recheck*.txt"), *CHUNKS.glob("second*.txt")):
        old.unlink()
    now = time.strftime("%m%d%H%M%S")  # vqa.py names the verdict file after the chunk: a new one keeps the old verdicts
    for name, ids in ((f"recheck{now}", recheck), (f"second{now}", second)):
        (CHUNKS / f"{name}.txt").write_text("".join(f"{i}\t{sheets[i]}\n" for i in ids), encoding="utf-8")
        print(f"{name}: {len(ids)} sheets")
    return 0


def white_rows(shot):
    """[(y, height)] of the text lines: rows with ink of the narration's white; its picture is darkened"""
    im = Image.open(shot).convert("RGB")
    ink = [any(im.getpixel((x, y)) == (255, 255, 255) for x in range(im.width)) for y in range(im.height)]
    rows, start = [], None
    for y, on in enumerate([*ink, False]):
        if on and start is None:
            start = y
        elif not on and start is not None:
            rows.append((start, y - start))
            start = None
    return [r for r in rows if r[1] > 3]  # not the dot of a letter cut off from it


def inkboxes():
    """the command that measures each line of the centred cards"""
    out = []
    for scene in CENTRED:
        shot = TOUR / scene / "p0/final.png"
        out.append(skill("inkbox.py", str(shot), *(f"0,{y},320,{h}" for y, h in white_rows(shot)), "--ink", "255,255,255",
                         "--diff", "2", "--tol", "3"))
    return out


def main():
    parts = {
        "smoke": [*PY, "tools/run_emu.py", "build/noir_en.cue", "--out", "work/qa/smoke", "--route",
                  "tools/routes/boot.txt", "--smoke"],
        "tour": [*PY, "tools/tour.py", "check"],
        "text coverage": skill("textcover.py", str(TOUR), "build/strings.tsv", "--waive", "docs/text_unshown.tsv"),
        "verdicts": skill("qa_gate.py", "check", str(MANIFEST), str(VERDICTS), "--polish", "docs/polish.md"),
        **{f"centred {s}": c for s, c in zip(CENTRED, inkboxes())}}

    def one(cmd):
        return subprocess.run(cmd, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              encoding="utf-8", errors="replace")
    ok = True
    with ThreadPoolExecutor(4) as pool:
        for name, p in zip(parts, pool.map(one, parts.values())):
            ok = ok and not p.returncode
            print(f"{'FAIL' if p.returncode else 'ok  '} {name}")
            if p.returncode:
                print("\n".join("     " + x for x in p.stdout.splitlines()[-40:]))
    return int(not ok)


if __name__ == "__main__":
    sys.exit({"init": init, "again": again}.get(sys.argv[1] if len(sys.argv) > 1 else "", main)())
