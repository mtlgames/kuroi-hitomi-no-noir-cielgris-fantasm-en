"""tour_calls.py: the scenes of the QA tour that need a state no event sets up. tools/tour.py runs them with
tools/debug/calls.lua, which makes the game call its own routines with the arguments and the memory given here.

scenes(text) -> {scene: (frames, {variable: Lua text}, Japanese variables or None)}. Addresses are the original game's."""
import gametext
import joins

BASE = gametext.BASE
APPEND, NUMBER, SAY, WAIT, LABEL, LABEL_OFF = 0x800760D8, 0x8007617C, 0x800738D8, 0x80073C24, 0x80097374, 0x8009754C
CLOSE, TICK, NEW_MONSTER, PAUSE, BATTLE, REQUEST = 0x80073BA4, 0x8009A858, 0x8004E480, 0x8008E288, 0x800599CC, 0x800754F8
MUSIC = 0x8007FD60
BUFFER, RECORD = 0x8000F300, 0x8000F400  # unused kernel RAM beside the program's own
HERO, HERO_HP, HERO_EXP = 0x8012B4AE, 0x8012B4C2, 0x8012B4D0
BAG, BAG_SLOTS, NO_ITEM = 0x8012A846, 50, 0x4E       # pairs: item, 1 when appraised
STALL = 0x8012A8AA                                   # the free market stand: 20 pairs
PARTY, PARTY_SLOTS = 0x8012A9AE, 64                  # 44 bytes each, first byte ff = free
SPELLS = 0x8012B864                                  # a bit per spell
JOBS = 0x8012B86C                                    # 32 requests of 14 bytes, first byte 0c = none
PLACE = 0x8012A644                                   # bits 17-23: the town
FLAGS = 0x8012A668                                   # story flags, a bit each: 17 the lower map, 18-2b its places
MONEY = 0x80050874                                  # a0: silver to add
POINTS = 0x8012A844                                  # arena points (s16)
SPELL_COUNT, ITEM_COUNT, MONSTER_ROWS = 87, joins.ITEM_COUNT, 143


def lua(call):
    *args, poke = call if isinstance(call[-1], dict) else (*call, {})
    out = [f'"{a}"' if isinstance(a, str) else f"{a:#x}" for a in args]
    if poke:
        out.append("poke={" + ",".join(f'[{a:#x}]="{b if isinstance(b, str) else b.hex()}"' for a, b in poke.items()) + "}")
    return "{" + ",".join(out) + "}"


def calls(steps):
    return "{" + ",".join(lua(s) for s in steps) + "}"


def at(o):
    return f"text:{o + BASE:x}"


def town(n):
    return {PLACE + 2: bytes([2 * n])}  # New Game leaves the other bits of this byte 0


def bag(pairs, slots=BAG_SLOTS):
    pairs = list(pairs)[:slots]
    return b"".join(bytes(p) for p in pairs) + bytes([NO_ITEM, 0]) * (slots - len(pairs))


def request(kind, place=0, to=0, days=5, what=0):
    """a request as the game keeps it: due in `days` + 1 days, on 10/28"""
    return bytes([kind, place, to, 0]) + days.to_bytes(2, "little", signed=True) + (300).to_bytes(2, "little") \
        + bytes([10, 28]) + what.to_bytes(2, "little") + b"\0\0"


def columns(text):
    """{variable of joins.py: [string offsets it can stand for]}"""
    def column(table, stride, rows, field):
        found = [gametext.u32(text.exe, table - BASE + i * stride + field) - BASE for i in range(rows)]
        return list(dict.fromkeys(o for o in found if o in text.entry and text.entry[o]["jp"]))
    hunted = [int.from_bytes(text.exe[joins.HUNTS - BASE + 16 * i:][:2], "little") for i in range(joins.HUNT_COUNT)]
    return {"item": column(joins.ITEMS, 24, ITEM_COUNT, 0), "unknown": column(joins.ITEMS, 24, ITEM_COUNT, 16),
            "monster": column(joins.MONSTERS, 44, MONSTER_ROWS, 0), "spell": column(joins.SPELLS, 24, SPELL_COUNT, 0),
            "town": column(joins.TOWNS, 24, 8, 4), "town_short": column(joins.TOWNS, 24, 8, 8),
            "hunt_place": column(joins.HUNTS, 16, joins.HUNT_COUNT, 8),
            "hunt_monster": [gametext.u32(text.exe, joins.MONSTERS - BASE + 44 * i) - BASE for i in dict.fromkeys(hunted)]}


def joined(text, build):
    """every message of joins.py in all its forms, with the longest names and numbers"""
    names, steps = columns(text), []
    for _, _, kind, pieces in joins.JOINS:
        for flat in joins.expand(pieces):
            to = BUFFER
            for p in flat:
                if isinstance(p, tuple):
                    steps.append((NUMBER, to, 10 ** min(p[1], 5) - 1))
                elif p == "name":
                    w = text.words.encode("W" * 9) if build == "en" else "ＷＷＷＷＷＷＷＷ".encode("cp932")
                    steps.append((APPEND, to, RECORD, {RECORD: w + b"\0"}))
                else:
                    o = p if isinstance(p, int) else max(names[p], key=lambda o: text.font.px(text.en(o)))
                    steps.append((APPEND, to, at(o)))
                to = "ret"
            if kind == "label":  # a popup does not wait: show it beside a line that does
                steps += [(LABEL, 0, BUFFER, 0x38, 0x86), (SAY, 0, at(0x0075A8)), (WAIT, TICK), (LABEL_OFF, 0)]
            else:
                steps += [(SAY, 0, BUFFER), (WAIT, TICK)]
    young_man = next(i for i, a in text.names.items() if a == 0x005958)
    return steps + [(SAY, young_man, at(0x0075A8)), (WAIT, TICK), (CLOSE,)]


def requests():
    """the request texts, put together by the game's own routine (800754f8)"""
    records = [request(0, t) for t in range(8)] + [request(1, t % 8, what=3 * t) for t in range(4)]
    records += [request(2, 1, i % 8, what=i) for i in range(joins.HUNT_COUNT)]
    records += [request(3, days=d, what=i) for i in range(5) for d in (5, 0, -1)]
    records += [request(6, t, what=9 * t) for t in range(8)]
    records += [request(k, days=d) for k in (7, 8, 9, 10) for d in (0, 1)]
    records += [request(k, 3, 3, days=d) for k in (0, 1, 2, 6) for d in (0, -1)]
    steps = []
    for r in records:
        steps += [(REQUEST, RECORD, BUFFER, 0, {RECORD: r, BUFFER: b"\0"}), (SAY, 0, BUFFER), (WAIT, TICK)]
    return steps + [(CLOSE,)]


def fight(monsters, silver=0, item=NO_ITEM, appraised=0, flags=0):
    """a battle's record: 6 places of (monster, level)"""
    pairs = b"".join(bytes(m) for m in monsters) + b"\xff\xff" * (6 - len(monsters))
    return pairs + silver.to_bytes(2, "little") + bytes([item, appraised, 0, 0, flags, 0])


def scenes(text):
    out = {}

    def add(name, frames, steps, japanese=None, **variables):
        def table(s):
            return {"CALLS": calls(s), **{k: str(v) for k, v in variables.items()}}
        out[name] = (frames, table(steps), table(japanese) if japanese else None)
    add("joins", 9000, joined(text, "en"), joined(text, "jp"))
    add("jobtexts", 9000, requests())

    strong = 'HOLD={[%#x]="e703"}' % HERO_HP
    hold = strong[5:]
    add("battle_won", 9000, [(BATTLE, RECORD, 1, 100, {RECORD: fight([(5, 1), (9, 1)], 12345, 3, 1), HERO_EXP: b"\x40\0"})],
        HOLD=hold)
    add("battle_found", 9000, [(BATTLE, RECORD, 1, 100, {RECORD: fight([(5, 1)], 7, 3, 0)})], HOLD=hold)
    # a monster is caught when the battle's note of it (80129764) is set
    add("battle_caught", 9000, [(BATTLE, RECORD, 1, 100, {RECORD: fight([(5, 1)])})],
        HOLD=hold[:-1] + ',[0x80129764]="0500"}')
    add("battle_lost", 6000, [(BATTLE, RECORD, 1, 100, {RECORD: fight([(5, 9), (9, 9)]), HERO_HP: b"\x01\0"})])
    names = columns(text)
    # a monster in the party has its own command menu, the only place with "Recall" (it sends the monster back)
    slime = gametext.u32(text.exe, joins.MONSTERS - BASE + 44) - BASE
    if slime in names["monster"]:
        # no auto-player: summon it (third command), then leave its menu open
        add("monster_turn", 3000, [(NEW_MONSTER, PARTY + 44, 1, 30),
                                   (BATTLE, RECORD, 1, 100, {RECORD: fight([(5, 1), (9, 1)])})], HOLD=hold, AUTO=0,
            WALK="{at=900,n=1,wait=200,key='down down circle circle circle'}")
    words =[o for o in text.entry if text.group[o] in ("popup", "spell")]
    for i in range(0, len(words), 42):
        some = ",".join(f"{o + BASE:#x}" for o in words[i:i + 42])
        add(f"popups{i // 42}", 2600, [(BATTLE, RECORD, 1, 100, {RECORD: fight([(5, 1), (9, 1), (5, 1)])})],
            HOLD=hold, POPUPS="{" + some + "}", AUTO=0)

    # long lists of the pause menu: party, magic, items, jobs
    def walk(name, keys, steps, n, wait=12, key="down"):
        start = 362 + 206 * len(keys.split()) + 100  # the calls begin at frame 362; a key takes 206
        add(name, start + n * wait + 60, steps, WKEYS=f"'w120 {keys}'", AUTO=0,
            WALK=f"{{at={start},n={n},wait={wait},key='{key}'}}")

    def menu(name, downs, steps, n, then="", **how):
        walk(name, "down " * downs + "circle" + then, [*steps, (PAUSE, 1)], n, **how)
    all_spells = {SPELLS: b"\xff" * 10 + b"\x7f"}
    menu("allmagic", 1, [(MONEY, 1, all_spells)], 9)
    walk("spellnotes", "down circle", [(MONEY, 1, {**town(5), **all_spells}), (0x8007959C,)], 64)
    # the shop lists spells 0-63; the other 23 are the monsters' own, so their rows take the first ones' place
    walk("spellnotes2", "down circle",
         [(MONEY, 1, {**town(5), SPELLS: b"\xff\xff\x7f", joins.SPELLS: f"copy {joins.SPELLS + 64 * 24:x} {23 * 24}"}),
          (0x8007959C,)], 23)
    items = [(i, 1) for i in range(ITEM_COUNT)] + [(i, 0) for i in range(ITEM_COUNT)]
    for i in range(0, len(items), BAG_SLOTS):
        part = items[i:i + BAG_SLOTS]
        fill = (MONEY, 999999, {BAG: bag(part)})
        menu(f"allitems{i // BAG_SLOTS}", 2, [fill], len(part))
        if i < ITEM_COUNT:  # "the bag is full, throw something away": the list with each item's effect
            walk(f"effects{i // BAG_SLOTS}", "", [fill, (0x8004EBA0,)], len(part))
    rows = [i for i in range(MONSTER_ROWS) if gametext.u32(text.exe, joins.MONSTERS - BASE + 44 * i) - BASE in names["monster"]]
    for i in range(0, len(rows), PARTY_SLOTS):
        part = rows[i:i + PARTY_SLOTS]
        menu(f"allparty{i // PARTY_SLOTS}", 0, [(NEW_MONSTER, PARTY + 44 * k, m, 30) for k, m in enumerate(part)],
             -(-len(part) // 8), " right circle", key="right", wait=30)  # 8 a page
    menu("options", 5, [], 12, key="circle down circle down", wait=120)  # each option to its second value
    many = [request(0, 1), request(1, 3, what=3), request(2, 1, 2, what=4), request(6, 5, what=9),
            *(request(3, what=i) for i in range(5)), *(request(k) for k in (7, 8, 9, 10))]
    table = b"".join(many) + (b"\x0c" + b"\0" * 13) * (32 - len(many))
    menu("alljobs", 3,[(MONEY, 1, {JOBS: table})], len(many), wait=20)

    # shops and other places, with goods, silver and beasts at hand: the auto-player goes through them, once per entry
    goods = {BAG: bag([*((i, 0) for i in range(12)), *((i, 1) for i in range(12, 40))]),
             STALL: bag([(i, 1) for i in range(20, 26)], 20), POINTS: b"\xe7\x03", SPELLS: b"\x0f\xff\x0f"}
    beasts = [(NEW_MONSTER, PARTY + 44 * k, m, 30) for k, m in enumerate(rows[:12])]
    for name, place, call in (("shop_item", 1, 0x8007A3E0), ("shop_magic", 5, 0x8007959C), ("academy", 5, 0x8007ADE0),
                              ("arena_desk", 4, 0x8007CA80), ("manor", 5, 0x8007DCF0), ("stand", 3, 0x8007DE6C),
                              ("stand2", 3, 0x8007E67C)):
        add(name, 9000, [(MONEY, 50000, {**town(place), **goods}), *beasts, (call,)])
    # the world map from each of its places, all of them open; "gohere" moves on to the next place and asks to go
    for place in range(20):
        def world(n):
            return [(0x8006E240, {PLACE: bytes([n, 0]), FLAGS + 2: b"\x80\xff", FLAGS + 4: b"\xff\x0f"}),
                    (0x800718E0,), (0x800525DC, 0x8006F020, 0xFFFFFF01, 0), (0x8006F9CC,)]
        add(f"map{place}", 700, world(place), AUTO=0)
    add("gohere", 1000, [(world(1)[0][0], {**world(1)[0][1], PLACE + 2: b"\x02"}), *world(1)[1:]], AUTO=0,
        WALK="{at=700,n=1,wait=61,hold=17,key='right circle'}")
    for i, card in enumerate((12, 13)):  # the two bad endings: a card of narration, then the credits
        add(f"badend{i}", 3400, [(0x800A9524, card)], AUTO=0, WALK="{at=600,n=8,wait=330,key='-'}")
    add("staffroll", 9100, [(0x800A9524, 13)], AUTO=0, WALK="{at=5700,n=14,wait=226,key='-'}")  # all of it, to "Fin"
    # the endings, by voice track: a picture and the staff roll while Noir reads a letter, with subtitles
    # (tbl/voice_subs.tsv). 1: the letter goes to the friend who likes her best (0x8012a99a + 1..6)
    friends = {0x5A: 1, 0x5B: 2, 0x5C: 4, 0x5D: 3, 0x5E: 5, 0x5F: 6}
    for track in range(0x59, 0x6A):
        likes = bytes(100 if i == friends.get(track) else 0 for i in range(1, 7))
        which = 0 if track == 0x59 else 1 if track in friends else track - 0x5E
        add(f"ending{track:x}", 9800, [(0x800A9524, which, {0x8012A99B: likes})], AUTO=0,
            WALK="{at=800,n=36,wait=250,key='-'}")
    for i in range(5):  # FIRST BATTLE ... LAST BATTLE
        add(f"banner{i}", 700, [(0x80098ABC, i), (WAIT, 0x8005E6F0)], AUTO=0)
    add("arcade", 12000, [(0x8009B3C4,)])
    add("narration2k", 2600, [(0x80097920, 2)], AUTO=0)
    return out


ANSWERS = {"shop_item": 5, "shop_magic": 4, "academy": 6, "arena_desk": 3, "manor": 3, "stand": 3, "stand2": 3, "arcade": 6}
