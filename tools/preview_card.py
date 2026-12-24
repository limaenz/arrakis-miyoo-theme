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


def main(card, onion, theme):
    shutil.copytree(os.path.join(onion, "miyoo", "app"), os.path.join(card, "miyoo", "app"))
    shutil.copytree(theme, os.path.join(card, "Themes", os.path.basename(theme)))
    icons = os.path.join(card, "Icons")
    shutil.copytree(os.path.join(onion, "Themes", "Silky RedOnion", "icons"), icons)
    if os.path.isdir(os.path.join(theme, "icons")):
        shutil.copytree(os.path.join(theme, "icons"), icons, dirs_exist_ok=True)
    os.makedirs(os.path.join(card, "Saves", "CurrentProfile", "theme"))
    for folder, (label, icon, titles) in GAMES.items():
        picture = f"/mnt/SDCARD/Icons/{icon}.png"
        write(f"{card}/Emu/{folder}/config.json", json.dumps(dict(
            label=label, icon=picture, iconsel=picture, launch="launch.sh", rompath=f"../../Roms/{folder}", imgpath=f"../../Roms/{folder}/Imgs",
            useswap=0, shorname=0, hidebios=0, extlist="zip")))
        write(f"{card}/Emu/{folder}/launch.sh")
        write(f"{card}/Roms/{folder}/Homebrew/Demo.zip")
        for title in titles:
            write(f"{card}/Roms/{folder}/{title}.zip")
    os.makedirs(f"{card}/Roms/SFC/Imgs")
    cover = Image.linear_gradient("L").resize((250, 340))
    Image.merge("RGB", [cover.point(lambda v, k=k: int(40 + v * k)) for k in (.7, .5, .35)]).save(f"{card}/Roms/SFC/Imgs/Arena of Glass.png")
    for app, about in APPS.items():
        write(f"{card}/App/{app}/config.json", json.dumps(dict(label=app.title(), icon=f"/mnt/SDCARD/Icons/app/{app}.png", launch="launch.sh", description=about)))
        write(f"{card}/App/{app}/launch.sh")
    os.makedirs(f"{card}/settings/default")
    write(f"{card}/settings/rows10/.romListRows", "10\n")
    write(f"{card}/settings/carousel/console-view.json", '{"games": "carousel"}\n')
    write(f"{card}/settings/list/console-view.json", '{"games": "list", "list": {"row_icon": "none", "thumbs": true}}\n')
    write(f"{card}/settings/expert/.showExpert")
    for name, label in EXPERT.items():
        picture = f"/mnt/SDCARD/Icons/rapp/{name}.png"
        write(f"{card}/RApp/{name}/config.json", json.dumps(dict(label=label, icon=picture, iconsel=picture, launch="launch.sh", rompath="../../Roms/SFC", extlist="zip")))
        write(f"{card}/RApp/{name}/launch.sh")
    lines = ["#!/bin/bash", "# one copy of the card per screen, so they do not share the game cache"]
    for name, settings, keys, *language in SCREENS:
        system = json.dumps(dict(language=(language or ["en.lang"])[0], vol=8, bgmvol=8, brightness=7, theme=f"/mnt/SDCARD/Themes/{os.path.basename(theme)}/"))
        lines.append(f"""( cp -r /base /tmp/{name}; echo {shlex.quote(system)} > /tmp/{name}/system.json
  timeout 40 /src/build/MainUI-dev --sd-root /tmp/{name} --theme "/mnt/SDCARD/Themes/$THEME" --fallback /mnt/SDCARD/miyoo/app \\
    --config-dir /tmp/{name}/settings/{settings} --battery 82 --input {keys} --elapsed 1200 --snapshot /out/{name}.bmp >/tmp/{name}.log 2>&1 \\
    || cp /tmp/{name}.log /out/{name}.failed ) &""")
    write(f"{card}/run.sh", "\n".join(lines + ["wait", ""]))


main(*sys.argv[1:4])
