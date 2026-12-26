# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D7 are the owner's standing answers from the harness prompt. "Agent" marks a default the agent chose.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-26 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-26 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-26 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-26 | Graphics text left in Japanese | none (default), list | None: titles, menus, banners and cards are all translated. The Japanese logo stays only if there is no official English version |
| D5 | 2026-12-26 | Specs and plans | need approval, pre-approved | Pre-approved; go through every checkpoint without asking |
| D6 | 2026-12-26 | Review agent | claude, codex, opencode, antigravity | codex |
| D7 | 2026-12-26 | Publishing | - | Never run `gh release create` or change the repo's visibility; stop at a built, verified release zip |
| D8 | 2026-12-26 | Abbreviations | engine work first (default), abbreviate | Agent: engine work first, the skill's default |
| D9 | 2026-12-26 | Black boot in PCSX-Redux (`docs/re/boot.md`) | fix in emulator runs only, or carry the fix in the patch | Agent: emulator runs only, so the patch changes no loader code. Revisit at release: carrying it would let players on PCSX-Redux boot the game |
| D10 | 2026-12-26 | Text engine | fixed-width letters, sprite per letter, compose lines into the old glyph cache | Agent: compose. Proportional text with word wrap in the same video memory; each game buffer keeps its size (`docs/re/font.md`) |
| D11 | 2026-12-26 | Brackets 「」 the game draws around dialogue | keep, turn into quotes, drop | Agent: drop. The box and name plate already show who speaks |
| D12 | 2026-12-26 | Save title and load list | keep the Japanese date order, English | Agent: "Noir: File 1  Year 1, 07/26 ..." on the card, "Year 1, 07/26 / Time: 00:00" in the list; the lengths are fixed by code |
| D13 | 2026-12-26 | Label over a monster that can be caught | "Get", a longer word with moved sprites | Agent: "Get", since the code places exactly 3 letters |
