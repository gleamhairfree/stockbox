"""Minimal BMP writer for Rockbox skins.

Rockbox loads 24-bit BMPs (magenta FF00FF = transparent) and 32-bit BMPs
with a per-pixel alpha channel (quantised to 4 bits on load).  Pillow's own
BMP writer does not store alpha, so we write the files ourselves.
"""
import struct
from PIL import Image


def save_bmp(img, path, alpha=None):
    """Save a PIL image as BMP.

    alpha=None  -> 32-bit if the image has an alpha channel, else 24-bit
    alpha=True  -> force 32-bit BGRA
    alpha=False -> force 24-bit BGR (alpha dropped)
    """
    if alpha is None:
        alpha = img.mode in ("RGBA", "LA") or "transparency" in img.info
    img = img.convert("RGBA" if alpha else "RGB")
    w, h = img.size
    bpp = 32 if alpha else 24
    row = ((w * bpp // 8) + 3) & ~3
    px = img.load()
    data = bytearray()
    for y in range(h - 1, -1, -1):  # bottom-up
        line = bytearray()
        for x in range(w):
            p = px[x, y]
            if alpha:
                r, g, b, a = p
                line += bytes((b, g, r, a))
            else:
                r, g, b = p
                line += bytes((b, g, r))
        line += b"\0" * (row - len(line))
        data += line
    header = struct.pack("<2sIHHI", b"BM", 14 + 40 + len(data), 0, 0, 54)
    info = struct.pack("<IiiHHIIiiII", 40, w, h, 1, bpp, 0, len(data),
                       2835, 2835, 0, 0)
    with open(path, "wb") as f:
        f.write(header + info + data)


def strip(frames, vertical=True):
    """Join equally sized frames into one strip (Rockbox %xl subimages are
    stacked vertically)."""
    w, h = frames[0].size
    mode = frames[0].mode
    out = Image.new(mode, (w, h * len(frames)) if vertical else (w * len(frames), h))
    for i, f in enumerate(frames):
        out.paste(f, (0, i * h) if vertical else (i * w, 0))
    return out
