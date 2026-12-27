# Bugs

## Human QA, from 2026-12-27

- [x] (fixed) the voice at the start of the game has no subtitles: `tbl/voice_subs.tsv`, D26
- [x] (fixed) the letters read aloud in the 17 voiced endings have no subtitles: `tbl/voice_subs.tsv`, D27
## Agent playtest, 2026-12-27 (build before the fixes below; 9 playtesters, sessions in `work/playtest/p1`..`p9`)

Covered: cold boot to Cel, scenes of every story chapter and the ending, towns, taverns, palace, shops, menus, battles,
minigames. No freeze, leftover Japanese, garbled glyph or text outside its box was reported.

- [x] (fixed) p1,p2 - "I will!" (11a59c) answers yes/no questions: now "Yes!"
- [x] (fixed) p1 - level-up of a summoned monster says "I leveled up!": now "Yay, a level up!"
- [x] (fixed) p1 - monster's recall command reads "Back": now "Recall"
- [x] (waived: the line is shared by every party member and monster, so it says "them") p1 - "Where will you put them?"
- [x] (fixed) p1 - "Noir... -chan...", "Bernard... -san" read like typos (01005c, 00f718, 036870, 038890)
- [x] (fixed) p2 - "You know, ...somehow..." (0138d8)
- [x] (fixed) p3 - declining the free night reads rude: "No, I couldn't ask that much..."
- [x] (fixed) p6 - "Am I teasing you?" is Noir repeating the question: "You're asking if I'm teasing you?"
- [x] (fixed) p7 - "Really!?" for surprise (02a868): "Huh!?"
- [x] (fixed) p7,p8,p9 - forced break after an automatic wrap, mid-sentence (007e74, 020d9c)
- [x] (waived: the Japanese game shows the same marks) p7 - marks inside Durand's name plate
- [x] (fixed) p8,p9 - "Sold out, no doubt!" (009648): "We're all sold out, you see."
- [x] (fixed) p8 - dish washing counts "Hits": "Presses"
- [x] (fixed) p9 - Settings values: Splash/Sluggish, Big/Small, Front/Back are now Instant/Gradual, Loud/Quiet, Start/End
- [x] (fixed) p9 - Veggie Rescue: "bounce", not "toss"
- [x] (fixed) p9 - arena ranks "E Rank": "Rank E"
- [x] (waived: cosmetic, only until the next save; in the release README) release check - a memory-card save made on
  the Japanese game shows its date in the load list as "Year 1年目07月26日"

Where a sentence ends just past an automatic wrap and the original's line break follows, a short tail sits alone on a
line ("...never come / back. / Come home..."). Waived: the sentence is whole and the break is the original's.
