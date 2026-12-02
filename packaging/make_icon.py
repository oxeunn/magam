# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow>=10"]
# ///
"""Draw the Magam icon (a month page with one deadline circled) for every platform.

    uv run packaging/make_icon.py

Writes macos/AppIcon.icns, windows/magam.ico, and ../docs/icon.png. macOS 26+ shows a classic
icon unframed only when its opaque shape is the system squircle on Apple's grid (an 824 px tile
100 px from each edge), so the artwork sits on that tile and the system adds the shadow.
"""

import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
S = 1024
RED = (239, 68, 68)
def vertical_gradient(top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    column = Image.new("RGB", (1, S))
    for y in range(S):
        t = y / (S - 1)
        column.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    return column.resize((S, S))


def squircle_mask(margin: int = 100, exponent: float = 5.0, oversample: int = 4) -> Image.Image:
    """Superellipse |x|^n + |y|^n <= 1, the continuous-corner shape macOS masks app icons with."""
    big = S * oversample
    half = (S - 2 * margin) * oversample / 2
    mask = Image.new("L", (big, big), 0)
    px = mask.load()
    c = big / 2
    for y in range(big):
        dy = abs((y + 0.5 - c) / half)
        if dy > 1:
            continue
        dx_max = (1 - dy**exponent) ** (1 / exponent) * half
        for x in range(int(c - dx_max), int(c + dx_max) + 1):
            px[x, y] = 255
    return mask.resize((S, S), Image.LANCZOS)


def tile(top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    """A transparent canvas holding the squircle tile filled with a top-to-bottom gradient."""
    icon = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    icon.paste(vertical_gradient(top, bottom), (0, 0), squircle_mask())
    return icon


def draw() -> Image.Image:
    icon = tile((124, 58, 237), (67, 26, 140))  # the app's purple
    left, top, right, bottom = 222, 236, 802, 830

    shadow = Image.new("L", (S, S), 0)
    ImageDraw.Draw(shadow).rounded_rectangle((left, top + 18, right, bottom + 18), 64, fill=120)
    icon.paste((30, 10, 70, 255), (0, 0), shadow.filter(ImageFilter.GaussianBlur(22)))

    d = ImageDraw.Draw(icon)
    d.rounded_rectangle((left, top, right, bottom), 64, fill=(255, 255, 255))  # page
    d.rounded_rectangle((left, top, right, top + 150), 64, fill=RED)  # header band
    d.rectangle((left, top + 90, right, top + 150), fill=RED)
    for x in (360, 664):  # binder rings
        d.rounded_rectangle((x - 18, top - 46, x + 18, top + 46), 18, fill=(229, 231, 235))

    # A 5 x 4 grid of days; one is the deadline.
    cols, rows, cell, gap = 5, 4, 70, 24
    gx = left + (right - left - (cols * cell + (cols - 1) * gap)) // 2
    gy = top + 150 + 44
    for r in range(rows):
        for c in range(cols):
            x, y = gx + c * (cell + gap), gy + r * (cell + gap)
            if (r, c) == (2, 3):
                d.ellipse((x - 10, y - 10, x + cell + 10, y + cell + 10), fill=RED)
                d.ellipse((x + 22, y + 22, x + cell - 22, y + cell - 22), fill=(255, 255, 255))
            else:
                d.rounded_rectangle((x, y, x + cell, y + cell), 18, fill=(237, 233, 254) if r or c > 1 else (243, 244, 246))
    return icon


def write_icns(master: Image.Image, path: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        iconset = Path(tmp) / "AppIcon.iconset"
        iconset.mkdir()
        for size in (16, 32, 128, 256, 512):
            master.resize((size, size), Image.LANCZOS).save(iconset / f"icon_{size}x{size}.png")
            master.resize((size * 2, size * 2), Image.LANCZOS).save(iconset / f"icon_{size}x{size}@2x.png")
        subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(path)], check=True)


if __name__ == "__main__":
    icon = draw()
    write_icns(icon, HERE / "macos" / "AppIcon.icns")
    # Windows draws no tile of its own, so its icon is the tile cropped to fill the frame.
    tile_only = icon.crop((100, 100, S - 100, S - 100)).resize((256, 256), Image.LANCZOS)
    tile_only.save(HERE / "windows" / "magam.ico", sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
    (HERE.parent / "docs").mkdir(exist_ok=True)
    icon.resize((256, 256), Image.LANCZOS).save(HERE.parent / "docs" / "icon.png")
    print("wrote AppIcon.icns, magam.ico, docs/icon.png")
