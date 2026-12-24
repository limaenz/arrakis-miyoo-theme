"""Host checks for the optional Cinema mixer. No recordings or device required."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

MIXER = Path(__file__).resolve().parents[1] / "extras/mixer"


@pytest.mark.skipif(not shutil.which("jq"), reason="requires jq")
def test_mixer_commit_and_rollback(tmp_path):
    sd = tmp_path / "card"
    theme = sd / "Themes/Arrakis Cinema by limaenz"
    sound = theme / "sound"
    app = sd / "App/ArrakisMixer"
    config = sd / ".tmp_update/config"
    for path in (sound, app, config):
        path.mkdir(parents=True)
    script = app / "save.sh"
    script.write_text((MIXER / "save.sh").read_text().replace("/mnt/SDCARD", str(sd)))
    system = sd / "system.json"
    settings = dict(theme=str(theme) + "/", vol=14, bgmvol=20, mute=0, language="en.lang")
    system.write_text(json.dumps(settings, indent=2))
    preset = config / "console-view.json"
    preset.write_text('{"carousel":{"gap":40},"custom":1}')
    (app / "levels").write_text("20 20\n")
    (sound / "bgm.mp3").write_bytes(b"original")
    (sound / "change.wav").write_bytes(b"click")

    def save(*values):
        return subprocess.run(["sh", script, *map(str, values)], cwd=app).returncode

    # The second file is missing. The first replacement must be undone.
    (app / "music.next").write_bytes(b"quiet")
    assert save(8, 15, 9, 0, 20, 20, 20, 1) != 0
    assert (sound / "bgm.mp3").read_bytes() == b"original"
    assert (sound / "change.wav").read_bytes() == b"click"
    assert json.loads(system.read_text()) == settings
    assert (app / "levels").read_text() == "20 20\n"
    assert save(8, 0, 20, 0, 20, 20, 20, 1) == 0
    assert not (sound / "bgm.mp3").exists()
    assert json.loads(system.read_text()) == dict(settings, bgmvol=8)
    motion = json.loads(preset.read_text())
    assert motion["custom"] == 1 and motion["carousel"]["gap"] == 40
    assert motion["carousel"]["animation"] == "none"
    (app / "music.next").write_bytes(b"original")
    assert save(20, 20, 20, 1, 8, 0, 20, 0) == 0
    assert (sound / "bgm.mp3").read_bytes() == b"original"
    assert json.loads(system.read_text()) == settings
    assert json.loads(preset.read_text())["carousel"]["duration_ms"] == 100


@pytest.mark.skipif(not shutil.which("cc"), reason="requires a C compiler")
def test_mixer_gain(tmp_path):
    source = tmp_path / "test.c"
    source.write_text(r'''
#include "gain.h"
#include <assert.h>
int main(void) {
    uint8_t frame[480] = {255,251,164,0}, copy[480];
    memset(frame+4,0xaa,32);
    memcpy(copy,frame,sizeof frame);
    assert(music_frame(frame,0) && !memcmp(copy,frame,sizeof frame));
    assert(music_frame(frame,5));
    // Only the four gain fields can change.
    for (int bit=0;bit<480*8;bit++) {
        if (bit>=73 && bit<258 && (bit-73)%59<8) continue;
        assert(!((copy[bit/8]^frame[bit/8]) & (128>>(bit%8))));
    }
    assert(memcmp(copy,frame,sizeof frame));
    frame[2]=0;
    assert(!music_frame(frame,5));
    return 0;
}
''')
    subprocess.run(["cc", "-I", MIXER, source, "-o", tmp_path / "test"], check=True)
    subprocess.run([tmp_path / "test"], check=True)
