"""Bundle English MainUI captures, actual charging frames and menu audio for offline review."""

import base64
import io
import json
import sys
from html import escape
from pathlib import Path

from PIL import Image


def embedded(data, mime):
    return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")


def chapters(name):
    if name != "Arrakis Cinema":
        return ""
    # Listening points in the private edit. Start a little before each swell.
    points = [(0, "Opening"), (13, "Voice"), (39, "First rise"), (80, "Bridge"), (122, "Pulse"),
              (218, "Reprise"), (282, "Crescendo"), (326, "Finale"), (380, "Return")]
    buttons = "".join(
        f'<button data-start="{t}"><time>{t // 60}:{t % 60:02}</time>{label}</button>'
        for t, label in points
    )
    return f'<div role="group" aria-label="Soundtrack chapters" class="cues">{buttons}</div>'


def gallery(theme, out):
    extra = theme / "skin/extra"
    pictures = []

    def add(name, image, **options):
        encoded = io.BytesIO()
        image.save(encoded, format="WEBP", lossless=True, **options)
        pictures.append((name, embedded(encoded.getvalue(), "image/webp")))

    def capture(name):
        with Image.open(out / name) as im:
            return im.convert("RGB")

    add("Home", capture("01-home.png"))
    add("Boot", Image.open(extra / "bootScreen.png"))
    for i, name in enumerate(("Recents", "Favorites", "Games", "Expert", "Apps", "Settings")):
        add(f"Home · {name}", capture(f"focus-{i}.bmp"))
    add("Console grid", capture("02-consoles.png"))
    # Sample the preset with MainUI itself, including the halfway change in label.
    slide = [capture(f"slide-{ms}.bmp") for ms in (1, 40, 80, 100)]
    if len({im.tobytes() for im in slide}) != len(slide):
        raise ValueError("Expected four different MainUI carousel frames")
    add("Carousel slide", slide[0], save_all=True, append_images=slide[1:], duration=[40, 40, 20, 1200], loop=1)
    add("Carousel still", slide[-1])
    for model, label in (("arcade", "Arcade"), ("gba", "Game Boy Advance"), ("nds", "Nintendo DS")):
        add("Carousel · " + label, capture(f"model-{model}.bmp"))
    for path in sorted(out.glob("[01][0-9]-*.png")):
        if 4 <= int(path.name[:2]) <= 14:
            add(path.stem[3:].replace("-", " ").capitalize(), capture(path.name))
    for filename, label in (("wifi", "Wi-Fi"), ("sound", "Menu sound"), ("sleep", "Sleep timer"),
                            ("display", "Display"), ("about", "About device"), ("favorites", "Favorites"),
                            ("recents", "Recents"), ("query", "Typing"), ("dense", "Twenty rows"), ("confirm", "Delete dialog")):
        add(label, capture(f"option-{filename}.bmp"))
    for label, name in (("Saving", "Screen_Off_Save"), ("Low battery", "lowBat"), ("Shutdown", "Screen_Off")):
        add(label, Image.open(extra / (name + ".png")))
    delay = json.loads((extra / "chargingState.json").read_text())["frame_delay"]
    frames = []
    for index in range(24):
        frame = Image.open(extra / f"chargingState{index}.png").convert("RGB")
        screen = Image.new("RGB", (640, 480))
        screen.paste(frame, (320 - frame.width // 2, 240 - frame.height // 2))
        frames.append(screen)
    add("Charging", frames[0], save_all=True, append_images=frames[1:], duration=delay, loop=0)
    still = io.BytesIO()
    frames[0].save(still, format="PNG")
    name = escape(json.loads((theme / "config.json").read_text())["name"])
    template = Path(__file__).with_name("gallery.html").read_text()
    html = template.replace("@NAME@", name).replace("@SCREENS@", json.dumps(pictures))
    html = html.replace("@CHAPTERS@", chapters(name))
    html = html.replace("@STILL@", embedded(still.getvalue(), "image/png"))
    html = html.replace("@BGM@", embedded((theme / "sound/bgm.mp3").read_bytes(), "audio/mpeg"))
    html = html.replace("@CLICK@", embedded((theme / "sound/change.wav").read_bytes(), "audio/wav"))
    (out / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    gallery(Path(sys.argv[1]), Path(sys.argv[2]))
