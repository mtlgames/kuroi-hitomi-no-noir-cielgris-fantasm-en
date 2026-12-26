"""gfx_draw.py: what tools/gfx.py draws into each image that held Japanese (survey: docs/re/graphics.md).

IMAGES: {image: function(Tim)}. A function changes tim.px and may return {EXE offset: bytes} for the tables that say
where the pieces of a sheet are. Letters come from the project's pixel fonts or from the open fonts in fonts/."""
import struct
import sys
from pathlib import Path

import numpy as np

from gfx import grow, lettering, nearest, pack, pixels, place

sys.path.append(str(Path(__file__).resolve().parent / "engine"))
import engine  # noqa: E402

BASE = 0x80010000 - 0x800
MAIN = engine.Font().main  # 11 rows a letter
SERIF, SERIF_BOLD = "OldStandard-Regular.ttf", "OldStandard-Bold.ttf"
TITLE, HAND, ROUND = "CinzelDecorative-Black.ttf", "Fondamento-Regular.ttf", "Fredoka.ttf"


def mix(a, b, k):
    """colour a to colour b by coverage k (an array)"""
    return np.asarray(a, float) * (1 - k[..., None]) + np.asarray(b, float) * k[..., None]


def tight(a):
    """a without its empty rows"""
    rows = np.flatnonzero(a.max(1) > 0.05)
    return a[rows[0]:rows[-1] + 1]


# ---- title menu ----

def title_menu(t):
    pal, px = t.rgb(), t.px
    px[:] = 0
    for text, top in (("New Game", 0), ("Continue", 17)):
        a = tight(lettering(text, ROUND, 14, weight=600))
        x = (px.shape[1] - a.shape[1]) // 2
        letters = place(a, px.shape, x, top + 2)
        edge = grow(letters)
        shade = np.zeros_like(edge)
        shade[1:, 1:] = edge[:-1, :-1]
        px[shade > 0.4] = 4
        px[edge > 0.3] = 6
        ink = letters > 0.25
        px[ink] = nearest(mix(pal[6], pal[3], letters), pal, [6, 8, 11, 10, 12, 3])[ink]


# ---- award screen ----

def award_heading(t):
    t.px[33:49, 78:106] = 10
    a = tight(lettering("Titles", HAND, 15))
    k = place(a, t.px.shape, 92 - a.shape[1] // 2, 35)
    ink = k > 0.15
    t.px[ink] = nearest(mix(t.rgb()[10], t.rgb()[2], k), t.rgb())[ink]


def award_names(t):
    t.px[:] = 12
    pal = t.rgb()
    k = np.zeros(t.px.shape)
    for i, text in enumerate(("Dragon Buster", "Dungeon Master", "Dungeon Walker", "Arena Master", "Chicken",
                              "Chicken Master")):
        a = lettering(text, HAND, 12)[3:15]
        k = np.maximum(k, place(a, k.shape, 60 - a.shape[1] // 2, i * 12))
    ink = k > 0.12
    t.px[ink] = nearest(mix(pal[12], pal[0], np.clip(k * 1.25, 0, 1)), pal, range(15))[ink]


# ---- arena banner sheet: 勝利ポイント ----

def victory_points(t):
    t.px[237:256, 0:64] = 15
    a = pixels("Victory points", MAIN)
    k = place(a, t.px.shape, 1, 240)
    t.px[(grow(k) > 0) & (np.indices(k.shape)[1] < 62)] = 2
    t.px[k > 0] = 0


# ---- minigames ----

def turns_left(t):
    """The plate says "あと N ターン" with the number in the middle, so it becomes "Turns N"."""
    t.px[83:93, 3:61] = 2
    t.px[84:92, 61] = 2
    t.px[82, 4:58] = 2
    a = tight(pixels("Turns", MAIN))
    k = place(a, t.px.shape, 4, 84)
    t.px[(grow(k, corners=False) > 0) & (t.px == 2)] = 3
    t.px[k > 0] = 1


def pen_sign(t):
    """ココ ("here") on the chicken pen's gate"""
    rows = ("..RRRR.RR..RR", "...RR..RRR.RR", "...RR..RRRRRR", "...RR..RR.RRR", "...RR..RR..RR", "..RRRR.RR..RR")
    for y, row in enumerate(rows):
        for x, c in enumerate(row):
            t.px[29 + y, 240 + x] = 5 if c == "R" else 4


# ---- date and money panel (glyph sheet), docs/re/graphics.md ----

def panel(t):
    def ramp(k, top):
        return np.where(k > 0.08, np.clip(np.round(k * top), 1, top), 0).astype(np.uint8)

    def slanted(text, size, xscale):
        return lettering(text, SERIF_BOLD, size, xscale, slant=0.25)

    # the slanted row, v 0xca-0xd6: 年目 月 日 Hp Mp 銀貨 枚 /
    t.px[10:22, 128:174] = 0
    t.px[10:22, 212:246] = 0
    for text, x, room in (("Year", 128, 33), ("Silver", 212, 33)):
        a = slanted(text, 12, 1.0)
        a = a[np.flatnonzero(a.max(1) > 0.05)[0]:][:11]
        if a.shape[1] > room:
            a = slanted(text, 12, room / a.shape[1])
            a = a[np.flatnonzero(a.max(1) > 0.05)[0]:][:11]
        k = place(a[:, :room], t.px.shape, x, 10)
        t.px[k > 0.08] = ramp(np.clip(k * 1.3, 0, 1), 11)[k > 0.08]
    # the upright row: 年目 月 日 / 銀貨 枚. Only 日 is drawn, after the days a trip takes.
    t.px[16:27, 80:126] = 0
    t.px[27:38, 80:114] = 0
    for text, x, y in (("days", 103, 16), ("Silver", 81, 27)):
        k = place(tight(pixels(text, MAIN))[:10], t.px.shape, x, y + 1)
        t.px[(grow(k) > 0) & (t.px == 0)] = 1
        t.px[k > 0] = 15
    out = {}
    year, slash, none, silver = (0x80, 0xCA, 33, 12), (0xF6, 0xCA, 7, 12), (0x80, 0xC0, 0, 0), (0xD4, 0xCA, 33, 12)
    for i, rect in ((0, year), (1, slash), (2, none), (5, silver), (6, none)):
        out[0x800F8090 - BASE + i * 4] = bytes(rect)
    out[0x800F807C - BASE + 2] = bytes((63, 4))  # the slash between month and day
    for at, x in ((0x8007F8AC, 38), (0x8007F8CC, 46), (0x8007F8EC, 55), (0x8007F90C, 69), (0x8007F92C, 78),
                  (0x8007F918, 36)):  # year, month, day, money: `addiu reg, reg, x`
        out[at - BASE] = struct.pack("<H", x)
    # the price panel (inn, training; 80096cdc, 96 px wide) has its own table, 銀貨 and 枚, and six digits from x 26
    out[0x80129D5C - BASE] = bytes(silver + none)
    out[0x80096F6C - BASE] = struct.pack("<H", 38)
    out[0x800F7268 - BASE] = bytes((102, 0xD0, 24, 11))  # world map: 日
    return out


# ---- world map: place names and the question box ----

PLACES = ["Nieke Village", "Bastor Village", "Chamour Village", "Hilhira", "Cel", "Soleilant", "Ephan", "Aldina",
          "Fire Temple", "Earth Temple", "Wind Temple", "Water Temple", "Tower of the White Star",
          "Ruins of the Crimson Sun", "Ruins of the Azure Moon", "Thousand-Year Tree", "Thousand-Year Tree",
          "Thousand-Year Tree", "Thousand-Year Tree", "Sealed Cave"]
PLACE_TABLE = 0x800F6AD8 - BASE  # 20 rows: x, y on the map; u, v, w, h in the sheet
ROW, MAP_RIGHT = 13, 318


def world_map(t):
    t.px[:130] = 0
    exe = (Path(__file__).resolve().parents[1] / "work/disc/tree/SLPS_014.50").read_bytes()
    art = {name: pixels(name, MAIN, slant=5) for name in PLACES}
    shelves, at = [], {}
    for name in sorted(art, key=lambda n: -art[n].shape[1]):
        w = art[name].shape[1] + 2
        s = next((s for s in shelves if s[1] + w <= 128), None)
        if s is None:
            s = [len(shelves) * ROW, 0]
            shelves.append(s)
        at[name] = (s[1], s[0], w)
        s[1] += w
    assert len(shelves) <= 10, "the place names need more room"
    out = {}
    for name, (u, v, w) in at.items():
        k = place(art[name], t.px.shape, u + 1, v + 1)
        t.px[grow(k) > 0] = 15
        t.px[k > 0] = 1
    for i, name in enumerate(PLACES):
        x, y, _, _, original = struct.unpack_from("<5h", exe, PLACE_TABLE + i * 12)
        u, v, w = at[name]
        x += (original - w) // 2  # the same middle as the original's label
        out[PLACE_TABLE + i * 12] = struct.pack("<6h", max(2, min(x, MAP_RIGHT - w)), y, u, v, w, ROW)
    # the box: ここでいい？ / はい / いいえ. The cursor points at the left of the answers.
    t.px[210:220, 9:63] = 15
    t.px[221:234, 12:60] = 15
    t.px[235:247, 12:60] = 15
    for text, x, y in (("Go here?", 16, 210), ("Yes", 22, 223), ("No", 22, 237)):
        k = place(tight(pixels(text, MAIN)), t.px.shape, x, y)
        t.px[k > 0] = 2
    return out


# ---- staff roll ----

STAFF = ["Game Design", "Yoshinao Miyazawa", "Takashi Makino", "Akira Tsuchiya", "Main Program", "Kenichi Takanashi",
         "Sub Program", "Kunihiro Takayanagi", "Character Design", "Event Graphics", "Megumi Maruta", "Monster Design",
         "Backgrounds", "Kazuma Sakamoto", "Dungeon Graphics", "Effects", "Akira Tsuchiya", "Minigame Graphics",
         "Izuho Tajiri", "Sound", "Daisuke Achiwa", "Monster SD Art", "Cool Kids Co., Ltd.", "Voices",
         "Tsumugi Osawa", "Junichi Kanemaru", "Naohiro Yamamoto", "Naoko Kinoshita", "Casting", "Radon'86", "Junko Araki",
         "Recording", "Q-Tec, Inc.", "Koji Aoyama", "Title Logo Design", "Hiroshi Okubo", "Jacket", "Ad Illustration",
         "Megumi Maruta", "Promotion", "Kae Matsubayashi", "Kenta Kudo", "Producer", "Shinichi Yoshiike",
         "Executive Producer", "Tadanobu Inoue", "& GUST ALL STAFF", "Produced and Copyright by", None, None, None]
STAFF_TABLE = 0x801107A8 - BASE  # 51 rows: y (u16), x, u, v, w; every piece is 14 high
KEEP = [(80, 176, 42, 32), (116, 246, 140, 10)]  # Fin (the code draws it) and the English company line


def staff_roll(t):
    exe = (Path(__file__).resolve().parents[1] / "work/disc/tree/SLPS_014.50").read_bytes()
    old = t.px.copy()
    t.px[:] = 15
    used = np.zeros(t.px.shape, bool)
    for x, y, w, h in KEEP:
        t.px[y:y + h, x:x + w] = old[y:y + h, x:x + w]
        used[y:y + h, x:x + w] = True
    used[224:, 116:] = True  # the company name, below
    pal, at = t.rgb(), {}
    art = {s: lettering(s, SERIF, 12) for s in STAFF if s}
    top = min(np.flatnonzero(a.max(1) > 0.1)[0] for a in art.values())
    art = {s: a[top:top + 14] for s, a in art.items()}
    for name in sorted(art, key=lambda n: -art[n].shape[1]):
        a = np.clip(art[name] * 1.35, 0, 1)
        w = a.shape[1] + 1
        spot = next((x, y) for y in range(0, 243) for x in range(0, 257 - w) if not used[y:y + 14, x:x + w].any())
        used[spot[1]:spot[1] + 14, spot[0]:spot[0] + w] = True
        ink = place(a, t.px.shape, *spot)
        t.px[ink > 0.06] = nearest(mix((0, 0, 0), (255, 255, 255), ink), pal)[ink > 0.06]
        at[name] = (*spot, w)
    a = tight(lettering("gust", TITLE, 20, track=2))  # small letters are this font's plain capitals
    k = place(a, t.px.shape, 178 - a.shape[1] // 2, 226)  # u 116 lands on x 98 of the screen, so 178 is its middle
    t.px[k > 0.06] = nearest(mix((0, 0, 0), (222, 222, 222), k), pal)[k > 0.06]
    out = {}
    for i, name in enumerate(STAFF):
        if name:
            y, x, _, _, _ = struct.unpack_from("<H4B", exe, STAFF_TABLE + i * 6)
            u, v, w = at[name]
            if i in (46, 47):
                x = 160 - w // 2
            out[STAFF_TABLE + i * 6] = struct.pack("<H4B", y, x, u, v, w)
    return out


# ---- full pictures, 16 bits a pixel ----

CARD_SIZE = 12.5


def story_card(lines, colour, ground, step, top):
    """lines: text with *red* words"""
    def draw(t):
        rgb = np.zeros((*t.px.shape, 3)) + unpack_one(ground)
        for i, line in enumerate(lines):
            if not line:
                continue
            whole = lettering(line.replace("*", ""), HAND, CARD_SIZE)
            x = (t.px.shape[1] - whole.shape[1]) // 2
            k = place(whole, t.px.shape, x, top + i * step)
            tint = np.zeros((*t.px.shape, 3)) + colour
            for n, part in enumerate(line.split("*")):
                if n % 2:
                    before = "".join(line.split("*")[:n])
                    a = x + round(advance(before, HAND, CARD_SIZE))
                    tint[:, a:a + round(advance(part, HAND, CARD_SIZE)) + 1] = (222, 16, 16)
            rgb = rgb * (1 - k[..., None]) + tint * k[..., None]
        t.px[:] = pack(rgb)
    return draw


def advance(text, font, size):
    from PIL import ImageFont

    from gfx import FONTS
    return ImageFont.truetype(str(FONTS / font), size * 4).getlength(text) / 4


def unpack_one(c):
    return np.array([(c & 31), (c >> 5 & 31), (c >> 10 & 31)]) * 255 / 31


LOST_TO_THE_DEMON = [
    "With courage and a vow held in her heart, a girl",
    "set out for a *cruel* fate and the hope beyond it.",
    "But what waited at the end was... *\"despair\"*.",
    "",
    "For the girl, it was a battle with everything at stake.",
    "For the Demon God, it was merely a passing amusement.",
    "And so this *life*, so small and so fleeting, was",
    "*stolen* away, and she *never* drew breath again...",
    "",
    "Yet there was no one to *grieve* for the girl's death.",
    "For those who would have *grieved* had followed her,",
    "by the Demon God's hand..."]
LOST_THE_GROUND = [
    "With a tremendous impact, the girl lost consciousness.",
    "And after that, she never stood up again.",
    "",
    "There are several reasons for this, but the gravest",
    "that can be considered here",
    "are presumed to be the following two.",
    "",
    "That the girl was already among the departed.",
    "",
    "And...",
    "",
    "That the \"ground\" she needed in order to stand up",
    "no longer existed in that place..."]


def flashback(number):
    def draw(t):
        a = tight(pixels(f"Flashback {number}", MAIN))
        k = place(a, t.px.shape, 80 - a.shape[1] // 2, 50)
        t.px[:] = 0x7FFF
        t.px[k > 0] = 0x4F9F
    return draw


# The logo 黒い瞳のノア stays Japanese wherever it appears (docs/decisions.md D4).
IMAGES = {
    "SYSTEM.DAT_00fde0_00000": title_menu,
    "SYSTEM.DAT_010200_00000": panel,
    "SYSTEM.DAT_029800_00000": award_heading,
    "SYSTEM.DAT_02ad84_00000": award_names,
    "SYSTEM.DAT_030000_00000": victory_points,
    "SYSTEM.DAT_05a800_00000": turns_left,
    "SYSTEM.DAT_05e800_00000": pen_sign,
    "SYSTEM.DAT_073000_00000": staff_roll,
    "MAP2.DAT_027488_00000": world_map,
    "EV.DAT_63e000": story_card(LOST_TO_THE_DEMON, (214, 214, 214), 0x0C63, 15, 16),
    "EV.DAT_660000": story_card(LOST_THE_GROUND, (200, 8, 8), 0x0421, 14, 14),
    "MEV.DAT_0b4000": flashback(1),
    "MEV.DAT_0c6000": flashback(3),
}
VIEW = {"SYSTEM.DAT_010200_00000": 3, "SYSTEM.DAT_05e800_00000": 0}  # palette row that shows an image best
