# Arrakis: a Dune-inspired theme pack for the Miyoo Mini Plus

Five themes for [RedOnion](https://github.com/Amiga500/Onion) and [Onion](https://github.com/OnionUI/Onion), designed like frames of a film: rendered desert,
worm, sea and architecture, each with its own scenes, icons, charging animation, music and sounds, in 32 of the system's 34 languages. Everything is made by the code in this repository.

![Boot, shutdown and home screens of the five themes](docs/images/hero.webp)

Thinking machines are forbidden in the Imperium, so here **every console is a relic**: a colossal machine half swallowed by the sand, its screen still awake.

![Relics](docs/images/relics.webp)

| Theme | Place | Charging animation | Music |
|---|---|---|---|
| **Arrakis** | Low sun, pale dust | Sand running into Shai-Hulud's mouth | Throat drone, baliset, frame drums in ten, a lone voice |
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

To undo, apply any other theme. These themes hold only pictures, sounds, fonts and settings: no scripts, and nothing that writes outside their own folder.

## Carousel

RedOnion can show the consoles as a carousel, and each theme has a poster for all 58. This is your setting, not the theme's: on the SD card, copy
[extras/console-view.json](extras/console-view.json) to `.tmp_update/config/`. If that file already exists, keep a copy of it. To go back to the grid, delete it.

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

## Use the film's music, or any track you own

The Dune soundtracks are copyrighted, so they are not included. The five tracks here are original and only share the mood.
If you own a track, this puts it in your copy of the theme, converted to the rate the device needs:

```bash
python3 tools/use_my_music.py "my track.flac" "/path/to/SDCARD/Themes/Arrakis by limaenz" --start 0:30 --length 75
python3 tools/use_my_music.py "/path/to/SDCARD/Themes/Arrakis by limaenz" --restore    # undo
```

It keeps the theme's own track beside yours. It refuses a silent passage, and makes the loop shorter when the track ends early.

Keep the result to yourself: do not publish a theme with someone else's music in it.

## Build

Needs Python 3.12 or later and `ffmpeg`.

```bash
pip install -r requirements.txt
python3 build.py                                     # all themes, into dist/
tools/preview.sh "dist/Arrakis by limaenz" out       # 15 screens drawn by the real menu (needs podman or docker)
python3 tools/validate.py dist/*.zip                 # works on any Onion theme
python3 -m pytest -n 4                               # add --render to include the real menu
```

**Make your own:** copy a file in [editions](editions), change the colours and run `build.py`. It needs no art skills and takes seconds.
The photographs are already in the repository; only changing them needs Blender ([how](docs/design.md#how-the-pictures-are-made)).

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

## Licence

- **Code:** [MIT](LICENSE)
- **Art, animations, music and sounds:** [CC BY 4.0](LICENSE-ASSETS.md)
- **Fonts:** Arrakis Display and Arrakis Text, made from [Jost](https://github.com/indestructible-type/Jost), [Didact Gothic](https://fonts.google.com/specimen/Didact+Gothic) and [Noto Sans](https://fonts.google.com/noto), under the [SIL Open Font License](arrakis/fonts/OFL-Fonts.txt)

This is an unofficial fan work inspired by Frank Herbert's *Dune*. It is not affiliated with or endorsed by the Herbert estate, Legendary or
Warner Bros., and it contains no picture, logo, likeness or recording from the books or films.
