#!/bin/sh
set -eu
cd /mnt/SDCARD/App/ArrakisMixer
export PATH="/mnt/SDCARD/.tmp_update/bin:$PATH"
theme="/mnt/SDCARD/Themes/Arrakis Cinema by limaenz"
config=/mnt/SDCARD/.tmp_update/config
if [ "$(jq -r .theme /mnt/SDCARD/system.json)" != "$theme/" ] || [ ! -d "$theme/sound" ]; then
    infoPanel --title "ARRAKIS" --message "Select Arrakis Cinema in Themes first." --ok
    exit 0
fi
vol=$(jq -er '.bgmvol' /mnt/SDCARD/system.json)
motion=$(jq -r 'if .carousel.animation=="none" then 0 elif .carousel.duration_ms<=105 then 1 else 2 end' "$config/console-view.json")
read -r music click < levels
if [ -f "$config/.bgmMute" ]; then music=0; fi
export LD_PRELOAD=/mnt/SDCARD/miyoo/lib/libpadsp.so
exec ./mixer "$vol" "$music" "$click" "$motion"
