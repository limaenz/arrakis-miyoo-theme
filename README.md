# Arrakis: a Dune-inspired theme pack for the Miyoo Mini Plus

Four themes for [RedOnion](https://github.com/Amiga500/Onion) and [Onion](https://github.com/OnionUI/Onion), designed like frames of a film: rendered desert,
worm and architecture, with their own icons, fonts, charging animations, music and sounds. Everything is made by the code in this repository.

![Boot, shutdown and home screens of the four themes](docs/images/hero.webp)

| Theme | Place | Charging animation | Music |
|---|---|---|---|
| **Arrakis** | Low sun, pale dust | Shai-Hulud's mouth, lit from the throat | Throat drone, frame drums in ten, a lone voice |
| **Arrakis Night** | The same desert under two moons | The mouth in moonlight | Wind, falling water, a distant voice |
| **Giedi Prime** | White stone and a black sun, in infrared | An eclipse that breathes | Machines in five, struck metal |
| **New Arrakeen** | The capital at dusk, amber and black | The mouth, in embers | Low horns, a slow drum, a voice |

All four work on RedOnion and on stock Onion.

> [!IMPORTANT]
> These themes have not been tried on a real Miyoo yet. They were tested on a PC with RedOnion's own menu code.
> [What is and is not tested](#what-is-tested) has the details. If you install one, please [report how it went](https://github.com/limaenz/arrakis-miyoo-theme/issues).

## Install

1. Download a `.zip` from the [latest release](https://github.com/limaenz/arrakis-miyoo-theme/releases/latest). Do not unzip it.
2. Copy it to the `Themes` folder on the SD card.
3. On the Miyoo, open **Apps → Themes** and apply it. Say yes to the icons if asked.

The system deletes the zip from the card after unpacking it, so keep your copy. For the music, **Settings → Menu sound** must be above 0.

To undo, apply any other theme. These themes hold only pictures, sounds, fonts and settings: no scripts, and nothing that writes outside their own folder.

## Screens

| | |
|---|---|
| **Arrakis** | ![Twelve screens of Arrakis](docs/images/arrakis/screens.webp) |
| **Arrakis Night** | ![Twelve screens of Arrakis Night](docs/images/arrakis-night/screens.webp) |
| **Giedi Prime** | ![Twelve screens of Giedi Prime](docs/images/giedi-prime/screens.webp) |
| **New Arrakeen** | ![Twelve screens of New Arrakeen](docs/images/new-arrakeen/screens.webp) |

**Charging**

![Sandworm mouth](docs/images/arrakis/charging.webp) ![Sandworm mouth by night](docs/images/arrakis-night/charging.webp) ![Black sun](docs/images/giedi-prime/charging.webp)

**Events:** boot, shutdown, saving, and low battery, shown as low water.

![Event screens](docs/images/arrakis/events.webp)

**Icons:** 58 for consoles and 42 for apps, as bas-relief in dark stone.

![Console icons](docs/images/arrakis/consoles.webp)

## Use the film's music, or any track you own

The Dune soundtracks are copyrighted, so they are not included. The four tracks here are original and only share the mood.
If you own a track, this puts it in your copy of the theme, converted to the rate the device needs:

```bash
python3 tools/use_my_music.py "my track.flac" "/path/to/SDCARD/Themes/Arrakis by limaenz" --start 0:30 --length 75
python3 tools/use_my_music.py "/path/to/SDCARD/Themes/Arrakis by limaenz" --restore    # undo
```

Keep the result to yourself: do not publish a theme with someone else's music in it.

## Build

Needs Python 3.11 or later and `ffmpeg`.

```bash
pip install -r requirements.txt
python3 build.py                                     # all themes, into dist/
tools/preview.sh "dist/Arrakis by limaenz" out       # 12 screens drawn by the real menu (needs podman or docker)
python3 tools/validate.py dist/*.zip                 # works on any Onion theme
python3 -m pytest -n 4                               # add --render to include the real menu
```

**Make your own:** copy a file in [editions](editions), change the colours and run `build.py`. It needs no art skills and takes seconds.
The photographs are already in the repository; only changing them needs Blender ([how](docs/design.md#how-the-pictures-are-made)).

- [How to create a theme](docs/creating-a-theme.md): the complete guide to the format, with sizes, sound, motion, limits and common mistakes. It applies to any theme.
- [Design notes](docs/design.md): how these four were designed, and what they owe to the films.

## What is tested

| Checked automatically, on every change | Not checked |
|---|---|
| Text contrast on every surface, including the brightest part of each photograph | The Themes app on a device |
| Picture sizes, letters of 11 language groups, numerals that cannot be confused | How the colours look on the Miyoo's screen |
| 12 screens drawn by RedOnion 4.6.1's menu code | Tweaks, GameSwitcher and the other apps |
| The menu still opens when files are missing or damaged | Smoothness of the charging animation |
| Animation loops, music rate, loudness and silent ends | How the music sounds on the Miyoo's speaker |
| Safe zips, no private data, identical results on a second build; the published zips unpack with RedOnion's own scripts (checked by hand) | Effect on speed and battery |

There is no warranty. A theme can only change how the menu looks and sounds, and applying another one undoes it.

## Licence

- **Code:** [MIT](LICENSE)
- **Art, animations, music and sounds:** [CC BY 4.0](LICENSE-ASSETS.md)
- **Fonts:** Arrakis Display and Arrakis Text, made from [Jost](https://github.com/indestructible-type/Jost), under the [SIL Open Font License](arrakis/fonts/OFL-Jost.txt)

This is an unofficial fan work inspired by Frank Herbert's *Dune*. It is not affiliated with or endorsed by the Herbert estate, Legendary or
Warner Bros., and it contains no picture, logo, likeness or recording from the books or films.
