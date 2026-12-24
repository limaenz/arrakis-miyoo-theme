#!/usr/bin/env bash
# Build the private app from the Cinema ZIP and RedOnion libraries without a device.
set -euo pipefail
cd "$(dirname "$0")/../.."
cache=${MIYOO_PREVIEW_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/miyoo-preview}
engine=$(command -v podman || command -v docker)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
src=extras/mixer
dest=dist/personal/App/ArrakisMixer
mkdir -p "$dest" "$work/libs"
"$engine" run --rm --network none miyoo-preview tar -C /usr/include -cf - SDL | tar xf - -C "$work"
for lib in libSDL-1.2.so.0 libSDL_mixer-1.2.so.0 libSDL_ttf-2.0.so.0 libSDL_image-1.2.so.0; do
    git -C "$cache/redonion" show "1d70a6f87dacabe70372b075144a5eebdadff02b:static/build/miyoo/lib/$lib" > "$work/libs/$lib"
done
"${ZIG:-zig}" cc -target arm-linux-gnueabihf.2.28 -mcpu=cortex_a7 -Os -Wall -Wextra -s \
    -I"$work/SDL" "$src/mixer.c" "$work"/libs/*.so.0 -lm -o "$dest/mixer"
cp "$src"/{config.json,launch.sh,save.sh} "$dest/"
printf '20 20\n' > "$dest/levels"
cp extras/console-view.json dist/personal/console-view.json
python3 - <<'PY'
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
root = Path("dist/personal")
app = root / "App/ArrakisMixer"
theme = "Arrakis Cinema by limaenz"
with ZipFile(root / (theme + ".zip")) as package:
    for asset, name in [("sound/change.wav", "master.wav"), ("sound/bgm.mp3", "master.mp3"),
                        ("icons/app/audiotune.png", "icon.png")]:
        (app / name).write_bytes(package.read(f"{theme}/{asset}"))
with ZipFile(root / "Arrakis-Mixer.zip", "w", ZIP_DEFLATED) as package:
    for name in ("mixer", "master.mp3", "master.wav", "icon.png", "levels", "config.json", "launch.sh", "save.sh"):
        package.write(app / name, f"App/ArrakisMixer/{name}")
PY
