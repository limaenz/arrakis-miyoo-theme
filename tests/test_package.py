"""What gets installed: safe, small, identical on every build, and private."""

import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile

import pytest
from conftest import HERE, builder
from validate import validate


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
    assert os.path.getsize(theme.zip) < 12 * 2**20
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
    assert "SIL OPEN FONT LICENSE" in open(theme.file("OFL-Jost.txt"), encoding="utf-8").read()
    text = open(theme.file("LICENSE.md"), encoding="utf-8").read()
    assert "CC BY 4.0" in text and "unofficial" in text


def test_no_private_data(theme):
    home = os.path.expanduser("~").encode()
    for directory, _, files in os.walk(theme.path):
        for f in files:
            with open(os.path.join(directory, f), "rb") as h:
                data = h.read()
            assert home not in data and not re.search(rb"[\w.]+@(gmail|outlook|hotmail)\.", data), f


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


def test_own_music_tool(theme, tmp_path):
    copy = tmp_path / "theme"
    (copy / "sound").mkdir(parents=True)
    (copy / "config.json").write_text("{}")
    (copy / "sound" / "bgm.mp3").write_bytes(b"the original")
    source = tmp_path / "mine.wav"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i", "sine=440:r=44100:d=12", "-ac", "2", str(source)], check=True)
    tool = [sys.executable, os.path.join(HERE, "tools", "use_my_music.py")]
    subprocess.run([*tool, str(source), str(copy), "--start", "0:01", "--length", "8"], check=True)
    from validate import probe
    codec, rate, seconds = probe(str(copy / "sound" / "bgm.mp3"))
    assert (codec, rate) == ("mp3", 48000) and abs(seconds - 8) < .2
    subprocess.run([*tool, str(copy), "--restore"], check=True)
    assert (copy / "sound" / "bgm.mp3").read_bytes() == b"the original"
    assert sorted(os.listdir(copy / "sound")) == ["bgm.mp3"]
    assert subprocess.run([*tool, "missing.mp3", str(copy)], capture_output=True).returncode != 0
