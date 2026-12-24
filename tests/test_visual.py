"""What you see: readable text, right sizes, pictures the menu can use."""

import os
import struct

import numpy as np
import pytest
from conftest import HERE
from PIL import Image, ImageFont
from validate import LANGUAGES, SMALLEST, USUAL, color, contrast, luma, validate

from arrakis import machines, plates
from arrakis.devices import APPS, CONSOLES, POSTER, TILE
from arrakis.machines import EXPERT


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
    assert contrast(color(c["list"]["valuecolor"]), bright) >= 4.5
    assert contrast(color(c["grid"]["color"]), bright) >= 4.5


def test_no_text_is_small(theme):
    """The screen is 3.5 inches wide: letters under 16 pixels are smaller than those of a newspaper."""
    c = theme.config
    sizes = {"title": c["title"]["size"], "hint": c["hint"]["size"], "list": c["list"]["size"], "home and consoles": c["grid"]["grid1x4"], "emulators": c["grid"]["grid3x4"],
             "battery": c["batteryPercentage"]["size"]}
    assert min(sizes.values()) > SMALLEST, sizes
    assert sizes["title"] > sizes["hint"] and sizes["list"] > sizes["home and consoles"], "what matters most is largest"


def test_console_names_fit_the_grid(theme):
    """Allow two pixels for each side of the frame and room for the glyphs."""
    face = ImageFont.truetype(theme.file(theme.config["grid"]["font"]), theme.config["grid"]["grid1x4"])
    tile = picture(theme, "bg-game-item-f")
    width = np.count_nonzero(np.asarray(tile)[tile.height // 2, :, 3] >= 128)
    for name in ("Game Boy Advance", "Commodore Amiga", "Super Nintendo", "Atari 2600", "Master System", "Mega Drive"):
        assert face.getlength(name) <= width - 6, name


def test_popup_highlight_clears_the_frame(theme):
    selection = picture(theme, "bg-list-popup-s")
    assert selection.size == (385, 60)
    left, top, right, bottom = selection.getbbox()
    assert min(left, top, selection.width - right, selection.height - bottom) >= 4
    for rows in range(1, 7):
        panel = picture(theme, f"bg-pop-menu-{rows}")
        assert panel.size == (selection.width, rows * selection.height)
        assert panel.getchannel("A").getextrema() == (255, 255)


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


def home_cells(theme, name, state):
    """Composite at MainUI's four slot positions. Transparent RGB is never displayed."""
    page = picture(theme, "background").rotate(180)
    logo = picture(theme, "miyoo-topbar")
    page.alpha_composite(logo, (20, (60 - logo.height) // 2))
    card = picture(theme, f"ic-{name}-{state}")
    for left in (10, 165, 320, 475):
        cell = page.crop((left, 66, left + 156, 394))
        yield np.asarray(Image.alpha_composite(cell, card).convert("RGB")).astype(float)


def test_home_labels_are_readable_on_the_photographs(theme):
    """The menu writes the names over the lower part of the cards."""
    for name in ("recent", "favorite", "game", "retroarch", "app", "setting"):
        for state, key, least in (("f", "selectedcolor", 4.5), ("n", "color", 4.5)):
            for cell in home_cells(theme, name, state):
                area = cell[199:241, 10:146] if theme.edition["plates"] == "arrakis" else cell[214:238, 20:136]
                area = area.reshape(-1, 3)
                bright = area[np.argsort(area @ plates.LUMA)[-len(area) // 50:]].mean(0)
                assert contrast(color(theme.config["grid"][key]), bright) >= least, (name, state)


def test_arrakis_keeps_the_header_clear_and_portraits_muted(out):
    skin = os.path.join(out, "Arrakis by tester", "skin")
    with Image.open(os.path.join(skin, "miyoo-topbar.png")) as logo:
        assert logo.height <= 60
    for name in ("recent", "favorite", "game", "retroarch", "app", "setting"):
        for state in ("n", "f"):
            with Image.open(os.path.join(skin, f"ic-{name}-{state}.png")) as card:
                body = np.asarray(card.convert("RGBA"))[34:260, 14:142]
                assert body[..., 3].min() == 255, (name, state)
                # Leave highlights in the sky, with deep shadows and low chroma overall.
                rgb = body[..., :3].astype(float)
                assert (rgb @ plates.LUMA).mean() < 100, (name, state)
                assert np.ptp(rgb, axis=2).mean() < 25, (name, state)


def test_signs_stand_out_on_the_photographs(theme):
    for name in ("recent", "favorite", "game", "retroarch", "app", "setting"):
        if theme.edition["plates"] == "arrakis":
            accent = color(theme.colors["accent"])
            for cell in home_cells(theme, name, "f"):
                diamond = cell[253:275, 67:89]
                assert (np.abs(diamond - accent).max(2) < 8).sum() >= 8
                assert contrast(accent, cell[253:275, 60:66].mean((0, 1))) >= 3
        focus = "accent" if theme.edition["plates"] == "arrakis" else "text"
        for state, tint in (("f", theme.colors[focus]), ("n", theme.colors["muted"])):
            area = np.asarray(picture(theme, f"ic-{name}-{state}").convert("RGB")).astype(float)[176:201, 65:91].reshape(-1, 3)
            if theme.edition["plates"] == "arrakis":
                assert (np.abs(area - color(tint)).max(1) < 12).sum() >= 6, (name, state)
            around = area[np.argsort(area @ [.2126, .7152, .0722])[:len(area) // 2]].mean(0)  # the darker half is what lies behind the lines
            assert contrast(color(tint), around) >= 3, (name, state)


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
        for a, b in zip(home_cells(theme, name, "n"), home_cells(theme, name, "f")):
            assert np.abs(a - b).mean() > 12, name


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


def test_arrakis_poster_titles_share_one_centre_and_baseline(out):
    folder = os.path.join(out, "Arrakis by tester", "consoles")
    for _, code, name in CONSOLES.values():
        with Image.open(os.path.join(folder, name + ".png")) as im:
            sky = np.asarray(im.convert("L"))[:45, 1:-1]
        y, x = np.nonzero(sky > 160)
        assert abs((x.min() + x.max() + 1) - sky.shape[1]) <= 1, code
        assert (y.min(), y.max()) == (18, 39), code


def test_glass_lettering_is_centred_inside_each_screen():
    # Before projection the inscription must have equal margins on the glass.
    lit = set()
    for name in (*CONSOLES, *machines.EXTRA):
        level, glow = machines.draw(name, lettering=True, k=6)
        if not np.any((level == machines.GLASS) & (glow > .4)):
            continue
        lit.add(name)
        for panel, ink in zip(np.nonzero(glow), np.nonzero(glow > .4)):
            left, right = ink.min() - panel.min(), panel.max() - ink.max()
            assert min(left, right) >= 3 * 6, name
            assert abs(left - right) <= 3, name  # half a model unit
    assert {"arcade", "gb", "gba", "nds"} <= lit


def test_inlaid_codes_are_flush_and_dimmer_than_glass():
    for name in ("fds", "zxs", "3do", "cd32", "ld", "tape"):
        level, glow = machines.draw(name, lettering=True)
        stone, _ = machines.draw(name)
        assert np.array_equal(level, stone), name
        assert 0 < glow.max() < .5, name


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


@pytest.mark.parametrize("pack,names", [("icons", CONSOLES), ("icons/app", APPS)])
def test_icons_are_all_different(theme, pack, names):
    seen = {}
    for name in names:
        data = Image.open(theme.file(pack, name + ".png")).tobytes()
        assert data not in seen, f"{name} equals {seen.get(data)}"
        seen[data] = name


def test_expert_mode_has_its_own_tiles(theme):
    """One per emulator that RedOnion brings; anything absent would show the system's coloured logo."""
    for name, (_, _, _, folders) in EXPERT.items():
        assert Image.open(theme.file("icons", "rapp", name + ".png")).size == TILE, name
        for folder in folders:
            assert folder == folder.lower(), "the menu looks for lower case"
            assert Image.open(theme.file("skin", "header", "consoles", "expert", folder + ".png")).size == (32, 32), folder
    assert len(EXPERT) >= 73


def test_keyboard_wears_the_theme(theme):
    """Sizes of the stock pictures: the menu places them without scaling."""
    for name, size in {"icon-OK": (54, 26), "icon-L2": (24, 24), "icon-R2": (24, 24), "icon-shift": (22, 20), "icon-shift-active": (22, 20), "icon-abc": (36, 36),
                       "icon-character": (32, 32), "icon-delete": (32, 32), "icon-space": (36, 8), "icon-y": (24, 24), "list-num": (90, 14), "num-bg": (44, 24),
                       "progress-dot": (8, 8)}.items():
        assert picture(theme, name).size == size, name
    strip = np.asarray(picture(theme, "list-num").getchannel("A"))
    assert all(strip[:, 9 * k:9 * k + 9].max() > 150 for k in range(10)), "a digit is missing"


def test_saving_sign_is_visible(theme):
    """The hourglass has to stand out from the sky behind it, bright or dark."""
    im = np.asarray(picture(theme, "extra/Screen_Off_Save").convert("RGB")).astype(float)
    sky = np.concatenate([im[38:82, 540:552].reshape(-1, 3), im[38:82, 604:616].reshape(-1, 3)]).mean(0)
    sign = im[77, 578]  # the middle of its lower bar
    assert contrast(sign, sky) >= 4.5


@pytest.mark.parametrize("language,sample", [
    ("Portuguese", "ãõçáéíóúâêôàÃÕÇ"), ("Spanish", "ñ¿¡üÑ"), ("French", "œèëîïùûÿ"), ("German", "äöüßÄÖÜ"), ("Nordic", "åøæÅØÆ"),
    ("Polish", "ąćęłńóśźżŁ"), ("Czech", "čďěňřšťůž"), ("Turkish", "ğışİĞŞ"), ("Romanian", "ăâîșț"), ("Hungarian", "őűŐŰ"), ("Russian", "абвгдёжзийклщыэюя")])
def test_fonts_have_the_letters_of(theme, language, sample):
    for font in {theme.config[k]["font"] for k in ("title", "hint", "list", "grid", "batteryPercentage")}:
        face = ImageFont.truetype(theme.file(font), 30)
        empty = bytes(face.getmask("\U000F1234"))
        assert not [ch for ch in sample if bytes(face.getmask(ch)) == empty], (font, language)


def test_fonts_have_the_letters_of_every_menu_language(theme):
    """menu-characters.txt holds every character of RedOnion's language files, but for the two that its menu cannot draw: Arabic and Bengali."""
    with open(os.path.join(HERE, "tools", "menu-characters.txt"), encoding="utf-8") as f:
        wanted = {ch for ch in f.read() if ord(ch) > 32}
    for font in ("ArrakisDisplay.ttf", "ArrakisText.ttf"):
        face = ImageFont.truetype(theme.file(font), 20)
        empty = bytes(face.getmask("\U000F1234"))
        assert not [ch for ch in wanted | set("".join(LANGUAGES.values())) if bytes(face.getmask(ch)) == empty], font
    assert not [n for n in validate(theme.path)[0][1].notes if "letters are missing" in n]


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


def test_no_theme_borrows_another_theme_s_scenes():
    """Night, Giedi Prime and New Arrakeen once showed Arrakis in other colours. Compare the shapes: small, grey, equally bright."""
    from arrakis.skin import CARDS
    seen = {}
    for look in plates.LOOKS:
        for name in ("boot", "off", "save", "background", *CARDS):
            small = plates.crop(plates.plate(look, name), 24, 32) @ plates.LUMA
            seen[look, name] = (small - small.mean()) / (small.std() + 1e-6)
    pairs = [(a, b) for a in seen for b in seen if a < b and (seen[a] * seen[b]).mean() > .97]
    assert len(pairs) <= 1, pairs


def test_every_look_has_every_photograph():
    from arrakis.skin import CARDS
    for look in plates.LOOKS:
        for name in ("boot", "off", "save", "background"):
            assert plates.plate(look, name).shape == (480, 640, 3), (look, name)
        for name in CONSOLES:
            assert plates.plate(look, "relics/" + name).shape == (200, 200, 3) and plates.plate(look, "posters/" + name).shape == (390, 294, 3), (look, name)
        for name in {relic for relic, _, _, _ in EXPERT.values()}:
            assert plates.plate(look, "relics/" + name).shape == (200, 200, 3), (look, name)
        for name in CARDS:
            h, w = plates.plate(look, name).shape[:2]
            assert h >= 480 and w >= 264, (look, name)
