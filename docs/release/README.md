# Kuroi Hitomi no Noir: Cielgris Fantasm, English translation v{VERSION}

An unofficial English fan translation of Kuroi Hitomi no Noir: Cielgris Fantasm (PlayStation, Gust, 1999).
This zip holds a patch only. You need your own dump of the Japanese game. Please do not share patched discs.

## What you need

A two-track BIN/CUE dump of the Japanese disc, as Redump lists it:

    Kuroi Hitomi no Noir - Cielgris Fantasm (Japan) (Track 1).bin
    Kuroi Hitomi no Noir - Cielgris Fantasm (Japan) (Track 2).bin
    Kuroi Hitomi no Noir - Cielgris Fantasm (Japan).cue

The patch is for Track 1:

    {BASE}
    MD5 135470c9a3a6d1b72539c848aba26fca

Track 2 is not changed (46,078,032 bytes, CRC32 5BE2B293, SHA-1 454076c1b48bb4e9f2cb630f5cd5cfd613a3bdbc).

After patching, Track 1 is:

    {PATCHED}

## How to patch

1. Make a copy of your dump.
2. Apply the .xdelta file to the Track 1 .bin with any xdelta3 patcher (Delta Patcher, xdelta UI, the Rom Patcher JS
   web page), or on the command line:

       xdelta3 -d -B 259291536 -s "Kuroi Hitomi no Noir - Cielgris Fantasm (Japan) (Track 1).bin" Kuroi_Hitomi_no_Noir_EN_v{VERSION}.xdelta patched.bin

3. Put the patched file in place of Track 1, under the original Track 1 name. Keep your .cue and Track 2.
4. Start the game from the .cue with a fresh boot. Do not load an emulator savestate made on the Japanese game: a
   savestate holds the old text and graphics. Saves on the memory card are fine, those from the Japanese game included.

## What is translated

Story and town dialogue, menus, item, spell and monster descriptions, system messages, name entry (Latin letters),
text drawn as graphics, and the staff roll. The voice in the opening and the endings, which had no text on screen, now
has English subtitles. The game's logo stays Japanese, and the audio is untouched.

## Testing

Tested in PCSX-Redux only, by automated runs: every story event was played to its end and agent playtesters played
parts of each chapter. It has not been played through from start to end by a person, and not tried on real hardware or
other emulators.

PCSX-Redux note: the game, the original disc included, stays on a black screen there. This comes from how that emulator
reads the disc; the patch does not change the game's loading code.

## Known issues

- A save made on the Japanese game keeps the Japanese characters for year, month and day in the load list, until you
  save over it.
- The Namama Nut's note says it restores 30 MP and its effect text says 40 MP. The Japanese game says the same.
- The staff names in the credits are the usual readings of the kanji and may be wrong.
- The subtitles were written from speech-recognition transcripts; nobody who speaks Japanese has checked them by ear.

Bug reports are welcome: https://github.com/mtlgames/kuroi-hitomi-no-noir-cielgris-fantasm-en/issues

## Credits

Kuroi Hitomi no Noir is (c) Gust. This project is not affiliated with Gust or Koei Tecmo.
The translation was made with extensive AI assistance (Claude by Anthropic, reviews by OpenAI Codex).
Fonts in the drawn graphics: Old Standard TT, Cinzel Decorative, Fondamento and Fredoka (SIL Open Font License 1.1).
