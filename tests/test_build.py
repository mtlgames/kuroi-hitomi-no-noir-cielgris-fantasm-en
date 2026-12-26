"""build.py must run its tools for a caller that has no usable stdin, such as an unattended harness."""
import ctypes
import sys
from ctypes import wintypes
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402


@pytest.mark.skipif(sys.platform != "win32", reason="Windows std handles")
def test_run_with_an_invalid_stdin_handle():
    k = ctypes.WinDLL("kernel32")
    k.GetStdHandle.argtypes, k.GetStdHandle.restype = [wintypes.DWORD], wintypes.HANDLE
    k.SetStdHandle.argtypes = [wintypes.DWORD, wintypes.HANDLE]
    stdin = wintypes.DWORD(-10)
    old = k.GetStdHandle(stdin)
    k.SetStdHandle(stdin, wintypes.HANDLE(-1))  # INVALID_HANDLE_VALUE
    try:
        build.run([sys.executable, "-c", "pass"], ROOT)
    finally:
        k.SetStdHandle(stdin, old)
