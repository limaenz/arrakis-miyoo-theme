# Design notes

## Idea

The screen is a frame of a film: a 640x360 picture between two black bars, thin lines, wide capitals, and nothing that looks like a toy.
Version 1 was drawn with flat shapes and looked like a cartoon. Version 2 is photographed: every place is a 3D scene with real light, sand and haze.

## What was taken from the films

The method, not the material. No still, logo, likeness or recording is used; the scenes are modelled and lit from scratch.

| What the filmmakers describe | What it became here |
|---|---|
| Giedi Prime was [shot in infrared](https://www.motionpictures.org/2024/03/dune-part-two-cinematographer-greig-fraser-on-building-the-bloodless-light-of-giedi-prime/), not just desaturated | Black sky, stone brighter than the air behind it, and a sun that is only an edge |
| Arrakis in dust and low sun, with people as small dark marks | Haze by distance, a sun 10 to 15 degrees high, one figure for scale |
| Part Three has [richer colour and a noir feeling](https://www.goldderby.com/film/2026/dune-part-three-cinematography-linus-sandgren-interview/) | New Arrakeen in amber and near-black |
| [Inverted pyramids](https://www.designboom.com/design/oscar-winning-production-designer-patrice-vermette-dune-part-three/) and brutalist mass in the new capital | A stepped pyramid standing on its head over the crowd |
| A worm with a mouth of fine baleen and a cracked hide | About 1,500 bristles in seven rings around a throat that falls away |
| The ornithopter as a dragonfly | Eight tapered blades and a thin tail |
| Carved friezes in the palace | Console and app icons as worn bas-relief in dark stone |

## Where things appear

| Element | Where |
|---|---|
| Shai-Hulud | Boot screen, Games card, charging animation |
| Paul Muad'Dib, hooded, seen from behind | Shutdown screen |
| Fremen walking a crest | Saving screen, the page behind every list |
| Footprints not yet covered | Recents |
| The two moons, or the black sun | Favorites |
| Ornithopter | Expert |
| A hall in Arrakeen; the capital in New Arrakeen; the avenue on Giedi Prime | Apps |
| Thumper; a wall of fins on Giedi Prime | Settings |
| The arena | Games, on Giedi Prime |
| Water | Low battery is low water |

## How the pictures are made

1. [art/shots.py](../art/shots.py) builds each scene in Blender with code only. Dunes are a wind-shaped height field whose steep sides slide until no slope
   passes 33 degrees, the angle at which dry sand rests. Cloaks are simulated cloth in the wind ([art/people.py](../art/people.py)).
2. Cycles renders light, depth and position to an EXR file.
3. [art/develop.py](../art/develop.py) prints that one negative in four looks: haze by depth and height, sun, glow, film curve, vignette and grain.
4. The results are committed in [arrakis/plates](../arrakis/plates), so `build.py` does not need Blender.

To redo them, with Blender 5.3 on the path:

```bash
blender -b --factory-startup -P art/people.py                        # cloth, once: about 4 minutes
blender -b --factory-startup -P art/shots.py -- boot field figure    # names from the file; --draft for a quick look; frames:0-23 for charging
uv run --no-project --with OpenEXR --with numpy --with pillow python art/develop.py
```

## Screen

- **Cards** are stills. The focused one is taller, fully lit and underlined; the others are dim and nearly without colour.
- **The selected row** is a band of light that fades to the right from a bright edge. It is dark enough for pale text, so all four themes also work on stock Onion,
  which ignores the selected-text colour, and in RedOnion's own apps, which choose their text from the brightness of the bar.
- **Header and footer** are the black bars of a wide picture. Text on them never competes with the photograph.
- **Icons** in lists are thin lines.

## Type

| Font | Use |
|---|---|
| Arrakis Display | Titles, hints, counters, battery. Light, widely spaced capitals; the A has no crossbar |
| Arrakis Text | Games, settings, labels. Plain and quick to read |

Both come from Jost and are built by [tools/build_font.py](../tools/build_font.py). All numerals are equally wide, so counters do not move.
Arrakis Text is a regular weight because the menu itself thickens it in Settings and Apps.

**Hierarchy:** title 21 px in capitals, content 24 px, labels 18 and 16 px, hints and battery 15 px. Muted text is for detail, the accent colour only for "here".

The tests require 4.5:1 for text to read and 3:1 for secondary text, measured against the brightest part of the background rather than its average.
The names on the home cards are measured against the photograph beneath them.

## Motion

The menu swaps pictures without a transition, so the *difference* between two pictures is the animation: a still lights up when it takes the focus.

The charging animation is the only real animation a theme controls: 24 frames of 80 ms. The throat brightens and dims, the mouth opens and closes, and a
sway runs down the rings of bristles. All three follow one phase from 0 to 2π, so the last frame leads into the first. Frames are 360x360 on black: 12 MB of memory instead of 28 MB.

## Sound

Each track is synthesised in [arrakis/audio.py](../arrakis/audio.py) from sine waves and noise: a throat-singing drone, frame drums, a sung line built
from vowel formants, low horns, struck metal, drops. Nothing is sampled or transcribed. All four are at −22 LUFS, so changing theme does not change the volume.
Lines use the Hijaz scale and leave room, because menu music is heard for a minute, then again.

The navigation sounds last 85 ms and are quiet: they are heard hundreds of times.
