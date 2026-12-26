"""decompile.py: the game's EXE as C, for reading (work/re/noir.c, not committed).

    GHIDRA=<ghidra folder> JAVA_HOME=<jdk 21+> python -X utf8 tools/debug/ghidra/decompile.py
    python -X utf8 tools/debug/ghidra/decompile.py show 80052bd8 [...]    print those functions from the dump
    python -X utf8 tools/debug/ghidra/decompile.py callers 80052bd8       functions whose C names FUN_80052bd8"""
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "work/re"
DUMP = OUT / "noir.c"


def functions():
    for part in DUMP.read_text(encoding="utf-8").split("//// ")[1:]:
        yield part[:8], part


def main(argv):
    if argv[:1] == ["show"]:
        want = {a.lower() for a in argv[1:]}
        for addr, text in functions():
            if addr in want:
                print(re.sub(r"\n\s*\n", "\n", text))
        return
    if argv[:1] == ["callers"]:
        for target in argv[1:]:
            print(target, *(a for a, t in functions() if f"FUN_{target}" in t and a != target))
        return
    ghidra = Path(os.environ["GHIDRA"])
    OUT.mkdir(parents=True, exist_ok=True)
    code = OUT / "noir_80010000.bin"
    code.write_bytes((ROOT / "work/disc/tree/SLPS_014.50").read_bytes()[0x800:])
    (OUT / "ghidra").mkdir(exist_ok=True)
    here = str(Path(__file__).parent)
    subprocess.run([str(ghidra / "support/analyzeHeadless.bat"), str(OUT / "ghidra"), "noir", "-import", str(code),
                    "-overwrite", "-processor", "MIPS:LE:32:default","-loader", "BinaryLoader",
                    "-loader-baseAddr", "0x80010000", "-scriptPath", here,
                    "-preScript", "SeedFuncs.java", "8004ca04", "800c5600",
                    "-postScript", "DumpC.java", str(DUMP)], stdin=subprocess.DEVNULL, check=True)


if __name__ == "__main__":
    main(sys.argv[1:])
