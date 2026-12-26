"""mdec.py: look at the disc's MDEC pictures (docs/re/graphics.md): the movie's frames and the stills of BG5.DAT.

    python -X utf8 tools/mdec.py movie     MOVIE.DAT -> work/gfx/movie.png (a contact sheet) and work/gfx/movie.wav
    python -X utf8 tools/mdec.py stills    BG5.DAT -> work/gfx/bg5_N.png

ffmpeg decodes both; it reads PS1 movies as raw 2352-byte sectors, so the sync and header bytes the dump's tree leaves
out are put back, and each still is wrapped in the sectors of a one-frame movie."""
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREE, OUT = ROOT / "work/disc/tree", ROOT / "work/gfx"
SYNC = b"\0" + b"\xff" * 10 + b"\0"


def bcd(n):
    return n // 10 << 4 | n % 10


def sector(n, body):
    """body: 2336 bytes, subheader first"""
    m, s, f = n // 75 // 60, n // 75 % 60, n % 75
    return SYNC + bytes([bcd(m), bcd(s), bcd(f), 2]) + body


def video_sectors(first, frame, data, w, h):
    """one frame's bitstream as STR video sectors"""
    chunks = [data[i:i + 2016] for i in range(0, len(data), 2016)]
    out = []
    for k, c in enumerate(chunks):
        head = struct.pack("<HHHHIIHH", 0x0160, 0x8001, k, len(chunks), frame, len(data), w, h) + data[:8] + bytes(4)
        body = bytes([1, 1, 0x48, 0]) * 2 + head + c.ljust(2016, b"\0") + bytes(280)
        out.append(sector(first + k, body))
    return b"".join(out)


def ffmpeg(*args):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if r.stderr:
        print(r.stderr[:400])


def movie():
    d = (TREE / "MOVIE.DAT").read_bytes()
    raw = OUT / "movie.str"
    raw.write_bytes(b"".join(sector(i, d[i * 2336:(i + 1) * 2336]) for i in range(len(d) // 2336)))
    ffmpeg("-f", "psxstr", "-i", raw, "-vf", "select=not(mod(n\\,18)),scale=200:-1,tile=6x6", "-frames:v", 1, OUT / "movie.png")
    ffmpeg("-f", "psxstr", "-i", raw, "-vn", OUT / "movie.wav")


def stills():
    d = (TREE / "BG5.DAT").read_bytes()
    starts = [o for o in range(0, len(d), 2048) if d[o + 2:o + 4] == b"\0\x38" and d[o + 6:o + 8] in (b"\2\0", b"\3\0")]
    out, n = [], 0
    for k, o in enumerate(starts):
        end = starts[k + 1] if k + 1 < len(starts) else len(d)
        s = video_sectors(n, k + 1, d[o:end].rstrip(b"\0") + bytes(4), 320, 216)
        n += len(s) // 2352
        out.append(s)
    raw = OUT / "bg5.str"
    raw.write_bytes(b"".join(out))
    print(len(starts), "pictures")
    ffmpeg("-f", "psxstr", "-i", raw, "-vf", "scale=240:-1,tile=6x5", OUT / "bg5_%d.png")


if __name__ == "__main__":
    {"movie": movie, "stills": stills}[sys.argv[1]]()
