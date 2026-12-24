"""What moves and what you hear."""

import json
import subprocess
import wave

import numpy as np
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


def decoded(path):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-f", "s16le", "-ac", "1", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<i2") / 32768


def test_music(theme):
    path = theme.file("sound", "bgm.mp3")
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-of", "json", "-show_streams", path], capture_output=True, check=True).stdout)["streams"]
    assert len(info) == 1 and info[0]["codec_name"] == "mp3"
    assert info[0]["sample_rate"] == "48000", "any other rate plays at the wrong speed"
    sound = decoded(path)
    assert 30 <= len(sound) / 48000 <= 90
    assert np.abs(sound).max() < .85
    assert abs(audio.loudness(sound) - audio.LOUDNESS) < 1
    assert np.abs(sound[:1200]).max() < .003 and np.abs(sound[-4800:]).max() < .003, "the loop needs silent ends"


def test_music_has_no_dropout(theme):
    sound = decoded(theme.file("sound", "bgm.mp3"))
    middle = sound[4 * 48000:-6 * 48000]
    level = np.sqrt(np.mean(middle[:len(middle) // 24000 * 24000].reshape(-1, 24000) ** 2, axis=1))
    assert level.min() > .002


def test_navigation_sound(theme):
    with wave.open(theme.file("sound", "change.wav")) as f:
        assert (f.getnchannels(), f.getsampwidth(), f.getframerate()) == (1, 2, 48000)
        sound = np.frombuffer(f.readframes(f.getnframes()), "<i2") / 32768
    assert len(sound) / 48000 <= .12
    assert .1 < np.abs(sound).max() < .5
    assert abs(sound[0]) < .01 and abs(sound[-1]) < .01, "it would click at the ends"


def test_loudness_meter_agrees_with_ffmpeg(theme):
    path = theme.file("sound", "bgm.mp3")
    log = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    measured = float([line for line in log.splitlines() if line.strip().startswith("I:")][-1].split()[1])
    assert abs(measured - audio.loudness(decoded(path))) < .3
