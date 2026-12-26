"""leftover.py: Japanese the English EXE can still show. Part of the check (tests/test_rom.py).

    python -X utf8 tools/leftover.py [EXE]      default: the EXE of the last English build (work/disc/noir_en)

Two passes over the built EXE:
  kana    the skill's jp_left.py, keeping the runs a pointer reaches: every slot of script/ decoded from the built
          file, every pointer word, and the name grid (also its spaced-text scan);
  kanji   every string a slot of script/ reaches, read as the engine reads it (dictionary codes are one byte), for
          names with no kana. jp_left --kanji-runs reads packed English and full-width letters out of step.
tbl/jp_known.tsv lists what stays, by offset, with the reason it is never shown. Anything else fails."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import gametext  # noqa: E402

KNOWN = ROOT / "tbl/jp_known.tsv"
JAPANESE = re.compile(r"[぀-ヿ㐀-鿿ｦ-ﾟ]")


def slot_targets(new, entries):
    """{(slot offset, target offset)}: where each reference of script/ points in the built EXE."""
    out = set()
    for e in entries:
        for s in e["slots"]:
            kind, at = s.split(":")
            if kind == "w":
                slot = int(at, 16)
                out.add((slot, gametext.u32(new, slot) - gametext.BASE))
            elif kind == "li":
                hi, lo = (int(x, 16) for x in at.split("/"))
                low = gametext.u32(new, lo)
                imm = low & 0xFFFF
                if low >> 26 == 9:  # addiu: signed
                    imm -= imm >> 15 << 16
                out.add((lo, ((gametext.u32(new, hi) << 16) + imm & 0xFFFFFFFF) - gametext.BASE))
            else:  # the code reads the string where it is
                out.add((int(at, 16), int(e["id"], 16)))
    # the name grid: its records are reached by index from the first
    out |= {(int(e["id"], 16), int(e["id"], 16)) for e in entries if e["box"] == "grid"}
    return out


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
    """{offset: reason}"""
    rows = [x.split("\t") for x in KNOWN.read_text(encoding="utf-8").splitlines() if x and x[0] != "#"]
    assert all(len(r) == 2 and r[1].strip() for r in rows), f"{KNOWN.name}: want OFFSET<tab>REASON"
    return {int(o, 16): why for o, why in rows}


def scan(path, work):
    """(failed, output) of both passes over the EXE file at path; work: a folder for the slot and known lists."""
    new = Path(path).read_bytes()
    entries = [e for es in gametext.read_script().values() for e in es]
    reached = {(s, t) for s, t in slot_targets(new, entries) if 0 <= t < len(new)}
    words = {(o, gametext.u32(new, o) - gametext.BASE) for o in range(0x800, len(new) - 3, 4)}
    kept = known()

    work.mkdir(parents=True, exist_ok=True)
    slots, allowed = work / "slots.txt", work / "known.txt"
    slots.write_text("".join(f"{s:x} {t:x}\n" for s, t in sorted(reached | words) if 0x800 <= t < len(new)),
                     encoding="ascii")
    allowed.write_text("".join(f"{o:x} # {why}\n" for o, why in kept.items()), encoding="utf-8")
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "jp_left.py", str(path), "--sjis",
                        "--slots", str(slots), "--known", str(allowed)], cwd=ROOT, stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode in (0, 1), r.stderr

    hits = [f"0x{t:06X} {japanese(new, t)!r} <- 0x{s:06X}" for s, t in sorted(reached, key=lambda x: x[::-1])
            if t not in kept and japanese(new, t)]
    out = f"kana:\n{r.stdout}{r.stderr}kanji and kana in pointed strings: {len(hits)}\n" + "\n".join(hits[:40])
    return bool(r.returncode or hits), out


if __name__ == "__main__":
    failed, out = scan(sys.argv[1] if sys.argv[1:] else ROOT / "work/disc/noir_en/SLPS_014.50", ROOT / "work/leftover")
    print(out)
    sys.exit(int(failed))
