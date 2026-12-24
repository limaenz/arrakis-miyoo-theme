# Arrakis: a Dune-inspired theme pack for the Miyoo Mini Plus

Five themes for [RedOnion](https://github.com/Amiga500/Onion) and [Onion](https://github.com/OnionUI/Onion), designed like frames of a film: rendered desert,
worm, sea and architecture, each with its own scenes, icons, charging animation, music and sounds, in 32 of the system's 34 languages.

**Arrakis 3.4** frames six desert scenes against dark dunes. The selected card rises above its neighbours, with a fine sand-coloured border and a diamond below its name.
On the charging screen a wave of light runs out along the worm's teeth as sand falls in. Listen to [Sea of Sand](arrakis/sound/sea-of-sand.mp3), the menu score.

![Arrakis home screen](docs/images/arrakis/01-home.png)

![Boot, shutdown and home screens of the five themes](docs/images/hero.webp)

Thinking machines are forbidden in the Imperium, so here **every console is a relic**: a colossal machine half swallowed by the sand, its screen still awake.

![Relics](docs/images/relics.webp)

| Theme | Place | Charging animation | Music |
|---|---|---|---|
| **Arrakis** | Dust, dark stone and pale sand | A pulse of light through Shai-Hulud's teeth | Sea of Sand · flute, plucked strings and distant percussion |
| **Arrakis Night** | The same desert under two moons | The first moon goes through its phases as the second passes | A sleeping choir, falling water, a reed far off |
| **Giedi Prime** | White stone and a black sun, in infrared | An eclipse that breathes | Machines in five, struck metal, a rank of throats |
| **New Arrakeen** | The capital at dusk, amber and black | A vortex of spice | Low strings and choir, a slow drum, a voice |
| **Caladan** | Mist, stone and a grey sea | A drop falls into dark water | Surf, rain, a drone and old pipes |

All five work on RedOnion and on stock Onion.

> [!IMPORTANT]
> These themes have not been tried on a real Miyoo yet. They were tested on a PC with RedOnion's own menu code.
> [What is and is not tested](#what-is-tested) has the details. If you install one, please [report how it went](https://github.com/limaenz/arrakis-miyoo-theme/issues).

## Install

1. Download a `.zip` from the [latest release](https://github.com/limaenz/arrakis-miyoo-theme/releases/latest). Do not unzip it.
2. Copy it to the `Themes` folder on the SD card.
3. On the Miyoo, open **Apps → Themes** and apply it. Say yes to the icons if asked.

The system deletes the zip from the card after unpacking it, so keep your copy. For the music, **Settings → Menu sound** must be above 0.

English is the default for the theme preview, gallery and documentation. On the device, MainUI draws labels in the system language. Choose **English** under **Settings → Change language** to match the preview.

To undo, apply any other theme. These themes hold only pictures, sounds, fonts and settings: no scripts, and nothing that writes outside their own folder.

## Carousel

RedOnion can show all 58 console posters in a carousel. The optional [console-view.json](extras/console-view.json) preset uses a 100 ms slide
with smooth acceleration and deceleration. Copy it separately to `.tmp_update/config/` on the card. If you already have that file, save it first
or merge only the `games` and `carousel` keys. Restore your old file to undo the change, or remove the preset if you started without one.

![The carousel in three of the themes](docs/images/carousel.webp)

## Screens

| | |
|---|---|
| **Arrakis** | ![Screens of Arrakis](docs/images/arrakis/screens.webp) |
| **Arrakis Night** | ![Screens of Arrakis Night](docs/images/arrakis-night/screens.webp) |
| **Giedi Prime** | ![Screens of Giedi Prime](docs/images/giedi-prime/screens.webp) |
| **New Arrakeen** | ![Screens of New Arrakeen](docs/images/new-arrakeen/screens.webp) |
| **Caladan** | ![Screens of Caladan](docs/images/caladan/screens.webp) |

**Charging**

![Sandworm mouth](docs/images/arrakis/charging.webp) ![Two moons](docs/images/arrakis-night/charging.webp) ![Black sun](docs/images/giedi-prime/charging.webp) ![Spice vortex](docs/images/new-arrakeen/charging.webp) ![Drop in water](docs/images/caladan/charging.webp)

**Events:** boot, shutdown, saving, and low battery, shown as low water.

| Arrakis | Arrakis Night | Giedi Prime |
|---|---|---|
| ![Event screens of Arrakis](docs/images/arrakis/events.webp) | ![Event screens of Arrakis Night](docs/images/arrakis-night/events.webp) | ![Event screens of Giedi Prime](docs/images/giedi-prime/events.webp) |

| New Arrakeen | Caladan |
|---|---|
| ![Event screens of New Arrakeen](docs/images/new-arrakeen/events.webp) | ![Event screens of Caladan](docs/images/caladan/events.webp) |

**Icons:** 58 consoles as relics, 76 tiles for the emulators of Expert mode, and 42 app signs cut in stone and lit from inside.

![Console icons](docs/images/arrakis/consoles.webp)

![Expert tiles](docs/images/arrakis/expert.webp)

![App signs](docs/images/arrakis/apps.webp)

## Languages

The fonts have every letter of RedOnion's menu in 32 languages: the Latin ones with Vietnamese, Greek, Russian, Ukrainian, Belarusian, Japanese, Korean, and Chinese
in both scripts. For game names in Japanese, Chinese and Korean they carry the common characters, about 7,800 with those of the menu; a rare one stays blank.
Arabic and Bengali need joined letters, which the system's menu cannot draw with any font.

## Compact lists

The default list has six rows. For a dense game library, the optional [20-row preset](extras/dense/) pairs 18 px rows with 16 px type. Copy both hidden files, `.romListRows` and `.romListFontSize`, to `.tmp_update/config/` after saving any existing copies. Restore your copies or remove the two overrides to revert. Setting only the row count can leave the 26 px default font overlapping adjacent games.

## Use the film's music, or any track you own

The Dune soundtracks are copyrighted, so they are not included. The five tracks here are original and only share the mood.
If you own a track, this puts it in your copy of the theme, converted to the rate the device needs:

```bash
python3 tools/use_my_music.py "my track.flac" "/path/to/SDCARD/Themes/Arrakis by limaenz" --start 0:30 --length 75
python3 tools/use_my_music.py "/path/to/SDCARD/Themes/Arrakis by limaenz" --restore    # undo
```

It keeps the theme's own track beside yours. It refuses a silent passage, and makes the loop shorter when the track ends early.

Keep the result to yourself: do not publish a theme with someone else's music in it.

The local four-recording edit uses [tools/cinema.py](tools/cinema.py) after the Arrakis build. Its cue points are specific to those four files. Pass their paths in numerical order. It writes a separate RedOnion-only ZIP under `dist/personal/`, outside the release packages. The original recordings, regular Arrakis score and navigation sound stay untouched. The Cinema edition also uses the RedOnion keyboard text colour option for a dark search field.

The Cinema loop runs for 6 min 33 s. It follows recordings 1, 4, 2 and 3, with 10–14 seconds of overlap. Wind and percussion lead into the voice about 14 seconds in. The opening ambience returns under the last swell and continues across the restart. The builder decodes the MP3 to check its duration, quiet passages and the level change at the seam. The offline Cinema gallery has nine listening points. Select **Return** to check the loop.

### Arrakis Mixer

Open **Apps → Arrakis Mixer** in the private Cinema edition. Use up/down to select a row and left/right to change it. **X** toggles mute on an audio row, **Y** restores full channel levels and Quick motion, **A** saves and **B** discards changes. Menu sound is the native RedOnion menu volume. Music and Navigation click each have a separate 0–20 level relative to it. The hardware volume and game settings are independent. Quick keeps a 100 ms slide, Smooth uses 120 ms with VSync, and Instant switches posters immediately.

The [companion app](extras/mixer/) opens only while Cinema is active. It previews changes in memory. Saving updates the affected sound files from local masters without re-encoding the MP3. Muting music removes the playback copy while preserving the master. Wait for Apps to return before powering off. To remove the app, first reset and save the mix, then remove `App/ArrakisMixer`.

For a private build, run `tools/preview.sh` once to prepare the RedOnion checkout and SDL headers. After building Cinema, run `extras/mixer/build.sh` with Zig 0.13.0 on PATH or set `ZIG` to its executable. Extract `dist/personal/Arrakis-Mixer.zip` at the card root with Cinema installed in Themes. Copy the carousel preset as above. The app archive includes private recordings and must stay local.

## Build

The private Cinema build supports `--optimize` with `pyoxipng==9.1.1` installed (tested on Python 3.12). It repacks the PNGs before archiving and checks decoded pixels, transparency, dimensions and the charging palette. The 64 ms navigation sound uses a damped mechanical click over a quiet excerpt of recording 2.

Needs Python 3.12 or later and `ffmpeg`.

```bash
pip install -r requirements.txt
python3 build.py                                     # all themes, into dist/
tools/preview.sh "dist/Arrakis by limaenz" out       # 15 screens drawn by the real menu (needs podman or docker)
tools/preview.sh "dist/Arrakis by limaenz" dist/english --gallery  # offline gallery at dist/english/index.html
python3 tools/validate.py dist/*.zip                 # works on any Onion theme
python3 -m pytest -n 4                               # add --render to include the real menu
```

Set `ARRAKIS_JOBS=1` or `2` when building or testing on a machine with limited memory. This caps simultaneous edition builds independently of pytest workers.

**Make your own:** copy a file in [editions](editions), change the colours and run `build.py`. It needs no art skills and takes seconds.
The [artwork](docs/design.md#how-the-pictures-are-made) and [audio assets](docs/design.md#sound) are included. A normal build runs offline without Blender or generation services.

- [How to create a theme](docs/creating-a-theme.md): the complete guide to the format, with sizes, sound, motion, limits and common mistakes. It applies to any theme.
- [Design notes](docs/design.md): how these five were designed, and what they owe to the films.

## What is tested

| Checked automatically, on every change | Not checked |
|---|---|
| Text contrast on every surface, including the brightest part of each photograph | The Themes app on a device |
| Picture and text sizes, letters of 32 languages, numerals that cannot be confused | How the colours look on the Miyoo's screen |
| 15 screens drawn by RedOnion 4.6.1's menu code | Tweaks, GameSwitcher and the other apps |
| The menu still opens when files are missing or damaged | Smoothness of the charging animation |
| Animation loops; music rate, loudness, silent ends and how much of it a small speaker can play | How the music sounds on the Miyoo's speaker |
| Safe zips, no private data, identical results on a second build; the published zips unpack with RedOnion's own scripts (checked by hand) | Effect on speed and battery |

There is no warranty. A theme can only change how the menu looks and sounds, and applying another one undoes it.

## Related

[miyoo-mini-plus-enhancements](https://github.com/limaenz/miyoo-mini-plus-enhancements): fixes and patches for ports, sharper scaling, library descriptions and a frame-time bench for the same console.

## Licence

- **Code:** [MIT](LICENSE)
- **Art, animations, music and sounds:** [CC BY 4.0](LICENSE-ASSETS.md)
- **Fonts:** Arrakis Display and Arrakis Text, made from [Jost](https://github.com/indestructible-type/Jost), [Didact Gothic](https://fonts.google.com/specimen/Didact+Gothic) and [Noto Sans](https://fonts.google.com/noto), under the [SIL Open Font License](arrakis/fonts/OFL-Fonts.txt)

This is an unofficial fan work inspired by Frank Herbert's *Dune*. It is not affiliated with or endorsed by the Herbert estate, Legendary or
Warner Bros., and it contains no picture, logo, likeness or recording from the books or films.
