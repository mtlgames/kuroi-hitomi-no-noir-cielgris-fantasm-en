"""check.py: the repo's one-command check (tests + text lint). The pre-commit hook runs it.

    python -X utf8 tools/check.py

lint: control codes, printf conversions, glossary, encodability, Japanese left (tools/batches.py lint). Tests: among
them the width gate inside the build and the ranges the build writes (tests/test_rom.py). Tests that need the dump skip
when rom/ is absent; slow emulator tests are marked `slow` and left out here (run them with `python -m pytest -m slow`).
Exit 0 only when both pass."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARTS = (["tools/batches.py", "lint"], ["-m", "pytest", "-q", "-m", "not slow", "tests"])

if __name__ == "__main__":
    codes = [subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL).returncode
             for args in PARTS]
    sys.exit(int(any(codes)))
