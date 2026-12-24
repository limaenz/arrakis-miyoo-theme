#!/usr/bin/env python3
"""Build the themes.

  python3 build.py                      every edition, into dist/
  python3 build.py arrakis-night        one edition
  python3 build.py --author "Your Name" --no-zip

An edition is a JSON file in editions/. Copy one, change its colours and build it.
"""

import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from arrakis import __version__, audio, motion, skin  # noqa: E402
from arrakis.config import DISPLAY, TEXT, theme_config  # noqa: E402

FONTS = os.path.join(HERE, "arrakis", "fonts")
COLORS = {"ink", "background", "bar", "panel", "border", "text", "muted", "selection", "selection_end", "selection_text", "accent",
          "accent_text", "danger", "sky_top", "sky_low", "sun", "sand_lit", "sand_dark"}
SCENES = {"desert", "night", "industrial"}


def safe_name(text):
    """Folder names must work on the card's FAT32 file system and inside the device's shell scripts."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,40}", text) or text != text.strip(" ."):
        raise SystemExit(f"use letters, numbers, spaces, '.', '_' and '-' only: {text!r}")
    return text


def load_edition(path):
    with open(path, encoding="utf-8") as f:
        edition = json.load(f)
    problems = [f"missing colour {k}" for k in sorted(COLORS - edition.get("colors", {}).keys())]
    problems += [f"{k} must be #RRGGBB, not {v!r}" for k, v in edition.get("colors", {}).items() if not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(v))]
    for key, allowed in (("scene", SCENES), ("charging", motion.STYLES), ("music", audio.TRACKS), ("click", ("thumper", "drop", "anvil"))):
        if edition.get(key) not in allowed:
            problems.append(f"{key} must be one of {', '.join(sorted(allowed))}")
    for key in ("name", "description", "wordmark"):
        if not edition.get(key):
            problems.append(f"missing {key}")
    if problems:
        raise SystemExit(f"{path}: " + "; ".join(problems))
    edition.setdefault("stock_onion", False)
    return edition


def write_zip(folder, path):
    """A zip that is identical on every run: sorted entries and a fixed date."""
    base = os.path.dirname(folder)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for directory, subfolders, files in os.walk(folder):
            subfolders.sort()
            for name in sorted(files):
                full = os.path.join(directory, name)
                entry = zipfile.ZipInfo(os.path.relpath(full, base), (2024, 3, 1, 0, 0, 0))
                entry.compress_type, entry.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
                with open(full, "rb") as f:
                    z.writestr(entry, f.read())


def build(path, out, author, zipped):
    """Build beside the destination and swap at the end, so a failed build never leaves half a theme."""
    edition = load_edition(path)
    title = f"{safe_name(edition['name'])} by {safe_name(author)}"
    os.makedirs(out, exist_ok=True)
    work = tempfile.mkdtemp(prefix=".build-", dir=out)
    try:
        root = os.path.join(work, title)
        os.makedirs(root)
        with concurrent.futures.ThreadPoolExecutor(3) as threads:
            parts = [threads.submit(skin.Skin(edition, root, os.path.join(FONTS, DISPLAY)).build),
                     threads.submit(motion.build, edition, root), threads.submit(audio.build, edition, root)]
            for part in parts:
                part.result()
        for name in (DISPLAY, TEXT, "OFL-Jost.txt"):
            shutil.copyfile(os.path.join(FONTS, name), os.path.join(root, name))
        shutil.copyfile(os.path.join(HERE, "LICENSE-ASSETS.md"), os.path.join(root, "LICENSE.md"))
        shot = os.path.join(HERE, "docs", "images", os.path.splitext(os.path.basename(path))[0], "preview.png")
        if os.path.isfile(shot):
            shutil.copyfile(shot, os.path.join(root, "preview.png"))
        with open(os.path.join(root, "config.json"), "w", encoding="utf-8") as f:
            json.dump(theme_config(edition, author, __version__), f, indent=2, ensure_ascii=False)
            f.write("\n")
        final = os.path.join(out, title)
        if zipped:
            write_zip(root, os.path.join(work, title + ".zip"))
            os.replace(os.path.join(work, title + ".zip"), final + ".zip")
        if os.path.isdir(final):
            os.rename(final, os.path.join(work, "old"))
        os.rename(root, final)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return final


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("editions", nargs="*", help="names from editions/ (default: all)")
    parser.add_argument("--author", default="limaenz")
    parser.add_argument("--out", default=os.path.join(HERE, "dist"))
    parser.add_argument("--no-zip", action="store_true")
    args = parser.parse_args()
    available = {os.path.splitext(f)[0]: os.path.join(HERE, "editions", f) for f in sorted(os.listdir(os.path.join(HERE, "editions"))) if f.endswith(".json")}
    unknown = [n for n in args.editions if n not in available]
    if unknown:
        parser.error(f"unknown edition: {', '.join(unknown)} (available: {', '.join(available)})")
    names = args.editions or list(available)
    with concurrent.futures.ProcessPoolExecutor(min(3, len(names))) as pool:
        for folder in pool.map(build, [available[n] for n in names], [args.out] * len(names), [args.author] * len(names), [not args.no_zip] * len(names)):
            print(folder)
    zips = sorted(f for f in os.listdir(args.out) if f.endswith(".zip"))
    if zips and not args.no_zip:
        with open(os.path.join(args.out, "SHA256SUMS"), "w") as f:
            for name in zips:
                with open(os.path.join(args.out, name), "rb") as z:
                    f.write(f"{hashlib.sha256(z.read()).hexdigest()}  {name}\n")


if __name__ == "__main__":
    main()
