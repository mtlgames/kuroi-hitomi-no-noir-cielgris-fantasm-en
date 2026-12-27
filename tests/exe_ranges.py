"""Where the English build may write in the EXE, per kind of write. Derived from the original game (its strings,
pointer slots, message tables) and from the addresses below, never from the build's log or its own lists of what it
did: a writer that uses a wrong address must land outside its range."""
import struct

import engine
import gametext

B = gametext.BASE

# hook sites: (RAM address, number of instructions)
HOOKS = {
    "capture label position": [(0x80061EE0, 1)],
    "dialogue block size": [(0x80073904, 1)],
    "no dialogue brackets": [(0x80073A2C, 1)],
    "dialogue buffer": [(0x80073A30, 1), (0x80073AE0, 1), (0x80073AEC, 1)],
    "priced list row": [(0x8009611C, 5)],
    "spell name spread": [(0x800639CC, 1)],
    "name entry block size": [(0x80073E1C, 1)],
    "load list date": [(0x800944E8, 12)],
    "monster name padding": [(0x8004E89C, 1)],
    "voice subtitles": [(a, 1) for a in (0x800A7424, 0x800A9A00, 0x8005E758, 0x800A97CC, 0x800A97F0, 0x800A9834,
                                         0x800A985C, 0x800A9930, 0x800A9EAC)],
    "name position": [(a, 1) for a in (0x8005C458, 0x8005D32C, 0x80074D60, 0x80090C00, 0x80090EA4, 0x80091DAC,
                                       0x8009382C)],
}
# the tables that place the pieces of a redrawn sheet (docs/re/graphics.md): (RAM address, bytes)
GRAPHICS = [(0x800F6AD8, 20 * 12), (0x800F7268, 4), (0x800F807C, 9 * 2), (0x800F8090, 9 * 4), (0x801107A8, 51 * 6),
            (0x80129D5C, 2 * 4), *((a, 2) for a in (0x80096F6C, 0x8007F8AC, 0x8007F8CC, 0x8007F8EC, 0x8007F90C, 0x8007F918, 0x8007F92C))]


def allowed(exe):
    """{kind: [(start, end)] in file offsets}; "table NAME" counts as "table"."""
    found = gametext.strings(exe)
    every = {o: s for group in found.values() for o, s in group.items()}
    refs = gametext.references(exe, {o: len(s) for o, s in every.items()})
    movable = {o for name in ("data", "main", "short") for o in found[name]
               if refs[o] and not any(s.startswith("load") for s in refs[o])}
    pool = [(o, o + (len(every[o]) + 4) // 4 * 4) for o in movable]  # the text allocations of the original
    slots = [s for o in every for s in refs[o]]
    replaced = {engine.jal(a) for a in engine.REPLACED}
    calls = [o for o in range(*gametext.CODE, 4)
             if gametext.u32(exe, o) in replaced and not any(a <= o + B < a + n for a, n in engine.REGIONS.values())]
    speakers = []
    for n, _ in gametext.messages(exe):
        o = gametext.u32(exe, gametext.EVENTS - B + 16 * n + 8) - B
        while gametext.is_pointer(gametext.u32(exe, o + 4)):
            if gametext.u32(exe, o + 4) - B in gametext.SPOKEN_BY:
                speakers.append((o, o + 1))
            o += 8
    out = {
        "text": pool, "table": pool, "free": pool,
        "text kept in place": [(o, o + len(s)) for o, s in every.items() if o not in movable],
        "text pointer": [(int(s[2:], 16), int(s[2:], 16) + 4) for s in slots if s.startswith("w:")],
        "text address in code": [(int(s.split("/")[1], 16), int(s.split("/")[1], 16) + 2)
                                 for s in slots if s.startswith("li:")],
        "engine code": [(a - B, a - B + n) for a, n in engine.REGIONS.values()] + pool,  # .text.p lives in the pool
        "engine call": [(o, o + 4) for o in calls],
        "graphics table": [(a - B, a - B + n) for a, n in GRAPHICS],
        "right name plate": speakers,
    }
    for kind, sites in HOOKS.items():
        out[kind] = [(a - B, a - B + 4 * n) for a, n in sites]
    return out


def merged(spans):
    out = []
    for lo, hi in sorted(spans):
        if out and lo <= out[-1][1]:
            out[-1][1] = max(out[-1][1], hi)
        else:
            out.append([lo, hi])
    return out


def outside(writes, ranges):
    """writes: romdiff.load_writes(). The ones that are not wholly inside a range of their kind."""
    ranges = {kind: merged(spans) for kind, spans in ranges.items()}
    bad = []
    for off, old, _, by in writes:
        kind = by.replace("_", " ")
        kind = "table" if kind.startswith("table ") else kind
        if not any(lo <= off and off + len(old) <= hi for lo, hi in ranges.get(kind, ())):
            bad.append(f"0x{off:06X}: {len(old)} bytes of '{kind}' outside what that write may touch")
    return bad


def every_range(ranges):
    return [range(lo, hi) for lo, hi in merged(s for spans in ranges.values() for s in spans)]
