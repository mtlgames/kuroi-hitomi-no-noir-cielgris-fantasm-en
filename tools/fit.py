"""fit.py: the width gate. Every string's box is known and measured, and every English line fits it.

    python -X utf8 tools/fit.py            # exit 1 on any problem
    python -X utf8 tools/fit.py --marker   # first build the marker ROM and take each box's shot in the game again

tbl/groups.tsv says which box a string is drawn in (tools/debug/groups.py makes it), docs/boxes.tsv what fits there:
group, wrap, line_max, shot, lines, note (all widths in px of the engine's font; the shot is the marker build's).
Writes work/boxes/TEXT.tsv and runs the skill's boxes.py on it, then measures the English in pixels. tools/build.py
runs problems() too, so a build never holds a line that does not fit."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/engine")]
import engine  # noqa: E402

SMALL = {"monster", "spell", "command", "popup", "capture"}  # measured with the small font, by tools/insert.py
OWN_RULE = {"grid", "card", "digit"}  # fixed by the build: engine.GRID, insert.CARD_TITLE; digits stay full-width
FOX = 256  # px of the last of a message's lines that the page cursor (a fox) leaves free


def table(path, columns):
    rows = [x.split("\t") for x in path.read_text(encoding="utf-8").splitlines() if x and x[0] != "#"]
    bad = [r for r in rows if len(r) != columns]
    assert not bad, f"{path.name}: {bad[0]} has {len(bad[0])} columns, not {columns}"
    return rows


def groups():
    return {int(i, 16): g for i, g in table(ROOT / "tbl/groups.tsv", 2)[1:]}


def boxes():
    """{group: (px, lines)}"""
    return {r[0]: (int(r[2]), int(r[4])) for r in table(ROOT / "docs/boxes.tsv", 6)}


def problems(english, encoded, original, font):
    """english: {offset: text, "\\n" for a line break}; encoded, original: {offset: bytes}."""
    out, group, box = [], groups(), boxes()
    for o, text in sorted(english.items()):
        g = group[o]
        if g == "digit":
            out.append(f"{o:06x} (digit): stays Japanese (full-width), its code counts 2 bytes a character")
        if g in SMALL or g in OWN_RULE:
            continue
        if g == "part":
            if len(encoded[o]) > len(original[o]):
                out.append(f"{o:06x} ({g}): {len(encoded[o])} bytes, {len(original[o])} fit: {text!r}")
            continue
        most, count = box[g]
        lines = font.wrap(text, most) if g == "message" else text.split("\n")
        wide = [x for x in lines if font.px(x) > most]
        if wide:
            out.append(f"{o:06x} ({g}): {font.px(wide[0])} px, {most} fit: {wide[0]!r}")
        elif len(lines) > count:
            out.append(f"{o:06x} ({g}): {len(lines)} lines, {count} fit: {text!r}")
        elif g == "message" and len(lines) == count and font.px(lines[-1]) > FOX:
            out.append(f"{o:06x} ({g}): the last line runs into the page cursor ({font.px(lines[-1])} px, {FOX} fit)")
    return out


def main():
    import gametext
    import insert
    import joins
    entries = {int(e["id"], 16): e for es in gametext.read_script().values() for e in es}
    group = groups()
    missing = sorted(set(entries) - set(group))
    bad = [f"no group: {o:06x}" for o in missing]
    text = ROOT / "work/boxes/TEXT.tsv"
    text.parent.mkdir(parents=True, exist_ok=True)
    text.write_text("".join(f"{o:06x}\t{group.get(o, '?')}\t{e['jp'].replace('[n]', chr(92) + 'n')}\t"
                            f"{e['en'].replace('[n]', chr(92) + 'n')}\n" for o, e in sorted(entries.items())),
                    encoding="utf-8", newline="\n")
    r = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/skill.py"), "boxes.py", str(text),
                        str(ROOT / "docs/boxes.tsv"), "--root", str(ROOT)], stdin=subprocess.DEVNULL)
    english = {o: insert.to_engine(e["en"]) for o, e in entries.items() if e["en"]}
    words = insert.dictionary()
    font = engine.Font()
    bad += problems(english, {o: words.encode(t) for o, t in english.items()},
                    {o: gametext.encode(e["jp"]) for o, e in entries.items()}, font)
    bad += joins.problems(english, words, font, gametext.EXE.read_bytes())
    print(*bad, f"fit: {len(bad)} problems, {len(english)} of {len(entries)} strings in English", sep="\n")
    return 1 if bad or r.returncode else 0


def marker():
    """build the marker ROM and take each box's shot in the game"""
    for args in (["tools/build.py", "--marker"],
                 ["tools/debug/shots.py", "build/marker.cue", "work/qa/boxes", "--boxes"]):
        if subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL).returncode:
            sys.exit(f"{args[0]} failed")


if __name__ == "__main__":
    if sys.argv[1:] == ["--marker"]:
        marker()
    elif sys.argv[1:]:
        sys.exit(__doc__)
    sys.exit(main())
