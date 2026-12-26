"""tim.py: find every TIM image on the disc (raw and inside MIT blocks) and draw them for the graphics-text survey.

    python -X utf8 tools/tim.py [TREE] [--out work/gfx/sweep]

Writes OUT/<file>_<offset>[_<offset in block>].png (one per distinct image), OUT/index.tsv (every copy) and
numbered contact sheets OUT/sheet_NNN.png whose cell labels are the "n" column of the index."""
import argparse
import hashlib
import struct
from pathlib import Path

from PIL import Image, ImageDraw

import mit

ROOT = Path(__file__).resolve().parents[1]


def colour(v):
    return ((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3)


def parse(d, o):
    """(image, bytes used) for the TIM at d[o:], or None."""
    if d[o:o + 4] != b"\x10\0\0\0" or o + 20 > len(d):
        return None
    flags = struct.unpack_from("<I", d, o + 4)[0]
    if flags not in (0, 1, 2, 3, 8, 9):
        return None
    p = o + 8
    clut = None
    if flags & 8:
        n, _, _, cw, ch = struct.unpack_from("<IHHHH", d, p)
        if n != 12 + cw * ch * 2 or not cw or not ch or p + n > len(d):
            return None
        clut = struct.unpack_from("<%dH" % (cw * ch), d, p + 12)
        p += n
    if p + 12 > len(d):
        return None
    n, _, _, w, h = struct.unpack_from("<IHHHH", d, p)
    if n != 12 + w * h * 2 or not 0 < w <= 1024 or not 0 < h <= 512 or p + n > len(d):
        return None
    raw = d[p + 12:p + n]
    mode = flags & 3
    if mode == 0:
        width = w * 4
        idx = bytearray()
        for b in raw:
            idx += bytes((b & 15, b >> 4))
    elif mode == 1:
        width, idx = w * 2, raw
    elif mode == 2:
        width = w
    else:
        width = w * 2 // 3
    img = Image.new("RGB", (width, h))
    if mode < 2:
        size = 16 if mode == 0 else 256
        pal = clut[:size] if clut else ()
        # a palette that draws the image in one colour (fade frames) says nothing: fall back to grey
        if len({pal[i] & 0x7FFF for i in set(idx) if i < len(pal)}) < 2:
            pal = [(i * (31 if mode == 0 else 1) // (15 if mode == 0 else 8)) * 0x421 for i in range(size)]
        lut = [colour(v) for v in pal] + [(255, 0, 255)] * (256 - len(pal))
        img.putdata([lut[i] for i in idx])
    elif mode == 2:
        img.putdata([colour(v) for v in struct.unpack("<%dH" % (width * h), raw)])
    else:
        img = Image.frombytes("RGB", (width, h), b"".join(raw[y * w * 2:y * w * 2 + width * 3] for y in range(h)))
    return img, p + n - o


def scan(d):
    """(offset, image, size) for every TIM stored raw in d."""
    o = d.find(b"\x10\0\0\0")
    while o >= 0:
        r = parse(d, o)
        if r:
            yield o, r[0], r[1]
            o = d.find(b"\x10\0\0\0", o + r[1])
        else:
            o = d.find(b"\x10\0\0\0", o + 1)


def images(tree):
    """(name, image) for every TIM in the unpacked disc."""
    for f in sorted(Path(tree).iterdir()):
        if f.suffix in (".XA8", ".X16", ".WAV"):
            continue
        d = f.read_bytes()
        for o in mit.blocks(d):
            for i, img, _ in scan(mit.decompress(d, o)):
                yield "%s_%06x_%05x" % (f.name, o, i), img
        for o, img, _ in scan(d):
            yield "%s_%06x" % (f.name, o), img


def sheets(cells, out, width=1280, height=1600):
    """Pack (number, image) cells onto numbered sheets; small images are doubled."""
    page, x, y, row, count = None, 0, 0, 0, 0

    def save():
        page.crop((0, 0, width, max(y + row, 1))).save(out / ("sheet_%03d.png" % count))

    for n, img in cells:
        if max(img.size) <= 128:
            img = img.resize((img.width * 2, img.height * 2), Image.NEAREST)
        img.thumbnail((width // 2, height // 2))
        w, h = max(img.width, 40) + 4, img.height + 14
        if page and x + w > width:
            x, y, row = 0, y + row, 0
        if page is None or y + h > height:
            if page:
                save()
                count += 1
            page, x, y, row = Image.new("RGB", (width, height), (40, 0, 60)), 0, 0, 0
        ImageDraw.Draw(page).text((x + 2, y), str(n), fill=(255, 255, 0))
        page.paste(img, (x + 2, y + 12))
        x, row = x + w, max(row, h)
    if page:
        save()
        count += 1
    return count


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tree", nargs="?", default=str(ROOT / "work/disc/tree"))
    ap.add_argument("--out", default=str(ROOT / "work/gfx/sweep"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    seen, rows, cells = {}, [], []
    for name, img in images(a.tree):
        key = (img.size, hashlib.sha1(img.tobytes()).digest())
        if key not in seen:
            seen[key] = len(seen)
            img.save(out / (name + ".png"))
            cells.append((seen[key], img))
        rows.append("%d\t%s\t%dx%d" % (seen[key], name, *img.size))
    (out / "index.tsv").write_text("n\tname\tsize\n" + "\n".join(rows) + "\n", encoding="utf-8")
    print("%d TIMs, %d distinct, %d sheets in %s" % (len(rows), len(seen), sheets(cells, out), out))


if __name__ == "__main__":
    main()
