"""marker.py: the marker build's text (tools/build.py --marker): every string is its own id plus filler up to the budget
of its box in docs/boxes.tsv, so a tour shows which string is where and proves each budget.
make(...) -> (dictionary, {offset: text})."""
from itertools import cycle

import fit
import gametext

FOX = "The quick brown fox jumps over the lazy dog and "
# the filler as one-byte words, so 6000 full boxes fit in memory
WORDS = [FOX, "The quick brown fox ", "jumps over the ", "lazy dog and ", "The quick ", "brown fox ", "The ", "quick ",
         "brown ", "fox ", "jumps ", "over ", "the ", "lazy ", "dog ", "and "]


def fill(font, start, width, lines=1, last=None):
    """start plus filler, wrapped by the engine into `lines` lines of at most `width` px (the last one `last` px)."""
    text, x, line = start, font.px(start), 1
    for word, w in cycle((word, font.px(word)) for word in FOX.split()):
        if x + font.width[" "] + w > (last or width if line == lines else width):
            if line == lines:
                break
            line, x = line + 1, w
        else:
            x += font.width[" "] + w
        text += " " + word
    # letters to the last pixel, so an overflow or a clipped edge shows
    return text + "i" * max(0, ((last or width) - x) // font.width["i"])


def make(entries, small, fixed, font):
    """small: {offset: kind} of the small font's strings; fixed: offsets whose text the build sets itself."""
    import insert
    out, group, box = {}, fit.groups(), fit.boxes()
    for o, e in entries.items():
        g, name = group[o], e["id"].lstrip("0")
        if g in fit.OWN_RULE or o in fixed:
            continue
        if g == "part":
            out[o] = name[:len(gametext.encode(e["jp"]))]
        elif o in small:  # longer than a row's 9 sprites, as "Lightning Breath" is, to exercise the letter pairs
            out[o] = name if small[o] == "command" else f"{name} Foxglove"[:14]
        elif g == "save":  # copied by value
            out[o] = f"{name} The quick fox"[:len(gametext.encode(e["jp"]))]
        elif g == "message":
            out[o] = fill(font, f"[{name}]", box[g][0], box[g][1], fit.FOX)
        else:
            rows = e["jp"].count("[n]") + 1
            out[o] = "\n".join(fill(font, f"[{name}{f'.{i}' if rows > 1 else ''}]", box[g][0]) if box[g][0] > 50 else name
                               for i in range(rows))
    return insert.dictionary(WORDS), out
