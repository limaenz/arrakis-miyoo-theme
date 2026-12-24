#!/usr/bin/env python3
"""Put a track you own into your own copy of a theme.

  python3 tools/use_my_music.py "my track.flac" "/path/to/SDCARD/Themes/Arrakis by limaenz" --start 0:30 --length 75

Converts to the only rate the device plays correctly (48000 Hz), evens the loudness and fades both ends so the loop
is not heard. The theme's own music is kept as sound/bgm.original.mp3; --restore puts it back.

The result is for your card only. This project ships no film music: soundtracks are copyrighted, so do not publish
a theme with one in it.
"""

import argparse
import os
import shutil
import subprocess
import tempfile


def seconds(text):
    total = 0.0
    for part in text.split(":"):
        total = total * 60 + float(part)
    return total


def convert(track, target, start, length):
    fade = min(3.0, length / 4)
    filters = (f"loudnorm=I=-20:TP=-3:LRA=9,afade=t=in:d=1,afade=t=out:st={length - fade - .25}:d={fade},apad=whole_dur={length}")
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-ss", str(start), "-t", str(length), "-i", track, "-vn", "-map_metadata", "-1",
                    "-af", filters, "-t", str(length), "-ar", "48000", "-ac", "1", "-c:a", "libmp3lame", "-b:a", "96k", "-f", "mp3", target], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("track", nargs="?", help="any audio file ffmpeg can read")
    parser.add_argument("theme", help="the theme's folder")
    parser.add_argument("--start", type=seconds, default=0.0, help="where to begin, as seconds or m:ss")
    parser.add_argument("--length", type=seconds, default=75.0, help="how long the loop lasts (default 75 seconds)")
    parser.add_argument("--restore", action="store_true", help="put the theme's own music back")
    args = parser.parse_args()
    folder = os.path.join(args.theme, "sound")
    if not os.path.isfile(os.path.join(args.theme, "config.json")):
        parser.error(f"{args.theme} is not a theme folder")
    music, kept = os.path.join(folder, "bgm.mp3"), os.path.join(folder, "bgm.original.mp3")
    if args.restore:
        if not os.path.isfile(kept):
            parser.error("there is no kept original to restore")
        os.replace(kept, music)
        print("restored", music)
        return
    if not args.track or not os.path.isfile(args.track):
        parser.error("give an audio file")
    if not 5 <= args.length <= 600:
        parser.error("--length must be between 5 seconds and 10 minutes")
    os.makedirs(folder, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:  # same disk, so the swap at the end is a rename
        made = os.path.join(tmp, "bgm.mp3")
        convert(args.track, made, args.start, args.length)
        if os.path.isfile(music) and not os.path.isfile(kept):
            shutil.copyfile(music, kept)
        os.replace(made, music)
    print(f"wrote {music} ({os.path.getsize(music) // 1024} KB)")


if __name__ == "__main__":
    main()
