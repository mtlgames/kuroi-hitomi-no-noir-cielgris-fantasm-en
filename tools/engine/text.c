/* text.c: the proportional text engine (docs/re/font.md). Replaces the game's glyph cache and its layout and draw
   routines in place; engine.py compiles it, links it over the old code and points the old call sites here.

   The game cached one 16x13 cell per character and moved one sprite per character by a fixed pitch. Here a cell is a
   16 px wide slice of a finished line: each string is composed once with proportional glyphs and word wrap, and its
   sprites show the slices. The callers keep their sprite buffers. No $gp use: absolute addresses only. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed short s16;

typedef struct { u32 tag; u8 r, g, b, code; s16 x, y; u8 u, v; u16 clut, w, h; } Sprt;
typedef struct { const u8 *str; u32 stamp; u16 hash, head; } Slot;  /* head: first cell, columns << 9 */
typedef struct { const u8 *p, *d; } It;

/* linker symbols: tables written by tools/engine.py */
extern const u8 FONT[][11], ADV[], DICT[], SMALL[][3], PAIRS[][5];
extern const u16 DICT_AT[], FULL[][2];

/* the game's functions */
extern void LoadImage(const s16 *rect, const void *data);
extern void DrawSync(int mode);
extern void AddPrim(void *ot, void *prim);
extern void SetSprt(void *prim);
extern void *Malloc(int size);

#define CELLS 288
#define SLOTS 36
#define END 0x1FF
#define USED 0x8000
/* the old glyph buffers and tables, 0x8012de30-0x8012e247 */
#define LINK ((u16 *)0x8012DE30)            /* per cell: next cell, lines to go down before it << 9, USED */
#define SLOT ((Slot *)0x8012E070)
#define CLOCK (*(u32 *)0x8012E220)
#define NEXT (*(u16 *)0x8012E224)

#define JP_FONT ((const u8 *)0x800C914C)
#define JP_CHARS ((const u8 *)0x800D14DC)
#define JP_COUNT 1531
#define BUFFER (*(s16 *)0x801297B0)         /* which of the two frames is being built */
#define OT ((u32 *)0x8012A510 + BUFFER)
#define WRAP 266                            /* the dialogue box: 19 characters of 14 px */
#define BOX_CELLS 60                        /* sprites in the dialogue box's buffer */

#define SECTION(name) __attribute__((section(name)))
#define KEEP __attribute__((used))
#define POOL SECTION(".text.p") __attribute__((noinline))  /* code that does not fit where the old routines were */

/* full-width characters that have a proportional glyph */
POOL static int full(int c) {
  int i;
  if (c >= 0x824F && c <= 0x8258) return c - 0x824F + '0';
  if (c >= 0x8260 && c <= 0x8279) return c - 0x8260 + 'A';
  if (c >= 0x8281 && c <= 0x829A) return c - 0x8281 + 'a';
  for (i = 0; FULL[i][0]; i++)
    if (FULL[i][0] == c) return FULL[i][1];
  return c;
}

/* next character: 0 at the end, 10 for a line break, a glyph code 0x20-0x9f, or a Shift-JIS code >= 0x8140 */
static int get(It *t) {
  int c;
  for (;;) {
    if (t->d) {
      c = *t->d++;
      if (c) return c;
      t->d = 0;
    }
    c = *t->p;
    if (!c) return 0;
    t->p++;
    if ((c >= 0x81 && c < 0xA0) || c >= 0xE0) {
      int low = *t->p;
      if (!low) return 0;
      t->p++;
      return full(c << 8 | low);
    }
    if (c == 10 || (c >= 0x20 && c < 0x80)) return c;
    t->d = DICT + DICT_AT[c < 0x20 ? c : c - 0x80];
  }
}

static int width(int c) { return c < 0x100 ? ADV[c - 0x20] : 12; }

POOL static void ink(u32 *buf, int x, int c) {
  const u8 *g;
  int y, sh = x & 31;
  if (c < 0x100) {
    g = FONT[c - 0x20];
  } else {
    const u8 *k = JP_CHARS;
    int i;
    g = 0;
    for (i = 0; i < JP_COUNT; i++, k += 2)
      if (k[0] == c >> 8 && k[1] == (c & 0xFF)) { g = JP_FONT + 22 * i; break; }
    if (!g) return;
  }
  buf += 11 + (x >> 5);
  for (y = 0; y < 11; y++, buf += 11) {
    u32 bits;
    if (c < 0x100) {
      bits = (u32)*g++ << 24;
    } else {
      bits = (u32)g[0] << 24 | (u32)g[1] << 16;
      g += 2;
    }
    buf[0] |= bits >> sh;
    if (sh) buf[1] |= bits << (32 - sh);
  }
}

/* one line: its width in px; draws it into buf (13 rows of 11 words) when given. *more = 0 at the end of the string */
static int line(It *t, u32 *buf, int *more) {
  int x = 0;
  *more = 1;
  for (;;) {
    It back = *t;
    int c = get(t), w;
    if (!c) { *more = 0; return x; }
    if (c == 10) return x;
    w = width(c);
    if (c == ' ') {  /* does the next word still fit? */
      It ahead = *t;
      int end = x + w, d;
      while ((d = get(&ahead)) > ' ') end += width(d);
      if (end > WRAP && x) return x;
    } else {
      if (x + w > WRAP && x) { *t = back; return x; }
      if (buf) ink(buf, x + 1, c);
    }
    x += w;
  }
}

static void drop(Slot *s) {
  int c = s->head & END;
  while (c != END) {
    int next = LINK[c] & END;
    LINK[c] = 0;
    c = next;
  }
  s->str = 0;
}

/* the string unused for longest, other than self */
static Slot *oldest(Slot *self) {
  Slot *s = SLOT, *best = 0;
  for (; s < SLOT + SLOTS; s++)
    if (s != self && s->str && (!best || s->stamp < best->stamp)) best = s;
  return best;
}

static int newcell(Slot *self) {
  for (;;) {
    int i;
    Slot *s;
    for (i = 0; i < CELLS; i++) {
      int c = NEXT;
      NEXT = c + 1 == CELLS ? 0 : c + 1;
      if (!LINK[c]) return c;
    }
    s = oldest(self);
    if (!s) return -1;
    drop(s);
  }
}

/* slice i of the line in buf, outlined like the game's glyphs (ink 1, else 1 + the number of inked neighbours) */
POOL static void upload(int cell, const u32 *buf, int i) {
  u32 rows[15];
  u16 out[13 * 4], *o = out;
  s16 rect[4];
  int y, k, j;
  rows[0] = rows[14] = 0;
  buf += i >> 1;
  for (y = 1; y < 14; y++, buf += 11) {
    u32 r;
    if (i & 1) r = (buf[0] & 0x1FFFF) << 1 | buf[1] >> 31;
    else r = buf[0] >> 15 | (i ? (buf[-1] & 1) << 17 : 0);
    rows[y] = r;
  }
  for (y = 1; y < 14; y++) {
    u32 m = 1 << 16, r = rows[y], up = rows[y - 1], down = rows[y + 1];
    for (k = 0; k < 4; k++) {
      u32 px = 0;
      for (j = 0; j < 16; j += 4, m >>= 1) {
        u32 n;
        if (r & m) {
          n = 1;
        } else {
          n = ((up & m) != 0) + ((down & m) != 0) + ((r & m << 1) != 0) + ((r & m >> 1) != 0);
          if (n) n++;
        }
        px |= n << j;
      }
      *o++ = px;
    }
  }
  rect[0] = 0x300 + (cell & 15) * 4;
  rect[1] = 0x100 + (cell >> 4) * 13;
  rect[2] = 4;
  rect[3] = 13;
  LoadImage(rect, out);
  DrawSync(0);
}

static void render(Slot *s, int cap) {
  u32 buf[13 * 11 + 1];
  It t;
  int more = 1, down = 0, last = -1, first = END, widest = 0;
  t.p = s->str;
  t.d = 0;
  while (more) {
    int i, w;
    for (i = 0; i < 13 * 11 + 1; i++) buf[i] = 0;
    w = line(&t, buf, &more);
    if (w > widest) widest = w;
    for (i = 0; i * 16 < w; i++) {
      int c = cap-- > 0 ? newcell(s) : -1;
      if (c < 0) { more = 0; break; }
      LINK[c] = USED | down << 9 | END;
      if (last < 0) first = c;
      else LINK[last] = (LINK[last] & ~END) | c;
      last = c;
      down = 0;
      upload(c, buf, i);
    }
    if (down < 7) down++;
  }
  s->head = first | (widest + 11) / 12 << 9;
}

/* the string's slot, rendered; a buffer whose text changed is rendered again */
static Slot *cache(const u8 *str, int cap) {
  Slot *s, *found = 0, *empty = 0;
  const u8 *p;
  u32 hash = 0;
  for (p = str; *p; p++) hash = hash * 31 + *p;
  hash = (hash ^ hash >> 16) & 0xFFFF;
  for (s = SLOT; s < SLOT + SLOTS; s++) {
    if (s->str == str) found = s;
    else if (!s->str) empty = s;
  }
  s = found;
  if (!s || s->hash != hash) {
    if (s) drop(s);
    else s = empty ? empty : oldest(0);
    if (s->str) drop(s);
    s->str = str;
    s->hash = hash;
    s->head = END;
    render(s, cap);
  }
  s->stamp = ++CLOCK;
  return s;
}

/* the game also passes NULL, for a box without text; an empty slot's str is NULL too */
static int layout(const u8 *str, Sprt *p, int cap) {
  Slot *s;
  int c;
  if (!str) return 0;
  s = cache(str, cap);
  c = s->head & END;
  for (; c != END; c = LINK[c] & END, p++) {
    SetSprt(p);
    p->r = p->g = p->b = 0x80;
    p->clut = 0x7CC4;
    p->h = 13;
  }
  return s->head >> 9;
}

/* show < 0: all of it, else only the first `show` px */
static void place(const u8 *str, Sprt *p, void *ot, int x, int y, int dy, int show, const u8 *starts) {
  Slot *s;
  int c, left = x;
  if (!str) return;
  for (s = SLOT; s < SLOT + SLOTS && s->str != str; s++) {}
  if (s == SLOT + SLOTS) s = cache(str, BOX_CELLS);
  s->stamp = ++CLOCK;
  c = s->head & END;
  if (starts) x = left = *starts;
  for (; c != END; p++) {
    int link = LINK[c], down = link >> 9 & 7, w = 16;
    if (down) {
      y += dy * down;
      if (starts) { starts += down; left = *starts; }
      x = left;
    }
    if (show >= 0) {
      if (!show) return;
      if (show < 16) w = show;
      show -= w;
    }
    p->x = x;
    p->y = y;
    p->w = w;
    p->u = c << 4;
    p->v = (c >> 4) * 13;
    AddPrim(ot, p);
    x += 16;
    c = link & END;
  }
}

/* ---- replacements for the game's routines, same arguments ---- */

KEEP void t_reset(void) {                                   /* 80053004 */
  u32 *p = (u32 *)LINK;
  while (p < (u32 *)0x8012E248) *p++ = 0;
}

KEEP void t_register(const u8 *str) { if (str) cache(str, BOX_CELLS); }  /* 80052870 */

KEEP void t_unregister(const u8 *str) {                     /* 8005306c: first in line to be reused */
  Slot *s = SLOT;
  for (; s < SLOT + SLOTS; s++)
    if (s->str == str) s->stamp = 0;
}

KEEP int t_layout(const u8 *str, Sprt *p) { return layout(str, p, BOX_CELLS); }  /* 80052a74 */

KEEP void t_draw(const u8 *str, Sprt *p, void *ot, int x, int y, int dx, int dy, int cols) {  /* 800530a4 */
  place(str, p, ot, x, y, dy, -1, 0);
}

KEEP void t_reveal(const u8 *str, Sprt *p, void *ot, int x, int y, int dx, int dy, int cols, int n) {  /* 80053268 */
  place(str, p, ot, x, y, dy, n * dx, 0);
}

SECTION(".text.b") KEEP int t_columns(const u8 *str) {       /* 800534a4: width in 12 px columns */
  It t;
  int more = 1, widest = 0;
  if (!str) return 0;
  t.p = str;
  t.d = 0;
  while (more) {
    int w = line(&t, 0, &more);
    if (w > widest) widest = w;
  }
  return (widest + 11) / 12;
}

extern void SetMode(void *prim);

/* full-screen narration: state at 0x80129d68 (u16 id, frames to run, frame; u8 x of each line; u8 y at 0x12) */
#define NARRATION (*(u16 **)0x80129D68)
#define NARRATION_PRIMS (*(u8 **)0x80129D6C)
#define NARRATIONS ((const u8 *const *)0x800FC434)

SECTION(".text.c") KEEP void n_open(int id) {                /* 80097a98 */
  const u8 *str = NARRATIONS[id];
  u16 *n = Malloc(0x1420);
  u8 *prims = Malloc(0x2840);
  It t;
  int more = 1, lines = 0, px = 0, i;
  NARRATION = n;
  NARRATION_PRIMS = prims;
  n[0] = id;
  n[2] = 0;
  t.p = str;
  t.d = 0;
  while (more && lines < 12) {
    int w = line(&t, 0, &more);
    ((u8 *)n)[6 + lines++] = (320 - w) >> 1;
    px += (w + 15) & ~15;
  }
  ((u8 *)n)[0x12] = (216 - lines * 15) >> 1;
  n[1] = (px / 14 + 1) * 4;                                 /* one JP character (14 px) every 4 frames */
  for (i = 0; i < 2; i++, prims += 0x1420) {
    SetMode(prims);
    layout(str, (Sprt *)(prims + 12), 256);
  }
}

SECTION(".text.d") KEEP void n_draw(const u8 *str, Sprt *p, void *ot, int n) {  /* 80097de8 */
  const u8 *state = (const u8 *)NARRATION;
  place(str, p, ot, 0, state[0x12], 15, n < 0 ? -1 : n * 14, state + 6);
}

/* subtitles of voice whose words are not on screen: the opening and the endings (docs/re/boot.md). SUBS, all u16: per
   track {low half of its record's address, offset of its lines}, then 0, 0; a track's lines are {first, last vblank
   after the track was started, offset of the text}, then 0, 0, 0. SUB_PRIMS: the line on screen (u16, its offset, 0 =
   none), then per frame buffer a draw mode and the sprites. */
extern const u16 SUBS[];
extern u8 SUB_PRIMS[];
extern void StartFrame(void);
extern void ClearOTag(u32 *ot, int n);
extern int VSync(int mode);
extern void GameFrame(void);
extern void RollFrame(void);
#define SUB_SPRITES 40                      /* engine.SUB_SPRITES */
#define SUB_COPIES 5                        /* engine.SUB_COPIES */
#define SUB_SIZE (12 + SUB_COPIES * SUB_SPRITES * 20)
#define VOICE_ON (*(volatile s16 *)0x80129C34)
#define VOICE_START (*(volatile int *)0x80129C30)
#define VOICE_TRACK (*(volatile u16 *)0x8012A54C)  /* address of its record, low half */

/* adds the line being spoken to this frame. Called before anything else is added, so it is drawn over the rest */
POOL static void subtitle(void) {
  u16 *now = (u16 *)(((u32)SUB_PRIMS + 3) & ~3);
  u8 *prims = (u8 *)(now + 2), xs[4];
  const u8 *str;
  const u16 *s = SUBS;
  int t, k, i, more = 1, lines = 0;
  It at;
  if (!VOICE_ON) return;
  while (s[0] != VOICE_TRACK) {
    if (!s[0]) return;
    s += 2;
  }
  s = SUBS + (s[1] >> 1);
  t = VSync(-1) - VOICE_START;
  while (s[1] && t >= s[1]) s += 3;
  if (!s[1] || t < s[0]) return;
  str = (const u8 *)SUBS + s[2];
  if (*now != s[2]) {
    *now = s[2];
    for (k = 0; k < 2; k++) {
      Sprt *p = (Sprt *)(prims + k * SUB_SIZE + 12);
      SetMode(prims + k * SUB_SIZE);
      for (t = 0; t < SUB_COPIES; t++, p += SUB_SPRITES) {
        layout(str, p, SUB_SPRITES);
        if (t)
          for (i = 0; i < SUB_SPRITES; i++) p[i].r = p[i].g = p[i].b = 0;
      }
    }
  }
  at.p = str;
  at.d = 0;
  xs[1] = 0;
  while (more && lines < 2) xs[lines++] = (320 - line(&at, 0, &more)) >> 1;
  prims += BUFFER * SUB_SIZE;
  /* the text, then black copies one pixel off to each corner under it: with the glyphs' own outline, 2 px of dark */
  for (k = 0; k < SUB_COPIES; k++) {
    int dx = !k ? 0 : k & 1 ? 1 : -1, y = 200 - lines * 15 + (!k ? 0 : k > 2 ? 1 : -1);
    u8 at_x[4];
    at_x[0] = xs[0] + dx;
    at_x[1] = xs[1] + dx;
    place(str, (Sprt *)(prims + 12) + k * SUB_SPRITES, OT, 0, y, 15, -1, at_x);
  }
  AddPrim(OT, prims);
}

/* the first call of the opening's (800a7424) and of the staff roll's (800a9a00) frame routine */
POOL KEEP void v_start(void) {
  StartFrame();
  subtitle();
}

/* the last list cleared by the game's usual frame routine (8005e758) */
POOL KEEP void v_clear(u32 *ot, int n) {
  ClearOTag(ot, n);
  subtitle();
}

/* the ending's still waits (VSync(n) in 800a9524) and the one after the roll: keep drawing frames */
POOL KEEP void v_wait(int n) {
  int end = VSync(-1) + n;
  do GameFrame(); while (VSync(-1) - end < 0);
}

POOL KEEP void v_roll_wait(int n) {
  int end = VSync(-1) + n;
  do RollFrame(); while (VSync(-1) - end < 0);
}

/* one row of the priced list (80095e0c): draws it, dimmed when its flag is 0 */
SECTION(".text.s") KEEP void l_row(int row) {
  u8 *o = *(u8 **)0x80129D54;
  Sprt *p = (Sprt *)(o + BUFFER * 0x654 + 0x1E0 + row * 0xB4);
  const u8 *flags = *(const u8 **)(o + 0x1708);
  int i, shade;
  place(*(const u8 **)(o + 0xEA0 + row * 4), p, OT, *(s16 *)(o + 0x1736) + 8, *(s16 *)(o + 0x1738) + 8 + row * 12, 12,
        -1, 0);
  if (!flags) return;
  shade = flags[*(s16 *)(o + 0x170E) + row] ? 0x80 : 0x40;
  for (i = 0; i < 9; i++, p++) p->r = p->g = p->b = shade;
}

/* ---- the small font (names in lists, battle menu): one sprite per glyph, its width kept in the sprite ---- */

#define SMALL_MAX 9

SECTION(".text.d") static void small(Sprt *p, const u8 *g) {
  p->u = g[0];
  p->v = 0xB0 + g[1] * 11;
  p->w = g[2];
}

/* 800634a8. Long 1-byte names use letter pairs until they fit the 9 sprites a list row has. */
SECTION(".text.f") KEEP int s_text(Sprt *p, const u8 *str) {
  u8 g[40];
  It t;
  int n = 0, c, i, out = 0, left;
  t.p = str;
  t.d = 0;
  while (n < 40 && (c = get(&t))) g[n++] = c > 0x7F ? '?' : c;
  if (n && t.p[-1] == ' ')
    while (n && g[n - 1] == ' ') n--;
  left = n;
  for (i = 0; i < n; i++, p++, out++) {
    if (left > SMALL_MAX && t.p - str < 2 * n && i + 1 < n) {
      const u8 *q = PAIRS[0];
      for (; q[0]; q += 5)
        if (q[0] == g[i] && q[1] == g[i + 1]) break;
      if (q[0]) {
        small(p, q + 2);
        i++;
        left--;
        continue;
      }
    }
    small(p, SMALL[g[i] - 0x20]);
  }
  return out;
}

/* 800640cc for a line of s_text: align 1 = centred on x, 2 = ends at x */
SECTION(".text.d") KEEP void s_place(Sprt *p, int x, int y, int align, int n) {
  int i, w = 0;
  for (i = 0; i < n; i++) w += p[i].w - 1;
  if (align == 1) x -= w >> 1;
  if (align == 2) x -= w;
  for (; n > 0; n--, p++) {
    p->x = x;
    p->y = y;
    x += p->w - 1;
  }
}

/* the letters of a spell name flying apart in battle (80063848): their final x. at = 20 * the effect's number */
SECTION(".text.f") KEEP void s_spread(int at, int n, int centre) {
  u8 *o = *(u8 **)0x80129840;
  Sprt *p = (Sprt *)(o + 0x1F68 + at * 10);
  s16 *x = (s16 *)(o + 0x1A04 + at);
  int i, w = 0;
  for (i = 0; i < n; i++) w += p[i].w - 1;
  centre -= w >> 1;
  for (i = 0; i < n; i++) {
    x[i] = centre;
    centre += p[i].w - 1;
  }
}

/* 80063848 jumps here at its end, with its registers: s5 = at, a2 = n, fp = centre */
__asm__(".section .text.b,\"ax\",@progbits\n.set noreorder\n.globl s_spread_stub\ns_spread_stub:\n"
        "move $a0, $s5\nmove $a1, $a2\njal s_spread\nmove $a2, $fp\nj 0x800639EC\nnop\n.set reorder\n.text\n");

/* 800760d8 and 8007611c: append a string, return its end. The names of monsters are kept padded to 16 bytes: no blanks after them
   in a sentence. */
SECTION(".text.e.2") KEEP u8 *t_append(u8 *to, const u8 *from) {
  int padded = (u32)from >= 0x8012A800;
  while (*from) *to++ = *from++;
  if (padded)
    while (to[-1] == ' ') to--;
  *to = 0;
  return to;
}

/* ---- name entry: a Latin grid, 1-byte names ---- */

extern const u8 GRID[10][26];                /* 17 characters, then the label of rows 6-9 */
extern void Animate(void *window);
extern void DrawWindow(void *prims, void *rect, void *ot);
extern void DrawCursor(void *cursor);
extern void SetSmall(Sprt *p, int n, int x, int y);
extern void EntryOpen(void);
extern int Config(int id);
extern void Sound(int id);
extern void Hand(int x, int y);
extern void Free(void *block);

#define ENTRY (*(u8 **)0x801299BC)
#define ENTRY_NAME 0x253C                    /* added at the end of the block: 9 sprites for each frame */
#define COL 0x2530
#define ROW 0x2532
#define POS 0x2534
#define TEXT 0x2538
#define S16(o, at) (*(s16 *)((o) + (at)))
#define NAME_MAX 9
#define LABELS 17                            /* the column of the labels in rows 6-9 */

POOL KEEP void e_draw(void) {  /* 800740d4 */
  u8 *o = ENTRY;
  Sprt *p;
  int x, y, n, i, row, col, frame = BUFFER;
  if (!o) return;
  Animate(o + 0x2480);
  x = S16(o, 0x2482);
  y = S16(o, 0x2484);
  p = (Sprt *)(o + ENTRY_NAME + frame * NAME_MAX * 20);
  SetSmall(p, NAME_MAX, 0, 0);
  n = s_text(p, *(u8 **)(o + TEXT));
  s_place(p, x + 8, y + 6, 0, n);
  for (i = 0; i < n; i++) AddPrim(OT, p + i);
  AddPrim(OT, o + frame * 12 + 0x2458);
  S16(o, 0x2528) = (S16(o, POS) < n ? p[S16(o, POS)].x : n ? p[n - 1].x + p[n - 1].w - 1 : x + 8) - 1;
  S16(o, 0x252A) = y + 6;
  S16(o, 0x252C) = 7;
  S16(o, 0x252E) = 11;
  DrawCursor(o + 0x24E0);
  S16(o, 0x3B8) = x;
  S16(o, 0x3BA) = y;
  DrawWindow(o + frame * 0xEC + 0x1E0, o + 0x3B8, OT);

  Animate(o + 0x2470);
  x = S16(o, 0x2472);
  y = S16(o, 0x2474);
  p = (Sprt *)(o + frame * 4000 + 0x3C0);
  for (row = 0; row < 10; row++) {
    int at = x + 8 + LABELS * 10;
    for (col = 0; col < 20; col++, p++) {
      int label = row >= 6 && col >= 15, c = GRID[row][label ? col + 2 : col];
      if (!c || (!label && col >= LABELS)) c = ' ';
      small(p, SMALL[c - 0x20]);
      p->r = p->b = label ? 0 : 0x80;
      p->x = label ? at : x + 8 + col * 10;
      p->y = y + 8 + row * 11;
      if (label) at += p->w - 1;
      AddPrim(OT, p);
    }
  }
  AddPrim(OT, o + frame * 12 + 0x2300);
  col = S16(o, COL);
  row = S16(o, ROW);
  S16(o, 0x24D8) = x + 7 + col * 10;
  S16(o, 0x24DA) = y + 8 + row * 11;
  S16(o, 0x24DC) = col == LABELS ? 0x20 : 8;
  S16(o, 0x24DE) = 11;
  DrawCursor(o + 0x2490);
  S16(o, 0x1D8) = x;
  S16(o, 0x1DA) = y;
  DrawWindow(o + frame * 0xEC, o + 0x1D8, OT);
}

/* the name into a 16-byte field padded with blanks; returns its length */
SECTION(".text.e.2") static int e_copy(u8 *to, const u8 *from) {
  It t;
  int i, c = 1, n = 0;
  t.p = from;
  t.d = 0;
  for (i = 0; i < 16; i++) {
    if (c) c = get(&t);
    to[i] = c > ' ' && c < 0x80 ? c : ' ';
    if (to[i] != ' ') n = i + 1;
  }
  to[16] = 0;
  return n;
}

#define PRESSED (*(volatile u16 *)0x801297C8)

SECTION(".text.e") KEEP void e_run(void (*tick)(void), u8 *name) {  /* 80074480 */
  u8 text[20];
  u8 *o;
  int n = e_copy(text, name), pos;
  EntryOpen();
  o = ENTRY;
  *(u8 **)(o + TEXT) = text;
  pos = Config(0x3C) ? 0 : n < NAME_MAX ? n : NAME_MAX - 1;
  for (;;) {
    int col = S16(o, COL), row = S16(o, ROW), keys, i, down, up, left, right;
    S16(o, POS) = pos;
    tick();
    down = *(volatile u16 *)0x801297CC;
    up = *(volatile u16 *)0x801297CA;
    left = *(volatile u16 *)0x801297CE;
    right = *(volatile u16 *)0x801297D0;
    if (down) row = row == 9 ? 0 : row + 1;
    else if (up) row = row ? row - 1 : 9;
    /* columns 0-12 hold characters; rows 6-9 end in a label */
    if (col == LABELS && row < 6) col = 12;
    if (left) col = col == LABELS ? 12 : col ? col - 1 : row >= 6 ? LABELS : 12;
    else if (right) col = col == LABELS ? 0 : col < 12 ? col + 1 : row >= 6 ? LABELS : 0;
    if (col != S16(o, COL) || row != S16(o, ROW)) Sound(2);
    S16(o, COL) = col;
    S16(o, ROW) = row;
    Hand(col * 10 + 0x3D, row * 11 + 0x48);
    keys = PRESSED;
    if (keys & 0xA4) {
      if (col == LABELS) {
        if (row == 6) { if (pos < NAME_MAX - 1) pos++; }
        else if (row == 7) { if (pos) pos--; }
        else if (row == 8) goto reset;
        else goto done;
      } else {
        for (i = NAME_MAX; i < 16; i++) text[i] = ' ';
        text[pos] = GRID[row][col];
        if (pos < NAME_MAX - 1) pos++;
      }
    } else if (keys & 0x41) {
      if (!pos) continue;
      pos--;
      for (i = pos; i < 15; i++) text[i] = text[i + 1];
      text[15] = ' ';
    } else if (keys & 0x800) {
      goto done;
    } else if (keys & 0x10) {
      goto reset;
    } else {
      continue;
    }
    Sound(1);
    continue;
  reset:
    e_copy(text, name);
    Sound(1);
    continue;
  done:
    for (i = 0; i < 16 && text[i] == ' '; i++) {}
    if (i == 16) continue;                   /* not without a name */
    e_copy(name, text);
    break;
  }
  Sound(1);
  DrawSync(0);
  Free(o);
  ENTRY = 0;
}
