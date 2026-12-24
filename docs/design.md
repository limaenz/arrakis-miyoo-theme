# Design notes

## Idea

The screen is a frame of a film: a 640x360 picture between two black bars, thin lines, wide capitals, and nothing that looks like a toy.
In Arrakis, diffuse light picks out the edges of dark fabric, windblown sand and stone. The other editions use 3D scenes with simulated light, sand and haze.

A menu of consoles needs one idea to belong here. In the Imperium thinking machines are forbidden, so the consoles are **relics**: colossal, worn, half buried, with a person beside each one for scale and a screen that has not quite gone out.

## What was taken from the films

The films informed the lighting, scale and silhouettes. The theme contains no film stills, logos, actors' likenesses or soundtrack recordings.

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
| A traveller in front of the sun, a worm's furrow or a stair between two walls | Recents |
| The two moons, over sand, a pass or the capital; the black sun | Favorites |
| Ornithopter; a Guild heighliner in New Arrakeen | Expert |
| A hall in Arrakeen; the mouth of a sietch; a hall lit from far above; a round door on Giedi Prime | Apps |
| Thumper; maker hooks; fires on a wet floor; a wall of fins on Giedi Prime | Settings |
| The worm; the arena; a crysknife; blades in training | Games |
| Ranks on a white square, guards on a ramp | Saving, on Giedi Prime and New Arrakeen |
| Household ships over the sea; a glowglobe | Boot screen and Settings, on Caladan |
| Water | Low battery is low water |

## How the pictures are made

The [Arrakis illustrations](../arrakis/plates/arrakis) were generated with OpenAI ImageGen. Two contact sheets supplied six vertical portraits
and four landscapes for boot, shutdown, saving and lists.
An ordinary run of `art/develop.py` preserves these illustrations. Explicitly naming an Arrakis shot, such as `arrakis boot`, replaces it with the old Blender render if the negative exists.

The other editions, the relics and the moving worm use the Blender workflow below.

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

- **Home** keeps the wordmark inside the 60 px header. Each Arrakis portrait grows from 134×236 to 144×274 px on focus. A sand-coloured frame and diamond mark the active card. The photograph fades to charcoal behind the icon and both lines of the native label, which stay in place as the frame grows.
- **Tiles** in the grid are niches: dark above, lit from below, with bright corners on the chosen one.
- **The selected row** is a band of light that fades to the right from a bright edge. It is dark enough for pale text, so all five themes also work on stock Onion,
  which ignores the selected-text colour, and in RedOnion's own apps, which choose their text from the brightness of the bar.
- **Header and footer** are the black bars of a wide picture. Text on them never competes with the photograph.
- **Icons** in lists are thin lines.

## Type

The 58 Arrakis carousel titles, boot screen and home signature use [custom strokes](../arrakis/inscriptions.py). The open bowls, arch of the N and three horizontal strokes of the E echo the film lettering. The title is centred by its visible edges above a small crescent. On the relic itself, the same strokes sit closer together and carry more weight. Blender renders them into the glass or stone before the camera projects the scene. All lettering is baked into the images, so the menu needs no extra font or drawing pass.

| Font | Use |
|---|---|
| Arrakis Display | Titles, hints, counters, battery. Light, widely spaced capitals; the A has no crossbar |
| Arrakis Text | Games, settings, labels. Plain and quick to read |

Both come from Jost and are built by [tools/build_font.py](../tools/build_font.py). Vietnamese, Ukrainian and Belarusian letters are put together from Jost's own parts;
Greek comes from Didact Gothic, drawn a little heavier; Japanese, Chinese and Korean from Noto Sans, a little lighter, because dense characters look darker. All numerals are equally wide, so counters do not move.
The menu asks for bold in Settings and Apps and for italics in the hints, and fakes both. These fonts say that they already are, so they stay as drawn.

**Hierarchy** uses a 24 px uppercase title, 26 px content, 17 px grid labels and 18 px hints and battery text. At 17 px, “Game Boy Advance” clears both sides of the selected tile. Muted text is for detail, the accent colour only for “here”.

The tests require 4.5:1 for all text, also the muted, measured against the brightest part of the background rather than its average.
The names on the home cards are measured against the photograph beneath them.

## Motion

The menu swaps pictures without a transition, so the *difference* between two pictures is the animation: a still lights up when it takes the focus.

The theme controls the 24 frames of the charging animation. Arrakis uses 320×320 indexed PNGs with one shared palette of charcoal, stone and pale sand and a 60 ms delay.
Its loop lasts 1.44 seconds. The indices occupy 2.34 MiB when decoded as 8-bit SDL surfaces, or 9.38 MiB if expanded to 32 bits.
The four other editions use 360×360 frames at 80 ms. The optional carousel preset is a separate MainUI preference.

| Theme | What moves |
|---|---|
| Arrakis | Light gathers behind a charging bolt and travels out along the baleen while 720 grains of sand spiral in and two highlights circle the rim |
| Arrakis Night | The first moon goes through its phases while the second goes once around it |
| Giedi Prime | The edge of the black sun flares |
| New Arrakeen | 2,600 grains of spice wind towards a heart that swells |
| Caladan | A drop falls; the rings of the last three are still travelling |

Everything follows one phase from 0 to 2π, or falls once per loop, so the last frame leads into the first.

## Sound

Arrakis uses two original recordings generated with OpenAI Sound. [Sea of Sand](../arrakis/sound/sea-of-sand.mp3) is a 63-second instrumental with
linked stereo gain control, equalisation for a small speaker and fades on both ends. The [latch](../arrakis/sound/latch.wav) is a 100 ms mono cut of a mechanical click.
The builder copies both mastered files without re-encoding. Select `caravan` and `thumper` in the edition JSON for the earlier sound.

The remaining tracks are synthesised in [arrakis/audio.py](../arrakis/audio.py) from sine waves and noise. Voices, reeds and pipes are waves shaped by
formants, with late vibrato and breath; a choir is many of them, none quite in tune. Drums have the overtones of a real skin, and all share one hall whose high notes
die first. Nothing is sampled or transcribed. All five are at −22 LUFS, so changing theme does not change the volume. They are in stereo for headphones, with little
difference between the sides, because the Miyoo's one speaker adds them together. That speaker plays almost nothing below 200 Hz, so the bass is turned down and given
overtones instead: the ear hears the low note from those alone. What lies above 450 Hz is within 2.5 dB in all five.

Desert lines use the Hijaz scale, Caladan the Dorian, and they leave room, because menu music is heard for a minute, then again.

The other navigation sounds last 85 ms.
