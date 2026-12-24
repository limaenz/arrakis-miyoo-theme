# How to create a theme for the Miyoo Mini Plus

Checked in December 2026 against **RedOnion 4.6.1** (menu: Open MainUI 1.2.1) and **Onion 4.3.1-1**, by reading their source and by running the
menu on a PC. What only a device can show is listed at the [end](#not-confirmed-on-a-device).

- [The essentials](#the-essentials)
- [Quick start](#quick-start)
- [Onion and RedOnion](#onion-and-redonion)
- [Files](#files)
- [config.json](#configjson)
- [Pictures](#pictures)
- [Console pictures](#console-pictures)
- [Backgrounds](#backgrounds)
- [The light selection bar](#the-light-selection-bar)
- [Events](#events)
- [Motion](#motion)
- [Effects and polish](#effects-and-polish)
- [Sound](#sound)
- [Performance](#performance)
- [Safety](#safety)
- [Options that belong to the user](#options-that-belong-to-the-user)
- [Install and publish](#install-and-publish)
- [Common mistakes](#common-mistakes)
- [Other projects worth knowing](#other-projects-worth-knowing)
- [Sources](#sources)

## The essentials

1. A theme is a folder with a `config.json`, PNG pictures in `skin/`, sounds in `sound/` and, if you like, icons in `icons/`. There is no code in it.
2. **A theme cannot animate the menu.** It controls one animation, frame by frame: the charging screen. The carousel's slide, scrolling titles and video previews exist, but they are the user's options.
3. **Music must be a 48000 Hz MP3.** At 44100 Hz it plays about 9% too fast.
4. RedOnion reads options that stock Onion ignores. A theme that depends on them can be unreadable on Onion.
5. A missing picture does not break a theme: the system's own appears instead.

## Quick start

With this repository:

```bash
cp editions/arrakis.json editions/my-theme.json     # change "name", "wordmark" and the colours
python3 build.py my-theme --author "Your Name"
python3 tools/validate.py "dist/My Theme by Your Name.zip"
tools/preview.sh "dist/My Theme by Your Name" out
```

1. **Say the idea in one sentence**, then choose the colours: background, panel, text, muted text, selection and accent.
2. **Change only the colours first** and look at the preview. That already gives a different theme.
3. **Then change shapes:** glyphs in [glyphs.py](../arrakis/glyphs.py), cards and bars in [skin.py](../arrakis/skin.py), photographs in [plates](../arrakis/plates).
4. **Then sound:** [audio.py](../arrakis/audio.py), or your own files.
5. **Look at all 15 screens.** Problems are rarely on the home screen: check the dialog, the context menu, ten rows, the cover, Expert mode and a language with long words.
6. **Validate, pack and try it on a device.**

An edition file accepts:

| Key | Values |
|---|---|
| `name`, `description`, `wordmark` | Text; `wordmark` is the lettering on the boot and home screens, two words at most |
| `plates` | The set of photographs: `arrakis`, `night`, `giedi-prime`, `new-arrakeen`, `caladan`, or a folder you add to `arrakis/plates` |
| `charging` | `worm` (needs `charging00` to `charging23` in the plates), `moons`, `eclipse`, `spice`, `rings` |
| `music` | `sea-of-sand`, `caravan`, `moons`, `foundry`, `throne`, `tides` |
| `click` | `latch`, `thumper`, `drop`, `anvil` |
| `background_level` | Optional: brightness of the lightest part of the page behind the lists, 0 to 255; 68 if absent |
| `colors` | 14 colours as `#RRGGBB` |

To work with pictures instead of code, start from the official [Blueprint](https://github.com/OnionUI/Themes/tree/main/themes/Blueprint%20by%20Aemiii91).

## Onion and RedOnion

| Feature | Onion 4.3.1-1 | RedOnion 4.6.1 |
|---|---|---|
| Menu | Miyoo's MainUI, closed source | Open MainUI 1.2.1, open source |
| Selected text colour (`list.selectedcolor`) | Ignored, except in one row of the Wi-Fi screen | Used by the menu; RedOnion's apps choose their own |
| Left header, modern dialog, compact icons | No | Yes |
| Selection bar for each row count (`bg-list-s_N.png`) | No | Yes, 6 to 20 rows |
| Consoles as a carousel or a list | No | Yes, chosen by the user |
| `consoles/` and `system/` folders | No | Yes |
| Accent colours and styles | No | 15 colours and 7 styles, with Silky RedOnion only |

RedOnion's source tree also holds an older `THEMES.md`, which says `list.selectedcolor` does nothing. The menu it installs is 1.2.1, where it works.
Follow [the guide for 1.2.1](https://github.com/robcodedev/onionos-mainui-opensource/blob/v1.2.1/docs/THEMES.md).

## Files

```text
Theme Name by Author/
├── config.json
├── preview.png            480x360, taken from the home screen
├── MyFont.ttf             optional, with its licence
├── skin/
│   ├── background.png …   the menu's pictures
│   ├── header/            20x20, RedOnion only
│   └── extra/             boot, shutdown, charging, brightness, GameSwitcher
├── sound/
│   ├── bgm.mp3
│   └── change.wav
├── icons/                 gba.png, sfc.png…; app/ for apps
├── consoles/              carousel pictures, RedOnion only
└── system/                pictures for the system's apps, RedOnion only
```

Each picture is looked for in `Saves/CurrentProfile/theme/skin/`, then in the theme, then in the system.

## config.json

Colours are always `#RRGGBB`. [config.py](../arrakis/config.py) writes a complete example.

**On both systems**

| Key | What it does |
|---|---|
| `name`, `author`, `description` | Shown in the Themes app; 255 bytes each |
| `title.font/size/color` | Screen titles |
| `hint.font/size/color` | Footer hints, always drawn in italics |
| `currentpage.color`, `total.color` | The counter in the footer |
| `grid.font`, `grid1x4`, `grid3x4` | Label font, with sizes for the home and Games screens and for Expert |
| `grid.color`, `grid.selectedcolor` | Label colours |
| `list.font/size/color` | Games, Settings and Apps |
| `batteryPercentage` | `visible`, `font`, `size`, `color`, `offsetX`, `offsetY`, `textAlign`, `fixed` |
| `hideLabels.icons`, `hideLabels.hints` | Hide the home labels or the hints |

Keep every size at 16 or more: the screen is 3.5 inches wide.

**On RedOnion only**

| Key | Values | What it does |
|---|---|---|
| `list.selectedcolor` | colour | Text of the selected row |
| `list.valuecolor` | colour | Values of the other rows in Settings |
| `list.arrows` | `selected`, `all` | Arrows on the selected row only |
| `list.settingsicons` | `compact`, `classic` | Smaller icons in Settings |
| `title.align` | `left`, `center` | Header at the left, with a picture and the page before |
| `gamelist.bold` | `true`, `false` | Weight of the text in game lists |
| `gamelist.iconleftmargin` | 0 to 300 | Left margin of game lists |
| `gamelist.searchcolor` | colour | The part of a name that matches a search |
| `dialog` | `style: "modern"`, colours, `overlayopacity` 0 to 100 | Dialogs drawn without a picture |
| `keyboard.color` | colour | Text in the field, for a dark `input.png` |

**Fonts already on the card**, used as `/mnt/SDCARD/miyoo/app/FILE`:

| Font | Accented letters |
|---|---|
| `Exo-2-Bold-Italic_Universal.ttf`, `Exo-2-Bold-Italic.ttf` | Yes |
| `Helvetica-Neue-2.ttf`, `HENB.TTF` | Yes |
| `wqy-microhei.ttc`, `MicrosoftYaHeiGB.ttf` | Yes, and Chinese |
| `BPreplayBold.otf` | **No**: "Español" appears as "Espa ol" |
| `AdobeBlank.ttc` | Empty on purpose, to hide text |

- Avoid variable fonts, because the device cannot choose their weight. Make a fixed one with `fonttools varLib.instancer`.
- The menu fakes bold in Settings, Apps and context menus, and italics in the hints: it smears and slants the letters. A font that says it already is bold and italic
  is left alone. Set bits 0 and 5 of `fsSelection` in its `OS/2` table and bits 0 and 1 of `macStyle` in `head` ([example](../tools/build_font.py)). Checked on a PC with SDL_ttf 2.0.10.1, the version in the card's `miyoo/lib`.

## Pictures

The screen is 640x480: title from y 0 to 59, list from 60 to 419, footer from 420 to 479. Pictures of another size are usually cut, not moved.

| File in `skin/` | Size | Notes |
|---|---|---|
| `background` | 640x480 | **Stored upside down** (rotated 180°) |
| `bg-title`, `tips-bar-bg` | 640x60 | Header and footer |
| `miyoo-topbar` | 148x42 | Logo of the home screen |
| `ic-{recent,favorite,game,retroarch,app,setting}-{n,f}` | 156x328 | Home cards: `n` normal, `f` focused. The label is centred near y 285 of the screen, 136 px wide |
| `dot-a`, `dot-n` | 24x14 | Page dots |
| `bg-list-s`, `bg-list-l` | 640x60, 640x90 | Selection bar: games and apps |
| `bg-list-s_N` | 640 x (360 ÷ N) | Bar for N rows, RedOnion only |
| `bg-game-item-n`, `-f` | 154x170 | Cell of the console grid |
| `bg-ra-list-item` | 214x120 | Selection in Expert |
| `bg-pop-menu-1` to `-6` | 385 x (60N) | Context menu with N rows and a 2 px frame |
| `bg-list-popup-s` | 385x60 | RedOnion draws the selection over the panel at x = 0, y = 60 × row (starting at zero). Keep 5 px transparent on all sides. |
| `pop-bg` | 640x330 | Classic dialog |
| `preview-bg` | 250x420 | Behind the cover |
| `icon-A-54`, `icon-B-54` | **32x32** | Despite the "54" |
| `power-0%-icon` … `power-full-icon`, `ic-power-charge-100%` | 88x48 | Battery |
| `icon-wifi-signal-01` to `-04` | 46x46 | |
| `icon-folder`, `icon-game` | 60x60, 1x60 | |
| Settings icons | 48x48 | `icon-Shutdown`, `icon-brightness-48`, `sound-icon`, `icon-setting-wifi`, `icon-sleep-48`, `color`, `icon-theme`, `fixit`, `icon-language-48`, `icon-device-info-48` |
| `header/*`, `header-badge` | **20x20**, **32x32** | Any other size is ignored |
| `header/consoles/<folder>` | **32x32** | Named after the folder in `Emu`, in lower case |
| `bg-btn-01-*`, `bg-btn-02-*`, `input` | 52x52, 112x52, 592x52 | Keyboard |
| `icon-shift`, `icon-shift-active`, `icon-abc`, `icon-character` | 22x20, 22x20, 36x36, 32x32 | Keys: capitals off and on, letters, symbols |
| `icon-OK`, `icon-space`, `icon-delete` | 54x26, 36x8, 32x32 | Keys. The drawing of the first two sits at the right of the picture: the menu moves them left |
| `icon-L2`, `icon-R2`, `icon-y` | 24x24 | Small signs on the keys that a button also presses |
| `list-num`, `num-bg` | 90x14, 44x24 | The digits 0 to 9, each 9 px wide, and the plate behind a counter |
| `header/consoles/expert/<folder>` | 32x32 | Header of a list in Expert mode; the folder's name in `RApp`, in lower case |
| `extra/bootScreen`, `Screen_Off`, `Screen_Off_Save`, `lowBat` | 640x480 | See [Events](#events) |
| `extra/lum0` to `lum10` | 40x369 | Brightness bar |
| `extra/gs-top-bar`, `gs-bottom-bar` | 640x40 | GameSwitcher; without them it uses the header and footer |
| `extra/toggle-on`, `-off` | 68x48 | Switches in Tweaks |

**Icons:** consoles 120x130 in `icons/`, apps 74x74 in `icons/app/`. In the grid the console's name is written over the last 25 rows or so of the icon,
so keep the drawing above them. Expert mode shows 192x72 tiles from
`icons/rapp/`; the names are those in each `RApp/*/config.json`, and the ones you leave out keep the system's coloured logos. Without an `icons` folder, applying the theme with icons enabled brings back the default ones.

## Console pictures

RedOnion only. They appear when the user chooses the carousel or the list for the consoles.

| File | Size | Notes |
|---|---|---|
| `consoles/<folder>.png` | 196x260 here; at most 560x260 | Named after the folder in `Emu`, in lower case. `_default.png` for the rest |
| `consoles/small-src/<folder>.png` | Square, 96 to 128 | Masters for the list's small pictures. RedOnion makes the final sizes |
| `consoles/small/` | | **Never include it.** RedOnion generates it |

- The menu shrinks a picture by picking pixels, which looks rough, and never enlarges one. At 196x260 it is drawn as it is in the carousel, name and count included, and in the list.
- The neighbours are drawn at 70% of the size and 50% of the opacity, unless the user changes it.

## Backgrounds

- One still picture is used on every page. There are no moving, per-page or GIF backgrounds.
- Remember to rotate it 180°.
- Design it dim. Check text against its **brightest** part, not its average: a pale moon behind one row is enough to hide a name.
- Smooth dark gradients show bands. A 4x4 ordered dither hides them and still compresses well; random noise does not.
- Put interest at the lower right, which short game names leave free.

## The light selection bar

This is the most common trap in modern themes.

- **Text:** set a dark `list.selectedcolor`.
- **Icons:** the menu draws the same icon on normal and selected rows. A white icon vanishes on a light bar, so give each icon a badge of its own.
- **RedOnion's apps** do not read `list.selectedcolor`. They use `list.color` if its brightness differs from the bar's by 50 or more, and otherwise choose dark or light text. A bar of medium brightness can end up with poor contrast. The validator works this out.
- **Stock Onion** uses `list.color` on the selected row. For both systems, use a dark bar.

## Events

What the system shows or plays when something happens:

| Event | What you supply |
|---|---|
| Boot | `extra/bootScreen` |
| Shutdown | `extra/Screen_Off` |
| Saving before shutdown | `extra/Screen_Off_Save` |
| Low battery | `extra/lowBat` |
| Charging while off | `extra/chargingState0` to `23` and `chargingState.json` |
| Brightness change | `extra/lum0` to `lum10` |
| Focus change | The `-f` pictures and `sound/change.wav` |
| Switch turned on or off | `extra/toggle-on`, `toggle-off` |
| Dialog or context menu | `dialog` in the config, `pop-bg`, `bg-pop-menu-N` |

## Motion

| Movement | Who controls it | Limits |
|---|---|---|
| **Charging animation** | The theme | 24 PNGs |
| Carousel slide | The user | 80 to 500 ms, normally 180; 25 frames a second at most |
| Scrolling of long titles | The user | A step every 40 ms |
| Video preview in the list | The user | Up to 1280x720, silent |
| Background, cards, page changes | Nobody | Not possible |

**Charging animation**

- The time between frames is in `extra/chargingState.json`: `{"frame_delay": 80}`. The least is 15 ms.
- On the Mini Plus it lasts **15 seconds** without a button press; then the device turns off. Make a loop of 2 to 3 seconds.
- `chargingState0.png` is required. Without it the others are ignored.
- To close the loop, make everything a periodic function: frame *k* has the phase `2π·k/24`. Whatever turns must turn by a whole tooth or spoke.
- **Frames can be smaller than the screen.** They are centred on black, and all stay in memory: 24 frames take 28 MB at 640x480 and 12 MB at 360x360.

**Movement without animation:** the change between the `-n` and `-f` cards is instant, so make them differ in height, colour and drawing. The eye supplies the movement.

## Effects and polish

- **Glow and shadow:** paint them into the PNG. The `-f` card has room for a soft edge of about 10 px.
- **Smooth edges:** draw at four times the size and reduce.
- **One family of shapes:** choose two or three and use them for cards, bars, keys and dialogs.
- **A mark on the selection:** a thin accent line on the bar helps those who do not see the colour difference.
- **Numerals of equal width:** counters and the battery percentage stop shifting.
- **Clean transparent pixels:** set the hidden colour to zero to make files smaller.
- **Test ugly data:** a very long name, accents, ten rows, a console without a cover.

## Sound

| | `sound/bgm.mp3` | `sound/change.wav` |
|---|---|---|
| Use | Menu music, repeating | Each move |
| Format | MP3, **48000 Hz** | 16-bit PCM WAV; other rates are converted |
| Suggestion | 96 to 112 kbps, 40 to 90 s, up to 1 MB; in stereo, check that it still sounds right in mono | 50 to 120 ms, quiet |
| If absent | Silence | The default sound |

- **Volume:** both follow Menu sound (0 to 20). There is no separate volume, so balance the two files.
- **Loop:** an MP3 adds a short gap when it repeats. Start and end in silence, or a sustained sound will stumble.
- **Speaker:** it is tiny. It plays almost nothing below 200 Hz. Leave out what is below 90 Hz, give low notes some overtones, and compare tracks by what lies above 450 Hz.
- **Convert:** `ffmpeg -i music.wav -ar 48000 -ac 1 -b:a 96k -map_metadata -1 bgm.mp3`
- **Rights:** use your own music or music with a free licence. The official repository removes themes when an owner complains. For a track you own, on your own card, there is [use_my_music.py](../tools/use_my_music.py).

Of the 118 readable `bgm.mp3` files in the official collection, 44 are at 44100 Hz and play too fast.

## Performance

[Limits of RedOnion's menu](https://github.com/robcodedev/onionos-mainui-opensource/blob/v1.2.1/docs/RESOURCE_LIMITS.md):

| What | Limit |
|---|---|
| Each picture | 2000x2000 px and 16 MB |
| The theme's pictures in memory | 32 MB |
| Menu and console icons | 24 MB |
| Each font | 64 MB |

What goes over a limit is not shown. A picture costs `width × height × 4` bytes in memory, whatever the size of its file. In order of benefit:

1. Make the charging frames smaller.
2. Cut empty margins.
3. Keep the music small. It is what most inflates themes: the largest in the collection is 33 MB.
4. Use one or two small fonts, or the card's.

No theme option I found in the source changes the processor speed or the battery life directly.

## Safety

A theme should be plain data. Two things deserve care when you install someone else's:

- **`system/`:** when a theme is applied, RedOnion copies everything in this folder over the card's own files, whatever the type. It is meant for pictures, but a script placed there would replace a system script. The validator refuses anything there that is not a picture.
- **The zip:** entries with `..`, absolute paths or links can point outside the folder. The validator checks before unpacking.

```bash
python3 tools/validate.py "Some Theme by Someone.zip"
```

## Options that belong to the user

| What | Where |
|---|---|
| Accent colour and style | Tweaks → Look (pictures change with Silky RedOnion only) |
| Battery, labels, hints, music | Tweaks → Theme tweaks |
| Replace one picture in any theme | `Saves/CurrentProfile/theme/skin/` |
| Replace one setting in any theme | `Saves/CurrentProfile/theme/config.json` |
| Carousel, list or grid | `.tmp_update/config/console-view.json` |
| Rounded covers, their width and place | `.tmp_update/config/preview.json` |
| Rows, 6 to 20 | `.tmp_update/config/.romListRows` |

A slow, smooth carousel suits these themes:

```json
{ "games": "carousel",
  "carousel": { "animation": "slide", "easing": "smooth", "duration_ms": 220, "opacity_unselected": 0.4 } }
```

A picture forgotten in `Saves/CurrentProfile/theme/skin/` wins over **every** theme. If something never changes, look there or use **Reset theme tweaks**.

## Install and publish

**Install:** copy the zip to `Themes/`, then apply it in **Apps → Themes**. The system reads the theme's name from the folder inside, so the zip may have another name, and one zip may hold several themes. It deletes the zip from the card after unpacking it.

**Publish:** the official repository asks for `[NAME] by [AUTHOR].zip`, a 480x360 `preview.png`, separate `name` and `author`, and 48000 Hz music.
See its [contribution guide](https://github.com/OnionUI/Themes/blob/main/CONTRIBUTING.md). It had no commits between March 2025 and December 2026, so a release in your own repository is faster.

## Common mistakes

| What you see | Likely cause |
|---|---|
| Background upside down | `background.png` was not rotated 180° |
| Music too fast | MP3 at 44100 Hz |
| No music and no clicks | Menu sound is 0 |
| Only the music is missing | **Mute background music** is on |
| Missing letters | A font without accents |
| Selected row unreadable | Light bar without `list.selectedcolor`, or a RedOnion theme on stock Onion |
| No picture in the header | Not exactly 20x20 or 32x32 |
| Theme not in the list | `config.json` at the top of the zip instead of inside a folder |
| Console names over the icons | The drawing reaches the bottom of the 120x130 icon |

## Other projects worth knowing

| Project | What it offers |
|---|---|
| [OnionUI/Themes](https://github.com/OnionUI/Themes) | The official collection, 249 theme configurations: 121 with music, 102 with icons, 181 with a charging animation. Median size 2.8 MB |
| [Remixed themes](https://github.com/OnionUI/Themes/blob/main/generated/remixed/index.md) | 15 variations: an easy way to start, crediting both authors |
| [Icon packs](https://github.com/OnionUI/Themes/blob/main/generated/icons_standalone/index.md) | 9 packs that go with any theme |
| [antonio-mendes/onion-themes](https://github.com/antonio-mendes/onion-themes) | Four themes generated by a Python script, with clear licences. The process that inspired this repository; no code or art was reused |
| [shyboytm/gamepal-dark-onion-os](https://github.com/shyboytm/gamepal-dark-onion-os) | A restrained dark theme with good type. It declares no licence: look, do not copy |
| [y-muller/OnionOS-Themes](https://github.com/y-muller/OnionOS-Themes) | A copy of the official collection from May 2023 |

## Not confirmed on a device

Installation through the Themes app, music volume and loop, smoothness of the charging animation, the look of Tweaks and GameSwitcher, real screen colours, and
the effect on speed and battery. If you test any of these, please [open an issue](https://github.com/limaenz/arrakis-miyoo-theme/issues).

## Sources

- Installing a theme: [installTheme.h](https://github.com/Amiga500/Onion/blob/RedOnion-v4.6.1-20261223-1d70a6f8/src/themeSwitcher/installTheme.h)
- Unpacking a zip: [themes_extract_previews.sh](https://github.com/Amiga500/Onion/blob/RedOnion-v4.6.1-20261223-1d70a6f8/src/themeSwitcher/script/themes_extract_previews.sh)
- Finding pictures: [image_path.h](https://github.com/Amiga500/Onion/blob/RedOnion-v4.6.1-20261223-1d70a6f8/src/common/theme/image_path.h)
- Applying icons: [apply_icons.h](https://github.com/Amiga500/Onion/blob/RedOnion-v4.6.1-20261223-1d70a6f8/src/common/utils/apply_icons.h)
- Charging animation: [chargingState.c](https://github.com/Amiga500/Onion/blob/RedOnion-v4.6.1-20261223-1d70a6f8/src/chargingState/chargingState.c#L38)
- Menu sound: [audio.c](https://github.com/robcodedev/onionos-mainui-opensource/blob/v1.2.1/src/platform/audio.c#L164-L175)
- Selected text in apps: [unified.h](https://github.com/Amiga500/Onion/blob/RedOnion-v4.6.1-20261223-1d70a6f8/src/common/theme/render/unified.h#L311)
- The `system` folder: [system_skin.sh](https://github.com/Amiga500/Onion/blob/RedOnion-v4.6.1-20261223-1d70a6f8/static/build/.tmp_update/script/system_skin.sh)
- Accent colours: [accent_color.sh](https://github.com/Amiga500/Onion/blob/RedOnion-v4.6.1-20261223-1d70a6f8/static/build/.tmp_update/script/accent_color.sh)
- Stock config: [config.h](https://github.com/OnionUI/Onion/blob/v4.3.1-1/src/common/theme/config.h)
- Carousel and lists: [NAVIGATION.md](https://github.com/robcodedev/onionos-mainui-opensource/blob/v1.2.1/docs/NAVIGATION.md)
- Onion's own guide: [Theme design](https://onionui.github.io/docs/theme-design)
