"""phase6.py: is the translation finished? Exit 0 when every part passes (docs/status.json, phase 6).

    python -X utf8 tools/phase6.py

lint of the whole script; every string inside its box; every string in a story chapter or skipped with a reason
(tbl/story.tsv); every chapter's story pass current and ok; every row of docs/re/graphics.md redrawn by a function of
tools/gfx_draw.py or kept with a reason."""
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORY = "work/qa/story"
PARTS = {"lint": ["tools/batches.py", "lint"],
         "width": ["tools/fit.py"],
         "story pass": ["tools/skill.py", "qa_gate.py", "check", f"{STORY}/manifest.tsv", f"{STORY}/verdicts"]}


def run(args):
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def stale_chapters(story=ROOT / STORY):
    """the reviewed chapter files, and the manifest, are exactly the chapters of today's script: every string is in
    one of them or skipped in tbl/story.tsv, and an edit after the review shows"""
    with tempfile.TemporaryDirectory() as out:
        code, text = run(["tools/batches.py", "chapters", "--out", out])
        new = {p.name: p.read_bytes() for p in Path(out).glob("*.txt")}
    bad = [f"batches.py chapters failed:\n{text}"] if code or not new else []
    old = {p.name: p.read_bytes() for p in (story / "chapters").glob("*.txt")}
    manifest = story / "manifest.tsv"
    listed = {line.split("\t")[0] + ".txt" for line in manifest.read_text(encoding="utf-8").splitlines() if line
              } if manifest.exists() else set()
    for name in sorted({*new, *old, *listed}):
        if name not in new:
            bad.append(f"{name}: no chapter of today's script")
        elif name not in old or name not in listed:
            bad.append(f"{name}: not among the reviewed files" if name not in old else f"{name}: not in the manifest")
        elif old[name] != new[name]:
            bad.append(f"{name}: the script changed after the review")
    return bad


def graphics():
    import gfx_draw
    bad, seen = [], set()
    for line in (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) != 5 or not re.match(r"\w+\.DAT", cells[0]):
            continue
        names, state = re.findall(r"\w+\.DAT_\w+", cells[0]), cells[4]
        seen.update(names)
        if state == "redrawn":
            bad += [f"{n}: no drawing function" for n in names if n not in gfx_draw.IMAGES]
        elif not re.fullmatch(r"kept \(.+\)", state):
            bad.append(f"{cells[0]}: {state}")
    return bad + [f"{n}: drawn, but not in docs/re/graphics.md" for n in gfx_draw.IMAGES if n not in seen]


def main():
    failed = False
    with ThreadPoolExecutor(4) as pool:
        jobs = {name: pool.submit(run, args) for name, args in PARTS.items()}
        chapters = pool.submit(stale_chapters)
        results = {name: job.result() for name, job in jobs.items()}
    for name, problems in (("chapters", chapters.result()), ("graphics", graphics())):
        results[name] = (bool(problems), "\n".join(problems) or "0 problems")
    for name, (code, text) in results.items():
        print(f"{'FAIL' if code else 'ok':5}{name}: " + ("\n" + text[-1500:] if code else text.splitlines()[-1] if text else ""))
        failed |= bool(code)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
