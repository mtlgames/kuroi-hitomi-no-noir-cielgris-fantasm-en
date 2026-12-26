"""mit.py: the game's "\\x01MIT" compressed blocks (docs/re/compression.md). Decompressor transcribed from the EXE
routine at 0x8004d634.

Block: "\\x01MIT", u32 block size (header included), u32 decompressed size, 7 code bytes, stream."""
import struct

MAGIC = b"\x01MIT"


def decompress(data, off=0):
    """The decompressed bytes of the block at data[off:]."""
    assert data[off:off + 4] == MAGIC, "no MIT block at %#x" % off
    size, outsize = struct.unpack_from("<II", data, off + 4)
    block = data[off:off + size]
    codes = block[12:19]
    out = bytearray()
    i = 19
    while i < size:
        b = block[i]
        i += 1
        k = codes.find(b)
        if k < 0:
            out.append(b)
        elif k == 0:  # escaped literal
            out.append(block[i])
            i += 1
        elif k <= 4:  # a run of a k-byte pattern
            pattern = block[i:i + k]
            n = block[i + k] + (4, 3, 2, 2)[k - 1]
            out += pattern * n
            i += k + 1
        else:  # back-reference: short (k=5) or long (k=6) distance
            if k == 5:
                dist, n = block[i] + 4, block[i + 1] + 4
                i += 2
            else:
                dist, n = (block[i] | block[i + 1] << 8) + 5, block[i + 2] + 5
                i += 3
            assert dist <= len(out), "back-reference before the start"
            for _ in range(n):
                out.append(out[-dist])
    assert len(out) == outsize, "block %#x: %d bytes out, header says %d" % (off, len(out), outsize)
    return bytes(out)


def compress(raw):
    """A block that decompress() turns back into raw: cheapest parse over literals, runs and the longest matches."""
    count = [0] * 256
    for b in raw:
        count[b] += 1
    codes = bytes(sorted(range(256), key=lambda b: (count[b], b))[:7])
    n = len(raw)
    seen, near, far = {}, [None] * n, [None] * n  # longest match per position: (length, distance)
    for i in range(n - 3):
        key = raw[i:i + 4]
        spots = seen.setdefault(key, [])
        for p in reversed(spots[-64:]):
            d = i - p
            for table, lo, hi, most in ((near, 4, 259, 259), (far, 5, 65540, 260)):
                if lo <= d <= hi and (table[i] is None or table[i][0] < most):
                    k = 4
                    while k < most and i + k < n and raw[i + k] == raw[p + k]:
                        k += 1
                    if table[i] is None or k > table[i][0]:
                        table[i] = (k, d)
        spots.append(i)
    cost, step = [0] * (n + 1), [None] * n
    for i in range(n - 1, -1, -1):
        lit = 2 if raw[i] in codes else 1
        best = (cost[i + 1] + lit, 1, (bytes([codes[0]]) if lit == 2 else b"") + raw[i:i + 1])
        for k, base in ((1, 4), (2, 3), (3, 2), (4, 2)):
            pattern = raw[i:i + k]
            times = 1
            while times < base + 255 and raw[i + k * times:i + k * (times + 1)] == pattern and len(pattern) == k:
                times += 1
            if times >= base:
                c = cost[i + k * times] + k + 2
                if c < best[0]:
                    best = (c, k * times, bytes([codes[k]]) + pattern + bytes([times - base]))
        if near[i]:
            length, d = near[i]
            for k in {length, max(4, length - 1), max(4, length - 2)}:
                if cost[i + k] + 3 < best[0]:
                    best = (cost[i + k] + 3, k, bytes([codes[5], d - 4, k - 4]))
        if far[i] and far[i][0] >= 5:
            length, d = far[i]
            for k in {length, max(5, length - 1), max(5, length - 2)}:
                if cost[i + k] + 4 < best[0]:
                    best = (cost[i + k] + 4, k, bytes([codes[6], d - 5 & 255, d - 5 >> 8, k - 5]))
        cost[i], step[i] = best[0], best[1:]
    out, i = bytearray(), 0
    while i < n:
        out += step[i][1]
        i += step[i][0]
    return MAGIC + struct.pack("<II", 19 + len(out), n) + codes + bytes(out)


def blocks(data):
    """Offsets of the MIT blocks in a container (each starts on a 4-byte boundary)."""
    i = data.find(MAGIC)
    while i >= 0:
        yield i
        i = data.find(MAGIC, i + 4)
