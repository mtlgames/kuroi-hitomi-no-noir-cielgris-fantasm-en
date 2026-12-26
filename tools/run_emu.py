"""run_emu.py: the skill's emu.py plus tools/lua/seekfix.lua, without which this game boots to a black screen in
PCSX-Redux (docs/re/boot.md). Same arguments and exit code as emu.py.

    python -X utf8 tools/run_emu.py build/noir_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke
    python -X utf8 tools/run_emu.py rom            --out ...     # "rom" = the original disc's .cue"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "rom":
        args[0] = str(next((ROOT / "rom").glob("*.cue")))
    sys.exit(subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), *args,
                             "--script", str(ROOT / "tools/lua/seekfix.lua")]).returncode)
