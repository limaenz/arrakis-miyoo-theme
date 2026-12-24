# Changelog

## 3.1.0

- **20 new scenes.** Arrakis Night, Giedi Prime and New Arrakeen no longer borrow pictures from Arrakis: two figures under the moons, a file of Fremen below the cliffs,
  the furrow of a worm, maker hooks, the mouth of a sietch, a balcony facing the black sun, ranks on a white square, fires on a wet floor, and more.
- **32 languages.** Greek, Vietnamese, Ukrainian, Belarusian, Japanese, Korean and Chinese menus had missing letters. The fonts now have them all.
- **Larger text** in titles, lists, hints and the battery, and muted text reads on the brightest part of every background.
- **Expert mode:** 76 tiles, one for each emulator, with 26 new relics, and matching pictures in the list headers.
- **Keyboard,** game counter and progress dot redrawn; they were still the system's own.
- Every app has its own sign. The one for Apps on the home screen is clear at its size.
- **Music** balanced for the Miyoo's small speaker: less bass that it cannot play, and nearly the same strength in all five themes.
- `use_my_music.py` no longer writes silence when `--start` lies past the end or the track is short, works while the device is muted, and keeps stereo.
- The validator finds damaged icons, posters and previews, small or pale text, and names the languages that a font cannot write.
- `SHA256SUMS` uses the names that GitHub gives the files, so `sha256sum -c SHA256SUMS` works.

## 3.0.0

- **Consoles are relics.** Every console is now its own 3D model: a colossal machine half buried in the sand, with a person beside it. 45 shapes instead of 16.
- **Carousel and console list artwork**, which RedOnion reads from a theme's `consoles` folder: 58 posters in each theme.
- New theme: **Caladan**, mist and a grey sea, with its own scenes, music and animation.
- A charging animation for each theme: sand running into the worm, two moons, an eclipse, a spice vortex, a drop in dark water.
- New scenes: a rider on a worm under the moon, the emperor before a door of light, a crysknife, a heighliner. The worm on the boot screen has a body.
- All music written again, now in stereo: choir, reed, plucked strings, drums with the overtones of real skins, and a hall around them.
- Letters are as thin as they were drawn. The menu no longer thickens or slants them.
- Cards, selection, tiles, header, footer and app icons redrawn.
- Edition files: `charging` also takes `moons`, `spice` and `rings`; `music` also takes `tides`.

## 2.0.0

A new look, closer to the films. The flat drawings are gone.

- Every place is now a rendered 3D scene: simulated dunes and cloaks, low sun, haze and film grain. Sources in `art/`.
- New theme: New Arrakeen, with its own music.
- All four themes now work on stock Onion too.
- Interface: photographs as home cards, wide black bars, a fading selection band, thin line icons, lighter and wider lettering.
- Console and app icons are bas-relief in stone.
- Edition files: `plates` replaces `scene`, `stone` replaces four landscape colours, and `stock_onion` is gone. Editions made for 1.0 need these changes.
- Fixed: long console names were cut in the grid.
- Guide and validator: the zip does not need the name of the folder inside it. The published themes are unchanged.

## 1.0.0

First release: Arrakis, Arrakis Night and Giedi Prime, the generator, the validator, the PC preview and the theme-making guide.
Tested on a PC with RedOnion 4.6.1's menu code. Not yet tried on a device.
