# Design notes

## Idea

The screen is a frame of a film: a 640x360 picture between two black bars, thin lines, wide capitals, and nothing that looks like a toy.
Every place is a 3D scene with real light, sand and haze, photographed and then graded like film.

A menu of consoles needs one idea to belong here. In the Imperium thinking machines are forbidden, so the consoles are **relics**: colossal, worn, half buried, with a person beside each one for scale and a screen that has not quite gone out.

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
| Riders stand on the worm's back with hooks and ropes | The Arrakis Night boot screen, with the first moon behind the rider |
| Caladan is overcast, wet and green before the desert takes over | The Caladan theme: grey light, slate and sea |
| Carved friezes in the palace | App icons as signs cut in dark stone |

## Where things appear

| Element | Where |
|---|---|
| Shai-Hulud | Boot screens, Games card, charging animation |
| Relics | Console icons, carousel, console list, list headers |
| Paul Muad'Dib, hooded, seen from behind | Shutdown screen; with Chani under the moons, by night; as emperor, before a door of light, in New Arrakeen |
| Fremen walking a crest, or in single file under the cliffs | Saving screen, the page behind every list |
| Footprints not yet covered; the furrow a worm leaves; a stair between two walls | Recents |
| The two moons, over sand, a pass or the capital; the black sun | Favorites |
| Ornithopter; a Guild heighliner in New Arrakeen | Expert |
| A hall in Arrakeen; the mouth of a sietch; a hall lit from far above; a round door on Giedi Prime | Apps |
| Thumper; maker hooks; fires on a wet floor; a wall of fins on Giedi Prime | Settings |
| The worm; the arena; a crysknife; blades in training | Games |
| Ranks on a white square, guards on a ramp | Saving, on Giedi Prime and New Arrakeen |
| Household ships over the sea; a glowglobe | Boot screen and Settings, on Caladan |
| Water | Low battery is low water |

## How the pictures are made

1. [art/shots.py](../art/shots.py) and [art/places.py](../art/places.py) build each scene in Blender with code only. Dunes are a wind-shaped height field whose steep sides slide until no slope
   passes 33 degrees, the angle at which dry sand rests. Cloaks are simulated cloth in the wind ([art/people.py](../art/people.py)).
2. Cycles renders light, depth and position to an EXR file.
3. [art/develop.py](../art/develop.py) prints each negative in the look of its theme: haze by depth and height, airborne sand, shafts of light, sun, glow, film curve, vignette and grain.
4. The results are committed in [arrakis/plates](../arrakis/plates), so `build.py` does not need Blender.

The relics take another road. [arrakis/machines.py](../arrakis/machines.py) draws each console once, as a height map: how far every key, screen and edge
stands out. [art/relics.py](../art/relics.py) turns the map into a solid 24 m wide, wears its edges, settles dust on it and sinks it in the sand. The small
pictures in the list headers are carved from the same map. 26 more relics stand on the tiles of Expert mode only.

To redo them, with Blender 5.3 on the path:

```bash
blender -b --factory-startup -P art/people.py                        # cloth, once: about 4 minutes
blender -b --factory-startup -P art/shots.py -- boot field figure    # names from the file; --draft for a quick look; frames:0-23 for charging
python3 art/relics.py maps                                           # height maps of the consoles (needs Pillow)
blender -b --factory-startup -P art/relics.py -- sfc gb              # relics; without names, all 84
uv run --no-project --with OpenEXR --with numpy --with pillow python art/develop.py
```

## Screen

- **Cards** are stills. The focused one is taller, closer and fully lit, with a glow at its foot; the others wait at dusk. Each has a small sign above its name.
- **Tiles** in the grid are niches: dark above, lit from below, with bright corners on the chosen one.
- **The selected row** is a band of light that fades to the right from a bright edge. It is dark enough for pale text, so all five themes also work on stock Onion,
  which ignores the selected-text colour, and in RedOnion's own apps, which choose their text from the brightness of the bar.
- **Header and footer** are the black bars of a wide picture. Text on them never competes with the photograph.
- **Icons** in lists are thin lines.

## Type

| Font | Use |
|---|---|
| Arrakis Display | Titles, hints, counters, battery. Light, widely spaced capitals; the A has no crossbar |
| Arrakis Text | Games, settings, labels. Plain and quick to read |

Both come from Jost and are built by [tools/build_font.py](../tools/build_font.py). Vietnamese, Ukrainian and Belarusian letters are put together from Jost's own parts;
Greek comes from Didact Gothic, drawn a little heavier; Japanese, Chinese and Korean from Noto Sans, a little lighter, because dense characters look darker. All numerals are equally wide, so counters do not move.
The menu asks for bold in Settings and Apps and for italics in the hints, and fakes both. These fonts say that they already are, so they stay as drawn.

**Hierarchy:** title 24 px in capitals, content 26 px, labels 18 and 17 px (the most that lets "Game Boy Advance" fit), hints and battery 18 px. Nothing is smaller: the screen is 3.5 inches wide. Muted text is for detail, the accent colour only for "here".

The tests require 4.5:1 for all text, also the muted, measured against the brightest part of the background rather than its average.
The names on the home cards are measured against the photograph beneath them.

## Motion

The menu swaps pictures without a transition, so the *difference* between two pictures is the animation: a still lights up when it takes the focus.

The charging animation is the only real animation a theme controls: 24 frames of 80 ms, 360x360 on black, which takes 12 MB of memory instead of 28 MB.

| Theme | What moves |
|---|---|
| Arrakis | The throat brightens, the mouth breathes, the baleen sways, and 420 grains of sand run in |
| Arrakis Night | The first moon goes through its phases while the second goes once around it |
| Giedi Prime | The edge of the black sun flares |
| New Arrakeen | 2,600 grains of spice wind towards a heart that swells |
| Caladan | A drop falls; the rings of the last three are still travelling |

Everything follows one phase from 0 to 2π, or falls once per loop, so the last frame leads into the first.

## Sound

Each track is synthesised in [arrakis/audio.py](../arrakis/audio.py) from sine waves and noise. Voices, reeds and pipes are waves shaped by
formants, with late vibrato and breath; a choir is many of them, none quite in tune. Drums have the overtones of a real skin, and all share one hall whose high notes
die first. Nothing is sampled or transcribed. All five are at −22 LUFS, so changing theme does not change the volume. They are in stereo for headphones, with little
difference between the sides, because the Miyoo's one speaker adds them together. That speaker plays almost nothing below 200 Hz, so the bass is turned down and given
overtones instead: the ear hears the low note from those alone. What lies above 450 Hz is within 2.5 dB in all five.

Desert lines use the Hijaz scale, Caladan the Dorian, and they leave room, because menu music is heard for a minute, then again.

The navigation sounds last 85 ms and are quiet: they are heard hundreds of times.
