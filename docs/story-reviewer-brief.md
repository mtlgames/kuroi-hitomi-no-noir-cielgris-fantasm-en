# Story reviewer brief - Noir of the Black Eyes: Cielgris Fantasm (PS1, Gust, 1999)

You read one chapter of a JP->English fan translation straight through, in story order, the way a player meets it,
judging what per-batch review (single lines, +-2 context) can't see. Read-only: no edits, no git, no processes.
Everything you need is in this prompt.

## Inputs (below)
- `docs/synopsis.md` (plot, who is who, late reveals, wrong speaker labels), `docs/style-reference.md` (voices),
  `glossary.md` (rulings at the top).
- The chapter: every line in story order, `>> id | speaker | JP` / `EN`. Read all of it to `## END - N entries`; state N.
  Branches of a scene (a choice, a second visit) follow each other in the file: they are no continuity breaks.
- A line starting `## ` is a note on the entries after it: who speaks, when, and which are alternatives. In chapters 14
  to 18, `[]` marks where the game joins an item, a name or a number to a piece of a sentence, and every other entry stands alone (the game picks one): judge each speaker's voice, callbacks to the story, and facts.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row. Name the line
  where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each: `id - JP gist - problem - suggested EN`. Only real faults: a different taste in wording is no issue.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
### Fixes
Last, one fenced block, one row per Critical and Important issue, `id<TAB>complete new English line` (keep the codes the
line needs; plain ASCII quotes; `...` for the ellipsis). Leave the block empty when there are none.
