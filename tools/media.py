#!/usr/bin/env python3
"""Make the documentation pictures from dist/ and the previews. Usage: python3 tools/media.py [author]"""

import json
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
IMAGES = os.path.join(HERE, "docs", "images")
ORDER = ("arrakis", "arrakis-night", "giedi-prime", "new-arrakeen", "caladan")
EVENTS = ("bootScreen", "Screen_Off", "Screen_Off_Save", "lowBat")


def sheet(pictures, columns, size, gap=8, color="#0D0D0D"):
    rows = -(-len(pictures) // columns)
    out = Image.new("RGB", (columns * (size[0] + gap) + gap, rows * (size[1] + gap) + gap), color)
    for i, im in enumerate(pictures):
        im = im.convert("RGBA").resize(size, Image.LANCZOS)
        out.paste(im, (gap + i % columns * (size[0] + gap), gap + i // columns * (size[1] + gap)), im)
    return out


def main(author="limaenz"):
    from arrakis.devices import APPS, CONSOLES, TILE
    from arrakis.machines import EXPERT
    hero = []
    for file in sorted(os.listdir(os.path.join(HERE, "editions"))):
        name = file[:-5]
        with open(os.path.join(HERE, "editions", file), encoding="utf-8") as f:
            edition = json.load(f)
        theme, target = os.path.join(HERE, "dist", f"{edition['name']} by {author}"), os.path.join(IMAGES, name)
        os.makedirs(target, exist_ok=True)

        def extra(n, theme=theme):
            return Image.open(os.path.join(theme, "skin", "extra", n + ".png")).convert("RGB")
        events = [extra(n) for n in EVENTS]
        sheet(events, 2, (480, 360)).save(os.path.join(target, "events.webp"), quality=88)
        shots = [Image.open(os.path.join(target, n)) for n in sorted(os.listdir(target)) if n[:2].isdigit()]
        sheet(shots, 3, (480, 360)).save(os.path.join(target, "screens.webp"), quality=88)
        frames = [extra(f"chargingState{k}").resize((240, 240), Image.LANCZOS) for k in range(24)]
        with open(os.path.join(theme, "skin", "extra", "chargingState.json")) as f:
            delay = json.load(f)["frame_delay"]
        frames[0].save(os.path.join(target, "charging.webp"), save_all=True, append_images=frames[1:], duration=delay, loop=0, quality=80)
        if name == ORDER[0]:  # the icon sheets are shown for one theme only
            art = [Image.open(os.path.join(theme, "icons", n + ".png")) for n in CONSOLES]
            sheet(art, 14, (90, 98), 6, edition["colors"]["background"]).save(os.path.join(target, "consoles.webp"), quality=90)
            art = [Image.open(os.path.join(theme, "icons", "app", n + ".png")) for n in APPS]
            sheet(art, 14, (74, 74), 14, edition["colors"]["background"]).save(os.path.join(target, "apps.webp"), quality=90)
            art = [Image.open(os.path.join(theme, "icons", "rapp", n + ".png")) for n in EXPERT]
            sheet(art, 6, TILE, 10, edition["colors"]["background"]).save(os.path.join(target, "expert.webp"), quality=90)
        hero += [(name, (events[0], events[1], shots[0]), shots[2], theme)]
    hero.sort(key=lambda h: ORDER.index(h[0]))
    sheet([p for column in zip(*(h[1] for h in hero)) for p in column], len(ORDER), (384, 288)).save(os.path.join(IMAGES, "hero.webp"), quality=88)
    sheet([hero[i][2] for i in (0, 1, 4)], 3, (640, 480)).save(os.path.join(IMAGES, "carousel.webp"), quality=88)
    names = ("gb", "sfc", "arcade", "psx", "neogeo", "nds", "atari", "md", "commodore", "gba")
    sheet([Image.open(os.path.join(hero[i % 5][3], "consoles", n + ".png")) for i, n in enumerate(names)], 5, (196, 260)).save(
        os.path.join(IMAGES, "relics.webp"), quality=90)


if __name__ == "__main__":
    main(*sys.argv[1:])
