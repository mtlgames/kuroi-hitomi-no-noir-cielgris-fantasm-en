# Translator brief - Kuroi Hitomi no Noir: Cielgris Fantasm (PS1, Gust, 1999)

You translate part of the Japanese script into English for a fan patch. A warm, funny coming-of-age RPG: Noir, a village
girl, accidentally frees the Demon God, and has about three years to undo the curse that turned her friend Destin to stone.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit, about 100 lines a call); a whole read of a big file comes back cut.

## Read first
1. `docs/style-reference.md` - character voices and example pairs. Match these voices.
2. `docs/synopsis.md` - "How the script works", "Who is who", the chapters your events belong to, and Open questions
   (wrong speaker labels!). Don't give a reveal away early.
3. `glossary.md` lines 1-35 (rulings and style). Its tables: `build/terms_<batch>.txt` holds the binding rows for a batch.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. Lines are in script order: use neighbours for context. Many events hold
alternative versions of a scene one after another. The speaker label is sometimes wrong; trust the content.
- box `message`: dialogue, 266 px wide, at most 3 lines, wrapped by the game: about 50 letters a line, 140 in all.
  Don't write line breaks to wrap text. Use `[n]` only where a break is a beat (a pause, a new thought, a list).
- box `menu`: a choice, one line, 180 px (about 34 letters). `item`, `request`, ...: one line, see the limit.
- `[n]` in the Japanese is only its own line wrap.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII, straight quotes, `...`, `--`; also allowed: é ♪ ♥ ★.
No quotation marks round a whole dialogue line. Trailing spaces are lost: none are needed.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run a line with `python -X utf8 tools/batches.py fit --id <id> "text"`. Fix single lines with the Edit tool.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Natural: what would this person say, in this moment, in American English? No calques ("It can't be helped", "As
  expected of", "I'll do my best!" on repeat, "That person"). Vary はい, そうですか, ええ.
- Keep the speaker audible. JP register markers carry voice and must turn into English devices, not vanish: old men's
  じゃ/のう/わし ("eh?", "my boy", "back in my day"), rough men's ぜ/ねぇ ("ain't", "ya", clipped grammar), feminine
  かしら/わよ/のね ("I wonder...", "you know", "dear"), drawls (stretched words). A line any speaker could have said is
  a mistake.
- Pronouns: Japanese drops subjects. Work out from the scene who does what; check sex in the synopsis.
- Names and terms exactly as in the glossary, never abbreviated. If a line can't fit without losing meaning, keep the
  meaning as well as you can and report it as `LONG: id`.
- Honorifics stay (Bernard-san, Lucia-chan, Nil-sama, Noir-dono), Western name order.
- Bernard calls Noir "squirt" in every scene. He says "Noir" once in the whole game, in 023c58, nowhere else.
- The same Japanese line in alternative versions of a scene gets the same English.

## Consistency
Never edit `glossary.md` or anything in `tools/`. For a recurring name or term not in the glossary, pick a form, use it
consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
