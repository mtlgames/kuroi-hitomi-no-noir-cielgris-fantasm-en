"""tour.py: the QA tour (phase 8). Shows every text of the English build in the running game, the original beside it.

    python -X utf8 tools/tour.py run [SCENE...] [--jobs 10]   play the scenes on both builds (skips what is up to date)
    python -X utf8 tools/tour.py check                        what a program can judge (below); exit 1 on any finding
    python -X utf8 tools/tour.py sheets                       contact sheets for the reviewers, work/qa/sheets/SCENE/
    python -X utf8 tools/tour.py all                          the three in a row

Scenes: evNNN, each story event played to its end once per entry of its choice lists (tools/debug/tour.lua presses the
buttons); sayN, the lines no event run showed, in the game's own dialogue box; and the screens of tools/debug/scenes.tsv
(tbl/tour_screens.tsv says which have other settings). Runs: work/qa/tour/en|jp/SCENE/pK/ (log.txt, shots).

check: every event ended by itself; both builds said the same lines in the same order; every line has its shot and its
pixels are the text of script/ as the engine should draw it; a line that closes by itself stays long enough to be typed;
the picture above the box is the original's."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/engine"), str(ROOT / "tools/debug")]
from PIL import Image, ImageChops  # noqa: E402

import engine  # noqa: E402
import gametext  # noqa: E402
import insert  # noqa: E402
import save  # noqa: E402
import tour_calls  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool  # noqa: E402

BASE = gametext.BASE
TOUR = ROOT / "work/qa/tour"
SHEETS = ROOT / "work/qa/sheets"
ROMS = {"en": ROOT / "build/noir_en.cue", "jp": next((ROOT / "rom").glob("*.cue"))}
CALLS = ROOT / "tools/debug/calls.lua"
EVENT_FRAMES = 16000
CREDITS = 68  # plays the staff roll: shot by the screen scene "credits"
PICKS = 5     # the most answers an event offers


def lua_map(path):
    """{name or address: value} of a build/*.lua table"""
    out = {}
    for k, v in re.findall(r"^\[?(\w+)\]?=(0x[0-9a-f]+)", path.read_text(encoding="ascii"), re.M):
        out[int(k, 16) if k.startswith("0x") else k] = int(v, 16)
    return out


def digest(*parts):
    h = hashlib.sha1()
    for p in parts:
        h.update(p.read_bytes() if isinstance(p, Path) else str(p).encode())
        h.update(b"\0")
    return h.hexdigest()


class Job:
    """one emulator run: a scene on one build"""

    def __init__(self, scene, build, pick=0, frames=EVENT_FRAMES, variables=()):
        self.scene, self.build, self.pick, self.frames, self.variables = scene, build, pick, frames, list(variables)
        self.calls = ""  # tools/debug/calls.lua: the game routines to run, a Lua table
        self.card = None  # the memory card it starts with
        self.name = f"{build}/{scene}/p{pick}"
        self.dir = TOUR / self.name
        self.warp = re.sub(r"^(?:say(?=\d)|(lists)(?=\d))\d+$", lambda m: m[1] or "lines", scene)  # its name for warp.lua

    def log(self):
        p = self.dir / "log.txt"
        return p.read_text(encoding="utf-8", errors="replace").splitlines() if p.exists() else []


def title_state(build, key):
    """A state at the title menu, booted cold on this very build: each run then skips the logos. Made again whenever
    the build changes (states keep old code and graphics)."""
    state, note = TOUR / f"title_{build}.sstate", TOUR / f"title_{build}.key"
    if not (state.exists() and note.exists() and note.read_text() == key):
        TOUR.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(ROMS[build]), "--out",
                        str(TOUR / f"title_{build}"), "--debugger", "--script", str(ROOT / "tools/lua/seekfix.lua"),
                        "--frames", "4400", "--state-out", str(state)], cwd=ROOT, check=True, stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL)
        note.write_text(key)
    return state


def run(jobs, workers):
    code = {b: digest(ROMS[b].with_suffix(".bin") if b == "en" else ROOT / "rom.sha1") for b in ROMS}
    scripts = digest(ROOT / "tools/debug/tour.lua", ROOT / "tools/debug/warp.lua", ROOT / "tools/debug/screens.lua",
                     ROOT / "tools/lua/seekfix.lua")
    state = {b: title_state(b, code[b]) for b in ROMS}

    def one(job):
        for old in job.dir.glob("*.png"):
            old.unlink()
        job.dir.mkdir(parents=True, exist_ok=True)
        symbols = ROMS[job.build].with_suffix(".symbols.lua")
        extra = ["--var", f"SYMS=dofile('{symbols.as_posix()}')"] if job.build == "en" else []
        if job.calls:  # in a file: too long for a command line
            (job.dir / "calls.lua").write_text("return " + job.calls, encoding="ascii")
            extra += ["--script", str(CALLS), "--var", f"CALLS=dofile('{(job.dir / 'calls.lua').as_posix()}')",
                      "--var", "SAY={}"]
        cmd = [sys.executable, "-X", "utf8", str(ROOT / "tools/debug/warp.py"), job.warp, "--rom",
               str(ROMS[job.build]), "--out", str(job.dir), "--frames", str(job.frames), "--script",
               str(ROOT / "tools/debug/tour.lua"), "--var", f"PICK={job.pick}", "--state-in", str(state[job.build]),
               "--var", "AT_TITLE=1", *extra]
        if job.card:
            cmd += ["--sav", str(job.card)]
        for v in job.variables:
            cmd += ["--var", v]
        rc = run_cmd(cmd, job.dir / "run.txt", 120 + job.frames // 40)
        return rc if rc or any(x.startswith(("WARP", "SCENE_OK")) for x in job.log()) else 1

    out = run_pool(jobs, one, workers=workers, cost=lambda j: j.frames, marker=lambda j: j.dir / "done",
                   key=lambda j: digest(code[j.build], scripts, j.name, j.frames, *j.variables,
                                        *([CALLS, j.calls] if j.calls else []), *([j.card] if j.card else [])))
    bad = [f"{j.name}: {r}" for j, r in out.items() if r.startswith("FAIL")]
    print(f"{len(jobs)} runs, {sum(r == 'skipped' for r in out.values())} up to date, {len(bad)} failed")
    for b in bad:
        print("  " + b)
    return not bad


def picks(job):
    """how many entries the longest choice list of a run had; longer lists are menus (party, shop), not answers"""
    return max([n for x in job.log() if x.startswith("MENU") and (n := int(x.split()[3])) <= PICKS], default=1)


def run_events(names, workers):
    first = [Job(n, b) for n in names for b in ROMS]
    ok = run(first, workers)
    more = [Job(j.scene, b, k) for j in first if j.build == "en" for k in range(1, picks(j)) for b in ROMS]
    keep = {j.dir for j in first + more}
    for n in names:  # answers of an older tour
        for b in ROMS:
            for old in (TOUR / b / n).glob("p*"):
                if old not in keep:
                    shutil.rmtree(old)
    return (run(more, workers) if more else True) and ok


def screen_jobs():
    """the screens of tools/debug/scenes.tsv, with their own keys; the longer English route to the map is worldmap_en"""
    out = []
    for row in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines():
        w = row.split("\t")
        if row.startswith("#") or len(w) < 3 or w[0] in ("title", "worldmap_en"):
            continue
        frames = int(w[2]) - 4370  # from the title menu, not from boot
        for b in ROMS:
            out.append(Job(w[0], b, frames=frames, variables=["AUTO=0"]))
            if w[0] == "worldmap" and b == "en":
                out[-1].warp = "worldmap_en"
    return out


def card_jobs():
    """the save list of a card with one save of this game, from the scene "saved", and no room left"""
    out = []
    for b in ROMS:
        card = TOUR / f"full_{b}.mcd"
        save.main([str(Job("saved", b).dir / "memcard1.mcd"), str(card), "--full"])
        out.append(Job("fullcard", b, frames=4300, variables=["AUTO=0", "WKEYS='circle w900'"]))
        out[-1].warp, out[-1].card = "memcard", card
    return out


def calls_jobs(text):
    """the scenes of tools/tour_calls.py: states no event sets up"""
    out = []
    for scene, (frames, variables, japanese) in tour_calls.scenes(text).items():
        for pick in range(tour_calls.ANSWERS.get(scene, 1)):
            for b in ROMS:
                v = dict(japanese if japanese and b == "jp" else variables)
                job = Job(scene, b, pick, frames)
                job.warp, job.calls = "lines", v.pop("CALLS")
                job.variables = [f"{k}={x}" for k, x in v.items()]
                out.append(job)
    return out


# ---- reading the runs ----

class Text:
    """script/, the original EXE and where this build put each string"""

    def __init__(self):
        self.exe = gametext.EXE.read_bytes()
        self.entry = {int(e["id"], 16): e for es in gametext.read_script().values() for e in es}
        self.group = {int(k, 16): v for k, v in
                      (x.split("\t") for x in (ROOT / "tbl/groups.tsv").read_text(encoding="utf-8").splitlines()[1:])}
        moved = lua_map(ROMS["en"].with_suffix(".strings.lua"))
        self.at = {a - BASE: to for a, to in moved.items()}  # string -> address in the English build
        self.words = insert.dictionary()
        self.english = {**insert.LIST_LINES, **insert.CAPTURE, **insert.script_english(self.entry)}
        self.names = dict(gametext.speaker_slots(self.exe))
        self.font = engine.Font()

    def en(self, o):
        """what the build should show for string o"""
        return self.english.get(o) or self.entry[o]["jp"].replace("[n]", "\n")

    def speaker(self, who):
        return self.en(self.names[who]) if who in self.names else ""


class Line:
    def __init__(self, words):
        self.n, self.frame, self.who, self.at = int(words[1]), int(words[2][1:]), int(words[3][3:]), int(words[4], 16)
        self.raw = bytes.fromhex(words[5]) if len(words) > 5 else b""
        self.shown, self.waited, self.shot = 0, False, True


def lines(job):
    """the lines of a run, without the New Game prompt"""
    out = []
    for x in job.log():
        w = x.split()
        if w[:1] == ["LINE"]:
            out.append(Line(w))
        elif w[:1] == ["SHOWN"]:
            out[-1].shown, out[-1].waited, out[-1].shot = int(w[2]), w[3] == "wait1", "NOSHOT" not in w
    return [x for x in out[1:]]


def done_jobs(scenes=()):
    """{(scene, pick)} of the runs on disk that both builds have"""
    out = []
    for d in sorted((TOUR / "en").glob("*/p*"), key=lambda d: (d.parent.name, d.name)):
        if (d / "done").exists() and (not scenes or d.parent.name in scenes):
            out.append((d.parent.name, int(d.name[1:])))
    return sorted(out, key=lambda x: (re.sub(r"\d+", "", x[0]), int(re.sub(r"\D+", "", x[0]) or 0), x[1]))


# ---- the viewer: what no event run showed ----

PER_RUN = 300  # lines in one viewer run (there is room for 440)


def viewer_jobs(text):
    """say0..: the dialogue lines no event run said, with their speaker. lists0..: the menu entries no event offered."""
    said, offered = set(), set()
    for scene, k in done_jobs():
        if scene.startswith("ev"):
            for x in Job(scene, "jp", k).log():
                w = x.split()
                if w[0] == "LINE":
                    said.add(int(w[4], 16) - BASE)
                elif w[0] == "MENU":
                    offered |= {int(a, 16) - BASE for a in w[4:]}
    who = {}
    for _, table in gametext.messages(text.exe):
        for o, w in table:
            who.setdefault(o, w)
    for o, ids in gametext.talks(text.exe).items():
        who.setdefault(o, ids[0])
    left = [o for o in text.entry if text.group[o] == "message" and o not in said and len(text.entry[o]["jp"]) > 1]
    names = {gametext.decode(text.exe[a:text.exe.index(0, a)]): i for i, a in reversed(text.names.items())}

    def speaker(o, build):
        fixed = gametext.SPOKEN_BY.get(o) if build == "en" else None
        w = names[fixed] if fixed else who.get(o, 0)
        return w if w in text.names else 0
    out = []
    for i in range(0, len(left), PER_RUN):
        part = left[i:i + PER_RUN]
        for b in ROMS:
            say = ",".join(f"{speaker(o, b)},{o + BASE:#x}" for o in part)
            out.append(Job(f"say{i // PER_RUN}", b, variables=[f"SAY={{{say}}}"]))
    # 11a1e4, 11a1ec: names of two kinds of job the game never hands out
    menu = [o for o in text.entry if text.group[o] == "menu" and o not in offered or o in (0x11A1E4, 0x11A1EC)]
    pages = ["{" + ",".join(f"{o + BASE:#x}" for o in menu[i:i + 9]) + "}" for i in range(0, len(menu), 9)]
    out += [Job("lists0", b, variables=[f"LISTS={{{','.join(pages)}}}"]) for b in ROMS]
    return out


# ---- what a program can judge ----

TEXT_AT, NAME_AT, STEP = (27, 162), (20, 142), 14  # first ink pixel of the dialogue and of the name plate
INK = (255, 255, 255)
FOX = (282, 188)                                    # the page cursor covers the box from here on


def ink(font, text, at):
    pts = set()
    for n, line in enumerate(font.wrap(text)):
        x = at[0]
        for c in line:
            for y, row in enumerate(font.main[c]):
                pts |= {(x + i, at[1] + STEP * n + y) for i, p in enumerate(row) if p == "#"}
            x += font.width[c]
    return pts


def plain(text):
    """full-width digits and letters the game's own code writes, as the engine draws them"""
    return "".join(chr(ord(c) - 0xFEE0) if "！" <= c <= "～" else " " if c == "　" else c for c in text)


def drawn_right(font, png, text, name):
    """'' when the text and the name plate on the shot are, pixel for pixel, what the engine should draw"""
    if any(c not in font.main for c in (text + name).replace("\n", "")):
        return "a character the English font does not have"
    px = Image.open(png).convert("RGB").load()
    want = ink(font, text, TEXT_AT)
    if any(x >= 294 or y >= 204 for x, y in want):
        return "runs out of the box"
    plate = ink(font, name, NAME_AT) if name else set()

    def wrong(dx, dy):
        fox = FOX[0] + dx, FOX[1] + dy
        moved = {(x + dx, y + dy) for x, y in want}
        lost = sum(px[p] != INK for p in moved if p[0] < fox[0] or p[1] < fox[1])
        box = {(x, y) for x in range(24 + dx, 294 + dx) for y in range(160 + dy, 204 + dy)
               if (x < fox[0] or y < fox[1]) and px[x, y] == INK}
        return lost, len(box - moved), sum(px[x + dx, y + dy] != INK for x, y in plate)
    first = wrong(0, 0)
    # some scenes shake the whole screen, the box with it
    if any(first) and all(any(wrong(dx, dy)) for dx in range(-8, 9) for dy in range(-8, 9)):
        return "{} ink pixels missing, {} too many, {} missing in the name".format(*first)
    return ""


def typing_frames(font, text):
    """frames until the typewriter has shown it all: 14 px every 2 frames, over slices of 16 px (t_reveal)"""
    cells = sum(-(-font.px(x) // 16) * 16 for x in font.wrap(text))
    return 2 * -(-cells // 14)


def picture(png):
    """the scene above the dialogue box, without the date panel, small"""
    im = Image.open(png).convert("RGB").crop((0, 0, 320, 130))
    im.paste((0, 0, 0), (216, 0, 320, 62))
    return im.resize((80, 32), Image.BOX)


def check_run(where):
    """(lines checked, [(where, what is wrong)], did it end) of one run"""
    scene, k = where
    global TEXT
    text = TEXT = TEXT or Text()
    findings, shots = [], 0
    en, jp = Job(scene, "en", k), Job(scene, "jp", k)
    a, b, name = lines(en), lines(jp), f"{scene}/p{k}"
    said_with = [w[1] for w in (x.split() for x in en.log()) if w[0] in ("LINE", "MENU")]
    kinds = [x.split()[0] for x in en.log() if x.startswith(("LINE", "MENU"))]
    listed = {int(n) for n, kind, after in zip(said_with, kinds, kinds[1:]) if (kind, after) == ("LINE", "MENU")}
    # screens go through a fixed list of keys: fewer pages in English, so the runs drift apart and a key may cut a line
    keyed = scene in {j.scene for j in screen_jobs()}
    if len(a) != len(b) and not keyed:
        findings.append((name, f"{len(a)} lines in English, {len(b)} in Japanese"))
    for x, y in zip(a, b):
        where = f"{name}/L{x.n:04d}"
        o = y.at - BASE
        if o in text.entry:
            where += f" {o:06x}"
            if text.at[o] != x.at and keyed:
                break
            if text.at[o] != x.at:
                findings.append((where, f"another line in English (at {x.at:x}): the runs went different ways"))
                break
            want = text.en(o)
        else:
            want = text.words.decode(x.raw)
        want = plain(want)
        said = plain(text.words.decode(x.raw))
        if said != want:
            findings.append((where, f"says {said!r}, script/ has {want!r}"))
        if "  " in said:
            findings.append((where, f"two blanks in a row: {said!r}"))
        # a line that closes by itself: long enough for the typewriter, wherever the original's was
        need, needed = typing_frames(text.font, want), len(y.raw)  # Japanese: a character (2 bytes) every 2 frames
        by_key = keyed or x.n in listed  # or the auto-player answered the list below it
        if not x.waited and not by_key and x.shown < need and y.shown >= needed:
            findings.append((where, f"closes by itself after {x.shown} frames, typing takes {need} (Japanese {needed})"))
        if not x.shot:
            if y.shot:
                findings.append((where, f"on screen for {x.shown} frames only (Japanese {y.shown}), no shot"))
            continue
        shots += 1
        wrong = drawn_right(text.font, en.dir / f"L{x.n:04d}.png", want, text.speaker(x.who))
        covered = re.match(r"0 ink pixels missing, 0 too many, [12] ", wrong)  # by the tip of a long list's arrow
        if wrong and not covered and (scene, o) not in LOOKED_AT:
            findings.append((where, wrong))
        # the picture behind: not where a choice list covers it, nor in a game where things move
        if y.shot and scene.startswith("ev") and x.n not in listed and scene not in MOVING:
            p, q = (picture(j.dir / f"L{n:04d}.png") for j, n in ((en, x.n), (jp, y.n)))
            s, t = p.tobytes(), q.tobytes()
            d = sum(max(abs(s[i + c] - t[i + c]) for c in range(3)) > 60 for i in range(0, len(s), 3))
            if d > 40:
                findings.append((where, f"the picture differs from the original ({d} of {80 * 32} points)"))
    return shots, findings, any(x.startswith("SCENE_END") for x in en.log())


TEXT = None        # one per worker process
MOVING = {"ev90"}  # the laundry game
LOOKED_AT = {("stay", 0x00D7D4),      # the price panel slides over the name plate, as in the original
             ("tavern7", 0x11A750)}   # its shot is taken while the screen still slides in, as in the original


def check(scenes):
    runs = done_jobs(scenes)
    with ProcessPoolExecutor(8) as pool:
        results = list(pool.map(check_run, runs, chunksize=4))
    findings = [f for _, found, _ in results for f in found]
    ended = {scene for (scene, _), (_, _, end) in zip(runs, results) if end}
    findings += [(s, "no run of this event ends by itself") for s in dict.fromkeys(s for s, _ in runs)
                 if s.startswith("ev") and s not in ended]
    for where, why in findings:
        print(f"{where}: {why}")
    print(f"{len(runs)} runs, {sum(n for n, _, _ in results)} lines checked pixel by pixel, {len(findings)} findings")
    return not findings


# ---- sheets for the reviewers ----

CROP = (8, 132, 312, 212)  # name plate and dialogue box


def sheet(path, tiles, columns, rows):
    """tiles: [image] of one size; pages path1.png, path2.png ..."""
    size = columns * rows
    for page in range(0, -(-len(tiles) // size)):
        part = tiles[page * size:(page + 1) * size]
        w, h = part[0].width + 6, part[0].height + 6
        out = Image.new("RGB", (columns * w - 6, -(-len(part) // columns) * h - 6), (255, 0, 255))
        for i, t in enumerate(part):
            out.paste(t, (i % columns * w, i // columns * h))
        path.mkdir(parents=True, exist_ok=True)
        out.save(path / f"{tiles.kind}{page + 1}.png")


class Tiles(list):
    def __init__(self, kind):
        super().__init__()
        self.kind = kind


def twice(im):
    return im.resize((im.width * 2, im.height * 2), Image.NEAREST)


def pair(en, jp):
    """English left, original right"""
    out = Image.new("RGB", (640 * 2 + 4, 432), (255, 0, 255))
    for i, p in enumerate((en, jp)):
        if p.exists():
            im = Image.open(p).convert("RGB")
            out.paste(twice(im) if im.width == 320 and im.height > 1 else im.resize((640, 432)), (i * 644, 0))
    return out


# where each redrawn image shows (docs/re/graphics.md): (shot, part of the screen); the map's names are in map0-map19
SCREEN = (0, 0, 320, 216)
GRAPHICS = [("title_{}/final.png", SCREEN), ("{}/pause/p0/final.png", (112, 0, 320, 70)),
            ("{}/academy/p2/L0022.png", (112, 100, 320, 156)), ("{}/minigame2/p0/final.png", (0, 0, 208, 60)),
            ("{}/gohere/p0/final.png", (100, 60, 308, 140)), ("{}/gohere/p0/final.png", (112, 160, 320, 216)),
            ("{}/badend0/p0/W0004.png", SCREEN), ("{}/badend1/p0/W0008.png", SCREEN),
            *(("{}/staffroll/p0/W%04d.png" % n, SCREEN) for n in range(1, 15))]


def graphics():
    """SCENE graphics: every redrawn image at zoom 3 (full screens at 2), English left, original right"""
    tiles = Tiles("g")
    for shot, box in GRAPHICS:
        out = Image.new("RGB", (640 * 2 + 4, 432))
        for i, b in enumerate(ROMS):
            im = Image.open(TOUR / shot.format(b)).convert("RGB").crop(box)
            zoom = 2 if im.width == 320 else 3
            out.paste(im.resize((im.width * zoom, im.height * zoom), Image.NEAREST), (i * 644, 0))
        tiles.append(out)
    return tiles


def far(a, b):
    """share of an 80x32 picture that differs"""
    s, t = a.tobytes(), b.tobytes()
    return sum(abs(x - y) > 40 for x, y in zip(s, t)) / len(s)


def sheets(text, scenes):
    """SCENE/d*.png: its dialogue lines, English only (check compared each with the original run); SCENE/x*.png: choice
    lists and everything else it showed, English left, original right; SCENE/w*.png: long lists gone through step by step
    and battle words, English only. What an earlier scene showed is not repeated."""
    shown, lists, seen, tiles = set(), set(), [], {}
    for scene, k in done_jobs():
        en, jp = Job(scene, "en", k), Job(scene, "jp", k)
        talk, other, walks = tiles.setdefault(scene, (Tiles("d"), Tiles("x"), Tiles("w")))
        japanese = {y.n: y for y in lines(jp)}
        for x in lines(en):
            key = (japanese[x.n].at if x.n in japanese and japanese[x.n].at - BASE in text.entry else x.raw, x.who)
            if x.shot and key not in shown:
                shown.add(key)
                talk.append(twice(Image.open(en.dir / f"L{x.n:04d}.png").convert("RGB").crop(CROP)))
        for row in en.log():
            w = row.split()
            if w[0] == "MENU" and tuple(w[4:]) not in lists:
                lists.add(tuple(w[4:]))
                name = f"M{int(w[1]):04d}.png"
            elif w[0] == "STALL" and (en.dir / f"S{int(w[1]):04d}.png").exists():
                name = f"S{int(w[1]):04d}.png"
                im = Image.open(en.dir / name).convert("RGB").resize((80, 54), Image.BOX)
                if max(max(c) for c in im.getextrema()) < 40 or any(far(im, old) < 0.12 for old in seen):
                    continue
                seen.append(im)
            elif w[:2] == ["final", "frame"] and not scene.startswith(("ev", "say", "lists")):
                name = "final.png"
            else:
                continue
            other.append(pair(en.dir / name, jp.dir / name))
        steps = sorted(en.dir.glob("W*.png"))  # a walk through a list (tools/debug/calls.lua)
        for p in dict.fromkeys([*steps[:1], *steps[len(steps) // 2:][:1]]):
            other.append(pair(p, jp.dir / p.name))
        steps = steps[::4] if scene.startswith("allitems") else steps  # their notes are lines, checked in sayN
        last = None
        for p in [*steps, *sorted(en.dir.glob("P*.png"))]:
            im = Image.open(p).convert("RGB")
            if last is None or ImageChops.difference(im, last).getbbox():
                walks.append(twice(im))
            last = im
    todo = [(SHEETS / "title", graphics(), 1, 3)]
    for scene, (talk, other, walks) in tiles.items():
        if scenes and scene not in scenes:
            continue
        for old in (SHEETS / scene).glob("*.png"):
            old.unlink()
        todo += [(SHEETS / scene, talk, 2, 7), (SHEETS / scene, other, 1, 3), (SHEETS / scene, walks, 2, 3)]
    with ThreadPoolExecutor(8) as pool:  # most of the time goes into packing the PNGs
        list(pool.map(lambda t: sheet(*t), todo))
    made = list(SHEETS.glob("*/*.png"))
    print(f"{len(made)} sheets in {SHEETS.relative_to(ROOT).as_posix()}")
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=["run", "check", "sheets", "all"])
    ap.add_argument("scenes", nargs="*")
    ap.add_argument("--jobs", type=int, default=10)
    a = ap.parse_args()
    events = [f"ev{n}" for n in range(gametext.EVENT_COUNT) if n != CREDITS]
    ok = True
    if a.step in ("run", "all"):
        ok = run_events([s for s in events if not a.scenes or s in a.scenes], a.jobs)
        text = Text()
        others = viewer_jobs(text) + screen_jobs() + calls_jobs(text)
        ok = run([j for j in others if not a.scenes or j.scene in a.scenes], a.jobs) and ok
        if not a.scenes or "fullcard" in a.scenes:
            ok = run(card_jobs(), a.jobs) and ok
    if a.step in ("check", "all"):
        ok = check(a.scenes) and ok
    if a.step in ("sheets", "all"):
        sheets(Text(), a.scenes)
    sys.exit(not ok)


if __name__ == "__main__":
    main()
