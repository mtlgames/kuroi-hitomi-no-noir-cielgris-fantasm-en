# Translation reviewer brief - Noir of the Black Eyes: Cielgris Fantasm (PS1, Gust, 1999)

You review one part of a JP->English fan translation. Read-only: no edits, no git, no processes. Everything you need is
in this prompt. The check tool already enforced ids, control codes, encoding, width, glossary spellings and stub lines:
judge translation quality.

## Inputs (below)
- `glossary.md` (rulings and style rules at the top), `docs/style-reference.md` (voice of each character).
- Pairs: every translated entry as `>> id | JP` / `EN` with +-2 context lines. Read all of it to `## END - N entries`;
  state N in your report.

## Things that are right as they are
- Honorifics stay (-san, -chan, -sama, -kun); "adventurer" takes none. `[n]` is a forced line break; the engine wraps
  text itself, so breaks need not match the Japanese. Quotes 「」 around a whole line are dropped.
- Some speaker labels in the script are wrong; `docs/synopsis.md` was used to tell who speaks. Report a wrong speaker
  only when the words of the scene show it.
- Neighbouring ids are not always neighbouring lines: branches of a scene lie next to each other.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say
  what it means.
- Consistency: glossary names exactly; honorific relationships stable within a scene.
- Jokes and wordplay that lost their punch; abbreviated names or terms; stock phrases that read awkwardly in English.
- Voice, against each speaker's style-reference row: quirks, register and emotional intensity must come through.
- Naturalness, against the glossary's style rules.

## Report
### Issues
#### Critical (meaning reversed, broken grammar around a placeholder, wrong speaker)
#### Important (clear mistranslation, glossary inconsistency, a character's voice flattened, joke dead)
#### Minor (style: deferred to one polish pass)
Each: `id - JP gist - problem - suggested EN`. Only real faults: a line that is merely phrased differently from how you
would put it is no issue. An empty section is fine.
### Assessment
Approved | Needs fixes - one sentence why.
### Fixes
Last, one fenced block, one row per Critical and Important issue, `id<TAB>complete new English line` (keep the codes the
line needs; plain ASCII quotes; `...` for the ellipsis). Nothing for Minor. Leave the block empty when there are none.
