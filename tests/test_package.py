"""What gets installed: safe, small, identical on every build, and private."""

import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile

import numpy as np
import pytest
from conftest import HERE, builder
from validate import probe, validate


def tree(folder):
    out = {}
    for directory, _, files in os.walk(folder):
        for f in files:
            path = os.path.join(directory, f)
            with open(path, "rb") as h:
                out[os.path.relpath(path, folder)] = hashlib.sha256(h.read()).hexdigest()
    return out


def test_validator_accepts_it(theme):
    for title, report in validate(theme.zip) + validate(theme.path):
        assert report.errors == [], title
        assert [w for w in report.warnings if "stock Onion" not in w and "preview.png" not in w] == [], title


def test_it_is_small(theme):
    assert os.path.getsize(theme.zip) < 20 * 2**20
    assert validate(theme.path)[0][1].memory < 16 * 2**20, "half of what the menu allows"


def test_it_holds_data_only(theme):
    assert not os.path.exists(theme.file("system")), "system/ would overwrite files outside the theme"
    ends = {os.path.splitext(f)[1] for _, _, files in os.walk(theme.path) for f in files}
    assert ends <= {".png", ".json", ".ttf", ".mp3", ".wav", ".md", ".txt"}


def test_zip_installs_on_the_device(theme):
    name = os.path.basename(theme.path)
    with zipfile.ZipFile(theme.zip) as z:
        assert z.testzip() is None
        for e in z.infolist():
            assert e.filename.startswith(name + "/") and ".." not in e.filename
            assert not re.search(r'[<>:"\\|?*]', e.filename), "FAT32 refuses this name"
        lower = [n.lower() for n in z.namelist()]
        assert len(lower) == len(set(lower)), "FAT32 does not tell upper case from lower case"


def test_licences_travel_with_it(theme):
    text = open(theme.file("OFL-Fonts.txt"), encoding="utf-8").read()
    assert "SIL OPEN FONT LICENSE" in text
    for owner in ("Jost", "Didact Gothic", "Noto"):
        assert owner in text, owner
    text = open(theme.file("LICENSE.md"), encoding="utf-8").read()
    assert "CC BY 4.0" in text and "unofficial" in text


def test_no_private_data(theme):
    home = os.path.expanduser("~").encode()
    for directory, _, files in os.walk(theme.path):
        for f in files:
            with open(os.path.join(directory, f), "rb") as h:
                data = h.read()
            assert home not in data, f
            if f != "OFL-Fonts.txt":  # a font's copyright notice, with its author's address, has to stay as it is
                assert not re.search(rb"[\w.]+@(gmail|outlook|hotmail)\.", data), f


def test_build_is_reproducible(out, tmp_path):
    again = builder.build(os.path.join(HERE, "editions", "arrakis-night.json"), str(tmp_path), "tester", True)
    first = os.path.join(out, os.path.basename(again))
    assert tree(first) == tree(again)
    assert tree(out)[os.path.basename(again) + ".zip"] == tree(tmp_path)[os.path.basename(again) + ".zip"]


def test_a_failed_build_keeps_the_previous_theme(tmp_path, monkeypatch):
    final = tmp_path / "Arrakis by tester"
    final.mkdir()
    (final / "config.json").write_text("previous")
    monkeypatch.setattr(builder.skin.Skin, "build", lambda self: None)
    monkeypatch.setattr(builder.motion, "build", lambda *a: None)

    def broken(*args):
        raise RuntimeError("no ffmpeg")
    monkeypatch.setattr(builder.audio, "build", broken)
    with pytest.raises(RuntimeError):
        builder.build(os.path.join(HERE, "editions", "arrakis.json"), str(tmp_path), "tester", True)
    assert (final / "config.json").read_text() == "previous"
    assert os.listdir(tmp_path) == ["Arrakis by tester"], "temporary files were left behind"


@pytest.mark.parametrize("author", ["../../etc", "a/b", "x$(reboot)", 'q"uote', "", " lead", "dot.", "semi;colon", "new\nline"])
def test_unsafe_author_names_are_refused(author):
    with pytest.raises(SystemExit):
        builder.safe_name(author)


@pytest.mark.parametrize("change,message", [
    (lambda e: e["colors"].pop("accent"), "missing colour accent"), (lambda e: e["colors"].update(text="red"), "must be #RRGGBB"),
    (lambda e: e.update(plates="ocean"), "plates must be"), (lambda e: e.update(music="ost"), "music must be"), (lambda e: e.pop("name"), "missing name")])
def test_bad_editions_are_explained(tmp_path, change, message):
    with open(os.path.join(HERE, "editions", "arrakis.json")) as f:
        edition = json.load(f)
    change(edition)
    path = tmp_path / "x.json"
    path.write_text(json.dumps(edition))
    with pytest.raises(SystemExit, match=message):
        builder.load_edition(str(path))


TOOL = [sys.executable, os.path.join(HERE, "tools", "use_my_music.py")]


@pytest.fixture
def card(tmp_path):
    """A theme on a card, and twelve seconds of the user's own music: louder on the left, so that a mono result shows."""
    theme = tmp_path / "theme"
    (theme / "sound").mkdir(parents=True)
    (theme / "config.json").write_text("{}")
    (theme / "sound" / "bgm.mp3").write_bytes(b"the original")
    source = tmp_path / "mine.wav"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i", "sine=440:r=44100:d=12", "-af", "pan=stereo|c0=c0|c1=.3*c0", str(source)], check=True)
    return theme, source


def use(*args):
    return subprocess.run([*TOOL, *map(str, args)], capture_output=True, text=True)


def sounds(theme):
    return sorted(os.listdir(theme / "sound"))


def test_own_music(card):
    theme, source = card
    assert use(source, theme, "--start", "0:01", "--length", "8").returncode == 0
    codec, rate, seconds = probe(str(theme / "sound" / "bgm.mp3"))
    assert (codec, rate) == ("mp3", 48000) and abs(seconds - 8) < .2
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(theme / "sound" / "bgm.mp3"), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    left, right = np.frombuffer(raw, "<i2").reshape(-1, 2).T.astype(float)
    assert left.std() > 2 * right.std(), "stereo was lost"
    assert use(theme, "--restore").returncode == 0
    assert (theme / "sound" / "bgm.mp3").read_bytes() == b"the original"
    assert sounds(theme) == ["bgm.mp3"]
    assert use("missing.mp3", theme).returncode != 0


def test_own_music_shorter_than_the_loop(card):
    """The loop becomes as long as the track; it does not end in silence."""
    theme, source = card
    done = use(source, theme, "--start", "2", "--length", "60")
    assert done.returncode == 0 and "only 10 seconds" in done.stdout
    assert abs(probe(str(theme / "sound" / "bgm.mp3"))[2] - 10) < .2


@pytest.mark.parametrize("options", [("--start", "0:40"), ("--start", "9"), ("--start", "x"), ("--length", "2"), ("--start", "nan")])
def test_own_music_refuses_what_would_be_silent(card, options):
    theme, source = card
    assert use(source, theme, *options).returncode != 0
    assert (theme / "sound" / "bgm.mp3").read_bytes() == b"the original" and sounds(theme) == ["bgm.mp3"]


def test_own_music_refuses_silence_and_broken_files(card, tmp_path):
    theme, source = card
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i", "anullsrc=d=9", str(tmp_path / "silence.wav")], check=True)
    (tmp_path / "text.mp3").write_text("no music here")
    for name in ("silence.wav", "text.mp3"):
        assert use(tmp_path / name, theme).returncode != 0, name
    assert (theme / "sound" / "bgm.mp3").read_bytes() == b"the original" and sounds(theme) == ["bgm.mp3"]


def test_own_music_while_the_device_is_muted(card):
    """RedOnion renames bgm.mp3 to bgm_muted.mp3, and moves it back over bgm.mp3 later: the original must survive that."""
    theme, source = card
    folder = theme / "sound"
    (folder / "bgm.mp3").rename(folder / "bgm_muted.mp3")
    assert use(source, theme, "--length", "8").returncode == 0
    assert sounds(theme) == ["bgm.original.mp3", "bgm_muted.mp3"]
    (folder / "bgm_muted.mp3").rename(folder / "bgm.mp3")  # the music is switched on again
    assert probe(str(folder / "bgm.mp3"))[1] == 48000
    (folder / "bgm.mp3").rename(folder / "bgm_muted.mp3")
    assert use(theme, "--restore").returncode == 0
    assert (folder / "bgm_muted.mp3").read_bytes() == b"the original" and sounds(theme) == ["bgm_muted.mp3"]


def test_release_checksums_use_the_published_names():
    """GitHub turns spaces into dots, and sha256sum -c looks for the names in the list."""
    with open(os.path.join(HERE, ".github", "workflows", "release.yml"), encoding="utf-8") as f:
        assert '"${f// /.}"' in f.read()
