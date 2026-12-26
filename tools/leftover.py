"""leftover.py: Japanese the English EXE can still show. Part of the check (tests/test_rom.py).

    python -X utf8 tools/leftover.py [EXE]      default: the EXE of the last English build (work/disc/noir_en)

Three passes over the built EXE:
  refs    every reference of script/ still in the built code (pointer words, addresses built in code, strings read in
          place, the name grid's records by index from its base) must reach the bytes script/ encodes to, and their NUL;
  kana    the skill's jp_left.py, keeping the runs a pointer reaches: those references, every pointer word, and the
          name grid (also its spaced-text scan);
  kanji   every string a reference reaches, read as the engine reads it (dictionary codes are one byte), for names with
          no kana. jp_left --kanji-runs reads packed English and full-width letters out of step.
tbl/jp_known.tsv lists what stays: the offset, the only references that may reach it, and why it is never shown. Any
other reference into the save title or the name grid fails, and so does any other Japanese."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/engine")]
import engine  # noqa: E402
import gametext  # noqa: E402
import insert  # noqa: E402

KNOWN = ROOT / "tbl/jp_known.tsv"
JAPANESE = re.compile(r"[぀-ヿ㐀-鿿ｦ-ﾟ]")
# code the engine overwrote, as file offsets: a reference of script/ in there is gone
REPLACED = [range(a - gametext.BASE, a - gametext.BASE + n) for a, n in engine.REGIONS.values()]
GRID_SPAN = range(gametext.GRID, gametext.GRID + gametext.GRID_ROWS * gametext.GRID_SIZE)
KEPT_SPANS = [range(*gametext.RANGES["save"]), GRID_SPAN]  # where Japanese stays in the file


def references(new, entries):
    """[(string offset, reference offset, target offset)]: where each reference of script/ points in the built EXE. A
    string with no reference stands for itself; the name grid's records are reached by index from the first."""
    out = []
    for e in entries:
        o = int(e["id"], 16)
        if not e["slots"] and o not in GRID_SPAN:
            out.append((o, o, o))
        for s in e["slots"]:
            kind, at = s.split(":")
            slot = int(at.split("/")[-1], 16)
            if any(slot in r for r in REPLACED):
                continue
            if kind == "w":
                t = gametext.u32(new, slot) - gametext.BASE
            elif kind == "li":
                low = gametext.u32(new, slot)
                imm = low & 0xFFFF
                if low >> 26 == 9:  # addiu: signed
                    imm -= imm >> 15 << 16
                t = ((gametext.u32(new, int(at.split("/")[0], 16)) << 16) + imm & 0xFFFFFFFF) - gametext.BASE
            else:
                assert kind == "load", f"{e['id']}: unknown slot {s}"
                t = o  # the code reads the string where it is
            out.append((o, slot, t))
    base = [(slot, t) for o, slot, t in out if o == gametext.GRID]
    out += [(gametext.GRID + k, slot, t + k) for slot, t in base
            for k in range(gametext.GRID_SIZE, len(GRID_SPAN), gametext.GRID_SIZE)]
    return out


def wrong_targets(new, refs, want):
    """The references that do not reach their string's expected bytes and NUL."""
    return [f"0x{slot:06X} -> 0x{t & 0xFFFFFFFF:06X}: not the text of {o:06x}" for o, slot, t in refs
            if not (0 <= t < len(new) and new[t:t + len(want[o]) + 1] == want[o] + b"\0")]


def japanese(new, o):
    """The kana and kanji of the string at o, in the engine's steps."""
    out = ""
    while o < len(new) and new[o]:
        b = new[o]
        if 0x81 <= b <= 0x9F or 0xE0 <= b <= 0xFC:
            c = new[o:o + 2].decode("cp932", "replace")
            out += c if JAPANESE.fullmatch(c) else ""
            o += 2
        else:
            o += 1
    return out


def known():
    """{offset: ({reference offsets that may reach it}, reason)}"""
    rows = [x.split("\t") for x in KNOWN.read_text(encoding="utf-8").splitlines() if x and x[0] != "#"]
    assert all(len(r) == 3 and r[2].strip() for r in rows), f"{KNOWN.name}: want OFFSET<tab>READERS<tab>REASON"
    out = {int(o, 16): ({int(x, 16) for x in readers.split(",")}, why) for o, readers, why in rows}
    assert all(any(o in r for r in KEPT_SPANS) for o in out), f"{KNOWN.name}: an offset outside the kept spans"
    return out


def scan(path, work):
    """(failed, output) of the passes over the EXE file at path; work: a folder for the slot and known lists."""
    new = Path(path).read_bytes()
    entries = [e for es in gametext.read_script().values() for e in es]
    refs = references(new, entries)
    wrong = wrong_targets(new, refs, insert.expected({int(e["id"], 16): e for e in entries}))
    words = {(o, gametext.u32(new, o) - gametext.BASE) for o in range(0x800, len(new) - 3, 4)}
    reached = {(s, t) for _, s, t in refs if 0 <= t < len(new)}
    kept = known()

    def allowed_pair(s, t):
        return s in kept.get(t, ((),))[0]
    # a reference into a kept span from anywhere but that offset's readers (the middle of a string included)
    wrong += [f"0x{s:06X} -> 0x{t:06X}: reads kept Japanese, not one of its readers ({KNOWN.name})"
              for s, t in sorted(reached | words) if any(t in r for r in KEPT_SPANS) and not allowed_pair(s, t)
              and (japanese(new, t) or (s, t) in words)]

    work.mkdir(parents=True, exist_ok=True)
    slots, allowed = work / "slots.txt", work / "known.txt"
    slots.write_text("".join(f"{s:x} {t:x}\n" for s, t in sorted(reached | words) if 0x800 <= t < len(new)),
                     encoding="ascii")
    allowed.write_text("".join(f"{o:x} # {why}\n" for o, (_, why) in kept.items()), encoding="utf-8")
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "jp_left.py", str(path), "--sjis",
                        "--slots", str(slots), "--known", str(allowed)], cwd=ROOT, stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode in (0, 1), r.stderr

    hits = [f"0x{t:06X} {japanese(new, t)!r} <- 0x{s:06X}" for s, t in sorted(reached, key=lambda x: x[::-1])
            if not allowed_pair(s, t) and japanese(new, t)]
    out = "\n".join([f"references not reaching their text: {len(wrong)}", *wrong[:40],
                     f"kana:\n{r.stdout}{r.stderr}kanji and kana in pointed strings: {len(hits)}", *hits[:40]])
    return bool(r.returncode or wrong or hits), out


if __name__ == "__main__":
    failed, out = scan(sys.argv[1] if sys.argv[1:] else ROOT / "work/disc/noir_en/SLPS_014.50", ROOT / "work/leftover")
    print(out)
    sys.exit(int(failed))
