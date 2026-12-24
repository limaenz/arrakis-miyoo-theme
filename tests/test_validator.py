"""The validator must catch each mistake. Every case breaks a good theme in one way."""

import json
import os
import shutil
import stat
import subprocess
import zipfile

import pytest
from conftest import Theme
from PIL import Image
from validate import validate


@pytest.fixture
def copy(out, tmp_path):
    good = Theme("arrakis-night", out)
    folder = str(tmp_path / "Copy by tester")
    shutil.copytree(good.path, folder)
    return folder


def edit(folder, change):
    path = os.path.join(folder, "config.json")
    with open(path, encoding="utf-8") as f:
        config = json.load(f)
    change(config)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f)


def save(folder, name, size, color="#000000"):
    Image.new("RGB", size, color).save(os.path.join(folder, "skin", name + ".png"))


def put(folder, name, data=b"x"):
    path = os.path.join(folder, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def tone(folder, name, *options):
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=440:d=2", *options, os.path.join(folder, "sound", name)], check=True)


ERRORS = {
    "broken config": (lambda f: put(f, "config.json", b"{"), "config.json is missing or invalid"),
    "config is a list": (lambda f: put(f, "config.json", b"[]"), "config.json is missing or invalid"),
    "bad colour": (lambda f: edit(f, lambda c: c["list"].update(color="white")), "colours are #RRGGBB"),
    "absent font": (lambda f: edit(f, lambda c: c["list"].update(font="Nope.ttf")), "is not in the theme"),
    "font outside the card's": (lambda f: edit(f, lambda c: c["list"].update(font="/usr/share/x.ttf")), "not one of the fonts"),
    "font is not a font": (lambda f: put(f, "ArrakisText.ttf", b"no"), "does not open"),
    "damaged picture": (lambda f: put(f, "skin/bg-title.png", b"\x89PNG\r\n\x1a\nbroken"), "does not open"),
    "wrong background": (lambda f: save(f, "background", (320, 240)), "must be 640x480"),
    "wrong header icon": (lambda f: save(f, "header/games", (24, 24)), "must be 20x20"),
    "giant picture": (lambda f: save(f, "pop-bg", (2400, 10)), "refuses more than 2000 px"),
    "unreadable selection": (lambda f: edit(f, lambda c: c["list"].update(selectedcolor="#1C365F")), "contrast of only"),
    "no first frame": (lambda f: os.remove(f + "/skin/extra/chargingState0.png"), "chargingState0.png is missing"),
    "broken delay": (lambda f: put(f, "skin/extra/chargingState.json", b"fast"), "chargingState.json is invalid"),
    "44.1 kHz music": (lambda f: tone(f, "bgm.mp3", "-ar", "44100"), "too fast"),
    "music is not MP3": (lambda f: tone(f, "bgm.mp3", "-f", "wav"), "holds pcm"),
    "script": (lambda f: put(f, "install.sh"), "unexpected file type"),
    "system script": (lambda f: put(f, "system/.tmp_update/runtime.sh"), "overwrite a system file"),
    "link": (lambda f: os.symlink("/etc/passwd", f + "/skin/x.png"), "is a link"),
    "generated folder": (lambda f: put(f, "consoles/small/sfc.png"), "consoles/small"),
}
WARNINGS = {
    "stock Onion": (lambda f: edit(f, lambda c: c["list"].update(color="#1C365F")), "on stock Onion"),
    "gap in the frames": (lambda f: os.remove(f + "/skin/extra/chargingState7.png"), "gaps"),
    "25th frame": (lambda f: save(f, "extra/chargingState24", (10, 10)), "are ignored"),
    "long click": (lambda f: tone(f, "change.wav"), "pile it up"),
    "muted name": (lambda f: put(f, "sound/bgm_muted.mp3"), "bgm_muted.mp3"),
    "leftovers": (lambda f: put(f, "skin/.DS_Store"), "leftovers"),
    "odd size": (lambda f: save(f, "icon-A-54", (54, 54)), "unusual sizes"),
    "font without accents": (lambda f: edit(f, lambda c: c["hint"].update(font="/mnt/SDCARD/miyoo/app/BPreplayBold.otf")), "no accented letters"),
    "no preview": (lambda f: os.path.exists(f + "/preview.png") and os.remove(f + "/preview.png"), "no preview.png"),
}


@pytest.mark.parametrize("case", ERRORS)
def test_error(copy, case):
    breakage, message = ERRORS[case]
    breakage(copy)
    assert any(message in e for e in validate(copy)[0][1].errors), validate(copy)[0][1].errors


@pytest.mark.parametrize("case", WARNINGS)
def test_warning(copy, case):
    breakage, message = WARNINGS[case]
    breakage(copy)
    assert any(message in w for w in validate(copy)[0][1].warnings), validate(copy)[0][1].warnings


def link_entry():
    entry = zipfile.ZipInfo("Bad/skin")
    entry.external_attr = (stat.S_IFLNK | 0o777) << 16
    return entry


@pytest.mark.parametrize("entry,data,message", [
    ("../outside.txt", b"x", "outside the theme folder"), ("/etc/passwd", b"x", "outside the theme folder"), ("C:\\x.txt", b"x", "outside the theme folder"),
    (link_entry(), b"/etc", "is a link"), ("config.json", b"{}", "at the top of the zip"), ("Bad/readme.txt", b"x", "no folder with a config.json")])
def test_hostile_or_wrong_zip(tmp_path, entry, data, message):
    path = tmp_path / "Bad.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(entry, data)
    assert any(message in e for e in validate(str(path))[0][1].errors)
    assert not (tmp_path / "outside.txt").exists()


def test_not_a_zip(tmp_path):
    path = tmp_path / "x.zip"
    path.write_bytes(b"hello")
    assert validate(str(path))[0][1].errors
