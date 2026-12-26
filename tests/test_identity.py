"""Unpacking and repacking the disc with no edits must give back the dump, byte for byte."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not list((ROOT / "rom").glob("*.cue")), reason="no dump in rom/")
def test_identity_build():
    r = subprocess.run([sys.executable, "-X", "utf8", "tools/build.py", "--identity"], cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr
