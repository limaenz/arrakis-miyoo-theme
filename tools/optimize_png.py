"""Repack a staged theme before zipping it. Requires Pillow and pyoxipng."""
import argparse
import io
from pathlib import Path

import oxipng
from PIL import Image


def optimize(folder):
    saved = changed = total = 0
    for path in sorted(folder.rglob("*.png")):
        if path == folder / "preview.png":
            # Keep the Theme Switcher preview byte-identical to the docs.
            continue
        source = path.read_bytes()
        total += len(source)
        # Keep SDL's original pixel format and the shared charging palette.
        # Never rewrite colour under transparency or remove the alpha channel.
        packed = oxipng.optimize_from_memory(
            source, level=3, optimize_alpha=False, bit_depth_reduction=False,
            color_type_reduction=False, palette_reduction=False, grayscale_reduction=False,
        )
        if len(packed) >= len(source):
            continue
        with Image.open(io.BytesIO(source)) as old, Image.open(io.BytesIO(packed)) as new:
            if (old.size != new.size or old.mode != new.mode or old.getpalette() != new.getpalette()
                    or old.convert("RGBA").tobytes() != new.convert("RGBA").tobytes()):
                raise ValueError(f"PNG mismatch: {path}")
        path.write_bytes(packed)
        saved += len(source) - len(packed)
        changed += 1
    print(f"{changed} PNGs reduced, {total} -> {total - saved} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    root = parser.parse_args().folder
    if not (root / "config.json").is_file() or not (root / "skin").is_dir():
        parser.error("Expected an unpacked theme directory")
    optimize(root)
