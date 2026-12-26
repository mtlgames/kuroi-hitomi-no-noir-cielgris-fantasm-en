"""check.py: the repo's one-command check (tests + text lint). The pre-commit hook runs it.

    python -X utf8 tools/check.py

lint: control codes, printf conversions, glossary, encodability, Japanese left (tools/batches.py lint). Tests: among
them the width gate inside the build, the joined messages, the ranges the build writes and the Japanese left in the
built EXE (tests/test_rom.py). Then the whole width gate (tools/fit.py: every box measured, with its proof shot in
work/qa; on a new clone take the shots with `fit.py --marker`), when the dump is there. Tests that need the dump skip
when rom/ is absent; slow emulator tests are marked `slow` and left out here (run them with `python -m pytest -m slow`).
Exit 0 only when all pass."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARTS = [["tools/batches.py", "lint"], ["-m", "pytest", "-q", "-m", "not slow", "tests"]]
if list((ROOT / "rom").glob("*.cue")):
    PARTS.append(["tools/fit.py"])  # after the tests: they unpack the dump

if __name__ == "__main__":
    codes = [subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL).returncode
             for args in PARTS]
    sys.exit(int(any(codes)))
