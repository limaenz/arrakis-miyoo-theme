#!/bin/sh
# Called only after A. Keep the native menu volume and the other system keys intact.
set -eu
unset LD_PRELOAD
cd /mnt/SDCARD/App/ArrakisMixer
theme="/mnt/SDCARD/Themes/Arrakis Cinema by limaenz"
cfg=/mnt/SDCARD/.tmp_update/config
sys=/mnt/SDCARD/system.json
preset="$cfg/console-view.json"
bgm="$theme/sound/bgm.mp3"
click="$theme/sound/change.wav"
muted="$theme/sound/bgm_muted.mp3"
[ "$(jq -r .theme "$sys")" = "$theme/" ]
[ "$(jq -r .bgmvol "$sys")" = "$5" ]
[ ! -e restore ] || exit 1
mkdir restore
# A backup is a same-volume rename. Restore any completed operations on failure.
undo() {
    for pair in "sys:$sys" "preset:$preset" "bgm:$bgm" "muted:$muted" "click:$click" "flag:$cfg/.bgmMute" "levels:levels"; do
        path=${pair#*:}
        old=restore/${pair%%:*}
        if [ -f "$old" ]; then mv -f "$old" "$path"
        elif [ -f "$old.absent" ]; then rm -f "$path"; fi
    done
    rm -f restore/*.absent
    rmdir restore
}
trap undo EXIT
trap 'exit 1' HUP INT TERM
backup() {
    if [ -f "$1" ]; then mv "$1" "restore/$2"; else : > "restore/$2.absent"; fi
}
if [ "$1" != "$5" ]; then
    # Keep the firmware's one-key-per-line format and check the entire diff.
    sed 's/\("bgmvol"[[:space:]]*:[[:space:]]*\)[0-9][0-9]*/\1'"$1"'/' "$sys" > system.next
    jq -e --slurpfile before "$sys" --argjson v "$1" '. == ($before[0] | .bgmvol=$v)' system.next >/dev/null
fi
if [ "$4" != "$8" ]; then
    jq --argjson m "$4" '.games="carousel" | .carousel.animation=(if $m==0 then "none" else "slide" end)
        | .carousel.duration_ms=(if $m==1 then 100 else 120 end) | .carousel.vsync=($m==2)' "$preset" > motion.next
    jq -e '.games=="carousel"' motion.next >/dev/null
fi
printf '%s %s\n' "$2" "$3" > levels.next
if [ "$2" != "$6" ]; then
    backup "$bgm" bgm
    backup "$muted" muted
    if [ "$2" != 0 ]; then
        backup "$cfg/.bgmMute" flag
        mv music.next "$bgm"
    fi
fi
if [ "$3" != "$7" ]; then backup "$click" click; mv click.next "$click"; fi
if [ "$4" != "$8" ]; then backup "$preset" preset; mv motion.next "$preset"; fi
if [ "$1" != "$5" ]; then
    cp "$sys" restore/sys.copy
    mv restore/sys.copy restore/sys
    mv -f system.next "$sys"
fi
backup levels levels
mv levels.next levels
sync
trap - EXIT INT TERM HUP
rm -f restore/*
rmdir restore
