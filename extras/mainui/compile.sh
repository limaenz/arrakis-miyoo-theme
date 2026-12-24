#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$PWD/compiler/ziglang:$PATH"
cd srcdir
flags=(-target arm-linux-gnueabihf.2.28 -mcpu=cortex_a7 -marm -fPIE -pie -O3 -fno-strict-aliasing -ffunction-sections -fdata-sections -Isrc -Ivendor/cjson -DCJSON_HIDE_SYMBOLS -D_FILE_OFFSET_BITS=64 -D_GNU_SOURCE -DMAINUI_ONION -DMAINUI_VERSION='"1.2.1"' -I../sdk/include -I../sdk/include/sqlite3 -I../../live/SDL -std=c11 -Wall -Wextra)
ld=(-s -Wl,--gc-sections -Wl,-rpath,/mnt/SDCARD/.tmp_update/lib:/mnt/SDCARD/miyoo/lib -L../sdk/lib -lsqlite3 -lshmvar ../../live/libs/libSDL-1.2.so.0 ../../live/libs/libSDL_{image-1.2,ttf-2.0}.so.0 -lm -lpthread -ldl)
zig cc "${flags[@]}" $(find src -name '*.c' | sort) vendor/cjson/cJSON.c "${ld[@]}" -o ../MainUI
python3 tools/verify_elf.py ../MainUI
readelf -d ../MainUI | grep -E 'NEEDED|RPATH'
