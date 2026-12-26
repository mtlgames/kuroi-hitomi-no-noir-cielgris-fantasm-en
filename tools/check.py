"""check.py: the repo's one-command check (tests + text lint). The pre-commit hook runs it.

    python -X utf8 tools/check.py

Exit code is pytest's. Tests that need the dump skip when rom/ is absent; slow emulator tests are marked `slow` and
left out here (run them with `python -m pytest -m slow`)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-m", "not slow", "tests"],
                            cwd=ROOT).returncode)
