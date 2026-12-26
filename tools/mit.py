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


def blocks(data):
    """Offsets of the MIT blocks in a container (each starts on a 4-byte boundary)."""
    i = data.find(MAGIC)
    while i >= 0:
        yield i
        i = data.find(MAGIC, i + 4)
