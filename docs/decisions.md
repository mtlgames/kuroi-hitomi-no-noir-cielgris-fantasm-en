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
| D7 | 2026-12-26 | Publishing | - | Never run `gh release create` or change the repo's visibility; stop at a built, verified release zip (v1.0: replaced by D28) |
| D8 | 2026-12-26 | Abbreviations | engine work first (default), abbreviate | Agent: engine work first, the skill's default |
| D9 | 2026-12-26 | Black boot in PCSX-Redux (`docs/re/boot.md`) | fix in emulator runs only, or carry the fix in the patch | Agent: emulator runs only, so the patch changes no loader code. Revisit at release: carrying it would let players on PCSX-Redux boot the game |
| D10 | 2026-12-26 | Text engine | fixed-width letters, sprite per letter, compose lines into the old glyph cache | Agent: compose. Proportional text with word wrap in the same video memory; each game buffer keeps its size (`docs/re/font.md`) |
| D11 | 2026-12-26 | Brackets 「」 the game draws around dialogue | keep, turn into quotes, drop | Agent: drop. The box and name plate already show who speaks |
| D12 | 2026-12-26 | Save title and load list | keep the Japanese date order, English | Agent: "Noir: File 1  Year 1, 07/26 ..." on the card, "Year 1, 07/26 / Time: 00:00" in the list; the lengths are fixed by code |
| D13 | 2026-12-26 | Label over a monster that can be caught | "Get", a longer word with moved sprites | Agent: "Get", since the code places exactly 3 letters |
| D14 | 2026-12-26 | The logo (title screen, movie, menu sheet, card back, two pictures) | redraw as "Noir of the Black Eyes", keep | Keep, by D4: no official English version exists. An English set was drawn and taken out again; drafts in `work/gfx/en_logos/` on the build machine, not in the repo |
| D15 | 2026-12-26 | Staff names in the credits | leave uncertain names Japanese, best reading | Agent: best reading. Only Tadanobu Inoue was backed by a source; the other readings (e.g. Yoshinao Miyazawa, Takashi Makino, Izuho Tajiri, Naohiro Yamamoto, Naoko Kinoshita) are the usual ones for the kanji |
| D16 | 2026-12-26 | Fixed wording | - | Agent: "X acquired!", "You can now travel to X.", "Maximum MP rose by N.", "arena tournament"; an ellipsis is always three dots; plain city names on the map |
| D17 | 2026-12-26 | Little Michelle calls herself by name in five one-line talks | first person in four of them (batch review), keep | Agent: keep. The player sees one line at a time, so the "once a scene" rule for this habit holds |
| D18 | 2026-12-26 | The goddesses Nil sealed the Demon God with | "older sisters" (literal 姉たち), "sisters" | Agent: "sisters": Agria calls Nil her older sister |
| D19 | 2026-12-26 | Ten lines the original shows under the wrong name (e.g. Bernard's "That's a shame" under Noir) | leave the bug, correct it | Agent: correct. One byte a line, `SPOKEN_BY` in `tools/gametext.py`. 01bb14 could be Noir or Coppe and stays |
| D20 | 2026-12-27 | Money on the price panel (inn, academy) | "2160er" (a counter), "Silver 2160" | Agent: "Silver 2160", no counter after the number, as on the date panel |
| D21 | 2026-12-27 | Place of drawn labels | keep the Japanese left edge, centre | Agent: map labels on the middle of the Japanese label; the centred lines of the credits on the middle of the screen |
| D22 | 2026-12-27 | Visual-QA remarks that are not bugs | - | Agent: listed in `docs/visual-qa-brief.md` with the reason. Among them: the cursor hand touches the first letter, name plates are left-aligned, "XXX" and pieces of joined messages in the viewer scenes, "IN" on the chicken pen |
| D23 | 2026-12-27 | What the patch applies to | both tracks joined, or Track 1 only | Agent: Track 1 of the two-track dump; players keep their .cue and Track 2 |
| D24 | 2026-12-27 | D9 at release: carry the black-boot fix in the patch? | carry it, or leave the loader alone | Agent: leave it (D9 stands). Only PCSX-Redux is known to need it; the README says so |
| D25 | 2026-12-27 | Load list of a save made on the Japanese game keeps 年目/月/日 | hook the load list, or document it | Agent: document. It lasts until the next save, and the engine's code spaces are nearly full |
| D26 | 2026-12-27 | Voice over the opening picture | - | User: subtitle it. Agent: drawn by the text engine at run time, no re-encoded footage; white text, dark outline, no box; times and text in `tbl/voice_subs.tsv` |
| D27 | 2026-12-27 | Other voice without text | - | User: subtitle all. Agent: the 17 ending letters, same style; the battle cry "Ei! Ei! Oh!" has nothing to translate and stays as it is |
| D28 | 2026-12-27 | Publish v1.0 | - | User: prepare the release, publish it, clean up. Public repo and GitHub release, as for the other games. The version stays 1.0, with the subtitles: the first 1.0 zip never left the build machine. Later releases still need the user's word |
