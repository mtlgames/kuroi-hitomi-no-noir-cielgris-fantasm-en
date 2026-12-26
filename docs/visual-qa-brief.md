# Visual-QA reviewer brief - Noir of the Black Eyes: Cielgris Fantasm (PS1, Gust, 1999)

You review contact sheets from the English build's QA tour and give each one a verdict. Read-only: no edits, no git, no
subagents.

## The sheets (`tools/tour.py sheets`)
- `SCENE/d1.png`, `d2`...: dialogue boxes with their name plate, English only, 2 a row, at twice the size. Read them in
  rows, left to right: they are consecutive lines, though an event's answers and versions follow each other too. A
  program has already compared every one of these boxes with the script, pixel by pixel.
- `SCENE/x1.png`...: full screens, English on the left, the original game at the same moment on the right.
- `SCENE/w1.png`...: full screens, English only, 2 a row: one long list gone through step by step, or battle words shown
  over the monsters (any two words at a time, on any monster: only their spelling and drawing count).
- `evN` are story events, `sayN` single lines out of context in a viewer (a plain room, neighbours unrelated), `listsN`
  menu entries put together only for this check (their grouping means nothing); all others are screens of the game.

## Judge
An `issue` is any of:
- Japanese still visible in the English screen (but see the standing non-bugs);
- text overflowing a box, clipped by a frame, or running off screen; text over other text;
- text off-centre where the original centres it: a label, a banner, an option;
- garbage tiles, wrong or missing glyphs, stray pixels across letters;
- a word split at a line end; a name plate that names the wrong kind of speaker for the line;
- an empty box or an empty screen on the left where the right one shows text;
- a cursor or icon covering a letter; two entries joined on one line; text left over from the previous screen;
- a name that differs from the glossary; a spelling or grammar mistake; a menu label that does not say what the
  original's says;
- a number, date or unit in the wrong place compared with the original.

A defect that repeats across sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or "nit" is
never a reason for `ok`. Write what you see, not a suggestion of style: the wording was reviewed line by line before.

Standing non-bugs, `ok`:
- the logo in Japanese brush letters (title screen, opening, card back, menu sheet): kept on purpose;
- the fox at the lower right of the dialogue box is the page cursor; it sits on the frame;
- brackets around dialogue are left out on purpose; Japanese honorifics (-san, -chan, -sama) stay;
- in `sayN`: a wrong or unrelated name plate, and pieces of a message without the name or number that belongs in them
  ("that Mylene-san wants...", "days left..."): the viewer shows each string alone. The whole messages are in `joins`,
  `jobtexts` and the shops;
- in `sayN` and `listsN`: "XXX" (an unused line that says ＸＸＸ in Japanese too) and an entry that is only "." (the end of
  a job's text: the English sentence needs no words there);
- in `joins`: `This is "Plan to Assassinate the King` with no end. Only the test shows it: the two item shops of the game
  (towns 1 and 4; 8007a27c, 8007a6ac) each add their own ending, and the Japanese has none there either;
- names at the left of their plate, with some room at the right: the plate grows in steps;
- `title/g*`: parts of screens and the credits, enlarged, black around them;
- the sign on the chicken pen says "IN" for ココ ("here"): it marks where the chickens go in;
- plain city names on the world map (no "City of ..."), and "Reset" in name entry (it puts the old name back);
- the hand touching the first letter of a save slot, as in the original;
- a line that is only "..." (small and dim over a dark picture: look twice before you call a box empty);
- an item's name without capitals when somebody says it ("the burning soil"); everyday spoken grammar and comma splices;
- a third dialogue line that ends just before the fox; ragged right edges; a last line of one or two words;
- dialogue drawn with the picture still fading in, or a black background, when the right side has the same;
- the red or black arrow of a long list touching the small label under it (as in the original), and the white pointing
  hand over the first letters of a map label;
- the hand's fingertip touching the first letter of the battle menu, or a minigame's sprites over its timer: same spot as
  in the original;
- "Powder??" (its Japanese name has two question marks as well);
- a `w` sheet with a black tile before or after a story card: the screen fades there;
- names repeated in a list, unknown items named "Rope?" or "Dirt?", and lists filled with everything at once: test data;
- the English side one or two lines ahead of the original, or on the next page, in a town, a shop or the arcade: English
  has fewer pages. Judge the English side by itself there;
- the two sides a few frames apart: units, cursors, fades, letters flying apart in battle, a different list position;
- HP, damage, money and dates that differ by a little between the sides (random numbers);
- the date panel reads "Year 1  7/26" and "Silver" where the original has 年目 月 日 銀貨 枚;
- letters 4 px wide in battle names and item names: the small font.

## Verdicts
One line per sheet id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which box, which text, what is wrong).
