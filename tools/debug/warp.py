"""warp.py: the debug tool's one entry point (docs/re/events.md).

    python -X utf8 tools/debug/warp.py ev100 [--rom build/noir_en.cue] [emu.py args...]   one event from a cold boot
    python -X utf8 tools/debug/warp.py regen [--rom ...] [--jobs 6] [--resume]           every scene in scenes.tsv

A single run stops at the event's first box (--frames 5600, final.png in work/qa/warp/<scene>); add
`--var TALK=1 --frames 20000 --shot-every 200` to page through it.

    python -X utf8 tools/debug/warp.py view 0x80016da8 0x8001cffc [...]   the string viewer

shows those strings (id = RAM address of the string) in the game's dialogue box, in the opening event's own lines;
up to 92 of them, one per box (work/qa/warp/view/f*.png)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

FRAMES = "5600"
SAVES = "work/saves/stress_*.mcd"
# title > つづきから > the first slot > the "loaded" message
LOAD_ROUTE = "4400 -;6 right;200 -;6 circle;300 -;6 circle;300 -;6 circle;900 -"
LOADED = "8012b4c4=24"  # the first member's MP (36): zero until a game is started or loaded, no stress case edits it


def warp_script():
    """scene_states.py runs the script from its own folder and passes no --var to save runs, so REPO is baked into a
    one-line loader (rewritten only on change, for --resume)."""
    path = ROOT / "work/warp_loader.lua"
    text = f"REPO = '{ROOT.as_posix()}'\ndofile(REPO .. '/tools/debug/warp.lua')\n"
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return str(path)


def base_save(rom):
    """A card the game itself wrote in the home village, made once: it holds the game's icon art, so it is not committed."""
    base = ROOT / "work/saves/village.mcd"
    if base.exists():
        return base
    out = ROOT / "work/qa/save"
    subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), rom, "--debugger", "--script",
                    warp_script(), "--var", "SCENE='memcard'", "--out", str(out), "--frames", "11000", "--var",
                    "WKEYS='circle w300 circle w300 circle w300 circle w900'"], cwd=ROOT, check=True)
    card = (out / "memcard1.mcd").read_bytes()
    if card[0x2000:0x2002] != b"SC":
        sys.exit(f"the game wrote no save: see {out}")
    base.parent.mkdir(parents=True, exist_ok=True)
    base.write_bytes(card)
    return base


def stress_saves(rom):
    """The edited saves regen boot-checks, rebuilt from the base card."""
    base = base_save(rom)
    cases ={"money_names": ["--money", "9999999", "--name", "0=ＷＷＷＷＷＷＷＷ", "--hp", "0=999"],
             "town5": ["--town", "5"]}
    out = ROOT / "work/saves"
    out.mkdir(parents=True, exist_ok=True)
    for name, edits in cases.items():
        subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/debug/save.py"), str(base),
                        str(out / f"stress_{name}.mcd"), *edits], check=True)


def main(argv):
    if not argv or argv[0].startswith("-"):
        sys.exit(__doc__)
    cmd, args = argv[0], argv[1:]
    rom = str(ROOT / "build/noir_en.cue")
    if "--rom" in args:
        i = args.index("--rom")
        rom = args[i + 1]
        del args[i:i + 2]
    if not Path(rom).exists() and Path(rom) == ROOT / "build/noir_en.cue":
        if subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/build.py")], cwd=ROOT).returncode:
            return 1
    # where this build moved each string (tools/build.py writes it), for the string viewer and the scene proofs
    moved = Path(rom).with_suffix(".strings.lua").absolute()
    if moved.exists():
        args = [*args, "--var", f"MAP='{moved.as_posix()}'"]
    if cmd == "regen":
        stress_saves(rom)
        run = [str(Path(SCRIPTS) / "scene_states.py"), "regen", str(ROOT / "tools/debug/scenes.tsv"), "--rom", rom,
               "--warp", warp_script(), "--out", str(ROOT / "work/states"), "--debugger", "--frames", FRAMES,
               "--sav-cases", str(ROOT / SAVES), "--sav-route", LOAD_ROUTE, "--sav-flag", LOADED, *args]
    else:
        if cmd == "view":
            ids = [a for a in args if a.startswith("0x")]
            args = [a for a in args if a not in ids]
            if not ids:
                sys.exit("view: give string addresses (0x8001....)")
            talk = [] if "--frames" in args else ["--frames", str(5100 + 246 * len(ids)), "--shot-every", "120"]
            args = ["--var", "SHOW={" + ",".join(ids) + "}", "--var", "TALK=1", *talk, *args]
        out = [] if "--out" in args else ["--out", str(ROOT / "work/qa/warp" / cmd)]
        frames = [] if "--frames" in args else ["--frames", FRAMES]
        run = [str(Path(SCRIPTS) / "emu.py"), rom, "--debugger", "--script", warp_script(), "--var",
               f"SCENE='{cmd}'", *out, *frames, *args]
    return subprocess.run([sys.executable, "-X", "utf8", *run], cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
