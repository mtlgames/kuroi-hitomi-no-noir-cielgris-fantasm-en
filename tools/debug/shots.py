"""shots.py: warp to several scenes of one build at the same time and lay the final frames out on a sheet.

    python -X utf8 tools/debug/shots.py build/marker.cue work/qa/m1 nameentry battle magic [--jobs 8] [--jp]

Each scene runs as long as tools/debug/scenes.tsv says. --jp puts the original's proof shot (work/states/) to the
right of each. Sheet: OUT/sheet.png. A scene written NAME@FRAME stops at that frame.

    python -X utf8 tools/debug/shots.py build/marker.cue work/qa/boxes --boxes

takes the shots docs/boxes.tsv names (BOXES: box, scene) and copies them to work/qa/shots/box_NAME.png."""
import argparse
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOXES = {"message": "town4", "speaker": "ev100", "menu": "tavern4", "item": "item_buy", "effect": "magic_buy",
         "spell_info": "popup@7760", "spell": "popup@7760", "label": "fusion", "request": "request_accept",
         "config": "config", "save": "saved", "narration": "narration2", "monster": "party", "command": "battle",
         "popup": "popup@8840", "capture": "capture", "part": "result", "grid": "nameentry"}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom")
    ap.add_argument("out")
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--jp", action="store_true")
    ap.add_argument("--boxes", action="store_true")
    a = ap.parse_args()
    if a.boxes:
        a.scenes = list(dict.fromkeys(BOXES.values()))
    if not a.scenes:
        ap.error("name the scenes, or --boxes")
    from PIL import Image
    frames = {}
    for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines():
        cells = line.split("\t")
        if len(cells) > 2 and not line.startswith("#"):
            frames[cells[0]] = cells[2]

    def run(scene):
        out = ROOT / a.out / scene
        name, _, frame = scene.partition("@")
        final = out / "final.png"
        final.unlink(missing_ok=True)
        r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/debug/warp.py"), name, "--rom", a.rom,
                            "--out", str(out), "--frames", frame or frames.get(name, "5600")], cwd=ROOT, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
        log = out / "log.txt"
        there = log.exists() and "SCENE_OK" in log.read_text(encoding="utf-8", errors="replace")
        why = ("" if there else "no SCENE_OK; ") + (r.stdout + r.stderr)[-300:]
        return scene, r.returncode or not there, final.exists(), why

    with ThreadPoolExecutor(a.jobs) as pool:
        done = list(pool.map(run, a.scenes))
    tiles, bad = [], 0
    for scene, code, shot, tail in done:
        if code or not shot:
            bad += 1
            print(f"FAILED {scene}: {tail}")
            continue
        pair = [Image.open(ROOT / a.out / scene / "final.png").convert("RGB")]
        jp = ROOT / f"work/states/{scene}.png"
        if a.jp and jp.exists():
            pair.append(Image.open(jp).convert("RGB"))
        tiles += pair
    if tiles:
        w, h = max(t.width for t in tiles), max(t.height for t in tiles)
        cols = min(4 if a.jp or len(tiles) > 6 else 2, len(tiles))
        sheet = Image.new("RGB", (cols * (w + 4), -(-len(tiles) // cols) * (h + 4)), "magenta")
        for i, t in enumerate(tiles):
            sheet.paste(t, (i % cols * (w + 4), i // cols * (h + 4)))
        if sheet.width <= 1000:
            sheet = sheet.resize((sheet.width * 3 // 2, sheet.height * 3 // 2), Image.NEAREST)
        sheet.save(ROOT / a.out / "sheet.png")
        print(f"{a.out}/sheet.png  {len(done) - bad} of {len(done)} scenes")
    if a.boxes and not bad:
        (ROOT / "work/qa/shots").mkdir(parents=True, exist_ok=True)
        for box, scene in BOXES.items():
            shutil.copyfile(ROOT / a.out / scene / "final.png", ROOT / f"work/qa/shots/box_{box}.png")
    sys.exit(bad > 0)
