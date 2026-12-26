"""review.py: independent translation reviews through the skill's review agent (docs/decisions.md names it).

    python -X utf8 tools/review.py batch b001 b002 ...     work/review/bNNN.txt (pairs) -> work/review/bNNN.report.md
    python -X utf8 tools/review.py story CHAPTER.txt ...   files of work/qa/story/chapters -> work/qa/story/NAME.report.md

The reviewer reads nothing itself: brief, glossary, style reference (and synopsis) go into the prompt. Four at a time; a
report newer than its input is kept (--again redoes it). Fixes of the report's last block go to a TSV beside it, for
`batches.py fix` after someone has read them."""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
AGENT = "codex"


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def one(kind, name):
    if kind == "batch":
        source = ROOT / f"work/review/{name}.txt"
        source.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "-X", "utf8", "tools/batches.py", "pairs", name, "--out", str(source)], cwd=ROOT,
                       check=True, capture_output=True)
        parts = ["docs/reviewer-brief.md", "glossary.md", "docs/style-reference.md"]
        base = source.with_suffix("")
    else:
        source = Path(name)
        parts = ["docs/story-reviewer-brief.md", "docs/synopsis.md", "glossary.md", "docs/style-reference.md"]
        base = ROOT / "work/qa/story" / source.stem
    report, prompt = Path(f"{base}.report.md"), Path(f"{base}.prompt.md")
    text = "\n\n".join(f"=== {p} ===\n{read(p)}" for p in parts) + f"\n\n=== {source.name} ===\n" + source.read_text(encoding="utf-8")
    if "--again" not in sys.argv and report.exists() and prompt.exists() and prompt.read_text(encoding="utf-8") == text:
        return f"{name}: kept"
    prompt.write_text(text, encoding="utf-8", newline="\n")
    with open(prompt, "rb") as f:
        r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), AGENT, "--out", str(report)],
                           cwd=ROOT, stdin=f, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode or not report.exists():
        return f"{name}: FAILED {(r.stdout + r.stderr)[-300:]}"
    body = report.read_text(encoding="utf-8")
    blocks = re.findall(r"```[a-z]*\n(.*?)```", body, re.S)
    rows = [x for x in (blocks[-1] if blocks else "").splitlines() if re.match(r"[0-9a-f]{6}\t", x)]
    Path(f"{base}.fixes.tsv").write_text("".join(x + "\n" for x in rows), encoding="utf-8", newline="\n")
    verdict = body.split("### Assessment")[-1].split("###")[0].strip().replace("\n", " ")
    return f"{name}: {len(rows)} fixes. {verdict[:140]}"


def main():
    kind, *names = [a for a in sys.argv[1:] if not a.startswith("--")]
    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(lambda n: one(kind, n), names):
            print(line, flush=True)


if __name__ == "__main__":
    main()
