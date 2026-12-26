"""makedict.py: choose the text engine's one-byte dictionary from the English in script/ (writes tools/engine/dict.txt).

    python -X utf8 tools/makedict.py            pick, write, and print the size of all text before and after

Run it again after large text changes; the build only reads the file. `_` stands for a space, one entry per line."""
import heapq
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/engine")]
import engine  # noqa: E402
import gametext  # noqa: E402
import insert  # noqa: E402

LONGEST = 16
BREAK = "\x01"  # stands for text already covered by an entry


def texts():
    seen = {insert.to_engine(e["en"]) for es in gametext.read_script().values() for e in es if e["en"]}
    return sorted(seen)


def pick(lines, room):
    """Entries that save the most bytes, chosen one at a time, each counted on the text the earlier ones left."""
    text = BREAK.join(lines)
    count = Counter()
    for run in re.findall(r"[ -~]+", text):  # plain ASCII only: a line break is no part of an entry
        for n in range(2, LONGEST + 1):
            count.update(run[i:i + n] for i in range(len(run) - n + 1))

    def gain(s, times):
        return times * (len(s) - 1) - len(s) - 3  # its letters, NUL and index entry cost room too

    heap = [(-gain(s, c), s) for s, c in count.items() if c > 3]
    heapq.heapify(heap)
    out = []
    while heap and len(out) < room:
        _, s = heapq.heappop(heap)
        now = gain(s, text.count(s))
        if now <= 0:
            continue
        if heap and now < -heap[0][0]:
            heapq.heappush(heap, (-now, s))
            continue
        out.append(s)
        text = text.replace(s, BREAK)
    return out


def size(lines, entries):
    d = insert.dictionary(entries)
    return sum(len(d.encode(x)) + 1 for x in lines)


def main():
    lines = texts()
    room = len(engine.DICT_CODES) - len(insert.NEEDED)
    entries = pick(lines, room)
    insert.DICT_FILE.write_text("\n".join(e.replace(" ", "_") for e in entries) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(lines)} different lines: {size(lines, [])} bytes without, {size(lines, entries)} with {len(entries)}")


if __name__ == "__main__":
    main()
