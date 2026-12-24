#!/bin/bash
# Render a theme on a PC with RedOnion 4.6.1's own menu code (Open MainUI 1.2.1).
#
#   tools/preview.sh "dist/Arrakis by limaenz" out/arrakis [--gallery|--edges]
#
# Needs podman or docker, git, and python3 with Pillow. The first run downloads and compiles the menu into
# ~/.cache/miyoo-preview; later runs take seconds. The menu (GPL-3.0) is fetched, not bundled with this project.
# The container has no network and sees the card copy read-only.
#
# Not covered: sound, the charging animation, Tweaks, GameSwitcher, and speed on the device.
set -euo pipefail
[ $# -ge 2 ] || { sed -n '2,11p' "$0"; exit 2; }
theme=$(realpath "$1"); mkdir -p "$2"; out=$(realpath "$2"); name=$(basename "$theme")
here=$(dirname "$(realpath "$0")")
cache=${MIYOO_PREVIEW_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/miyoo-preview}; mkdir -p "$cache"; cd "$cache"
engine=$(command -v podman || command -v docker)
menu_tag=v1.2.1
menu_commit=0c11b1f9effc1d80d72a1bdc69d7660e81648a82  # what v1.2.1 was when this was written
onion_tag=RedOnion-v4.6.1-20261223-1d70a6f8
image=miyoo-preview

[ -d menu ] || git -c advice.detachedHead=false clone -q --depth 1 -b "$menu_tag" https://github.com/robcodedev/onionos-mainui-opensource menu
if [ "$(git -C menu rev-parse HEAD)" != "$menu_commit" ]; then
  echo "the menu source is not the expected commit $menu_commit" >&2; exit 1
fi
if [ ! -d redonion ]; then
  git -c advice.detachedHead=false clone -q --depth 1 --filter=blob:none --sparse -b "$onion_tag" https://github.com/Amiga500/Onion redonion
  git -C redonion sparse-checkout set --no-cone '/static/build/miyoo/app/' '/static/build/Themes/Silky RedOnion/icons/'
fi
if ! $engine image inspect "$image" >/dev/null 2>&1; then
  printf '%s\n' 'FROM docker.io/library/debian:bookworm-slim' \
    'RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends build-essential python3 python3-pil libsqlite3-dev libsdl1.2-dev libsdl-image1.2-dev libsdl-ttf2.0-dev >/dev/null' \
    | $engine build -q -t "$image" - >/dev/null
fi
run() { $engine run -i --rm --network none --security-opt label=disable -e SDL_VIDEODRIVER=dummy "$@"; }
[ -x menu/build/MainUI-dev ] || run -v "$cache/menu:/src" -w /src "$image" sh -c 'make -j4 >/tmp/log 2>&1 || { tail -20 /tmp/log; exit 1; }'

# a pretend card, made again every time
card=$(mktemp -d "$cache/card.XXXXXX"); trap 'rm -rf "$card"' EXIT
python3 "$here/preview_card.py" "$card" "$cache/redonion/static/build" "$theme" "${3:-}"

run -e THEME="$name" -v "$cache/menu:/src:ro" -v "$card:/mnt/SDCARD:ro" -v "$card:/base:ro" -v "$out:/out" "$image" bash /base/run.sh
cd "$out"
if compgen -G '*.failed' >/dev/null; then echo "these screens did not render: $(echo *.failed)" >&2; exit 1; fi
python3 - "${3:-}" <<'P'
import glob, os, sys
from PIL import Image
shots = []
for path in sorted(glob.glob("[01][0-9]-*.bmp")):
    im = Image.open(path).convert("RGB")
    im.save(path[:-4] + ".png", optimize=True)
    shots.append(im)
    os.remove(path)
sheet = Image.new("RGB", (3 * 492, -(-len(shots) // 3) * 372), "#202020")
for i, im in enumerate(shots):
    sheet.paste(im.resize((480, 360), Image.LANCZOS), (6 + i % 3 * 492, 6 + i // 3 * 372))
sheet.save("all.png")
if sys.argv[1] != "--edges":
    shots[0].resize((480, 360), Image.LANCZOS).save("preview.png", optimize=True)
print(len(shots), "screens in", os.getcwd())
P
if [ "${3:-}" = --gallery ]; then
  python3 "$here/gallery.py" "$theme" "$out"
fi
