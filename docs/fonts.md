# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/engine/font_main.txt` | drawn for this project | same as the repo (`LICENSE`) | yes | dialogue, menus, narration; map labels, small plates | - |
| `tools/engine/font_small.txt` | drawn for this project | same as the repo (`LICENSE`) | yes | battle names, spells, popups | - |
| `fonts/OldStandard-Regular.ttf`, `-Bold.ttf` | https://github.com/google/fonts (ofl/oldstandardtt), 2026-12 | OFL 1.1 (`fonts/OldStandard-OFL.txt`) | yes | staff roll | drawn to pixels |
| `fonts/CinzelDecorative-Black.ttf` | https://github.com/google/fonts (ofl/cinzeldecorative), 2026-12 | OFL 1.1 (`fonts/CinzelDecorative-OFL.txt`) | yes | "GUST" in the staff roll | drawn to pixels |
| `fonts/Fondamento-Regular.ttf` | https://github.com/google/fonts (ofl/fondamento), 2026-12 | OFL 1.1 (`fonts/Fondamento-OFL.txt`) | yes | bad-ending cards, award titles | drawn to pixels |
| `fonts/Fredoka.ttf` | https://github.com/google/fonts (ofl/fredoka), 2026-12 | OFL 1.1 (`fonts/Fredoka-OFL.txt`) | yes | title menu | drawn to pixels, weight 600 |

The patch holds pictures of the letters only, never a font file.
