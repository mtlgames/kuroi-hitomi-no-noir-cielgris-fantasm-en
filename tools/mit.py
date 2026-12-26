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


def same(raw, i, p, most):
    """How many bytes from i on equal those from p on, up to most. (Halving on slices: long runs are common.)"""
    if raw[i:i + most] == raw[p:p + most]:
        return most
    low, high = 0, most  # low bytes are equal, high are not
    while high - low > 1:
        k = (low + high) // 2
        if raw[i:i + k] == raw[p:p + k]:
            low = k
        else:
            high = k
    return low


def compress(raw, size=None):
    """A block that decompress() turns back into raw: cheapest parse over literals, runs and the longest matches.

    size: fill the block to exactly that many bytes, if it is shorter. The game decodes every byte the header counts
    and looks for the next block of a chain right behind it, so a block can be neither padded with zeros (they would
    be drawn, past the end of the buffer) nor end early."""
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
                    k = same(raw, i, p, min(most, n - i))
                    if table[i] is None or k > table[i][0]:
                        table[i] = (k, d)
        spots.append(i)
    repeat = {}  # period: for each position, how many bytes equal the one a period later
    for k in (1, 2, 3, 4):
        r = repeat[k] = [0] * (n + 1)
        for i in range(n - k - 1, -1, -1):
            r[i] = r[i + 1] + 1 if raw[i] == raw[i + k] else 0
    cost, step = [0] * (n + 1), [None] * n
    for i in range(n - 1, -1, -1):
        lit = 2 if raw[i] in codes else 1
        best = (cost[i + 1] + lit, 1, (bytes([codes[0]]) if lit == 2 else b"") + raw[i:i + 1])
        for k, base in ((1, 4), (2, 3), (3, 2), (4, 2)):
            times = min(base + 255, 1 + repeat[k][i] // k)
            if times >= base:
                pattern = raw[i:i + k]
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
    parts, i = [], 0
    while i < n:
        parts.append(step[i][1])
        i += step[i][0]
    if size is not None:
        gap = size - 19 - sum(map(len, parts))
        plain, i, k = sum(len(p) == 1 for p in parts), 0, 0
        while gap > plain and k < len(parts):  # runs and matches become literals until the rest can be escapes
            length = step[i][0]
            literal = [bytes([codes[0], b]) if b in codes else bytes([b]) for b in raw[i:i + length]]
            more = sum(map(len, literal)) - len(parts[k])
            i += length
            if 0 < more <= gap and len(parts[k]) > 2:
                parts[k:k + 1] = literal
                gap -= more
                plain += sum(len(p) == 1 for p in literal)
                k += len(literal)
            else:
                k += 1
        for k, p in enumerate(parts):
            if gap > 0 and len(p) == 1:
                parts[k] = codes[:1] + p
                gap -= 1
        assert gap <= 0, f"no way to fill {gap} more bytes"
    out = b"".join(parts)
    return MAGIC + struct.pack("<II", 19 + len(out), n) + codes + out


def blocks(data):
    """Offsets of the MIT blocks in a container (each starts on a 4-byte boundary)."""
    i = data.find(MAGIC)
    while i >= 0:
        yield i
        i = data.find(MAGIC, i + 4)
