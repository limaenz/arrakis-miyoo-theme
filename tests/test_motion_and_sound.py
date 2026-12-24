"""What moves and what you hear."""

import json
import os
import subprocess
import wave
from pathlib import Path

import numpy as np
from conftest import EDITIONS, HERE, builder
from PIL import Image

from arrakis import audio


def load(theme):
    return [np.asarray(Image.open(theme.file("skin", "extra", f"chargingState{k}.png")).convert("RGB")).astype(float) for k in range(24)]


def test_charging_animation_loops_without_a_jump(theme):
    frames = load(theme)
    steps = [np.abs(frames[(k + 1) % 24] - frames[k]).mean() for k in range(24)]
    assert min(steps) > .05, "a frame repeats"
    assert steps[23] <= max(steps[:23]) * 1.05, "the loop jumps from the last frame to the first"


def test_charging_animation_is_light(theme):
    frames = load(theme)
    assert sum(f.shape[0] * f.shape[1] * 4 for f in frames) <= 12.5 * 2**20
    with open(theme.file("skin", "extra", "chargingState.json")) as f:
        delay = json.load(f)["frame_delay"]
    assert 15 <= delay <= 200
    assert delay * 24 <= 3000, "the device shows it for 15 seconds only"


def test_frames_end_in_black(theme):
    """The device centres them on a black screen: a coloured edge would show as a square."""
    for frame in load(theme):
        assert max(frame[0].max(), frame[-1].max(), frame[:, 0].max(), frame[:, -1].max()) <= 2


def test_arrakis_uses_one_palette_and_a_fixed_frame_budget(out):
    extra = Path(out, "Arrakis by tester", "skin", "extra")
    assert json.loads((extra / "chargingState.json").read_text())["frame_delay"] == 60
    images = sorted(extra.glob("chargingState*.png"))
    assert len(images) == 24
    assert sum(path.stat().st_size for path in images) < 2 * 2**20
    palettes = set()
    for path in images:
        with Image.open(path) as frame:
            assert frame.mode == "P" and frame.size == (320, 320)
            palettes.add(bytes(frame.getpalette()))
    assert len(palettes) == 1


def decoded(path):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-f", "s16le", "-ac", "2", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<i2").reshape(-1, 2).T / 32768


def test_music(theme):
    path = theme.file("sound", "bgm.mp3")
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-of", "json", "-show_streams", path], capture_output=True, check=True).stdout)["streams"]
    assert len(info) == 1 and info[0]["codec_name"] == "mp3"
    assert info[0]["sample_rate"] == "48000", "any other rate plays at the wrong speed"
    sound = decoded(path)
    assert info[0]["channels"] == 2
    assert 30 <= sound.shape[1] / 48000 <= 90
    assert np.abs(sound).max() < .85
    assert abs(audio.loudness(sound) - audio.LOUDNESS) < 1
    assert np.abs(sound[:, :1200]).max() < .003 and np.abs(sound[:, -4800:]).max() < .003, "the loop needs silent ends"


def test_music_has_no_dropout(theme):
    sound = decoded(theme.file("sound", "bgm.mp3")).mean(0)
    middle = sound[4 * 48000:-6 * 48000]
    level = np.sqrt(np.mean(middle[:len(middle) // 24000 * 24000].reshape(-1, 24000) ** 2, axis=1))
    assert level.min() > .002


def test_music_survives_the_single_speaker(theme):
    """The Miyoo has one speaker: what is heard with headphones must not cancel out when both sides are added."""
    sound = decoded(theme.file("sound", "bgm.mp3"))
    middle, side = sound.mean(0), (sound[0] - sound[1]) / 2
    assert np.mean(middle ** 2) > 1.5 * np.mean(side ** 2)
    assert abs(10 * np.log10(np.mean(sound[0] ** 2) / np.mean(sound[1] ** 2))) < 2, "one side is louder"


def test_a_tiny_speaker_can_play_it(theme):
    """It gives almost nothing below 200 Hz: a track that lives down there would be silent on the device."""
    sound = decoded(theme.file("sound", "bgm.mp3"))
    bass = audio.bands(sound.mean(0), 150)[0]
    assert np.mean(bass ** 2) < .40 * np.mean(sound.mean(0) ** 2), "too much bass"
    heard = audio.loudness(audio.bands(sound, 450)[1])
    assert -29.5 < heard < -25, "the themes should sound equally loud on the device"


def test_every_theme_has_its_own_music_and_motion():
    editions = [builder.load_edition(os.path.join(HERE, "editions", e + ".json")) for e in EDITIONS]
    for key in ("music", "charging", "plates"):
        assert len({e[key] for e in editions}) == len(editions), key


def test_arrakis_preserves_the_mastered_audio(out):
    source = Path(HERE, "arrakis", "sound")
    installed = Path(out, "Arrakis by tester", "sound")
    for master, name in (("sea-of-sand.mp3", "bgm.mp3"), ("latch.wav", "change.wav")):
        assert (installed / name).read_bytes() == (source / master).read_bytes()


def test_navigation_sound(theme):
    with wave.open(theme.file("sound", "change.wav")) as f:
        assert (f.getnchannels(), f.getsampwidth(), f.getframerate()) == (1, 2, 48000)
        sound = np.frombuffer(f.readframes(f.getnframes()), "<i2") / 32768
    assert len(sound) / 48000 <= .12
    assert .1 < np.abs(sound).max() < .5
    assert abs(sound[0]) < .01 and abs(sound[-1]) < .01, "it would click at the ends"
    if theme.config["name"] == "Arrakis Cinema":
        assert len(sound) <= 48000 * .070, "leave space for consecutive taps"
        assert np.abs(sound).argmax() < 48000 * .010, "late navigation transient"


def test_loudness_meter_agrees_with_ffmpeg(theme):
    path = theme.file("sound", "bgm.mp3")
    log = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    measured = float([line for line in log.splitlines() if line.strip().startswith("I:")][-1].split()[1])
    assert abs(measured - audio.loudness(decoded(path))) < .3
