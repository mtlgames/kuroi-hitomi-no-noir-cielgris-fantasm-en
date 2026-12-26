"""build.py: rebuild the disc from rom/ into build/noir_en.bin + .cue.

    python -X utf8 tools/build.py               # the English build
    python -X utf8 tools/build.py --identity    # no edits: build/identity.bin must equal the dump, else exit 1

Checks the dump against rom.sha1, unpacks it to work/disc/ when missing (dumpsxiso), then packs with mkpsxiso.
There are no edits yet, so both builds hold the original data."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402

DISC = ROOT / "work/disc"
NAME = "Kuroi Hitomi no Noir - Cielgris Fantasm (Japan)"
CUE = ROOT / f"rom/{NAME}.cue"
TRACKS = [ROOT / f"rom/{NAME} (Track {n}).bin" for n in (1, 2)]


def tool(name):
    hits = sorted((ROOT / "tools/mkpsxiso").rglob(name + ".exe"))
    if not hits:
        sys.exit(f"{name} not found: python tools/skill.py fetch_emu.py mkpsxiso")
    return str(hits[0])


def run(cmd, cwd):
    # stdin=DEVNULL: with stdin left inherited, a caller whose stdin handle is invalid gets WinError 6
    r = subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    if r.returncode:
        sys.exit(f"{Path(cmd[0]).name} failed ({r.returncode}):\n{(r.stdout + r.stderr)[-2000:]}")


def unpack():
    if (DISC / "done").exists():
        return
    DISC.mkdir(parents=True, exist_ok=True)
    # -x relative: dumpsxiso writes it verbatim into layout.xml
    run([tool("dumpsxiso"), "-x", "tree", "-s", "layout.xml", str(CUE)], DISC)
    (DISC / "done").write_text("unpacked by tools/build.py\n", encoding="utf-8")


def pack(layout, name):
    out = ROOT / "build"
    out.mkdir(exist_ok=True)
    run([tool("mkpsxiso"), "-y", "-o", f"build/{name}.bin", "-c", f"build/{name}.cue", str(layout)], ROOT)
    return out / f"{name}.bin"


def tracks(cue):
    """[(mode, {index: sector from the start of the disc})] for a cue with one or more BIN files."""
    out, start, size = [], 0, 0
    for line in cue.read_text(encoding="utf-8").splitlines():
        words = line.split()
        if not words:
            continue
        if words[0] == "FILE":
            start += size
            size = (cue.parent / line.split('"')[1]).stat().st_size // 2352
        elif words[0] == "TRACK":
            out.append((words[2], {}))
        elif words[0] == "INDEX":
            m, s, f = map(int, words[2].split(":"))
            out[-1][1][int(words[1])] = start + (m * 60 + s) * 75 + f
    return out


def same_as_dump(image):
    """The packed image is both tracks in one file, and its cue puts them where the dump's cue does."""
    if tracks(image.with_suffix(".cue")) != tracks(CUE):
        return False
    if image.stat().st_size != sum(t.stat().st_size for t in TRACKS):
        return False
    with open(image, "rb") as got:
        for t in TRACKS:
            with open(t, "rb") as want:
                while block := want.read(1 << 22):
                    if got.read(len(block)) != block:
                        return False
    return True


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true")
    a = ap.parse_args()
    check_rom.check()
    unpack()
    image = pack(DISC / "layout.xml", "identity" if a.identity else "noir_en")
    if a.identity and not same_as_dump(image):
        sys.exit("identity build differs from the dump")
    print(f"built {image.relative_to(ROOT).as_posix()}" + (" (identical to the dump)" if a.identity else ""))
