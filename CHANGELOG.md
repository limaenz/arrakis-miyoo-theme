# Changelog

## 3.4.0

- Two new relics: the three-pronged Nintendo 64 controller and, for EasyRPG, a sword driven into the sand. Both come with their poster, icon, list picture and header in every edition.
- The titles of the NES, Super Nintendo and Sega CD now read NES, SNES and SCD.
- `extras/mainui` has a patch and build for Open MainUI 1.2.1 that shortens a carousel move from 180 to 130 ms on a Miyoo Mini Plus.
- `extras/mixer` is a small volume and motion app for a home-made edition with your own music.
- Versions 3.2.0 and 3.3.0 were not published on their own: this release includes both.

## 3.3.0

- Context menu highlights now leave a 5 px margin on all sides. Long console names fit inside the selected tile, and the last row in Expert, Settings and Apps clears the footer.
- `tools/preview.sh` accepts `--edges` to capture 19 selection and boundary cases in MainUI.
- Six tall cards frame a traveller, two moons, a sandworm, an ornithopter, a monumental doorway and a thumper. The focused card grows around a fixed label and gains a pale border and diamond.
- The console grid, carousel and Expert tiles use muted stone tones. Dust softens the light on the new boot, shutdown and saving screens.
- Arrakis now uses custom lettering for all 58 carousel titles and the inscriptions on the machines. A small crescent marks the centre of each title.
- The same lettering appears at startup and in the home header. A moving glint traces the charging ring. Settings, context menus, empty lists and the brightness gauge use the sand palette.
- The gallery now shows 39 views including the display controls, Wi-Fi, search input, confirmation dialogs and the optional compact list.
- Arrakis uses a shared 256-colour palette for its 24 charging frames and a 60 ms frame delay. The optional Games carousel slides in 100 ms.
- `tools/preview.sh` now accepts `--gallery` to build an offline English preview with menu audio, the six focus states, native carousel captures and reduced motion.

## 3.2.0

- Arrakis has six new home illustrations, a sunset emblem and four desert landscapes. A larger gold frame and diamond show focus even with the sound off.
- The list background keeps the brightest ridges on the right. The low-water warning now includes a nearly empty battery.
- A wave of amber light travels against the falling sand in the 24-frame charging loop.
- Arrakis includes the original 63-second instrumental *Sea of Sand* and a 100 ms latch click. The previous `caravan` and `thumper` choices remain available.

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
