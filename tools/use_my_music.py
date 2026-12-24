#!/usr/bin/env python3
"""Put a track you own into your own copy of a theme.

  python3 tools/use_my_music.py "my track.flac" "/path/to/SDCARD/Themes/Arrakis by limaenz" --start 0:30 --length 75
  python3 tools/use_my_music.py "/path/to/SDCARD/Themes/Arrakis by limaenz" --restore

Converts to the only rate the device plays correctly (48000 Hz), evens the loudness and fades both ends so the loop
is not heard. The theme's own music is kept as sound/bgm.original.mp3; --restore puts it back. It also works while the
music is switched off on the device.

The result is for your card only. This project ships no film music: soundtracks are copyrighted, so do not publish
a theme with one in it.
"""

import argparse
import json
import os
import shutil
import subprocess
import tempfile

SHORTEST = 5


def seconds(text):
    total = 0.0
    try:
        for part in text.split(":"):
            total = total * 60 + float(part)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a time; write seconds or m:ss") from None
    if not 0 <= total < 1e6:
        raise argparse.ArgumentTypeError(f"{text!r} is not a usable time")
    return total


def duration(path):
    """Seconds of sound in a file; 0 when it holds none. Decodes the file, because some files state a wrong length."""
    out = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-nostats", "-progress", "-", "-i", path, "-map", "0:a:0", "-f", "null", os.devnull],
                         capture_output=True, text=True).stdout
    times = [line.split("=")[1] for line in out.splitlines() if line.startswith("out_time_us=")]
    return int(times[-1]) / 1e6 if times and times[-1].lstrip("-").isdigit() else 0.0


def loudness(source):
    """What loudnorm measures in a first pass, so that the second changes the level only and leaves the dynamics alone."""
    log = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", *source, "-af", "loudnorm=I=-20:TP=-3:LRA=20:print_format=json", "-f", "null", os.devnull],
                         capture_output=True, text=True).stderr
    return json.loads(log[log.rindex("{"):log.rindex("}") + 1])


def convert(track, target, start, length):
    source = ["-ss", str(start), "-t", str(length), "-i", track, "-map", "0:a:0"]
    m = loudness(source)
    if m["input_i"] in ("-inf", "inf") or float(m["input_i"]) < -60:
        raise SystemExit("that part of the track is silent; choose another --start")
    fade = min(3.0, length / 4)
    level = (f"loudnorm=I=-20:TP=-3:LRA=20:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
             f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}")
    filters = f"{level},aresample=48000,afade=t=in:d=1,afade=t=out:st={length - fade - .25}:d={fade},apad=whole_dur={length}"
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *source, "-map_metadata", "-1", "-af", filters, "-t", str(length),
                    "-ar", "48000", "-ac", "2", "-c:a", "libmp3lame", "-b:a", "128k", "-f", "mp3", target], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("track", nargs="?", help="any audio file ffmpeg can read")
    parser.add_argument("theme", help="the theme's folder")
    parser.add_argument("--start", type=seconds, default=0.0, help="where to begin, as seconds or m:ss")
    parser.add_argument("--length", type=seconds, default=75.0, help="how long the loop lasts (default 75 seconds, or what is left of the track)")
    parser.add_argument("--restore", action="store_true", help="put the theme's own music back")
    args = parser.parse_args()
    folder = os.path.join(args.theme, "sound")
    if not os.path.isfile(os.path.join(args.theme, "config.json")):
        parser.error(f"{args.theme} is not a theme folder")
    music, muted, kept = (os.path.join(folder, n) for n in ("bgm.mp3", "bgm_muted.mp3", "bgm.original.mp3"))
    # RedOnion renames the file when the music is switched off, and back when it is switched on again
    live = muted if os.path.isfile(muted) and not os.path.isfile(music) else music
    if args.restore:
        if not os.path.isfile(kept):
            parser.error("there is no kept original to restore")
        os.replace(kept, live)
        print("restored", live)
        return
    if not args.track or not os.path.isfile(args.track):
        parser.error("give an audio file")
    if not SHORTEST <= args.length <= 600:
        parser.error(f"--length must be between {SHORTEST} seconds and 10 minutes")
    if not shutil.which("ffmpeg"):
        parser.error("ffmpeg is not installed")
    whole = duration(args.track)
    if not whole:
        parser.error(f"{args.track} holds no sound that ffmpeg can read")
    left = whole - args.start
    if left < SHORTEST:
        parser.error(f"the track lasts {whole:.0f} seconds; --start must leave at least {SHORTEST} of them")
    length = min(args.length, left)
    if length < args.length:
        print(f"the track has only {left:.0f} seconds from there: the loop will last that long")
    os.makedirs(folder, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:  # same disk, so the swap at the end is a rename
        made = os.path.join(tmp, "bgm.mp3")
        convert(args.track, made, args.start, length)
        if os.path.isfile(live) and not os.path.isfile(kept):
            copied = os.path.join(tmp, "original.mp3")
            shutil.copyfile(live, copied)
            os.replace(copied, kept)
        os.replace(made, live)
        if live == music and os.path.isfile(muted):  # a leftover: the system would put it over the new one at the next start
            os.remove(muted)
    print(f"wrote {live} ({length:.0f} s, {os.path.getsize(live) // 1024} KB)" + (", silent until the music is switched on" if live == muted else ""))


if __name__ == "__main__":
    main()
