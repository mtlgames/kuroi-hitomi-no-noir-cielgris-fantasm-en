"""gfx.py: the text drawn as graphics, in English (docs/re/graphics.md).

    python -X utf8 tools/gfx.py                      draw every image of gfx_draw.py, write work/gfx/en/NAME.png
    python -X utf8 tools/gfx.py show NAME [ROW]      the original's indices (grey) and its colours, to work/gfx/show.png

An image is named FILE_offset (raw TIM) or FILE_offset_offset (TIM in a MIT block), as tools/tim.py names it. Pixels are
palette indices, so an edit never changes a colour. build() gives tools/insert.py the changed files and EXE tables."""
import hashlib
import struct
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import mit

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work/disc/tree"
FONTS = ROOT / "fonts"


class Tim:
    """A 4- or 8-bit TIM as an array of palette indices (px[y, x]) and its palettes."""

    def __init__(self, raw):
        self.raw = bytes(raw)
        flags, = struct.unpack_from("<I", raw, 4)
        if flags == 2:  # 16 bits: px holds the colours themselves
            self.bits, self.at = 16, 20
            w, h = struct.unpack_from("<HH", raw, 16)
            self.px = np.frombuffer(self.raw, "<u2", w * h, 20).reshape(h, w).copy()
            self.raw = self.raw[:20 + w * h * 2]
            return
        assert flags in (8, 9), f"not a TIM this tool reads: {flags}"
        self.bits = 4 if flags == 8 else 8
        n, _, _, w, h = struct.unpack_from("<IHHHH", raw, 8)
        self.clut = np.frombuffer(self.raw, "<u2", w * h, 20).reshape(h, w)
        self.at = 8 + n + 12
        n, _, _, w, h = struct.unpack_from("<IHHHH", raw, 8 + n)
        data = np.frombuffer(self.raw, np.uint8, w * h * 2, self.at)
        if self.bits == 4:
            data = np.stack([data & 15, data >> 4], 1)
        self.px = data.reshape(h, -1).copy()

    def bytes(self):
        flat = self.px.reshape(-1)
        if self.bits == 16:
            return self.raw[:20] + flat.astype("<u2").tobytes()
        assert flat.max() < 1 << self.bits
        if self.bits == 4:
            flat = flat[::2] | flat[1::2] << 4
        data = flat.astype(np.uint8).tobytes()
        return self.raw[:self.at] + data + self.raw[self.at + len(data):]

    def rgb(self, row=0):
        """Palette row as an (n, 3) array of 0-255."""
        return unpack(self.clut.reshape(-1)[row * (1 << self.bits):][:1 << self.bits])

    def colours(self, row=0):
        """The picture as an (h, w, 3) array of 0-255."""
        return unpack(self.px) if self.bits == 16 else self.rgb(row)[self.px]

    def image(self, row=0):
        return Image.fromarray(self.colours(row).astype(np.uint8), "RGB")


def unpack(c):
    c = c.astype(int)
    return np.stack([(c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31], -1)


def pack(rgb):
    """0-255 colours as 16-bit ones; pure black gets the high bit, since 0 is transparent"""
    v = np.clip(np.round(np.asarray(rgb) * 31 / 255), 0, 31).astype(np.uint16)
    c = v[..., 0] | v[..., 1] << 5 | v[..., 2] << 10
    return np.where(c == 0, 0x8000, c).astype(np.uint16)


def parse(name):
    """(file, offset, True when the TIM is in a MIT block)"""
    parts = name.split("_")
    return parts[0], int(parts[1], 16), len(parts) > 2


def load(name):
    file, off, packed = parse(name)
    data = (TREE / file).read_bytes()
    return Tim(mit.decompress(data, off) if packed else data[off:off + 0x40000])


def lettering(text, font, size, xscale=1.0, track=0, slant=0.0, weight=None):
    """Coverage (0-1) of a line of text, cropped to its ink at the sides; its height is the font's own, so lines of one
    font share a baseline. font: a file in fonts/, oversampled 4 times; slant: columns per row; weight: variable fonts."""
    f = ImageFont.truetype(str(FONTS / font), round(size * 4))
    if weight:
        f.set_variation_by_axes([weight if a["name"] in (b"Weight", b"wght") else a["default"] for a in f.get_variation_axes()])
    size = round(size)
    x, w = 0, int(sum(f.getlength(c) + track * 4 for c in text)) + size * 8
    img = Image.new("L", (w, size * 8), 0)
    d = ImageDraw.Draw(img)
    if track:
        for c in text:
            d.text((size * 2 + x, size), c, 255, f)
            x += f.getlength(c) + track * 4
    else:
        d.text((size * 2, size), text, 255, f)
    if slant:
        img = img.transform(img.size, Image.AFFINE, (1, slant, -slant * size * 2, 0, 1, 0), Image.BILINEAR)
    left, _, right, _ = img.getbbox()
    top, bottom = size, size + sum(f.getmetrics())
    img = img.crop((left, top, right, bottom))
    img = img.resize((max(1, round(img.width / 4 * xscale)), max(1, round(img.height / 4))), Image.BOX)
    return np.asarray(img).astype(float) / 255


def pixels(text, glyphs, gap=1, slant=0):
    """Coverage (0 or 1) of a line in one of the project's own pixel fonts ({character: rows of '#'}); slant: rows per
    column to the right."""
    rows = len(next(iter(glyphs.values())))
    out = []
    for c in text:
        out += [np.array([[p == "#" for p in r] for r in glyphs[c]], float), np.zeros((rows, gap))]
    a = np.concatenate(out[:-1], 1)
    if slant:
        push = [(rows - 1 - y) // slant for y in range(rows)]
        a = np.stack([np.pad(r, (p, push[0] - p)) for r, p in zip(a, push)])
    return a


def ink_rows(a):
    """a without its empty rows above and below; the number of rows cut above"""
    rows = np.flatnonzero(a.max(1) > 0.05)
    return a[rows[0]:rows[-1] + 1], rows[0]


def grow(a, r=1, corners=True):
    """a spread r pixels in every direction: an outline's coverage"""
    for _ in range(r):
        p = np.pad(a, 1)
        near = [p[1:-1, 1:-1], p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]]
        if corners:
            near += [p[:-2, :-2], p[:-2, 2:], p[2:, :-2], p[2:, 2:]]
        a = np.max(near, 0)
    return a


def place(a, shape, x, y):
    """a on an empty canvas of that shape, its corner at x, y; raises when it would be cut"""
    out = np.zeros(shape)
    h, w = a.shape
    assert 0 <= x and 0 <= y and x + w <= shape[1] and y + h <= shape[0], (x, y, w, h, shape)
    out[y:y + h, x:x + w] = a
    return out


def nearest(rgb, palette, allowed=None):
    """Palette index of the closest colour for each pixel of an (h, w, 3) array."""
    allowed = np.arange(len(palette)) if allowed is None else np.array(allowed)
    out = [allowed[((row[:, None] - palette[allowed]) ** 2 * np.array([3, 5, 2])).sum(-1).argmin(-1)] for row in rgb]
    return np.array(out).astype(np.uint8)


def draw():
    """({name: Tim}, {EXE offset: bytes}) of everything redrawn"""
    import gfx_draw
    images, exe = {}, {}
    for name, function in gfx_draw.IMAGES.items():
        images[name] = load(name)
        exe.update(function(images[name]) or {})
    return images, exe


def block_size(name):
    file, off, _ = parse(name)
    with open(TREE / file, "rb") as f:
        f.seek(off + 4)
        return struct.unpack("<I", f.read(4))[0]


def packed_images():
    """({name: bytes as they go into the file}, {EXE offset: bytes}), kept in build/ until a source of them changes"""
    sources = [ROOT / "tools" / n for n in ("gfx.py", "gfx_draw.py", "mit.py", "engine/engine.py", "engine/font_main.txt")]
    key = hashlib.sha1(b"".join(p.read_bytes() for p in sources + sorted(FONTS.glob("*.ttf")))).hexdigest()
    kept = ROOT / f"build/gfx_{key}.zip"  # an entry per image, and one per EXE offset under exe/
    if not kept.exists():
        images, exe = draw()
        raw = {name: tim.bytes() for name, tim in images.items()}
        small = [name for name in raw if parse(name)[2]]
        with ProcessPoolExecutor(6) as pool:
            raw.update(zip(small, pool.map(mit.compress, [raw[n] for n in small], [block_size(n) for n in small])))
        kept.parent.mkdir(exist_ok=True)
        for old in kept.parent.glob("gfx_*.zip"):
            old.unlink()
        part = kept.with_suffix(".part")
        with zipfile.ZipFile(part, "w") as z:
            for name, data in [*raw.items(), *((f"exe/{o:x}", data) for o, data in exe.items())]:
                z.writestr(name, data)
        part.replace(kept)
    with zipfile.ZipFile(kept) as z:
        every = {n: z.read(n) for n in z.namelist()}
    return ({n: data for n, data in every.items() if not n.startswith("exe/")},
            {int(n[4:], 16): data for n, data in every.items() if n.startswith("exe/")})


def build(files):
    """({file: bytes}, {EXE offset: bytes}): files (or the dump's) with the redrawn images in place."""
    images, exe = packed_images()
    out = dict(files)
    for name, raw in images.items():
        file, off, packed = parse(name)
        data = bytearray(out.get(file) or (TREE / file).read_bytes())
        room = len(raw)
        if packed:
            size = room = struct.unpack_from("<I", data, off + 4)[0]
            rest = data[off + size:-(-(off + size) // 2048) * 2048]
            if not any(rest[4:]):  # an empty rest of its last sector is free (some sizes are 1-3 bytes short)
                room += len(rest)
            assert len(raw) <= room, f"{name}: {len(raw)} bytes compressed, {room} fit"
            assert len(raw) >= size, f"{name}: {len(raw)} bytes compressed, fewer than the {size} of the original"
        data[off:off + len(raw)] = raw
        out[file] = bytes(data)
    return out, exe


def main(argv):
    out = ROOT / "work/gfx"
    if argv[:1] == ["show"]:
        t = load(argv[1])
        row = int(argv[2]) if len(argv) > 2 else 0
        grey = Image.fromarray((t.px * (17 if t.bits == 4 else 1)).astype(np.uint8), "L").convert("RGB")
        both = Image.new("RGB", (grey.width * 2 + 4, grey.height), (255, 0, 255))
        both.paste(grey, (0, 0))
        both.paste(t.image(row), (grey.width + 4, 0))
        both.save(out / "show.png")
        print(t.px.shape, "palettes", t.clut.shape, *(f"{i}:{tuple(int(v) for v in c)}" for i, c in enumerate(t.rgb(row)[:16])))
        return
    (out / "en").mkdir(parents=True, exist_ok=True)
    for name, tim in draw()[0].items():
        import gfx_draw
        tim.image(gfx_draw.VIEW.get(name, 0)).save(out / f"en/{name}.png")
        print(name)


if __name__ == "__main__":
    main(sys.argv[1:])
