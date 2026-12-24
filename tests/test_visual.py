"""What you see: readable text, right sizes, pictures the menu can use."""

import os
import struct

import numpy as np
import pytest
from PIL import Image, ImageFont
from validate import USUAL, color, contrast, luma

from arrakis import plates
from arrakis.devices import APPS, CONSOLES, POSTER


def picture(theme, name):
    with Image.open(theme.file("skin", name + ".png")) as im:
        return im.convert("RGBA")


def bar_colors(theme, name="bg-list-s"):
    im = picture(theme, name)
    return [im.getpixel((x, im.height // 2))[:3] for x in range(20, im.width - 30, 10)]


def test_text_is_readable_on_every_page_of_the_background(theme):
    im = Image.open(theme.file("skin", "background.png")).convert("RGB").rotate(180)
    area = np.asarray(im)[60:420].reshape(-1, 3)
    bright = area[np.argsort(area @ [.2126, .7152, .0722])[-int(len(area) * .001):]].mean(0)  # brightest 0.1 %
    c = theme.config
    assert contrast(color(c["list"]["color"]), bright) >= 4.5
    assert contrast(color(c["list"]["valuecolor"]), bright) >= 3
    assert contrast(color(c["grid"]["color"]), bright) >= 3


def test_header_and_footer_are_readable(theme):
    bar = color(theme.colors["bar"])
    for part in ("title", "hint", "currentpage", "total", "batteryPercentage"):
        assert contrast(color(theme.config[part]["color"]), bar) >= 4.5, part


@pytest.mark.parametrize("bar", ["bg-list-s", "bg-list-l", "bg-list-popup-s"])
def test_selected_text_is_readable_along_the_whole_bar(theme, bar):
    chosen = color(theme.config["list"]["selectedcolor"])
    assert min(contrast(chosen, c) for c in bar_colors(theme, bar)) >= 4.5


def test_selected_text_is_readable_in_redonion_apps(theme):
    """Tweaks, Themes and the others pick their own colour from the bar's brightness."""
    base = color(theme.config["list"]["color"])
    for bar in bar_colors(theme):
        used = base if abs(luma(base) - luma(bar)) >= 50 else (28, 28, 30) if luma(bar) > 140 else (255, 255, 255)
        assert contrast(used, bar) >= 4.5


def test_selected_text_is_readable_on_stock_onion(theme):
    """Stock Onion ignores list.selectedcolor and keeps list.color."""
    assert min(contrast(color(theme.config["list"]["color"]), c) for c in bar_colors(theme)) >= 4.5


def test_selected_row_stands_out(theme):
    """The bar fades to the right, so its bright left edge has to do the work, also over the brightest row."""
    page = np.asarray(Image.open(theme.file("skin", "background.png")).convert("RGB").rotate(180)).astype(float)[60:420, :200]
    bar = np.asarray(picture(theme, "bg-list-s").convert("RGB")).astype(float)
    assert np.abs(bar[30, 0:3] - color(theme.colors["accent"])).max() <= 1, "no bright edge"
    area = page.reshape(-1, 3)
    bright = area[np.argsort(area @ plates.LUMA)[-len(area) // 1000:]].mean(0)
    assert contrast(color(theme.colors["accent"]), bright) >= 3


def test_home_labels_are_readable_on_the_photographs(theme):
    """The menu writes the names over the lower part of the cards."""
    for name in ("recent", "favorite", "game", "retroarch", "app", "setting"):
        for state, key, least in (("f", "selectedcolor", 4.5), ("n", "color", 4.5)):
            area = np.asarray(picture(theme, f"ic-{name}-{state}").convert("RGB")).astype(float)[214:238, 20:136].reshape(-1, 3)
            bright = area[np.argsort(area @ [.2126, .7152, .0722])[-len(area) // 50:]].mean(0)
            assert contrast(color(theme.config["grid"][key]), bright) >= least, (name, state)


def test_dialog_and_buttons_are_readable(theme):
    d = theme.config["dialog"]
    panel = color(d["background"])
    assert contrast(color(d["titlecolor"]), panel) >= 4.5
    assert contrast(color(d["textcolor"]), panel) >= 4.5
    assert contrast(color(d["buttoncolor"]), color(d["buttonbackground"])) >= 4.5
    c = theme.colors
    assert contrast(color(c["accent"]), color(c["accent_text"])) >= 4.5


def test_every_picture_has_the_usual_size(theme):
    for name, size in USUAL.items():
        assert picture(theme, name).size == size, name


def test_a_selection_bar_exists_for_every_row_count(theme):
    for rows in range(6, 21):
        assert picture(theme, f"bg-list-s_{rows}").size == (640, 360 // rows)


def test_background_is_stored_upside_down(theme):
    stored = np.asarray(picture(theme, "background").convert("L")).astype(float)
    upright = plates.background(theme.edition) @ plates.LUMA
    assert np.abs(stored[::-1, ::-1] - upright).mean() < 2 < np.abs(stored - upright).mean()


def test_focus_is_unmistakable(theme):
    """The menu swaps cards at once, without a transition: the two must differ a lot."""
    for name in ("recent", "favorite", "game", "retroarch", "app", "setting"):
        a, b = (np.asarray(picture(theme, f"ic-{name}-{s}")).astype(int) for s in "nf")
        assert np.abs(a - b)[..., :3].mean() > 12, name


def test_brightness_steps_grow(theme):
    fill = [np.asarray(picture(theme, f"extra/lum{k}")).astype(int) for k in range(11)]
    base = [np.abs(f - fill[0]).sum() for f in fill]
    assert base == sorted(base) and len(set(base)) == 11


def test_icon_art_stays_above_its_label(theme):
    """The menu writes the console's name over the last rows of the icon."""
    for name in CONSOLES:
        im = Image.open(theme.file("icons", name + ".png"))
        assert im.size == (120, 130)
        assert im.getchannel("A").getbbox()[3] <= 106, name


def test_icon_pack_is_complete(theme):
    for name, (_, _, folder) in CONSOLES.items():
        assert Image.open(theme.file("skin", "header", "consoles", folder + ".png")).size == (32, 32)
    for name in APPS:
        assert Image.open(theme.file("icons", "app", name + ".png")).size == (74, 74)


def test_carousel_has_a_picture_for_every_console(theme):
    """Named after the folder in Emu/, and no larger than the menu shows: it scales by picking pixels, which looks rough."""
    folders = {folder for _, _, folder in CONSOLES.values()} | {"_default"}
    for sub, size in ((("consoles",), POSTER), (("consoles", "small-src"), (96, 96))):
        names = {f[:-4] for f in os.listdir(theme.file(*sub)) if f.endswith(".png")}
        assert names == folders
        for name in names:
            assert Image.open(theme.file(*sub, name + ".png")).size == size, name
    assert not os.path.exists(theme.file("consoles", "small")), "RedOnion makes these itself"


def test_posters_carry_a_readable_title(theme):
    """White letters in the sky: the picture behind them must be dark enough."""
    for name in ("sfc", "gb", "arcade", "_default"):
        area = np.asarray(Image.open(theme.file("consoles", name + ".png")).convert("RGB")).astype(float)[14:40]
        corner = np.concatenate([area[:, 4:30].reshape(-1, 3), area[:, -30:-4].reshape(-1, 3)])
        assert contrast((255, 255, 255), corner.mean(0)) >= 3, name


def test_fonts_are_not_thickened_or_slanted_by_the_menu(theme):
    """SDL_ttf fakes bold and italics unless the font says that it already is."""
    for font in ("ArrakisDisplay.ttf", "ArrakisText.ttf"):
        with open(theme.file(font), "rb") as f:
            data = f.read()
        tables = {}
        for i in range(struct.unpack(">H", data[4:6])[0]):
            tag, _, offset, _ = struct.unpack(">4sIII", data[12 + 16 * i:28 + 16 * i])
            tables[tag] = offset
        selection, = struct.unpack(">H", data[tables[b"OS/2"] + 62:tables[b"OS/2"] + 64])
        style, = struct.unpack(">H", data[tables[b"head"] + 44:tables[b"head"] + 46])
        assert selection & 0b100001 == 0b100001 and style & 3 == 3, font


def test_console_icons_are_all_different(theme):
    seen = {}
    for name in CONSOLES:
        data = Image.open(theme.file("icons", name + ".png")).tobytes()
        assert data not in seen, f"{name} equals {seen.get(data)}"
        seen[data] = name


@pytest.mark.parametrize("language,sample", [
    ("Portuguese", "ãõçáéíóúâêôàÃÕÇ"), ("Spanish", "ñ¿¡üÑ"), ("French", "œèëîïùûÿ"), ("German", "äöüßÄÖÜ"), ("Nordic", "åøæÅØÆ"),
    ("Polish", "ąćęłńóśźżŁ"), ("Czech", "čďěňřšťůž"), ("Turkish", "ğışİĞŞ"), ("Romanian", "ăâîșț"), ("Hungarian", "őűŐŰ"), ("Russian", "абвгдёжзийклщыэюя")])
def test_fonts_have_the_letters_of(theme, language, sample):
    for font in {theme.config[k]["font"] for k in ("title", "hint", "list", "grid", "batteryPercentage")}:
        face = ImageFont.truetype(theme.file(font), 30)
        empty = bytes(face.getmask("\U000F1234"))
        assert not [ch for ch in sample if bytes(face.getmask(ch)) == empty], (font, language)


def test_numerals_are_distinct_and_equally_wide(theme):
    """A clock or a counter must not jitter, and no digit may pass for another."""
    for font in ("ArrakisDisplay.ttf", "ArrakisText.ttf"):
        face = ImageFont.truetype(theme.file(font), 60)
        assert len({round(face.getlength(d), 2) for d in "0123456789"}) == 1
        pictures = {}
        for ch in "0123456789SBOIZG":
            im = Image.new("L", (90, 90))
            from PIL import ImageDraw
            ImageDraw.Draw(im).text((45, 45), ch, font=face, fill=255, anchor="mm")
            pictures[ch] = np.asarray(im).astype(int) / 255
        for a, b in (("8", "S"), ("8", "B"), ("0", "O"), ("5", "S"), ("2", "Z"), ("6", "G"), ("1", "I"), ("8", "0"), ("6", "8"), ("9", "8"), ("3", "8")):
            differ = np.abs(pictures[a] - pictures[b]).sum() / max(pictures[a].sum(), pictures[b].sum())
            assert differ > .12, (font, a, b, round(differ, 2))


def test_nothing_is_left_blank(theme):
    empty_on_purpose = {"bg-game-item-n", "icon-game", "div-line-h", "div-line-v-01"}
    for directory, _, files in os.walk(theme.file("skin")):
        for f in files:
            if f.endswith(".png") and f[:-4] not in empty_on_purpose:
                im = Image.open(os.path.join(directory, f)).convert("RGBA")
                assert im.getchannel("A").getextrema()[1] > 200, f


def test_every_look_has_every_photograph():
    from arrakis.skin import CARDS
    for look in plates.LOOKS:
        for name in ("boot", "off", "save", "background"):
            assert plates.plate(look, name).shape == (480, 640, 3), (look, name)
        for name in CONSOLES:
            assert plates.plate(look, "relics/" + name).shape == (200, 200, 3) and plates.plate(look, "posters/" + name).shape == (390, 294, 3), (look, name)
        for name in CARDS:
            h, w = plates.plate(look, name).shape[:2]
            assert h >= 480 and w >= 264, (look, name)
