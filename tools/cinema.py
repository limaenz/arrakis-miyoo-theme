"""Prepare a private Arrakis Cinema copy from four local recordings, in the supplied order.

Run after building Arrakis. Nothing in the regular edition or source recordings is modified.
The cue sheet is for the four specific recordings in this edit, not for arbitrary albums.
"""

import argparse
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from build import write_zip  # noqa: E402
from arrakis.canvas import rounded  # noqa: E402

# Input, in/out, overlap with the previous recording (including the wrap).
# Keep the lead-ins and releases within each continuous take. Inputs 2 and 4
# share an opening and finale, so only take 4's distinct middle movement.
CUES = [
    (1, 40, 146, 13.2), # loop at 53.2, voice at ~67 after the wind and drums
    (4, 300, 452, 12),    # sparse bridge, build at 344, release after 436
    (2, 286, 404, 14),    # first attack at 288 under the outgoing bed, final reprise
    (3, 117.8, 184, 10),  # quiet pickup, successive swells, peak at 178
]
RATE = 48000
EQ = "highpass=f=68,bass=g=-2:f=155,pan=stereo|c0=.88*c0+.12*c1|c1=.12*c0+.88*c1"


def ffmpeg(*args):
    return subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-xerror", "-y", *args],
                          check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True).stderr


def level(args, effects, target):
    log = ffmpeg(*args, "-map", "0:a:0", "-af", effects + ",loudnorm=print_format=json", "-f", "null", "-")
    data = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
    loudness, peak = float(data["input_i"]), float(data["input_tp"])
    if not math.isfinite(loudness) or loudness < -60:
        raise ValueError("No usable audio in selected cue")
    return min(target - loudness, -3.5 - peak)


def score(tracks, folder, work):
    inputs, transitions, duration = [], [], 0
    for i, (track, start, end, overlap) in enumerate(CUES):
        source = ["-ss", str(start), "-t", str(end - start), "-i", tracks[track - 1]]
        effects = EQ
        # The opening bed and the last swell meet at the loop boundary.
        if track == 1:
            # Ease into the wind from a quiet seam, then lift the drums.
            effects += (",volume='0.46+0.21*clip((t-13.2)/0.55,0,1)+0.33*clip((t-14)/4,0,1)"
                        "+0.55*clip((t-19)/3,0,1)*clip((44-t)/10,0,1)':eval=frame")
        elif track == 2:
            # Tame the repeated impacts without flattening the quieter bridge.
            effects += ",acompressor=threshold=0.13:ratio=1.7:attack=24:release=240"
        elif track == 3:
            effects += ",volume='1-0.33*clip((t-51)/12,0,1)':eval=frame"
        gain = level(source, effects, -22)
        clip = work / f"{i}.wav"
        ffmpeg(*source, "-map", "0:a:0", "-af", f"{effects},volume={gain}dB",
               "-ar", str(RATE), "-c:a", "pcm_f32le", clip)
        inputs.extend(["-i", clip])
        if i == 0:
            # Move the opening ambience to the end. The file then restarts
            # on the very next sample of the same take after the crossfade.
            split = round(overlap * RATE)
            transitions.extend(["[0:a]asplit[head][body]",
                                f"[head]atrim=end_sample={split}[return]",
                                f"[body]atrim=start_sample={split},asetpts=PTS-STARTPTS[j0]"])
            start += overlap
        else:
            transitions.append(f"[j{i-1}][{i}:a]acrossfade=ns={round(overlap * RATE)}:c1=qsin:c2=qsin[j{i}]")
            duration -= overlap
        print(f"{duration:6.1f}s   input {track}   {start:.1f}–{end:.1f}   {gain:+.1f} dB")
        duration += end - start
    mix = work / "mix.wav"
    wrap = CUES[0][3]
    print(f"{duration-wrap:6.1f}s   return to input 1   {CUES[0][1]}–{CUES[0][1]+wrap}")
    transitions.append(f"[j{i}][return]acrossfade=ns={round(wrap * RATE)}:c1=qsin:c2=qsin,"
                       f"afade=t=in:d=0.005,afade=t=out:st={duration-0.005}:d=0.005[out]")
    ffmpeg(*inputs, "-filter_complex", ";".join(transitions), "-map", "[out]", "-c:a", "pcm_f32le", mix)
    gain = level(["-i", mix], "anull", -22)
    ffmpeg("-i", mix, "-af", f"volume={gain}dB", "-map_metadata", "-1", "-ar", str(RATE), "-ac", "2",
           "-c:a", "libmp3lame", "-b:a", "160k", folder / "bgm.mp3")


def check_loop(path):
    """Verify timing and both sides of the seam after MP3 encoding."""
    samples = round(sum(end - start - overlap for _, start, end, overlap in CUES) * RATE)
    window = RATE // 2
    # Decode in half-second blocks to bound memory on long edits.
    with subprocess.Popen(["ffmpeg", "-v", "error", "-xerror", "-i", path, "-ar", str(RATE),
                           "-ac", "2", "-f", "f32le", "-"], stdout=subprocess.PIPE) as decoder:
        levels, count = [], 0
        while block := decoder.stdout.read(window * 2 * 4):
            pcm = np.frombuffer(block, "<f4")
            levels.append(10 * math.log10(float(np.mean(pcm ** 2)) + 1e-12))
            count += pcm.size // 2
        if decoder.wait() or count != samples:
            raise ValueError(f"Unexpected decoded loop length: {count} samples, expected {samples}")
    if min(levels) < -45 or abs(levels[-1] - levels[0]) > 1:
        raise ValueError("Check for a dropout or a level jump at the loop boundary")


def navigation(track, folder, work):
    # Keep a quiet, band-limited part of the original impact under the short detent.
    hit = work / "hit.wav"
    ffmpeg("-ss", "288.056", "-t", "0.112", "-i", track, "-i", folder / "change.wav",
           "-filter_complex", "[0:a]aformat=channel_layouts=mono,highpass=f=110,lowpass=f=3500,volume=0.78[a];"
           "[1:a]volume=0.65[b];[a][b]amix=inputs=2:normalize=0,afade=t=in:d=0.002,afade=t=out:st=0.036:d=0.075[out]",
           "-map", "[out]", "-c:a", "pcm_f32le", hit)
    log = ffmpeg("-i", hit, "-af", "volumedetect", "-f", "null", "-")
    peak = float(log.split("max_volume: ")[1].split()[0])
    body = work / "body.wav"
    ffmpeg("-i", hit, "-af", f"volume={-10-peak}dB", "-ar", str(RATE), "-ac", "1", "-c:a", "pcm_s16le", body)
    ffmpeg("-i", ROOT / "arrakis/sound/detent.wav", "-ss", "0.041", "-i", body,
           "-filter_complex", "[1:a]highpass=f=220,lowpass=f=1800,volume=0.39,"
           "afade=t=in:d=0.003,afade=t=out:st=0.010:d=0.046[low];"
           "[0:a][low]amix=inputs=2:duration=first:normalize=0,afade=t=out:st=0.048:d=0.016",
           "-ar", str(RATE), "-ac", "1", "-c:a", "pcm_s16le", folder / "change.wav")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tracks", nargs=4, type=Path)
    parser.add_argument("--optimize", action="store_true", help="Repack PNGs losslessly with pyoxipng before archiving")
    args = parser.parse_args()
    if args.optimize:
        from tools.optimize_png import optimize
    for number, _, minimum, _ in CUES:
        track = args.tracks[number - 1]
        length = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", track], text=True)
        if not math.isfinite(float(length)) or float(length) < minimum:
            parser.error(f"{track} is too short for its cue")
    destination = ROOT / "dist" / "personal"
    destination.mkdir(parents=True, exist_ok=True)
    name = "Arrakis Cinema by limaenz"
    with tempfile.TemporaryDirectory(dir=destination) as tmp:
        work = Path(tmp)
        theme = work / name
        shutil.copytree(ROOT / "dist" / "Arrakis by limaenz", theme)
        config = theme / "config.json"
        data = json.loads(config.read_text())
        data.update(name="Arrakis Cinema", description="Private edition with a four-part soundtrack edit.")
        # RedOnion supports a custom caret and text colour. Stock Onion requires a light field.
        data["keyboard"] = {"color": data["list"]["selectedcolor"]}
        field = rounded(592, 52, (0, 0, 592, 52), 2, data["dialog"]["background"], data["dialog"]["bordercolor"], 1)
        field.paste(data["currentpage"]["color"], (1, 50, 591, 52))
        field.save(theme / "skin" / "input.png")
        config.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        license_file = theme / "LICENSE.md"
        terms = license_file.read_text().replace("pictures, animations, icons, music and sounds", "pictures, animations and icons")
        terms = terms.replace("It contains no picture, logo, likeness, recording or music from the books or films.", "")
        license_file.write_text("Private copy. The files in sound/ use local recordings and are excluded from "
                                "the asset licence below. Do not redistribute this copy.\n\n" + terms)
        score(args.tracks, theme / "sound", work)
        check_loop(theme / "sound" / "bgm.mp3")
        navigation(args.tracks[1], theme / "sound", work)
        if args.optimize:
            optimize(theme)
        archive = work / (name + ".zip")
        write_zip(str(theme), str(archive))
        archive.replace(destination / archive.name)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        raise SystemExit(exc.stderr or str(exc)) from exc
