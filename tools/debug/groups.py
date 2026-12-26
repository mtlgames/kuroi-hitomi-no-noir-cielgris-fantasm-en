"""groups.py: which box each string is drawn in -> tbl/groups.tsv (id, group), read by tools/boxes_text.py.

    python -X utf8 tools/debug/ghidra/decompile.py          # once: work/re/noir.c
    python -X utf8 tools/debug/groups.py                    # writes tbl/groups.tsv, prints the count per group

A string in a pointer table takes the table's group. One the code loads takes the group of the function it goes to
(dialogue box, floating label) or, stored in a list of choices, "menu". "part" is a piece of a message that code puts
together in a buffer of its own: it must not get longer in bytes."""
import collections
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/engine")]
import gametext  # noqa: E402
import insert  # noqa: E402

BASE = gametext.BASE
# address of the pointer -> group; a callable gets (address, word before it)
TABLES = [
    (0x800C6E0C, 0x800C768C + 1, lambda a, before: "spell_info"),  # the names are found first, as small-font strings
    (0x800C834C, 0x800C8A84, lambda a, before: ("item", "", "", "message", "item", "effect")[(a - 0x800C834C) // 4 % 6]),
    (0x800F75AC, 0x800F76D4, "request"),
    (0x800F77B8, 0x800F78E0, "menu"),
    (0x800F7944, 0x800F8068, "menu"),
    (0x800FB140, 0x800FB194, "menu"),
    (0x800FB194, 0x800FB1C0, "config"),
    (0x800FB1C0, 0x800FB1F0, "config_value"),
    (0x800FB1F0, 0x800FC1A8, "message"),
    (0x800FC434, 0x800FC454, "narration"),
    (0x800FD09C, 0x80110380, "menu"),   # the choices of story events
    (0x801103D8, 0x801104A8, lambda a, before: "menu" if a < 0x801103F4 else "digit" if a >= 0x80110480 else "message"),
    (0x80129BF0, 0x80129C10, "menu"),
]
MINUS = 0x11AC78  # with the ten digits: the minigames' number routine (8009bca0) steps 2 bytes per character
CALLS = {"800738d8": "message", "800760d8": "part", "80073c88": "message", "80097374": "label",
         "8007611c": "message", "80073b78": "message", "800a79dc": "message",
         "800c16d8": "message"}  # a compare with a line's first character
# pieces the decompiled code shows no call for: a register is set in one branch and appended after it (8007a2ec)
APPENDED = {0x006358, 0x006364}
# a string in two places: the first of these that is one of them
NARROW = ["part", "item", "config", "config_value", "message"]


def by_code(c, address):
    """Group of a string the code loads, from the call it is an argument of in the decompiled source."""
    name = f"DAT_{address:08x}"
    got = set()
    for m in re.finditer(rf"\b(?:PTR_)?{name}\b", c):
        start = max(c.rfind(";", 0, m.start()), c.rfind("{", 0, m.start()), c.rfind("}", 0, m.start()))
        calls = re.findall(r"FUN_([0-9a-f]{8})\(", c[start:m.start()])
        got.add(next((CALLS[x] for x in calls if x in CALLS), "menu" if not calls else "?" + calls[-1]))
    return got


def main():
    c = (ROOT / "work/re/noir.c").read_text(encoding="utf-8")
    exe = (ROOT / "work/disc/tree/SLPS_014.50").read_bytes()
    entries = {int(e["id"], 16): e for es in gametext.read_script().values() for e in es}
    small = insert.small_names(entries, exe)
    out, odd = {}, []
    for o, e in sorted(entries.items()):
        if e["box"] in ("dialogue", "speaker", "grid", "save"):
            out[o] = {"dialogue": "message", "save": "card"}.get(e["box"], e["box"])
        elif o in small:
            out[o] = small[o]
        elif o in insert.CARD_TITLE:
            out[o] = "card"
        elif 0xD810 <= o < 0xD888:
            out[o] = "save"
        elif o == MINUS:
            out[o] = "digit"
        elif o in APPENDED:
            out[o] = "part"
        elif any(s.startswith("load") for s in e["slots"]):
            out[o] = "part"  # the minigames' result lines, put together byte by byte
        else:
            groups = set()
            for s in e["slots"]:
                if s.startswith("w:"):
                    a = int(s[2:], 16) + BASE
                    rule = next((g for lo, hi, g in TABLES if lo <= a < hi), "?table")
                    groups.add(rule(a, 0) if callable(rule) else rule)
            if not groups:
                groups = by_code(c, o + BASE)
                # no choice in the code's own lists is this long: a line kept in a variable on its way to the box
                if groups == {"menu"} and ("[n]" in e["jp"] or len(e["jp"]) >= 10):
                    groups = {"message"}
            if len(groups) > 1:
                groups = {next((g for g in NARROW if g in groups), "?")}
            if len(groups) != 1 or next(iter(groups))[:1] in ("?", ""):
                odd.append((e["id"], e["jp"][:30], sorted(groups), e["slots"][:2]))
                out[o] = "?"
            else:
                out[o] = groups.pop()
    for x in odd:
        print(*x)
    print(dict(collections.Counter(out.values())))
    path = ROOT / "tbl/groups.tsv"
    path.write_text("id\tgroup\n" + "".join(f"{o:06x}\t{g}\n" for o, g in out.items()), encoding="utf-8", newline="\n")
    return 1 if odd else 0


if __name__ == "__main__":
    sys.exit(main())
