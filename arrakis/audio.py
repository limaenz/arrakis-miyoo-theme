"""Original music and navigation sounds, synthesised here. Nothing is sampled or transcribed.

The device plays at 48000 Hz without resampling, so everything is made at that rate.
Every track starts and ends in silence, which hides the short gap an MP3 adds when it repeats.
"""

import os
import shutil
import subprocess
import tempfile
import wave

import numpy as np

RATE = 48000
LOUDNESS = -22  # LUFS, the same for every edition
HIJAZ = [0, 1, 4, 5, 7, 8, 10]  # the scale of the melodies
AH, OH, EE = [(730, 90, 1), (1090, 110, .5), (2440, 160, .22)], [(450, 80, 1), (800, 90, .45), (2830, 170, .1)], [(300, 60, 1), (2290, 150, .4), (3010, 190, .2)]


def fast(n):
    """Next power of two: transforms of other lengths can be many times slower."""
    return 1 << (n - 1).bit_length()


class Track:
    def __init__(self, seconds, seed):
        self.n = int(seconds * RATE)
        self.seconds, self.rng = seconds, np.random.default_rng(seed)
        self.dry, self.wet = np.zeros(self.n), np.zeros(self.n)

    def add(self, start, sound, gain=1.0, room=.35):
        i = int(start * RATE)
        sound = sound[:max(0, self.n - i)] * gain
        self.dry[i:i + len(sound)] += sound * (1 - room)
        self.wet[i:i + len(sound)] += sound * room

    def noise(self, seconds, low, high):
        n = int(seconds * RATE)
        size = fast(n)
        spectrum = np.fft.rfft(self.rng.standard_normal(size))
        f = np.fft.rfftfreq(size, 1 / RATE)
        spectrum *= 1 / (1 + (low / np.maximum(f, 1)) ** 4) / (1 + (f / high) ** 4)
        out = np.fft.irfft(spectrum, size)[:n]
        return out / np.abs(out).max()

    # ---------------------------------------------------------- instruments
    def voice(self, notes, length, formants, vibrato=.012, breath=.05, harmonics=26):
        """A sung line: notes = [(start, frequency)]; the pitch glides between them."""
        n = int(length * RATE)
        t = np.arange(n) / RATE
        pitch = np.interp(t, *zip(*[p for i, (s, f) in enumerate(notes) for p in ((s, f), ((notes[i + 1][0] if i + 1 < len(notes) else length) - .14, f))]))
        pitch = pitch * (1 + vibrato * np.sin(2 * np.pi * 5.2 * t) * np.clip(t / .8, 0, 1))
        phase = 2 * np.pi * np.cumsum(pitch) / RATE
        mean, out = float(np.mean(pitch)), np.zeros(n)
        for h in range(1, harmonics + 1):
            if h * mean > 5200:
                break
            weight = sum(g * np.exp(-((h * mean - f) / (w * 2.2)) ** 2) for f, w, g in formants) + .12 / h
            out += weight * np.sin(h * phase)
        out += breath * self.noise(length, 900, 5000)
        shape = np.clip(t / .35, 0, 1) ** 1.5 * np.clip((length - t) / .6, 0, 1) ** 1.3
        return out / np.abs(out).max() * shape

    def chant(self, root, length, sweep):
        """Throat singing: a rough low drone with a whistle that wanders through its harmonics."""
        t = np.arange(int(length * RATE)) / RATE
        out = np.zeros(len(t))
        whistle = 900 + 420 * np.sin(2 * np.pi * t / sweep)
        for h in range(2, 28):
            f = h * root
            weight = .9 / h + .7 * np.exp(-((f - whistle) / 95) ** 2)
            out += weight * np.sin(2 * np.pi * f * t + h * .7)
        out *= 1 + .35 * np.sin(np.pi * root * t)
        return out / np.abs(out).max() * np.clip(t / 2.5, 0, 1) * np.clip((length - t) / 2.5, 0, 1)

    def drum(self, deep=True):
        """A frame drum: struck in the middle (deep) or on the rim."""
        t = np.arange(int((.7 if deep else .16) * RATE)) / RATE
        if deep:
            body = np.sin(2 * np.pi * (88 * t + 4.2 * (1 - np.exp(-t * 28)))) * np.exp(-t * 7)
            return np.tanh(2.6 * body + .5 * self.noise(.7, 200, 1800) * np.exp(-t * 60)) * .8
        return (self.noise(.16, 1400, 6500) + .5 * np.sin(2 * np.pi * 780 * t)) * np.exp(-t * 42) * .6

    def metal(self, pitch):
        t = np.arange(int(2.2 * RATE)) / RATE
        return sum(g * np.sin(2 * np.pi * pitch * r * t) * np.exp(-t * d)
                   for r, g, d in ((1, 1, 2.2), (2.76, .6, 3.4), (5.4, .4, 5), (8.93, .22, 8))) * np.clip(t / .001, 0, 1) * .4

    def brass(self, pitch, length, swell=.45):
        """A low horn section: it opens as it grows louder. Three players, never quite in tune."""
        t = np.arange(int(length * RATE)) / RATE
        push = np.sin(np.pi * np.clip(t / length, 0, 1) ** swell) ** 1.6
        out = np.zeros(len(t))
        for detune in (.996, 1, 1.0045):
            for h in range(1, 15):
                out += np.exp(-h * (.62 - .42 * push)) * np.sin(2 * np.pi * pitch * detune * h * t + h * detune * 9)
        return np.tanh(1.6 * out / np.abs(out).max()) * push

    def water(self, pitch):
        t = np.arange(int(.5 * RATE)) / RATE
        return np.sin(2 * np.pi * (pitch * t + pitch * .9 * t * t)) * np.exp(-t * 15) * np.clip(t / .002, 0, 1)

    # ---------------------------------------------------------------- finish
    def mix(self, room=2.2, fade_in=1.2, fade_out=4.0):
        m = int(room * 2 * RATE)
        t = np.arange(m) / RATE
        tail = self.rng.standard_normal(m) * np.exp(-t * 6.9 / room) * np.clip(t / .012, 0, 1)
        size = fast(self.n + m)
        wet = np.fft.irfft(np.fft.rfft(self.wet, size) * np.fft.rfft(tail, size), size)[:self.n]
        wet *= np.sqrt(np.mean(self.wet ** 2) / max(np.mean(wet ** 2), 1e-12))
        out = self.dry + .9 * wet
        spectrum = np.fft.rfft(out, size)  # the speaker plays nothing useful below 90 Hz
        spectrum *= 1 / (1 + (90 / np.maximum(np.fft.rfftfreq(size, 1 / RATE), 1)) ** 6)
        out = np.fft.irfft(spectrum, size)[:self.n]
        t = np.arange(self.n) / RATE
        out *= np.clip((t - .05) / fade_in, 0, 1) * np.clip((self.seconds - .3 - t) / fade_out, 0, 1) ** 1.4
        return out / np.abs(out).max()


def tone(root, degree):
    return root * 2 ** ((HIJAZ[degree % 7] + 12 * (degree // 7)) / 12)


# ---------------------------------------------------------------- the tracks
def caravan():
    """Arrakis: a throat drone, frame drums in ten, and a lone voice over the sand."""
    beat = .36
    tr = Track(16 * 10 * beat, 10191)
    root = 146.83
    tr.add(0, tr.chant(root / 2, tr.seconds, 13), .5, .4)
    tr.add(0, tr.noise(tr.seconds, 300, 1100) * (.6 + .4 * np.sin(2 * np.pi * np.arange(tr.n) / RATE / 9.6)), .07)
    pattern = "D..tD.t.tt"
    for bar in range(2, 15):
        for i, hit in enumerate(pattern):
            swing = tr.rng.uniform(-.006, .006)
            level = min(1, (bar - 1) / 4)
            if hit == "D":
                tr.add((bar * 10 + i) * beat + swing, tr.drum(True), .62 * level, .25)
            elif hit == "t" and bar > 3:
                tr.add((bar * 10 + i) * beat + swing, tr.drum(False), (.3 if i in (3, 8) else .2) * level, .3)
    for bar, line, vowel in ((3, ((0, 4), (3, 5), (4, 4), (6, 2), (9, 1)), AH), (5, ((0, 2), (2, 1), (5, 0)), OH),
                             (8, ((0, 7), (4, 8), (5, 7), (7, 5), (10, 4)), AH), (10, ((0, 4), (2, 5), (3, 4), (5, 2), (7, 1), (9, 0)), AH),
                             (12, ((0, 2), (3, 1), (6, 0)), OH)):
        notes = [(b * beat, tone(root * 2, d)) for b, d in line]
        tr.add(bar * 10 * beat, tr.voice(notes, (line[-1][0] + 6) * beat, vowel), .42, .55)
    return tr.mix()


def moons():
    """Arrakis Night: wind, water falling in a sietch, a distant voice."""
    tr = Track(60, 1965)
    root = 130.81
    t = np.arange(tr.n) / RATE
    pad = sum(g * np.sin(2 * np.pi * root * r * t + p) * (.7 + .3 * np.sin(2 * np.pi * t / s + p))
              for r, g, s, p in ((1, 1, 15, 0), (1.5, .7, 12, 1), (2, .5, 20, 2), (3, .22, 10, 3), (4, .14, 8.6, 4)))
    tr.add(0, pad / np.abs(pad).max(), .4, .5)
    tr.add(0, tr.noise(60, 350, 900) * (.5 + .5 * np.sin(2 * np.pi * t / 20 - 1)) ** 2, .16, .4)
    for at, d in ((2.4, 9), (5.1, 7), (5.7, 11), (11, 9), (14.6, 12), (17.9, 7), (18.4, 9), (24, 11), (28.2, 7), (31.5, 9), (32.1, 12),
                  (38, 7), (41.3, 11), (45, 9), (45.6, 7), (50.2, 9)):
        tr.add(at, tr.water(tone(root * 2, d)), .3, .7)
    for at, line, length in ((8, ((0, 4), (1.6, 5), (2.4, 4), (4, 2)), 7), (20, ((0, 7), (2.2, 5), (3.2, 4)), 6.5),
                             (34, ((0, 4), (1.2, 2), (2.4, 1), (4.2, 0)), 8), (47, ((0, 2), (1.8, 1), (3.4, 0)), 7)):
        tr.add(at, tr.voice([(b, tone(root * 2, d)) for b, d in line], length, OH, breath=.12), .34, .75)
    return tr.mix(room=3.4)


def foundry():
    """Giedi Prime: machines in five, struck metal and a choir with no warmth."""
    beat = .42
    tr = Track(28 * 5 * beat, 10148)
    t = np.arange(tr.n) / RATE
    hum = np.tanh(3 * np.sin(2 * np.pi * 98 * t) + 1.5 * np.sin(2 * np.pi * 98.7 * t)) * (.6 + .4 * np.sin(2 * np.pi * t / (5 * beat)))
    tr.add(0, hum, .16, .2)
    for bar in range(1, 27):
        level = min(1, bar / 6) * (1 if bar < 24 else .6)
        tr.add(bar * 5 * beat, tr.drum(True), .7 * level, .3)
        tr.add((bar * 5 + 3) * beat, tr.drum(True), .4 * level, .3)
        if bar % 2 and bar > 3:
            tr.add((bar * 5 + 1.5) * beat, tr.metal(311 if bar % 4 == 1 else 277), .24, .55)
        if bar > 7:
            for i in (1, 2, 4, 4.5):
                tr.add((bar * 5 + i) * beat, tr.drum(False), .16, .3)
    for bar, degrees in ((5, (0, 1)), (10, (0, 4)), (15, (1, 5)), (20, (0, 1))):
        for d in degrees:
            tr.add(bar * 5 * beat, tr.voice([(0, tone(196, d))], 8.5, OH, vibrato=.004, breath=.02), .26, .6)
    return tr.mix(room=2.8)


def throne():
    """New Arrakeen: horns under a high roof, a slow drum, and a voice that does not belong to the court."""
    tr = Track(66, 10207)
    root = 110.0
    t = np.arange(tr.n) / RATE
    tr.add(0, tr.chant(root / 2, tr.seconds, 19), .30, .4)
    tr.add(0, tr.noise(66, 250, 800) * (.5 + .5 * np.sin(2 * np.pi * t / 16.5 - 1.2)) ** 2, .10, .4)
    for at, chord, length in ((5, (0, 4), 8), (14, (0, 4, 7), 9), (25, (1, 5), 8), (34, (0, 4, 7), 10), (46, (1, 5, 8), 8), (54.5, (0, 4), 8)):
        for d in chord:
            tr.add(at, tr.brass(tone(root, d), length), .24, .45)
        tr.add(at + length * .42, tr.drum(True), .8, .7)
        tr.add(at + length * .42 + .34, tr.drum(True), .4, .5)
    for at, line, length in ((10, ((0, 7), (1.4, 8), (2.2, 7), (4, 5)), 7), (29.5, ((0, 9), (1.8, 8), (3, 7)), 7), (42, ((0, 5), (1.1, 4), (2.6, 2), (4, 1), (5.4, 0)), 9)):
        tr.add(at, tr.voice([(b, tone(root * 2, d)) for b, d in line], length, AH, breath=.08), .34, .7)
    return tr.mix(room=3.6)


TRACKS = {"caravan": caravan, "moons": moons, "foundry": foundry, "throne": throne}


# --------------------------------------------------------- navigation sounds
def click(name):
    n = int(.085 * RATE)
    t = np.arange(n) / RATE
    noise = np.random.default_rng(7).standard_normal(n)
    if name == "thumper":  # a thumper striking the sand
        out = np.sin(2 * np.pi * (170 * t + 5 * (1 - np.exp(-t * 60)))) * np.exp(-t * 48) + .22 * np.convolve(noise, np.ones(6) / 6, "same") * np.exp(-t * 95)
    elif name == "drop":  # water, the coin of the desert
        out = np.sin(2 * np.pi * (720 * t + 4200 * t * t)) * np.exp(-t * 52)
    elif name == "anvil":
        out = sum(g * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, g, d in ((520, 1, 60), (1435, .5, 75), (2810, .25, 95)))
    else:
        raise ValueError(f"unknown sound: {name}")
    out *= np.clip(t / .0012, 0, 1) * np.clip((t[-1] - t) / .012, 0, 1)
    return out / np.abs(out).max() * .32


def write_wav(path, samples):
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())


def loudness(samples):
    """Integrated loudness in LUFS (ITU-R BS.1770, mono)."""
    size = fast(len(samples))
    f = np.fft.rfftfreq(size, 1 / RATE)
    z = np.exp(-2j * np.pi * f / RATE)
    gain = np.ones(len(f), complex)
    for b, a in (((1.53512485958697, -2.69169618940638, 1.19839281085285), (1, -1.69065929318241, .73248077421585)),
                 ((1, -2, 1), (1, -1.99004745483398, .99007225036621))):
        gain *= (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)
    weighted = np.fft.irfft(np.fft.rfft(samples, size) * gain, size)[:len(samples)]
    step, block = int(.1 * RATE), int(.4 * RATE)
    total = np.concatenate([[0], np.cumsum(weighted ** 2)])
    starts = np.arange(0, len(samples) - block, step)
    power = (total[starts + block] - total[starts]) / block
    level = -.691 + 10 * np.log10(np.maximum(power, 1e-12))
    kept = power[level > -70]
    kept = kept[-.691 + 10 * np.log10(kept) > -.691 + 10 * np.log10(kept.mean()) - 10]
    return float(-.691 + 10 * np.log10(kept.mean()))


def master(samples):
    """Same loudness everywhere, with peaks held under -3 dB."""
    for _ in range(3):
        samples = samples * 10 ** ((LOUDNESS - loudness(samples)) / 20)
        limit = 10 ** (-3 / 20)
        samples = np.where(np.abs(samples) > .7 * limit,
                           np.sign(samples) * limit * (.7 + .3 * np.tanh((np.abs(samples) / limit - .7) / .3)), samples)
    return samples


def build(edition, root):
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is required to make bgm.mp3")
    folder = os.path.join(root, "sound")
    os.makedirs(folder, exist_ok=True)
    write_wav(os.path.join(folder, "change.wav"), click(edition["click"]))
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "bgm.wav")
        write_wav(raw, master(TRACKS[edition["music"]]()))
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-i", raw, "-ar", str(RATE), "-ac", "1", "-b:a", "96k",
                        "-map_metadata", "-1", "-fflags", "+bitexact", os.path.join(folder, "bgm.mp3")], check=True)
