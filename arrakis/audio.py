"""Original music and navigation sounds. Arrakis ships a mastered recording in sound/.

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
AUDIBLE = .62   # strength of what lies above 450 Hz against what lies below: what the speaker plays
HIJAZ = [0, 1, 4, 5, 7, 8, 10]    # the desert
DORIAN = [0, 2, 3, 5, 7, 9, 10]   # the sea
# formants: (centre, width, level)
AH = ((730, 90, 1), (1090, 110, .55), (2540, 160, .30), (3400, 200, .16))
OH = ((450, 80, 1), (800, 90, .45), (2830, 170, .12), (3500, 200, .06))
OO = ((320, 60, 1), (870, 90, .20), (2240, 160, .05), (3300, 200, .03))
EE = ((290, 60, 1), (2290, 150, .40), (3010, 190, .28), (3700, 220, .14))
MM = ((260, 60, 1), (900, 120, .06), (2200, 200, .02))
REED = ((520, 130, 1), (1150, 180, .75), (1900, 260, .28), (3000, 400, .10))       # a duduk: apricot wood and air
PIPE = ((900, 260, .9), (1500, 300, 1), (2600, 400, .7), (3900, 600, .35))         # a chanter: narrow and bright


def fast(n):
    """Next power of two: transforms of other lengths can be many times slower."""
    return 1 << (n - 1).bit_length()


def bands(sound, *edges):
    """Split into bands that add up to the original again."""
    n = sound.shape[-1]
    size = fast(n)
    f = np.maximum(np.fft.rfftfreq(size, 1 / RATE), 1)
    spectrum, out, below = np.fft.rfft(sound, size), [], 0
    for edge in edges:
        upto = 1 / (1 + (f / edge) ** 4)
        out.append(np.fft.irfft(spectrum * (upto - below), size)[..., :n])
        below = upto
    return [*out, np.fft.irfft(spectrum * (1 - below), size)[..., :n]]


def rms(sound):
    return np.sqrt(np.mean(sound ** 2)) + 1e-12


def for_the_speaker(out):
    """A speaker the size of a coin plays almost nothing below 200 Hz. The ear finds a low note from its overtones alone, so the
    bass gives up part of its power and gets overtones instead; then every track gets the same share of what the speaker does play."""
    low, middle, high = bands(out, 170, 450)
    push = low.mean(0) / rms(low) * .9
    bent = np.tanh(push + .45) - np.tanh(.45)                                           # uneven bending: octave and fifth above it
    over = bands(bent, 210, 1100)[1]
    out = low * .52 + middle + high + over * (.55 * rms(low) / rms(over))
    low, high = bands(out, 450)
    share = rms(high) / rms(low)
    return low + high * np.clip(AUDIBLE / share, .8, 2.2)


def ramp(t, start, end):
    return np.clip((t - start) / (end - start), 0, 1)


class Track:
    """A stereo mix with one hall."""

    def __init__(self, seconds, seed):
        self.n = int(seconds * RATE)
        self.seconds, self.rng = seconds, np.random.default_rng(seed)
        self.dry, self.wet = np.zeros((2, self.n)), np.zeros((2, self.n))
        self.time = np.arange(self.n) / RATE

    def add(self, start, sound, gain=1.0, room=.35, pan=0.0):
        """sound is mono, or already stereo with shape (2, n); pan runs from -1 to 1."""
        i = int(start * RATE)
        sound = np.asarray(sound)[..., :max(0, self.n - i)] * gain
        if sound.ndim == 1:
            angle = (pan + 1) * np.pi / 4
            sound = np.stack([np.cos(angle) * sound, np.sin(angle) * sound]) * 1.4142
        self.dry[:, i:i + sound.shape[1]] += sound * (1 - room)
        self.wet[:, i:i + sound.shape[1]] += sound * room

    def noise(self, seconds, low, high):
        n = int(seconds * RATE)
        size = fast(n)
        spectrum = np.fft.rfft(self.rng.standard_normal(size))
        f = np.fft.rfftfreq(size, 1 / RATE)
        spectrum *= 1 / (1 + (low / np.maximum(f, 1)) ** 4) / (1 + (f / high) ** 4)
        out = np.fft.irfft(spectrum, size)[:n]
        return out / np.abs(out).max()

    def drift(self, n, depth, every=.35):
        """Slow random wandering: no player holds a pitch still."""
        points = self.rng.standard_normal(int(n / RATE / every) + 3) * depth
        return np.interp(np.arange(n) / RATE / every, np.arange(len(points)), points)

    # ------------------------------------------------------------- tone maker
    @staticmethod
    def cycle(pitch, formants, tilt=1.0, odd=1.0, top=9000):
        """One period of a wave whose overtones follow the formants; read at any speed it becomes a voice, a reed or a horn."""
        h = np.arange(1, min(96, int(top / pitch)) + 1)
        f = h * pitch
        weight = sum(level * np.exp(-.5 * ((f - centre) / (width * 1.6)) ** 2) for centre, width, level in formants) + .035
        weight = weight / h ** (tilt - .5) * np.where(h % 2, 1, odd)
        size = 2048
        spectrum = np.zeros(size // 2 + 1, complex)
        spectrum[h] = weight * np.exp(1j * (h * h * .37))
        table = np.fft.irfft(spectrum, size)
        return np.append(table, table[0]) / np.sqrt(np.mean(table ** 2))

    @staticmethod
    def read(table, phase):
        at = (phase % 1) * 2048
        i = at.astype(np.int32)
        return table[i] + (table[i + 1] - table[i]) * (at - i)

    def glide(self, notes, length, slur=.12):
        """Pitch over time for notes = [(start, frequency)], sliding into each new one."""
        t = np.arange(int(length * RATE)) / RATE
        times, pitches = [0], [notes[0][1]]
        for (s, f), (_, before) in zip(notes[1:], notes):
            times += [s - slur * .6, s + slur * .4]
            pitches += [before, f]
        return t, np.exp(np.interp(t, times, np.log(pitches)))

    def sing(self, notes, length, vowels=(AH, OH), vibrato=.011, breath=.05, slur=.14, tilt=1.0, odd=1.0, attack=.30, release=.7, rate=5.3):
        """One line that breathes: vibrato that arrives late, vowels that change, air around the note."""
        t, pitch = self.glide(notes, length, slur)
        n = len(t)
        since = t - np.array([s for s, _ in notes])[np.searchsorted([s for s, _ in notes], t, "right") - 1]
        late = ramp(since, .25, .9)
        pitch = pitch * (1 + vibrato * late * np.sin(2 * np.pi * rate * t + self.drift(n, .5)) + self.drift(n, .0016))
        phase = np.cumsum(pitch) / RATE
        mean = float(np.exp(np.mean(np.log(pitch))))
        tables = [self.cycle(mean, v, tilt, odd) for v in vowels]
        where = (np.sin(2 * np.pi * t / max(2.4, length / 2) - 1.2) * .5 + .5) * (len(tables) - 1)
        out = self.read(tables[0], phase) * (1 - np.clip(where, 0, 1))
        if len(tables) > 1:
            out = out + self.read(tables[1], phase) * np.clip(where, 0, 1)
        air = self.noise(length, 1200, 6000)
        dip = 1 - .35 * np.exp(-((since - .02) / .05) ** 2) * (t > .3)    # each new note is touched, not switched
        swell = (.82 + .18 * np.sin(2 * np.pi * t / 3.1 + 1)) * dip
        shape = ramp(t, 0, attack) ** 1.4 * ramp(length - t, 0, release) ** 1.3
        out = (out * swell + breath * 6 * air) * shape
        return out / np.abs(out).max()

    def choir(self, pitches, length, vowels=(OO, AH), voices=5, attack=1.6, release=2.4, swell=True):
        """Many singers per note, each a little late, a little off, and somewhere else on the stage."""
        t = np.arange(int(length * RATE)) / RATE
        out = np.zeros((2, len(t)))
        move = np.sin(np.pi * np.clip(t / length, 0, 1)) ** 1.5 if swell else np.full(len(t), .5)
        for pitch in pitches:
            tables = [self.cycle(pitch, v, 1.15) for v in vowels]
            for _ in range(voices):
                late = self.rng.uniform(0, .25)
                f = pitch * (1 + self.rng.normal(0, .0035) + self.drift(len(t), .0022) + .004 * np.sin(2 * np.pi * self.rng.uniform(4.6, 5.8) * t + self.rng.uniform(0, 6)))
                phase = np.cumsum(f) / RATE + self.rng.random()
                one = self.read(tables[0], phase) * (1 - move) + self.read(tables[1], phase) * move
                one *= ramp(t, late, late + attack) ** 1.5 * ramp(length - t, 0, release) ** 1.4
                angle = self.rng.uniform(.12, .88) * np.pi / 2
                out += np.stack([np.cos(angle) * one, np.sin(angle) * one])
        return out / np.abs(out).max()

    def chant(self, root, length, sweep, growl=.35):
        """Throat singing: a rough low drone with a whistle that wanders through its harmonics."""
        t = np.arange(int(length * RATE)) / RATE
        whistle = 950 + 430 * np.sin(2 * np.pi * t / sweep) + 120 * np.sin(2 * np.pi * t / sweep * 2.7)
        out = np.zeros((2, len(t)))
        for side in (0, 1):
            f = root * (1 + .0018 * (side * 2 - 1) + self.drift(len(t), .0025))
            turns = 2 * np.pi * np.cumsum(f) / RATE
            for h in range(2, 30):
                weight = 1.1 / h ** 1.1 + .55 * np.exp(-((h * root - whistle) / 80) ** 2)
                out[side] += weight * np.sin(h * turns + h * .7)
            out[side] *= 1 + growl * np.sin(turns / 2) + .10 * np.sin(2 * np.pi * 23 * t + side)
        return out / np.abs(out).max() * ramp(t, 0, 3) * ramp(length - t, 0, 3)

    def strings(self, pitches, length, push=.5):
        """Low strings and horns: they open as they grow louder."""
        t = np.arange(int(length * RATE)) / RATE
        bow = np.sin(np.pi * np.clip(t / length, 0, 1) ** push) ** 1.5
        out = np.zeros((2, len(t)))
        for pitch in pitches:
            dark = self.cycle(pitch, ((pitch * 1.5, pitch * 1.6, 1),), 1.4)
            open_ = self.cycle(pitch, ((pitch * 2, pitch * 4, 1), (1400, 900, .5)), 1.0)
            for detune in (-.0042, -.0011, .0017, .0046):
                phase = np.cumsum(pitch * (1 + detune + self.drift(len(t), .0012))) / RATE + self.rng.random()
                one = self.read(dark, phase) * (1 - bow * .8) + self.read(open_, phase) * bow * .8
                pan = np.clip(.5 + detune * 85, .1, .9) * np.pi / 2
                out += np.stack([np.cos(pan) * one, np.sin(pan) * one])
        out = np.tanh(1.5 * out / np.abs(out).max()) * bow
        return out / np.abs(out).max()

    # ------------------------------------------------------------- struck things
    def membrane(self, pitch, length, slap=.5, bend=.35, dull=1.0):
        """A skin has its own overtones; that is why a drum is not a bass note."""
        t = np.arange(int(length * RATE)) / RATE
        fall = 1 + bend * np.exp(-t * 34)
        turns = 2 * np.pi * np.cumsum(pitch * fall) / RATE
        out = sum(g * np.sin(r * turns + p) * np.exp(-t * d / length * dull) for r, g, d, p in (
            (1, 1, 5.2, 0), (1.594, .55, 7.5, .4), (2.136, .36, 9.5, 1), (2.296, .22, 10, 2), (2.653, .20, 12, .6), (2.918, .13, 13, 1.5), (3.6, .10, 16, 0)))
        hand = self.noise(length, 350, 3200) * np.exp(-t * 75) + .5 * self.noise(length, 1800, 7000) * np.exp(-t * 170)
        out = np.tanh(1.7 * out + slap * 1.6 * hand)
        return out * ramp(t, 0, .0015) * ramp(length - t, 0, .04)

    def rim(self):
        t = np.arange(int(.14 * RATE)) / RATE
        out = self.noise(.14, 1500, 7500) * np.exp(-t * 55) + .45 * np.sin(2 * np.pi * 815 * t) * np.exp(-t * 48) + .3 * np.sin(2 * np.pi * 1290 * t) * np.exp(-t * 60)
        return out / np.abs(out).max()

    def pluck(self, pitch, length=1.9, bright=.55):
        """The baliset: nine strings, plucked near the bridge, with a sympathetic one beside each."""
        t = np.arange(int(length * RATE)) / RATE
        out = np.zeros(len(t))
        for h in range(1, 26):
            f = pitch * h * np.sqrt(1 + .00012 * h * h)
            if f > 8500:
                break
            level = abs(np.sin(np.pi * h * .17)) / h ** (1.55 - bright)
            for detune, g in ((1, 1), (1.0017, .55)):
                out += g * level * np.sin(2 * np.pi * f * detune * t + h) * np.exp(-t * (1.7 + .42 * h))
        out += .25 * self.noise(length, 900, 5000) * np.exp(-t * 190)
        return out / np.abs(out).max() * ramp(t, 0, .0012) * ramp(length - t, 0, .15)

    def metal(self, pitch, length=3.2, hard=1.0):
        t = np.arange(int(length * RATE)) / RATE
        out = np.zeros(len(t))
        for r, g, d in ((1, 1, 1.6), (1.51, .5, 2.2), (2.76, .62, 2.6), (4.07, .3, 3.3), (5.40, .42, 4.0), (8.93, .24, 6.5), (13.3, .14, 9)):
            for detune in (.9985, 1.0021):
                out += g * hard ** (r / 5) * np.sin(2 * np.pi * pitch * r * detune * t) * np.exp(-t * d)
        out += .5 * self.noise(length, 2500, 9000) * np.exp(-t * 120)
        return out / np.abs(out).max() * ramp(t, 0, .0008)

    def scrape(self, pitch, length):
        """Bowed iron: noise that only a few resonances let through."""
        n = int(length * RATE)
        size = fast(n)
        f = np.fft.rfftfreq(size, 1 / RATE)
        gate = sum(g / (1 + ((f - pitch * r) / (1.6 + .0018 * pitch * r)) ** 2) for r, g in ((1, 1), (2.76, .8), (4.1, .45), (5.4, .55), (8.93, .3)))
        out = np.fft.irfft(np.fft.rfft(self.rng.standard_normal(size)) * gate, size)[:n]
        t = np.arange(n) / RATE
        return out / np.abs(out).max() * np.sin(np.pi * t / length) ** 1.3

    def whisper(self, length, syllables=3.1):
        """Other memory: words that never become clear."""
        t = np.arange(int(length * RATE)) / RATE
        out = np.zeros((2, len(t)))
        for side in (0, 1):
            for low, high, every, shift in ((500, 1100, 1.0, 0), (1500, 2600, .73, 2), (3200, 6000, .55, 4)):
                beat = np.sin(np.pi * t * syllables * every + shift + self.drift(len(t), 1.4, .5)) ** 2
                out[side] += self.noise(length, low, high) * beat ** 2
        return out / np.abs(out).max() * ramp(t, 0, 1.5) * ramp(length - t, 0, 1.5)

    def water(self, pitch):
        t = np.arange(int(.6 * RATE)) / RATE
        out = np.sin(2 * np.pi * (pitch * t + pitch * .9 * t * t)) * np.exp(-t * 14) + .3 * np.sin(2 * np.pi * pitch * 2.3 * t) * np.exp(-t * 40)
        return out * ramp(t, 0, .002)

    def wind(self, gain=.08, low=280, high=1100, period=11.0):
        """Two gusts that never coincide, one on each side."""
        t = self.time
        body = np.stack([self.noise(self.seconds, low, high) * (.45 + .55 * np.sin(2 * np.pi * t / p + q) ** 2) for p, q in ((period, 0), (period * 1.37, 1.3))])
        edge = np.stack([self.noise(self.seconds, high * 1.4, high * 3) * np.sin(2 * np.pi * t / p + q) ** 6 for p, q in ((period * .81, .4), (period * 1.13, 2))])
        self.add(0, body + .35 * edge, gain, .15)

    # ---------------------------------------------------------------- finish
    def mix(self, room=2.4, fade_in=1.2, fade_out=4.0, bright=1.0):
        """The hall: high notes die first, and the two walls answer differently."""
        m = int(room * 1.7 * RATE)
        t = np.arange(m) / RATE
        size = fast(self.n + m)
        f = np.fft.rfftfreq(size, 1 / RATE)
        out = self.dry.copy()
        for side in (0, 1):
            tail = np.zeros(m)
            for low, high, last in ((120, 500, 1.1), (500, 1800, .92), (1800, 5200, .55 * bright), (5200, 9500, .28 * bright)):
                tail += self.noise(m / RATE, low, high)[:m] * np.exp(-t * 6.9 / (room * last))
            tail *= ramp(t, .016, .040)
            for at, g in ((.013, .8), (.021, -.6), (.034, .5), (.047, -.35)):  # the first walls
                tail[int((at + .004 * side) * RATE)] += g * 3
            wet = np.fft.irfft(np.fft.rfft(self.wet[side] * .85 + self.wet[1 - side] * .15, size) * np.fft.rfft(tail, size), size)[:self.n]
            wet *= np.sqrt(np.mean(self.wet[side] ** 2) / max(np.mean(wet ** 2), 1e-12))
            out[side] += 1.05 * wet
        # the speaker plays nothing useful below 80 Hz, and a little less mud leaves room for the voice
        shape = 1 / (1 + (90 / np.maximum(f, 1)) ** 6) * (1 - .22 * np.exp(-((np.log2(np.maximum(f, 1) / 310)) / .7) ** 2)) / (1 + (f / 15000) ** 8)
        out = np.stack([np.fft.irfft(np.fft.rfft(ch, size) * shape, size)[:self.n] for ch in out])
        out = for_the_speaker(out)
        # glue: the loud passages lean back, slowly and together
        block = RATE // 50
        level = np.sqrt(np.mean((out[:, :self.n // block * block] ** 2).reshape(2, -1, block), axis=(0, 2)))
        level = np.convolve(np.pad(level, 12, "edge"), np.hanning(25) / np.hanning(25).sum(), "valid")
        loud = np.percentile(level, 70)
        gain = np.minimum(1, (loud / np.maximum(level, 1e-9)) ** .45)
        out = out * np.interp(np.arange(self.n), np.arange(len(gain)) * block + block / 2, gain)
        middle, side = out.mean(0), (out[0] - out[1]) / 2 * .62  # the speaker is mono: what differs must not matter
        out = np.stack([middle + side, middle - side])
        t = self.time
        out = out * np.clip((t - .05) / fade_in, 0, 1) * np.clip((self.seconds - .3 - t) / fade_out, 0, 1) ** 1.4
        return out / np.abs(out).max()


def tone(root, degree, scale=HIJAZ):
    return root * 2 ** ((scale[degree % 7] + 12 * (degree // 7)) / 12)


# ---------------------------------------------------------------- the tracks
def caravan():
    """Arrakis: wind, a throat drone, a baliset in ten, frame drums, and a voice over the sand."""
    beat = .34
    bars = 20
    tr = Track(bars * 10 * beat, 10191)
    root = 146.83
    tr.wind(.10)
    tr.add(0, tr.chant(root / 2, tr.seconds, 15), .34, .35)
    low, high, rim = [tr.membrane(82, .85, .5) for _ in range(3)], [tr.membrane(138, .45, .8, .2) for _ in range(3)], [tr.rim() for _ in range(4)]
    figure = ((0, 0), (1.5, 4), (3, 2), (4, 4), (5.5, 7), (7, 4), (8, 5), (9, 4))
    for bar in range(1, 18):
        level = min(1, bar / 4) * (.55 if bar in (9, 10) else 1) * (1 if bar < 16 else .6)
        for i, (at, d) in enumerate(figure):
            if (bar + i) % 7 != 5:  # a player leaves holes
                shift = -1 if bar % 4 == 3 and d else 0
                tr.add((bar * 10 + at) * beat + tr.rng.normal(0, .006), tr.pluck(tone(root, d + shift), bright=.5 + .1 * tr.rng.random()), .20 * level * (1.25 if i == 0 else 1), .3, -.35)
    for bar in range(3, 17):
        if bar in (9, 10):
            continue
        level = min(1, (bar - 2) / 3) * (1.12 if bar > 10 else 1)
        for i, hit in enumerate("D..tD.t.Tt"):
            at = (bar * 10 + i) * beat + tr.rng.normal(0, .005)
            if hit == "D":
                tr.add(at, low[bar % 3], .60 * level, .25)
            elif hit == "T":
                tr.add(at, high[(bar + i) % 3], .34 * level, .3, .25)
            elif hit == "t" and bar > 3:
                tr.add(at, rim[(bar + i) % 4], tr.rng.uniform(.10, .17) * level, .3, .35)
    def line(bar, notes, length, make, gain, pan, scale=2, **more):
        tr.add(bar * 10 * beat, make([(b * beat, tone(root * scale, d)) for b, d in notes], length * beat, **more), gain, .5, pan)
    reed = dict(vowels=(REED,), vibrato=.009, breath=.06, tilt=1.2, odd=1.0, attack=.18, rate=4.8, slur=.20)
    line(2, ((0, 4), (3, 5), (3.6, 4), (6, 2), (9, 1), (12, 0)), 19, tr.sing, .27, .3, 1, **reed)
    line(5, ((0, 4), (3, 5), (4, 4), (6, 2), (9, 1), (11, 2)), 17, tr.sing, .40, -.05, vowels=(AH, OH))
    line(7, ((0, 2), (2, 1), (5, 0)), 14, tr.sing, .36, -.05, vowels=(OH, OO))
    line(9, ((0, 7), (.7, 8), (1.4, 7), (5, 5), (8, 4), (12, 5), (13, 4)), 20, tr.sing, .27, .3, 1, **reed)
    tr.add(9 * 10 * beat, tr.choir([tone(root, d) for d in (0, 4)], 20 * beat, (MM, OO)), .22, .6)
    line(11, ((0, 7), (4, 8), (5, 7), (7, 9), (10, 8), (12, 7)), 18, tr.sing, .44, 0, vowels=(AH, EE))
    tr.add(11 * 10 * beat, tr.choir([tone(root, d) for d in (0, 4, 7)], 30 * beat, (OO, AH)), .34, .55)
    line(13, ((0, 4), (2, 5), (3, 4), (5, 2), (7, 1), (9, 0)), 18, tr.sing, .40, 0, vowels=(AH, OH))
    line(16, ((0, 2), (3, 1), (6, 0)), 18, tr.sing, .28, .3, 1, **reed)
    return tr.mix(2.3)


def moons():
    """Arrakis Night: a sietch asleep. Water, a sleeping choir, whispers, and a reed far off."""
    tr = Track(70, 1965)
    root = 130.81
    tr.wind(.07, 240, 800, 14)
    for at, chord, length in ((0.5, (0, 4), 15), (13, (0, 4, 7), 16), (27, (-2, 2, 5), 14), (39, (0, 4, 9), 16), (53, (0, 4, 7), 15)):
        tr.add(at, tr.choir([tone(root, d) for d in chord], length, (MM, OO), voices=4, attack=3.2, release=4), .36, .6)
    for at, d in ((2.4, 9), (5.1, 7), (5.7, 11), (11, 9), (14.6, 12), (17.9, 7), (18.4, 9), (24, 11), (28.2, 7), (31.5, 9), (32.1, 12),
                  (38, 7), (41.3, 11), (45, 9), (45.6, 7), (50.2, 9), (55.6, 12), (56.3, 9), (61, 7)):
        tr.add(at, tr.water(tone(root * 2, d)), .17, .75, tr.rng.uniform(-.8, .8))
    for k, d in enumerate((0, 4, 7, 4, 9, 7, 4, 2, 0, 4, 7, 11, 9, 7, 5, 4, 0, 4, 7, 4, 2, 1)):  # a baliset, a note at a time
        tr.add(8 + k * 2.25 + tr.rng.normal(0, .03), tr.pluck(tone(root, d), 3.4, .35), .21, .55, .3 * (-1) ** k)
    reed = dict(vowels=(REED,), vibrato=.008, breath=.10, tilt=1.35, attack=.35, release=1.2, rate=4.4, slur=.28)
    for at, notes, length in ((9, ((0, 4), (2.2, 5), (2.9, 4), (4.6, 2)), 8), (22, ((0, 7), (2.4, 5), (3.4, 4), (5, 2)), 8.5),
                              (36, ((0, 4), (1.4, 5), (2.6, 7), (5.2, 4)), 9), (50, ((0, 2), (2, 1), (3.8, 0)), 9)):
        tr.add(at, tr.sing([(b, tone(root, d)) for b, d in notes], length, **reed), .34, .75, .15)
    for at, length in ((16, 9), (33, 8), (46, 9)):
        tr.add(at, tr.whisper(length), .06, .6)
    tr.add(30, tr.sing([(0, tone(root * 2, 4)), (2.4, tone(root * 2, 5)), (3.4, tone(root * 2, 2))], 7.5, (OO, OH), breath=.12), .20, .85, -.3)
    return tr.mix(3.6, bright=.9)


def foundry():
    """Giedi Prime: machines in five, throats like engines, iron under a bow."""
    beat = .40
    bars = 32
    tr = Track(bars * 5 * beat, 10148)
    t = tr.time
    hum = np.tanh(3 * np.sin(2 * np.pi * 98 * t) + 1.5 * np.sin(2 * np.pi * 98.7 * t) + .8 * np.sin(2 * np.pi * 147.4 * t))
    pump = .35 + .65 * (1 - ramp((t / beat) % 5, 0, 1.2) * ramp(5 - (t / beat) % 5, 0, 4))
    tr.add(0, hum * pump, .13, .2)
    big, mid, tick = [tr.membrane(64, 1.3, .7, .5, .8) for _ in range(2)], [tr.membrane(96, .7, .9, .3) for _ in range(3)], [tr.rim() for _ in range(3)]
    iron = {p: tr.metal(p, 3.0, 1.1) for p in (311, 277, 208)}
    for bar in range(1, bars - 2):
        quiet = bar in (15, 16)
        level = min(1, bar / 5) * (.8 if bar >= bars - 5 else 1)
        if not quiet:
            tr.add(bar * 5 * beat, big[bar % 2], .85 * level, .3)
            tr.add((bar * 5 + 3) * beat, mid[bar % 3], .46 * level, .3, -.2)
            if bar > 16:
                tr.add((bar * 5 + 4.5) * beat, mid[(bar + 1) % 3], .34, .3, .2)
        if bar % 2 and bar > 3:
            tr.add((bar * 5 + 1.5) * beat, iron[311 if bar % 4 == 1 else 277], .17, .55, .5)
        if bar % 4 == 0 and bar > 6:
            tr.add((bar * 5 + 4) * beat, iron[208], .17, .6, -.5)
        if bar > 7 and not quiet:
            for i in (1, 2, 2.5, 4, 4.5):
                tr.add((bar * 5 + i) * beat, tick[(bar + int(i * 2)) % 3], .10, .3, .4 * np.sin(i * 3))
    # a rank of soldiers, not singing so much as grinding
    word = ((0, 1.6), (2, .7), (3, 1.5))
    for bar in (*range(9, 15), *range(19, 27)):
        for at, long in word:
            n = long * beat
            voice = tr.sing([(0, tone(98, 1 if bar % 4 == 2 else 0) * (1.0 if at else .97))], max(.3, n), (OH, AH), vibrato=0, breath=.10, attack=.03, release=.12, tilt=.8)
            tt = np.arange(len(voice)) / RATE
            voice = np.tanh(2.6 * voice * (1 + .8 * np.sin(2 * np.pi * 49 * tt)))
            tr.add((bar * 5 + at) * beat, voice, .22 if bar < 19 else .28, .45, -.15 if at else .15)
    for at, pitch, length in ((12, 392, 7), (28, 415, 9), (46, 370, 8), (54, 392, 7)):
        tr.add(at, tr.scrape(pitch, length), .20, .7, .6 * np.sin(at))
    for bar, degrees, length in ((5, (0, 1), 8.5), (13, (0, 4), 9), (20, (1, 5), 8), (25, (0, 1, 4), 9)):
        tr.add(bar * 5 * beat, tr.choir([tone(196, d) for d in degrees], length, (OH, AH), voices=4, attack=.8), .34, .6)
    return tr.mix(2.9)


def throne():
    """New Arrakeen: horns under a high roof, a slow drum, and a voice that does not belong to the court."""
    tr = Track(74, 10207)
    root = 110.0
    tr.wind(.07, 230, 700, 13)
    tr.add(0, tr.chant(root / 2, tr.seconds, 19), .24, .4)
    drum = [tr.membrane(66, 1.5, .5, .5, .8) for _ in range(2)]
    for k, (at, chord, length) in enumerate(((4.5, (0, 4), 9), (14, (0, 4, 7), 10), (25, (1, 5), 9), (35, (0, 4, 7), 11), (47.5, (1, 5, 8), 9), (57, (0, 4, 7), 11))):
        tr.add(at, tr.strings([tone(root, d) for d in chord], length), .50, .45)
        if k:
            tr.add(at + .4, tr.choir([tone(root * 2, d) for d in chord], length, (OO, AH), voices=4), .20 + .04 * k, .6)
        for shift, g in ((0, .85), (.42, .42)):
            tr.add(at + length * .42 + shift, drum[k % 2], g, .55)
        if k > 2:
            for i in range(4):
                tr.add(at + length * .42 + 2.1 + i * .70, drum[i % 2], .36 + .05 * i, .5)
    for at, notes, length, vowels in ((10, ((0, 7), (1.4, 8), (2.2, 7), (4, 5)), 8, (AH, OH)), (21, ((0, 4), (1.2, 5), (2.6, 7), (4.2, 5)), 7.5, (OH, AH)),
                                      (31, ((0, 9), (1.8, 8), (3, 7)), 7.5, (AH, EE)), (43, ((0, 7), (1.1, 8), (1.7, 9), (3.4, 8), (4.4, 7)), 8, (AH, OH)),
                                      (54, ((0, 5), (1.1, 4), (2.6, 2), (4, 1), (5.4, 0)), 10, (AH, OH))):
        tr.add(at, tr.sing([(b, tone(root * 2, d)) for b, d in notes], length, vowels, breath=.07), .36, .65, -.05)
    for k, (at, d) in enumerate(((18.5, 0), (19.2, 4), (19.9, 7), (29.6, 1), (30.3, 5), (40, 0), (40.7, 4), (41.4, 7), (42.1, 9), (66, 4), (66.8, 2), (67.6, 0))):
        tr.add(at, tr.pluck(tone(root, d), 3, .5), .22, .5, .4 * (-1) ** k)
    return tr.mix(3.6)


def tides():
    """Caladan: surf, rain on stone, a drone, and the old pipes of a house about to leave."""
    beat = .62
    tr = Track(76, 10190)
    root = 146.83 / 2 * 1.5  # A
    t = tr.time
    surf = np.stack([tr.noise(tr.seconds, 160, 1300) * (np.sin(np.pi * t / p + q) ** 6 * .8 + .2) for p, q in ((8.3, 0), (9.7, 1.1))])
    tr.add(0, surf, .16, .2)
    rain = np.zeros((2, tr.n))
    at = tr.rng.integers(0, tr.n - 400, 5200)
    rain[tr.rng.integers(0, 2, len(at)), at] = tr.rng.random(len(at)) ** 3
    size = fast(tr.n)
    f = np.fft.rfftfreq(size, 1 / RATE)
    rain = np.fft.irfft(np.fft.rfft(rain, size) * np.exp(-((f - 3600) / 1700) ** 2), size)[:, :tr.n]
    tr.add(0, rain / np.abs(rain).max(), .07, .3)
    drone = tr.choir([root, root * 1.5, root * 2], 58, (PIPE, REED), voices=2, attack=5, release=7, swell=False)
    tr.add(10, drone, .19, .35)
    for at, chord, length in ((3, (0, 4), 11), (15, (0, 2, 4), 11), (25.5, (-1, 1, 4), 11), (36, (-2, 0, 3), 11), (46.5, (0, 4, 7), 13), (59, (0, 2, 4), 12)):
        tr.add(at, tr.strings([tone(root, d, DORIAN) for d in chord], length, .8), .40, .5)
    pipe = dict(vowels=(PIPE,), vibrato=.004, breath=.015, tilt=.75, attack=.06, release=.35, slur=.03, rate=5.6)

    def tune(start, notes, gain):
        """Each long note is cut in with a quick one above it, as pipers do."""
        spelled, now = [], 0.0
        for d, long in notes:
            if long >= 1:
                spelled.append((now * beat, tone(root * 2, d + 2, DORIAN)))
                spelled.append((now * beat + .055, tone(root * 2, d, DORIAN)))
            else:
                spelled.append((now * beat, tone(root * 2, d, DORIAN)))
            now += long
        tr.add(start, tr.sing(spelled, now * beat + .3, **pipe), gain, .5, .1)
    tune(16, ((4, 2), (3, .5), (4, .5), (6, 2), (4, 1), (3, 1), (1, 1), (0, 3), (1, .5), (3, .5), (4, 3)), .20)
    tune(27.5, ((7, 2), (6, .5), (4, .5), (6, 2), (3, 1), (4, 1), (1, 1), (2, 1), (0, 4)), .24)
    tune(47, ((4, 1.5), (6, .5), (7, 2), (8, 1), (7, 1), (6, 1), (4, 2), (3, .5), (1, .5), (0, 5)), .25)
    for at, notes, length in ((38, ((0, 4), (2.0, 6), (3.2, 4), (5.0, 3)), 8.5), (60, ((0, 4), (1.8, 3), (3.2, 1), (4.6, 0)), 9)):
        tr.add(at, tr.sing([(b, tone(root * 2, d, DORIAN)) for b, d in notes], length, (OO, AH), breath=.10), .30, .75, -.15)
    drum = tr.membrane(72, 1.4, .3, .4, .8)
    for at in (15, 25.5, 36, 46.5, 48.98, 51.46, 53.94, 59):
        tr.add(at, drum, .55, .5)
    return tr.mix(3.0)


TRACKS = {"caravan": caravan, "moons": moons, "foundry": foundry, "throne": throne, "tides": tides}
SOUND = os.path.join(os.path.dirname(__file__), "sound")
RECORDINGS = {"sea-of-sand": "sea-of-sand.mp3"}
CLICKS = ("thumper", "drop", "anvil", "latch")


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
    """Mono, or stereo with shape (2, n)."""
    samples = np.asarray(samples)
    with wave.open(path, "wb") as f:
        f.setnchannels(samples.ndim)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes((np.clip(samples, -1, 1).T * 32767).astype("<i2").tobytes())


def loudness(samples):
    """Integrated loudness in LUFS (ITU-R BS.1770); samples is mono or has shape (2, n)."""
    samples = np.atleast_2d(samples)
    n = samples.shape[1]
    size = fast(n)
    f = np.fft.rfftfreq(size, 1 / RATE)
    z = np.exp(-2j * np.pi * f / RATE)
    gain = np.ones(len(f), complex)
    for b, a in (((1.53512485958697, -2.69169618940638, 1.19839281085285), (1, -1.69065929318241, .73248077421585)),
                 ((1, -2, 1), (1, -1.99004745483398, .99007225036621))):
        gain *= (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)
    weighted = np.fft.irfft(np.fft.rfft(samples, size) * gain, size)[:, :n]
    step, block = int(.1 * RATE), int(.4 * RATE)
    total = np.concatenate([[0], np.cumsum((weighted ** 2).sum(0))])
    starts = np.arange(0, n - block, step)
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
    change = os.path.join(folder, "change.wav")
    if edition["click"] == "latch":
        shutil.copyfile(os.path.join(SOUND, "latch.wav"), change)
    else:
        write_wav(change, click(edition["click"]))
    if edition["music"] in RECORDINGS:
        shutil.copyfile(os.path.join(SOUND, RECORDINGS[edition["music"]]), os.path.join(folder, "bgm.mp3"))
        return
    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "bgm.wav")
        write_wav(raw, master(TRACKS[edition["music"]]()))
        subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-i", raw, "-ar", str(RATE), "-b:a", "112k",
                        "-map_metadata", "-1", "-fflags", "+bitexact", os.path.join(folder, "bgm.mp3")], check=True)
