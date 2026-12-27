# Kuroi Hitomi no Noir: Cielgris Fantasm English translation

Unofficial English fan translation of **Kuroi Hitomi no Noir: Cielgris Fantasm** (PlayStation, Gust, 1999): the source
text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story | Translated |
| Menus, items, spells, monsters, system messages | Translated |
| Graphics with text (title menu, banners, cards, maps) | Translated; the game's logo stays Japanese |
| Name entry | Latin letters |
| Staff roll | Translated |
| Voice without text on screen (opening, 17 endings) | English subtitles |
| Songs and other audio | Unchanged |

Tested in PCSX-Redux only, by automated runs and agent playtesters; no full playthrough by a person, no real hardware.
The patch is for Track 1 of the Redump-style two-track dump; the hashes are below and the patching steps are in the
release zip.

Known issues: see [Issues](../../issues). The Namama Nut's two descriptions disagree (30 or 40 MP), as in Japanese.

| Base file | Size | CRC32 | SHA-1 |
|---|---|---|---|
| Track 1 (patched) | 259,291,536 | `15BB9063` | `8a9d61e09be29dca9ebccde29c287142c7d9c479` |
| Track 2 (unchanged) | 46,078,032 | `5BE2B293` | `454076c1b48bb4e9f2cb630f5cd5cfd613a3bdbc` |

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `tbl/voice_subs.tsv` | Subtitles of the opening and the endings, with their times. The Japanese is a speech-recognition transcript. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/kuroi-hitomi-no-noir-cielgris-fantasm-en
cd kuroi-hitomi-no-noir-cielgris-fantasm-en
# copy your dump (.cue and both .bin tracks) to rom/, named as in rom.sha1
#   (track 1: 259291536 bytes, SHA-1 8a9d61e09be29dca9ebccde29c287142c7d9c479;
#    track 2: 46078032 bytes, SHA-1 454076c1b48bb4e9f2cb630f5cd5cfd613a3bdbc; the build refuses any other dump)
# unpack mkpsxiso 2.30 (https://github.com/Lameguy64/mkpsxiso/releases) into tools/mkpsxiso/
python -X utf8 tools/build.py                          # -> build/noir_en.bin + .cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Gust's and is included only so the
translation can be checked against it. Kuroi Hitomi no Noir is (c) Gust; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
