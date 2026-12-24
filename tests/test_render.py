"""The real menu (Open MainUI 1.2.1, as shipped in RedOnion 4.6.1) opens the themes, also damaged ones."""

import os
import random
import shutil
import subprocess

import numpy as np
import pytest
from conftest import EDITIONS, HERE, Theme
from PIL import Image

pytestmark = pytest.mark.render


def render(theme, out, *options):
    done = subprocess.run([os.path.join(HERE, "tools", "preview.sh"), theme, str(out), *options], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr[-2000:]
    return {f: np.asarray(Image.open(os.path.join(out, f)).convert("RGB")).astype(float) for f in sorted(os.listdir(out)) if f[:2].isdigit()}


def test_selection_leaves_borders_intact(out, tmp_path):
    theme = Theme("arrakis", out)
    screens = render(theme.path, tmp_path / "edges", "--edges")
    assert len(screens) == 19
    popups = [(f"0{i + 1}-context.png", 5) for i in range(5)]
    popups.extend([("06-folder.png", 2), ("07-console.png", 2), ("08-app.png", 3)])
    for name, rows in popups:
        with Image.open(theme.file("skin", f"bg-pop-menu-{rows}.png")) as im:
            expected = np.asarray(im.convert("RGB"))
        actual = screens[name][:rows * 60, :385]
        assert np.array_equal(actual[[0, 1, -2, -1]], expected[[0, 1, -2, -1]]), name
        assert np.array_equal(actual[:, [0, 1, -2, -1]], expected[:, [0, 1, -2, -1]]), name
    for row in range(5):
        # Confirm that the navigation script actually moved the gold rail.
        rail = screens[f"0{row + 1}-context.png"][30:300:60, 6, 0]
        assert rail.argmax() == row and rail[row] > 160
    # Game Boy Advance is centred in the third column. Both strokes must
    # remain visible across the label as well as above it.
    edges = screens["16-long-name.png"][190:225, [322, 323, 472, 473]]
    assert edges.min(axis=(0, 1))[0] > 160 and np.ptp(edges, axis=0).max() < 8


@pytest.mark.parametrize("edition", EDITIONS)
def test_every_screen_looks_as_documented(edition, out, tmp_path):
    screens = render(Theme(edition, out).path, tmp_path / "shots")
    assert len(screens) == 15
    for name, now in screens.items():
        assert now.shape == (480, 640, 3)
        with Image.open(os.path.join(HERE, "docs", "images", edition, name)) as im:
            before = np.asarray(im.convert("RGB")).astype(float)
        assert np.abs(now - before).mean() < 2, f"{name} no longer matches docs/images; if the change is intended, update it"


def no_config(f): os.remove(f + "/config.json")
def broken_config(f): open(f + "/config.json", "w").write('{"list": {"size": "big", "color": 7}, "title":')
def no_fonts(f): [os.remove(os.path.join(f, n)) for n in os.listdir(f) if n.endswith(".ttf")]
def no_skin(f): shutil.rmtree(f + "/skin")


def half_the_pictures(f):
    files = sorted(n for n in os.listdir(f + "/skin") if n.endswith(".png"))
    for n in random.Random(1).sample(files, len(files) // 2):
        os.remove(os.path.join(f, "skin", n))


def damaged_pictures(f):
    for n in sorted(os.listdir(f + "/skin"))[::3]:
        path = os.path.join(f, "skin", n)
        if os.path.isfile(path):
            with open(path, "r+b") as h:
                h.truncate(os.path.getsize(path) // 2)


@pytest.mark.parametrize("damage", [no_config, broken_config, no_fonts, no_skin, half_the_pictures, damaged_pictures])
def test_the_menu_still_opens_with(damage, out, tmp_path):
    """A card can lose files. The menu must fall back to its own art, not stop."""
    folder = str(tmp_path / "Damaged by tester")
    shutil.copytree(Theme("arrakis", out).path, folder)
    damage(folder)
    screens = render(folder, tmp_path / "shots")
    assert len(screens) == 15
    assert all(s.std() > 5 for s in screens.values()), "a blank screen"
