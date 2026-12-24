# Design notes

## Idea

A place in three states: the desert at dusk, the same desert under two moons, and the enemy's world without colour. The sources are Frank Herbert's
descriptions and the restraint of the recent films: few elements, large shapes, one accent colour. Characters are drawn from the books, not from actors.

| Element | Where it appears |
|---|---|
| Shai-Hulud | Boot screen, Games card, both desert charging animations |
| Paul Muad'Dib, hooded, with the blue eyes of the spice | Shutdown screen, games without a cover |
| Fremen on the ridge, one with a crysknife, others in the sandwalk | Boot, background, saving screen |
| Muad'Dib, the desert mouse | On the larger moon; Kids mode icon |
| Hawk of House Atreides | Top left of the home screen |
| Spice, as a honeycomb | Apps |
| Ornithopter | Expert; in the sky on the boot screen |
| Water | Low battery is low water; the click of Arrakis Night is a drop |
| Thumper | The click of Arrakis |

## Shapes

Cards, keys and tiles are doors with two cut corners. Badges are hexagons. The selection bar is a blade: a bright hilt on the left, a cut point on the right.
Three shapes, used everywhere, are what make separate screens look like one system.

## Type

| Font | Use | Why |
|---|---|---|
| Arrakis Display | Titles, hints, counters, battery | Wide capitals with a knife cut through the round letters. Says where you are |
| Arrakis Text | Games, settings, labels | Plain and quick to read. Says what you can choose |

Both come from Jost and are built by [tools/build_font.py](../tools/build_font.py). The A has no crossbar, like a dune. The zero has an eye.
All numerals are equally wide, so counters do not move. The 8 has no cut, because a cut 8 looked like an S at small sizes.
Arrakis Text is a medium weight because the menu itself thickens it in Settings and Apps.

**Hierarchy:** title 25 px in capitals, content 24 px, labels 20 and 16 px, hints and battery 17 px. Muted text is for detail, the accent colour only for "here".

## Colour

One dark ground, one warm or cold selection colour and one accent. The tests require 4.5:1 for text to read and 3:1 for secondary text, measured against
the brightest part of the background rather than its average.

RedOnion's own apps ignore the theme's selected-text colour and choose from the brightness of the bar. The first Arrakis bar was a darker orange and
those apps would have shown pale text at 1.8:1. The bar was lightened until they choose dark text.

## Motion

The menu swaps pictures without a transition, so the *difference* between two pictures is the animation. The focused card is taller, filled with
spice, has higher sand and a larger glyph. The eye reads that as a door rising.

The charging animation is the only real animation a theme controls:

- 24 frames of 80 ms: a loop of about 2 seconds.
- Everything is a function of one phase from 0 to 2π, so the last frame leads into the first. Each ring of teeth turns by exactly one tooth per loop.
- Frames are 360x360 on black. That takes 12 MB of memory; full-screen frames would take 28 MB.

## Sound

Each track is synthesised in [arrakis/audio.py](../arrakis/audio.py) from sine waves and noise: a throat-singing drone, frame drums, a sung line built
from vowel formants, struck metal, drops. Nothing is sampled or transcribed. All three are at −22 LUFS, so changing theme does not change the volume.
Lines use the Hijaz scale and leave room, because menu music is heard for a minute, then again.

The navigation sounds last 85 ms and are quiet: they are heard hundreds of times.
