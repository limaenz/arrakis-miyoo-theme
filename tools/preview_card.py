#!/usr/bin/env python3
"""Fill a folder like a small Onion card for tools/preview.sh. Every game title here is invented."""

import json
import os
import shlex
import shutil
import sys

from PIL import Image

GAMES = {
    "SFC": ("Super Nintendo", "sfc", ["Arena of Glass", "Café Racer", "Caravan of the Lost Oasis - Director's Long Cut (Europe) (Rev 2)", "Desert Express",
                                      "El Niño Dorado", "Fortress Zero", "Ghosts of the Shield Wall", "Moonlit Run", "Señor Pixel", "Solar Sail '94", "Tidebreaker", "Zephyr"]),
    "GBA": ("Game Boy Advance", "gba", ["Demo"]), "FC": ("Nintendo", "fc", ["Demo"]), "MD": ("Mega Drive", "md", ["Demo"]),
    "GB": ("Game Boy", "gb", ["Demo"]), "PSX": ("PlayStation", "ps", ["Demo"]), "ARCADE": ("Arcade", "arcade", ["Demo"]), "NEOGEO": ("Neo Geo", "neogeo", ["Demo"]),
}
APPS = {"tweaks": "Change how the system looks and works", "themes": "Install and choose themes", "redamp": "Play music", "clock": "Set the date and time",
        "search": "Find your games"}
EXPERT = {"mame2000": "MAME 2000", "snes9x": "Snes9x", "pcsx_rearmed": "PCSX ReARMed", "scummvm": "ScummVM", "gearboy": "Gearboy", "FAKE08": "FAKE-08",
          "genesis_plus_gx_md": "Genesis Plus GX", "dosbox_pure": "DOSBox Pure", "vbam": "VBA-M"}
# screen | settings | buttons pressed: R L U D directions, A B X Y, S select, T start
SCREENS = [("01-home", "default", "R"), ("02-consoles", "default", "RA"), ("03-carousel", "carousel", "RARR"), ("04-games", "default", "RALA"),
           ("05-cover", "default", "RALAD"), ("06-ten-rows", "rows10", "RALADD"), ("07-context-menu", "default", "RALADS"), ("08-settings", "default", "LAD"),
           ("09-dialog", "default", "LAA"), ("10-languages", "default", "LAUUA"), ("11-apps", "default", "RRAD"), ("12-keyboard", "default", "RALADSDDDA"),
           ("13-expert", "expert", "RRAR"), ("14-console-list", "list", "RADD"), ("15-japanese", "default", "LAD", "ja.lang")]


def write(path, text=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def main(card, onion, theme, gallery=False, edges=False):
    shutil.copytree(os.path.join(onion, "miyoo", "app"), os.path.join(card, "miyoo", "app"))
    shutil.copytree(theme, os.path.join(card, "Themes", os.path.basename(theme)))
    icons = os.path.join(card, "Icons")
    shutil.copytree(os.path.join(onion, "Themes", "Silky RedOnion", "icons"), icons)
    if os.path.isdir(os.path.join(theme, "icons")):
        shutil.copytree(os.path.join(theme, "icons"), icons, dirs_exist_ok=True)
    os.makedirs(os.path.join(card, "Saves", "CurrentProfile", "theme"))
    games = GAMES.copy()
    if gallery:
        # Show the dual-screen inscription while keeping the fixture to one grid page.
        del games["FC"]
        games["NDS"] = ("Nintendo DS", "nds", ["Demo"])
        system, icon, titles = games["SFC"]
        games["SFC"] = (system, icon, titles + ["Glass Horizon", "Hollow Moon", "Night Signal", "Red Sky",
                                               "Sands of Dawn", "Silent Sea", "Stone Cipher", "Windfall"])
    for folder, (label, icon, titles) in games.items():
        picture = f"/mnt/SDCARD/Icons/{icon}.png"
        write(f"{card}/Emu/{folder}/config.json", json.dumps(dict(
            label=label, icon=picture, iconsel=picture, launch="launch.sh", rompath=f"../../Roms/{folder}", imgpath=f"../../Roms/{folder}/Imgs",
            useswap=0, shorname=0, hidebios=0, extlist="zip")))
        write(f"{card}/Emu/{folder}/launch.sh")
        write(f"{card}/Roms/{folder}/Homebrew/Demo.zip")
        for title in titles:
            write(f"{card}/Roms/{folder}/{title}.zip")
    os.makedirs(f"{card}/Roms/SFC/Imgs")
    target = f"{card}/Roms/SFC/Imgs/Arena of Glass.png"
    if gallery:
        shutil.copyfile(os.path.join(theme, "skin", "thumb-default.png"), target)
    else:
        # Use a stable gradient in regression captures, including damaged themes.
        cover = Image.linear_gradient("L").resize((250, 340))
        Image.merge("RGB", [cover.point(lambda v, k=k: int(40 + v * k)) for k in (.7, .5, .35)]).save(target)
    for app, about in APPS.items():
        write(f"{card}/App/{app}/config.json", json.dumps(dict(label=app.title(), icon=f"/mnt/SDCARD/Icons/app/{app}.png", launch="launch.sh", description=about)))
        write(f"{card}/App/{app}/launch.sh")
    os.makedirs(f"{card}/settings/default")
    write(f"{card}/settings/rows10/.romListRows", "10\n")
    preset = os.path.join(os.path.dirname(__file__), "..", "extras", "console-view.json")
    if gallery:
        os.makedirs(f"{card}/settings/carousel")
        shutil.copyfile(preset, f"{card}/settings/carousel/console-view.json")
    else:
        # The reference screenshots exercise the firmware defaults without the optional preset.
        write(f"{card}/settings/carousel/console-view.json", '{"games": "carousel"}\n')
    write(f"{card}/settings/list/console-view.json", '{"games": "list", "list": {"row_icon": "none", "thumbs": true}}\n')
    write(f"{card}/settings/expert/.showExpert")
    for name, label in EXPERT.items():
        picture = f"/mnt/SDCARD/Icons/rapp/{name}.png"
        write(f"{card}/RApp/{name}/config.json", json.dumps(dict(label=label, icon=picture, iconsel=picture, launch="launch.sh", rompath="../../Roms/SFC", extlist="zip")))
        write(f"{card}/RApp/{name}/launch.sh")
    screens = list(SCREENS)
    if edges:
        # The popup highlight is drawn after its frame. Check both ends of the
        # list and the last cells before the footer and right edge of the LCD.
        screens = [(f"0{i+1}-context", "default", "RALADS" + "D" * i) for i in range(5)]
        screens.extend([
            ("06-folder", "default", "RALAS"), ("07-console", "default", "RAS"),
            ("08-app", "default", "RRAS"), ("09-expert", "expert", "RRARRDD"),
            ("10-grid", "default", "RARRRD"), ("11-settings", "default", "LADDDDD"),
            ("12-apps", "default", "RRADDD"), ("13-games", "default", "RALADDDDD"),
            ("14-keyboard", "default", "RALADSDDDAUL"), ("15-about", "default", "LAUADDDDD"),
            ("16-long-name", "default", "RARR"), ("17-list", "list", "RADDDDD"),
            ("18-language", "default", "LAUUADD"), ("19-dialog", "default", "RALADSDDA"),
        ])
    if gallery:
        write(f"{card}/settings/all/.showRecents")
        write(f"{card}/settings/all/.showExpert")
        shutil.copytree(os.path.join(os.path.dirname(__file__), "..", "extras", "dense"), f"{card}/settings/dense")
        screens.extend([
            ("option-wifi", "default", "LADDA"),
            ("option-sound", "default", "LADDD"),
            ("option-sleep", "default", "LADDDD"),
            ("option-display", "default", "LADDDDDA"),
            ("option-about", "default", "LAUA"),
            ("option-favorites", "default", "A"),
            ("option-recents", "all", "A"),
            ("option-query", "default", "RALADSDDDA" + "DDRRA" + "URRRRA" + "DDLA" + "UULLLA"),
            ("option-dense", "dense", "RALADD"),
            ("option-confirm", "default", "RALADSDDA"),
        ])
        screens.extend((f"focus-{i}", "all", keys) for i, keys in enumerate(("RL", "R", "RR", "RRR", "RRRR", "RRRRR")))
        os.makedirs(f"{card}/settings/slide")
        shutil.copyfile(preset, f"{card}/settings/slide/console-view.json")
        # --elapsed 0 means the completed slide. Sample the first frame at 1 ms.
        screens.extend((f"slide-{ms}", "slide", "RAR") for ms in (1, 40, 80, 100))
        for model, keys in (("arcade", "RA"), ("gba", "RARR"), ("nds", "RALLL")):
            screens.append((f"model-{model}", "slide", keys))
    lines = ["#!/bin/bash", "# one copy of the card per screen, so they do not share the game cache"]
    for i, (name, settings, keys, *language) in enumerate(screens):
        if i and i % 8 == 0:
            lines.append("wait")
        elapsed = int(name.split("-")[1]) if name.startswith("slide-") else 1200
        system = json.dumps(dict(language=(language or ["en.lang"])[0], vol=8, bgmvol=8, brightness=7, theme=f"/mnt/SDCARD/Themes/{os.path.basename(theme)}/"))
        lines.append(f"""( cp -r /base /tmp/{name}; echo {shlex.quote(system)} > /tmp/{name}/system.json
  timeout 40 /src/build/MainUI-dev --sd-root /tmp/{name} --theme "/mnt/SDCARD/Themes/$THEME" --fallback /mnt/SDCARD/miyoo/app \\
    --config-dir /tmp/{name}/settings/{settings} --battery 82 --input {keys} --elapsed {elapsed} --snapshot /out/{name}.bmp >/tmp/{name}.log 2>&1 \\
    || cp /tmp/{name}.log /out/{name}.failed ) &""")
    write(f"{card}/run.sh", "\n".join(lines + ["wait", ""]))


main(*sys.argv[1:4], gallery="--gallery" in sys.argv[4:], edges="--edges" in sys.argv[4:])
