#!/usr/bin/env python3
"""Check a Miyoo Mini Plus theme (RedOnion 4.6.1 or Onion) before installing or publishing it.

  python3 tools/validate.py THEME_FOLDER_OR_ZIP [...]

Exits with 1 when there is an ERROR. A WARNING does not stop a theme from working.
Requires Pillow. ffprobe is optional and enables the sound checks.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

from PIL import Image, ImageFont

APP = "/mnt/SDCARD/miyoo/app/"
CARD_FONTS = {"BPreplayBold.otf", "Exo-2-Bold-Italic.ttf", "Exo-2-Bold-Italic_Universal.ttf", "Helvetica-Neue-2.ttf", "HENB.TTF",
              "wqy-microhei.ttc", "AdobeBlank.ttc", "AdobeBlank.ttf", "MicrosoftYaHeiGB.ttf"}
NO_ACCENTS = {"BPreplayBold.otf"}
LETTERS = "ãõáéíóúâêôàçñüöäßøåčšžłńğşţ"
LANGUAGES = {  # letters the menu draws in each; a font without them shows nothing in their place
    "Czech": "ěřůťďň", "Polish": "ąęśźżł", "Hungarian": "őű", "Romanian": "ăîțș", "Turkish": "ğışİ", "Vietnamese": "ăđơưạảấầẩậắặẹẻếềểệịọỏốồộớợụủứửự",
    "Greek": "αβγδεζηθικλμνξοπρστυφχψωςάέήίόύώΑΒΓΔΣΦΨΩ", "Russian": "абвгдежзийклмнопрстуфхцчшщъыьэюяЖЩЭЮЯ", "Ukrainian": "іїєґІЇЄҐ", "Belarusian": "ўі",
    "Japanese": "設定戻言語明音量消中あいうおかきけしすたてなにのはまるをアイウゲコスタテドナパプメモラリルレンー", "Korean": "게임설정뒤로선택언어밝기소리",
    "Chinese, simplified": "游戏设置返回选择语言亮度音关闭", "Chinese, traditional": "遊戲設定返回選擇語言亮度音關閉",
}
SMALLEST = 16  # below this, letters on the 3.5-inch screen are hard to read
MEDIA = {".png", ".json", ".ttf", ".otf", ".ttc", ".mp3", ".wav", ".txt", ".md", ".jpg"}
MENU_MEMORY, FILE_LIMIT, ZIP_LIMIT = 32 * 2**20, 16 * 2**20, 200 * 2**20

EXACT = {"background": (640, 480), "header-badge": (32, 32)}
USUAL = {
    "bg-title": (640, 60), "tips-bar-bg": (640, 60), "bg-list-s": (640, 60), "bg-list-l": (640, 90), "bg-game-item-n": (154, 170),
    "bg-game-item-f": (154, 170), "bg-ra-list-item": (214, 120), "pop-bg": (640, 330), "icon-A-54": (32, 32), "icon-B-54": (32, 32),
    "icon-folder": (60, 60),
    **{f"ic-{n}-{s}": (156, 328) for n in ("recent", "favorite", "game", "retroarch", "app", "setting") for s in "nf"},
    **{n: (88, 48) for n in ("power-0%-icon", "power-20%-icon", "power-50%-icon", "power-80%-icon", "power-full-icon", "ic-power-charge-100%")},
    **{n: (48, 48) for n in ("icon-Shutdown", "icon-brightness-48", "icon-setting-wifi", "sound-icon", "icon-sleep-48", "color", "fixit",
                             "icon-theme", "icon-language-48", "icon-device-info-48")},
    **{"extra/" + n: (640, 480) for n in ("bootScreen", "Screen_Off", "Screen_Off_Save", "lowBat")},
    **{f"extra/lum{k}": (40, 369) for k in range(11)},
}


def color(value):
    if isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))
    return None


def luminance(c):
    def linear(v):
        v /= 255
        return v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    return .2126 * linear(c[0]) + .7152 * linear(c[1]) + .0722 * linear(c[2])


def contrast(a, b):
    a, b = sorted((luminance(a), luminance(b)))
    return (b + .05) / (a + .05)


def luma(c):
    return (299 * c[0] + 587 * c[1] + 114 * c[2]) // 1000


def probe(path):
    """(codec, sample rate, seconds), or None without ffprobe."""
    if not shutil.which("ffprobe"):
        return None
    out = subprocess.run(["ffprobe", "-v", "quiet", "-of", "json", "-show_streams", "-show_format", path], capture_output=True, text=True).stdout
    data = json.loads(out or "{}")
    streams = [s for s in data.get("streams", []) if s.get("codec_type") == "audio"]
    return (streams[0]["codec_name"], int(streams[0]["sample_rate"]), float(data["format"].get("duration", 0))) if streams else ("nothing playable", 0, 0)


class Report:
    def __init__(self, root):
        self.root, self.skin = root, os.path.join(root, "skin")
        self.errors, self.warnings, self.notes = [], [], []
        self.sizes = {}

    def error(self, text): self.errors.append(text)
    def warn(self, text): self.warnings.append(text)

    def picture(self, name):
        path = os.path.join(self.skin, name + ".png")
        if name not in self.sizes:
            return None
        with Image.open(path) as im:
            return im.convert("RGBA")

    def run(self):
        self.check_safety()
        try:
            with open(os.path.join(self.root, "config.json"), encoding="utf-8") as f:
                self.config = json.load(f)
            if not isinstance(self.config, dict):
                raise ValueError("not a JSON object")
        except (OSError, ValueError) as e:
            self.error(f"config.json is missing or invalid: {e}")
            return self
        self.missing = {}
        for check in (self.check_config, self.check_sizes, self.check_pictures, self.check_icons, self.check_contrast, self.check_charging, self.check_sound, self.check_package):
            check()
        return self

    def section(self, name):
        value = self.config.get(name, {})
        return value if isinstance(value, dict) else {}

    # -------------------------------------------------------------- safety
    def check_safety(self):
        """A theme is data. Its only folder that can reach the rest of the card is system/."""
        for directory, folders, files in os.walk(self.root):
            for name in folders + files:
                full = os.path.join(directory, name)
                where = os.path.relpath(full, self.root)
                if os.path.islink(full):
                    self.error(f"{where} is a link; a theme must hold plain files")
                elif name in files:
                    end = os.path.splitext(name)[1].lower()
                    if where.split(os.sep)[0] == "system":
                        if end != ".png" and name != "accent.txt":
                            self.error(f"{where}: applying the theme would overwrite a system file on the card that is not a picture")
                    elif end not in MEDIA and not name.startswith("."):
                        self.error(f"{where}: unexpected file type; themes need no programs or scripts")
        if os.path.isdir(os.path.join(self.root, "system")):
            self.warn("system/ copies its files over the system's own when the theme is applied (RedOnion)")

    # -------------------------------------------------------------- config
    def check_config(self):
        for key in ("name", "author"):
            if not self.config.get(key):
                self.warn(f'config.json has no "{key}"')
        for key in ("name", "author", "description"):
            if len(str(self.config.get(key, "")).encode()) > 255:
                self.warn(f'"{key}" is over 255 bytes and will be cut')
        self.walk(self.config, "")

    def walk(self, node, prefix):
        for key, value in node.items():
            where = prefix + key
            if isinstance(value, dict):
                self.walk(value, where + ".")
            elif "color" in key.lower() or key == "background":
                if color(value) is None:
                    self.error(f"{where}: colours are #RRGGBB, not {value!r}")
            elif key == "font":
                self.check_font(where, str(value))

    def check_font(self, where, font):
        if font.startswith("/"):
            base = os.path.basename(font)
            if not font.startswith(APP) or base not in CARD_FONTS:
                self.error(f"{where}: {font} is not one of the fonts on the card")
            elif base in NO_ACCENTS:
                self.warn(f"{where}: {base} has no accented letters")
            return
        path = os.path.join(self.root, font)
        if not os.path.isfile(path):
            self.error(f"{where}: {font} is not in the theme")
            return
        try:
            face = ImageFont.truetype(path, 30)
        except OSError as e:
            self.error(f"{where}: {font} does not open ({e})")
            return
        empty = bytes(face.getmask("\U000F1234"))
        missing = "".join(ch for ch in LETTERS if bytes(face.getmask(ch)) == empty)
        if missing:
            self.warn(f"{where}: {font} has no {missing}")
        for language, letters in LANGUAGES.items():
            if any(bytes(face.getmask(ch)) == empty for ch in letters):
                self.missing.setdefault(language, set()).add(font)
        try:
            if face.get_variation_axes():
                self.warn(f"{where}: {font} is a variable font; the device only uses its default weight")
        except OSError:
            pass

    def check_sizes(self):
        """Type sizes, and the letters of the menu's languages."""
        small = []
        for section, key in (("title", "size"), ("hint", "size"), ("list", "size"), ("grid", "grid1x4"), ("grid", "grid3x4"), ("batteryPercentage", "size")):
            size = self.section(section).get(key)
            if size is None:
                continue
            if isinstance(size, bool) or not isinstance(size, int) or not 6 <= size <= 96:
                self.error(f"{section}.{key} must be a whole number of pixels, not {size!r}")
            elif size < SMALLEST:
                small.append(f"{section}.{key} {size}")
        if small:
            self.warn(f"small text, hard to read on a 3.5-inch screen: {', '.join(small)} (at least {SMALLEST} is better)")
        if self.missing:
            self.notes.append("languages whose letters are missing from a font: " + ", ".join(sorted(self.missing)))

    # ------------------------------------------------------------ pictures
    def check_pictures(self):
        memory, odd = 0, []
        for directory, _, files in os.walk(self.skin):
            for file in files:
                if not file.lower().endswith(".png"):
                    continue
                path = os.path.join(directory, file)
                name = os.path.relpath(path, self.skin)[:-4].replace(os.sep, "/")
                try:
                    with Image.open(path) as im:
                        im.load()
                        size, kind = im.size, im.format
                except Exception as e:  # Pillow raises many types for damaged files
                    self.error(f"skin/{name}.png does not open ({e})")
                    continue
                self.sizes[name] = size
                if kind != "PNG":
                    self.warn(f"skin/{name}.png is really a {kind}")
                if max(size) > 2000:
                    self.error(f"skin/{name}.png is {size[0]}x{size[1]}; the menu refuses more than 2000 px")
                if os.path.getsize(path) > FILE_LIMIT:
                    self.error(f"skin/{name}.png is over 16 MB; the menu refuses it")
                if not name.startswith(("extra/", "header/")):
                    memory += size[0] * size[1] * 4
                want = (32, 32) if name.startswith("header/consoles/") else (20, 20) if re.fullmatch(r"header/[a-z]+", name) else EXACT.get(name)
                rows = re.fullmatch(r"bg-list-s_(\d+)", name)
                if want and size != want:
                    self.error(f"skin/{name}.png must be {want[0]}x{want[1]}, not {size[0]}x{size[1]}")
                elif name in USUAL and size != USUAL[name]:
                    odd.append(f"{name} {size[0]}x{size[1]} (usually {USUAL[name][0]}x{USUAL[name][1]})")
                elif rows and 6 <= int(rows[1]) <= 20 and size[1] != 360 // int(rows[1]):
                    self.warn(f"skin/{name}.png is {size[1]} px tall; a row is {360 // int(rows[1])}")
        self.memory = memory
        self.notes.append(f"menu pictures: {memory / 2**20:.1f} MB in memory")
        if memory > MENU_MEMORY:
            self.warn(f"menu pictures need {memory / 2**20:.0f} MB; the menu stops at 32 MB")
        absent = [n for n in (*EXACT, *USUAL) if n not in self.sizes and not (n == "header-badge" and self.section("title").get("align") != "left")]
        if absent:
            self.warn(f"{len(absent)} pictures are absent, the system's own will show: {', '.join(absent[:6])}{'...' if len(absent) > 6 else ''}")
        if odd:
            self.warn(f"{len(odd)} pictures have unusual sizes, check them in a preview: {'; '.join(sorted(odd)[:4])}{'...' if len(odd) > 4 else ''}")

    def check_icons(self):
        """The icon pack, the carousel's pictures and the preview: none may be damaged."""
        count = 0
        for top in ("icons", "consoles", "system"):
            for directory, _, files in os.walk(os.path.join(self.root, top)):
                for file in sorted(files):
                    path = os.path.join(directory, file)
                    where = os.path.relpath(path, self.root).replace(os.sep, "/")
                    if not file.lower().endswith(".png"):
                        continue
                    count += 1
                    try:
                        with Image.open(path) as im:
                            im.load()
                            size, kind = im.size, im.format
                    except Exception as e:  # Pillow raises many types for damaged files
                        self.error(f"{where} does not open ({e})")
                        continue
                    if kind != "PNG":
                        self.warn(f"{where} is really a {kind}")
                    if max(size) > 2000:
                        self.error(f"{where} is {size[0]}x{size[1]}; the menu refuses more than 2000 px")
                    elif where.startswith("icons/rapp/") and size != (192, 72):
                        self.warn(f"{where} is {size[0]}x{size[1]}; Expert mode's tiles are 192x72")
        if count:
            self.notes.append(f"icons and console pictures: {count}")

    def check_contrast(self):
        bar = self.picture("tips-bar-bg")
        hint = color(self.section("hint").get("color"))
        if bar and hint:
            r, g, b, a = bar.getpixel((bar.width // 2, bar.height // 2))
            if a >= 128 and contrast(hint, (r, g, b)) < 4.5:
                self.warn(f"hint.color has a contrast of only {contrast(hint, (r, g, b)):.1f}:1 on tips-bar-bg")
        entries = self.section("list")
        base = color(entries.get("color"))
        bar = self.picture("bg-list-s")
        if not bar or not base:
            return
        y, solid = bar.height // 2, []
        for x in range(60, bar.width - 60, 20):
            r, g, b, a = bar.getpixel((x, y)) if x < bar.width else (0, 0, 0, 0)
            if a >= 128:
                solid.append((r, g, b))
        if not solid:
            self.warn("bg-list-s is transparent; check the selected row in a preview")
            return
        chosen = color(entries.get("selectedcolor")) or base
        worst = min(contrast(chosen, c) for c in solid)
        self.notes.append(f"selected row: {worst:.1f}:1")
        if worst < 3:
            self.error(f"the selected row's text has a contrast of only {worst:.1f}:1; change list.selectedcolor")
        middle = solid[len(solid) // 2]
        app = base if abs(luma(base) - luma(middle)) >= 50 else (28, 28, 30) if luma(middle) > 140 else (255, 255, 255)
        if contrast(app, middle) < 3:
            self.warn(f"in RedOnion's own apps the selected text has {contrast(app, middle):.1f}:1 (they do not read list.selectedcolor)")
        self.stock_contrast = min(contrast(base, c) for c in solid)
        if self.stock_contrast < 3:
            self.warn("on stock Onion the selected row is unreadable: it uses list.color, not list.selectedcolor")
        dialog = self.picture("pop-bg")
        if dialog and self.section("dialog").get("style") != "modern":
            r, g, b, a = dialog.getpixel((dialog.width // 2, dialog.height // 2))
            for name in ("total", "grid"):
                text = color(self.section(name).get("color"))
                if a > 128 and text and contrast(text, (r, g, b)) < 3:
                    self.warn(f"{name}.color is hard to read on pop-bg (classic dialogs)")

    # ------------------------------------------------------ motion and sound
    def check_charging(self):
        found = sorted(int(m[1]) for m in (re.fullmatch(r"extra/chargingState(\d+)", n) for n in self.sizes) if m)
        used = [k for k in found if k < 24]
        if not used:
            return
        if used[0] != 0:
            self.error("chargingState0.png is missing: without it the whole animation is ignored")
        if used != list(range(len(used))):
            self.warn("chargingState numbers have gaps; the remaining frames play in order")
        if len(found) > len(used):
            self.warn("frames after chargingState23 are ignored")
        memory = sum(w * h * 4 for w, h in (self.sizes[f"extra/chargingState{k}"] for k in used)) / 2**20
        self.notes.append(f"charging animation: {len(used)} frames, {memory:.0f} MB in memory")
        path = os.path.join(self.skin, "extra", "chargingState.json")
        if os.path.isfile(path):
            try:
                with open(path) as f:
                    delay = json.load(f).get("frame_delay", 80)
                delay = delay / 1000 if delay >= 10000 else delay
                if delay < 15:
                    self.warn("a frame_delay under 15 ms becomes 15 ms")
            except (ValueError, TypeError, AttributeError) as e:
                self.error(f"chargingState.json is invalid: {e}")

    def check_sound(self):
        music, click = (os.path.join(self.root, "sound", n) for n in ("bgm.mp3", "change.wav"))
        if os.path.isfile(music) and (info := probe(music)):
            codec, rate, seconds = info
            if codec != "mp3":
                self.error(f"bgm.mp3 holds {codec}")
            elif rate != 48000:
                self.error(f"bgm.mp3 is {rate} Hz and will play {48000 / max(rate, 1):.2f}x too fast; convert it to 48000 Hz")
            if os.path.getsize(music) > 8 * 2**20:
                self.warn(f"bgm.mp3 is {os.path.getsize(music) / 2**20:.0f} MB")
            self.notes.append(f"bgm.mp3: {rate} Hz, {seconds:.0f} s, {os.path.getsize(music) / 1024:.0f} KB")
        if os.path.isfile(click) and (info := probe(click)):
            if info[0] != "pcm_s16le":
                self.warn(f"change.wav is {info[0]}; 16-bit PCM is safest")
            if info[2] > .25:
                self.warn(f"change.wav lasts {info[2]:.2f} s; fast scrolling will pile it up")
        if os.path.isfile(os.path.join(self.root, "sound", "bgm_muted.mp3")):
            self.warn("bgm_muted.mp3 is the name the system gives to muted music; ship bgm.mp3")

    def check_package(self):
        path = os.path.join(self.root, "preview.png")
        if not os.path.isfile(path):
            self.warn("no preview.png (480x360), which the official theme repository requires")
        else:
            try:
                with Image.open(path) as im:
                    im.load()
                    if im.size != (480, 360):
                        self.warn("preview.png should be 480x360")
            except Exception as e:
                self.error(f"preview.png does not open ({e})")
        if os.path.isdir(os.path.join(self.root, "consoles", "small")):
            self.error("do not ship consoles/small: RedOnion generates it")
        junk = sorted({n for _, folders, files in os.walk(self.root) for n in files + folders
                       if n in (".DS_Store", "Thumbs.db", "__MACOSX", ".rescaled") or n.endswith((".bak", "_back.png"))})
        if junk:
            self.warn("leftovers to delete: " + ", ".join(junk[:6]))


def check_zip(path, out):
    """Problems of the zip itself. Nothing is extracted unless every entry is safe."""
    report = Report(out)
    with zipfile.ZipFile(path) as z:
        entries = z.infolist()
        for e in entries:
            parts = e.filename.replace("\\", "/").split("/")
            if e.filename.startswith(("/", "\\")) or ".." in parts or ":" in parts[0]:
                report.error(f"zip entry {e.filename!r} points outside the theme folder")
            elif (e.external_attr >> 16) & 0o170000 == 0o120000:
                report.error(f"zip entry {e.filename!r} is a link")
        if sum(e.file_size for e in entries) > ZIP_LIMIT:
            report.error("the zip unpacks to more than 200 MB")
        if report.errors:
            return report, []
        if z.testzip():
            report.error("the zip is damaged")
            return report, []
        z.extractall(out)
    name = os.path.splitext(os.path.basename(path))[0]
    if os.path.isfile(os.path.join(out, "config.json")):
        report.error("config.json is at the top of the zip; the installer looks for a folder with the theme's name")
        return report, []
    folders = sorted(d for d in os.listdir(out) if os.path.isfile(os.path.join(out, d, "config.json")))
    if not folders:
        report.error("no folder with a config.json in the zip")
    elif len(folders) == 1 and folders[0].replace(" ", ".") != name.replace(" ", "."):  # GitHub turns spaces into dots
        report.warn(f"the zip is not named after its folder {folders[0]!r}; it installs, but the official repository asks for it")
    return report, folders


def validate(path):
    """Returns [(title, Report)]."""
    path = path.rstrip("/")
    if os.path.isdir(path):
        return [(os.path.basename(path), Report(path).run())]
    if not zipfile.is_zipfile(path):
        report = Report(path)
        report.error("not a folder or a zip file")
        return [(os.path.basename(path), report)]
    with tempfile.TemporaryDirectory() as tmp:
        package, folders = check_zip(path, tmp)
        reports = [(name, Report(os.path.join(tmp, name)).run()) for name in folders]
    return [(os.path.basename(path), package), *reports]


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    failed = False
    for path in sys.argv[1:]:
        errors = warnings = 0
        for title, report in validate(path):
            print(f"== {title}")
            for text in report.notes:
                print("       ", text)
            for text in report.errors:
                print("ERROR  ", text)
            for text in report.warnings:
                print("WARNING", text)
            errors, warnings = errors + len(report.errors), warnings + len(report.warnings)
        print(f"{errors} error(s), {warnings} warning(s)\n")
        failed |= errors > 0
    sys.exit(failed)


if __name__ == "__main__":
    main()
