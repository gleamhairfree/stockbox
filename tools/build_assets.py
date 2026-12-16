#!/usr/bin/env python3
"""Generate every bitmap and font of the StockBox themes.

usage: python3 tools/build_assets.py [--fonts] [--convttf PATH] [--ttf-dir DIR]

Bitmaps are always rebuilt.  Fonts are rebuilt only with --fonts: they need
Rockbox's `convttf` tool (rockbox/tools/convttf.c) and Liberation Sans 2.x
(SIL OFL 1.1).  Everything is written into ../.rockbox/.

All artwork is drawn here with Pillow at 4x size and scaled down, so the
themes contain no third-party images.
"""
import argparse
import math
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bmpio import save_bmp, strip  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RB = os.path.join(ROOT, ".rockbox")
SS = 4  # supersampling factor


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def lerp(c1, c2, t):
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c1, c2))


def rgb565(c):
    """Round-trip a colour through RGB565 the way Rockbox does."""
    r, g, b = c[:3]
    x = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
    return (((x >> 8) & 0xF8) | ((x >> 13) & 0x07),
            ((x >> 3) & 0xFC) | ((x >> 9) & 0x03),
            ((x << 3) & 0xF8) | ((x >> 2) & 0x07), 255)


def rb_gradient_rows(start, end, height):
    """Row colours of Rockbox's lcd_gradient_fillrect_part() (selection bar)."""
    a, b = rgb565(hexc(start)), rgb565(hexc(end))
    step_mul = (1 << 16) // height
    h = [(a[i] << 16) + (1 << 15) for i in range(3)]
    st = [(a[i] - b[i]) * step_mul for i in range(3)]
    rows = []
    for _ in range(height):
        rows.append(rgb565(tuple(v >> 16 for v in h)))
        h = [h[i] - st[i] for i in range(3)]
    return rows


def onto_rows(img, rows, y0):
    """Flatten an RGBA image onto horizontal bands: row y of the image gets
    colour rows[y0 + y].  Gives an opaque bitmap that matches what Rockbox
    drew underneath (alpha bitmaps in stock Rockbox blend with the backdrop
    layer, not with the selection bar)."""
    w, h = img.size
    bg = Image.new("RGBA", (w, h))
    for y in range(h):
        for x in range(w):
            bg.putpixel((x, y), rows[y0 + y])
    bg.alpha_composite(img)
    return bg.convert("RGB")


def vgrad(w, h, stops):
    """Vertical gradient. stops = [(pos 0..1, (r,g,b,a)), ...]"""
    im = Image.new("RGBA", (w, h))
    px = im.load()
    for y in range(h):
        t = y / max(1, h - 1)
        for i in range(len(stops) - 1):
            p0, c0 = stops[i]
            p1, c1 = stops[i + 1]
            if p0 <= t <= p1:
                c = lerp(c0, c1, (t - p0) / max(1e-9, p1 - p0))
                break
        else:
            c = stops[-1][1]
        for x in range(w):
            px[x, y] = c
    return im


def big(w, h, fill=(0, 0, 0, 0)):
    """Canvas at supersampled size."""
    im = Image.new("RGBA", (w * SS, h * SS), fill)
    return im, ImageDraw.Draw(im)


def down(im):
    w, h = im.size
    return im.resize((w // SS, h // SS), Image.LANCZOS)


def mask_fill(mask, fill):
    """Return RGBA image: `fill` (colour tuple or RGBA image) through `mask` (L)."""
    if isinstance(fill, tuple):
        out = Image.new("RGBA", mask.size, fill)
    else:
        out = fill.resize(mask.size)
    a = ImageChops.multiply(out.getchannel("A"), mask)
    out.putalpha(a)
    return out


def flatten(im, bg):
    """Composite RGBA image onto a solid background colour -> RGB."""
    base = Image.new("RGBA", im.size, bg)
    base.alpha_composite(im)
    return base.convert("RGB")


def s(v):
    return int(round(v * SS))


# ---- glyph shapes (drawn in a supersampled mask) -------------------------
def glyph_play(d, x, y, w, h, fill=255):
    d.polygon([(s(x), s(y)), (s(x + w), s(y + h / 2)), (s(x), s(y + h))], fill=fill)


def glyph_pause(d, x, y, w, h, fill=255):
    bw = w * 0.36
    d.rectangle([s(x), s(y), s(x + bw), s(y + h)], fill=fill)
    d.rectangle([s(x + w - bw), s(y), s(x + w), s(y + h)], fill=fill)


def glyph_lock(d, x, y, w, h, fill=255, stroke=1.6):
    body_top = y + h * 0.45
    d.rounded_rectangle([s(x), s(body_top), s(x + w), s(y + h)], radius=s(1.2), fill=fill)
    sw = s(stroke)
    d.arc([s(x + w * 0.18), s(y), s(x + w * 0.82), s(y + h * 0.75)], 180, 360, fill=fill, width=sw)
    d.line([s(x + w * 0.18) + sw // 2, s(y + h * 0.37), s(x + w * 0.18) + sw // 2, s(body_top + 1)], fill=fill, width=sw)
    d.line([s(x + w * 0.82) - sw // 2, s(y + h * 0.37), s(x + w * 0.82) - sw // 2, s(body_top + 1)], fill=fill, width=sw)


def glyph_chevron(d, x, y, w, h, fill=255, stroke=1.7):
    d.line([(s(x), s(y)), (s(x + w), s(y + h / 2)), (s(x), s(y + h))], fill=fill, width=s(stroke), joint="curve")
    r = s(stroke) / 2
    for px, py in [(x, y), (x, y + h)]:
        d.ellipse([s(px) - r, s(py) - r, s(px) + r, s(py) + r], fill=fill)


def glyph_note(d, cx, cy, size, fill=255):
    """Beamed pair of eighth notes, centred on cx, cy, `size` tall.

    Proportions follow the stock iPod no-artwork note: big tilted oval
    heads, stems flush with the heads' right edges, and a tall beam
    rising to the right.  Drawn as exact polygons in the supersampled
    mask, so every joint lines up after downsampling."""
    u = size / 100.0
    a, b = 19 * u, 12.5 * u               # head semi-axes
    phi = math.radians(-22)               # head tilt (right end up)
    stem = 11.5 * u
    beam = 26 * u
    rise = 11 * u                         # right note sits this much higher
    c, sn = math.cos(phi), math.sin(phi)
    ext_x = math.hypot(a * c, b * sn)     # head half-width
    ext_y = math.hypot(a * sn, b * c)     # head half-height
    hy0 = cy + 50 * u - ext_y             # left head rests on the bottom
    heads = [(cx - 44 * u + ext_x, hy0), (cx + 44 * u - ext_x, hy0 - rise)]

    def oval(hx, hy, n=96):
        return [(hx + a * math.cos(t) * c - b * math.sin(t) * sn,
                 hy + a * math.cos(t) * sn + b * math.sin(t) * c)
                for t in (2 * math.pi * i / n for i in range(n))]

    rights = []
    for hx, hy in heads:
        rights.append(max(oval(hx, hy, 720)))   # rightmost point of the head
        d.polygon([(s(x), s(y)) for x, y in oval(hx, hy)], fill=fill)
    (x0, _), (x1, _) = rights
    slope = -rise / (x1 - x0)

    def beam_top(x):                      # beam top is at cy - 50u on the right
        return cy - 50 * u + (x - x1) * slope

    for rx, ry in rights:
        lx = rx - stem
        d.polygon([(s(lx), s(beam_top(lx) + 1)), (s(rx), s(beam_top(rx) + 1)),
                   (s(rx), s(ry)), (s(lx), s(ry + 2 * u))], fill=fill)
    xa, xb = x0 - stem, x1
    d.polygon([(s(xa), s(beam_top(xa))), (s(xb), s(beam_top(xb))),
               (s(xb), s(beam_top(xb) + beam)), (s(xa), s(beam_top(xa) + beam))], fill=fill)


def stock_noart(w, h, cx, cy, size):
    """Stock iPod no-artwork picture: white note on a steel-blue diagonal
    gradient, lighter towards the top left, with a soft shadow."""
    im = Image.new("RGBA", (w, h))
    px = im.load()
    stops = [(0, hexc("bcc7d0")), (0.45, hexc("889db0")), (1, hexc("6f87a0"))]
    for y in range(h):
        for x in range(w):
            t = (x / max(1, w - 1) + y / max(1, h - 1)) / 2
            for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
                if t <= p1:
                    px[x, y] = lerp(c0, c1, (t - p0) / (p1 - p0))
                    break
    m, d = L(w, h)
    glyph_note(d, cx, cy, size)
    note = downL(m)
    shadow = note.filter(ImageFilter.GaussianBlur(max(1.0, size / 40)))
    im.alpha_composite(mask_fill(shadow, hexc("2f4258", 110)), (0, 1))
    im.alpha_composite(mask_fill(note, hexc("f8fafc")))
    return im


def L(w, h):
    m = Image.new("L", (w * SS, h * SS), 0)
    d = ImageDraw.Draw(m)
    d._image = m
    return m, d


def downL(m):
    w, h = m.size
    return m.resize((w // SS, h // SS), Image.LANCZOS)


# --------------------------------------------------------------------------
# shared pieces
# --------------------------------------------------------------------------
def battery_frames(style):
    """12 frames for %xd(Bat,%bl) plus 12 charging frames.

    style 'classic': silver case, glossy green fill (iPod classic 2007).
    style 'modern' : thin grey outline, flat green fill (reference build).
    """
    frames, charge = [], []
    if style == "classic":
        W, H = 25, 12
        body_w = 22
    else:
        W, H = 24, 11
        body_w = 21
    for chg in (False, True):
        for i in range(12):
            level = i / 11.0
            im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            if style == "classic":
                # case
                case = vgrad(body_w * SS, H * SS, [(0, hexc("fbfcfd")), (0.5, hexc("e2e5e9")), (1, hexc("c3c8cf"))])
                cm, cd = L(body_w, H)
                cd.rounded_rectangle([0, 0, s(body_w) - 1, s(H) - 1], radius=s(2.2), fill=255)
                im.alpha_composite(mask_fill(cm, case), (0, 0))
                # outline
                d.rounded_rectangle([s(0.5), s(0.5), s(body_w - 0.5), s(H - 0.5)], radius=s(2.2), outline=hexc("5e646c"), width=s(1))
                # nub
                d.rounded_rectangle([s(body_w), s(3.5), s(body_w + 2.6), s(H - 3.5)], radius=s(0.8), fill=hexc("7a8089"))
                # fill
                inner_x0, inner_y0, inner_x1, inner_y1 = 2, 2, body_w - 2, H - 2
                fw = (inner_x1 - inner_x0) * level
                if fw > 0.3:
                    low = level < 0.2 and not chg
                    stops = ([(0, hexc("f5b3a9")), (0.45, hexc("e0503f")), (0.55, hexc("c62f1f")), (1, hexc("d8483a"))] if low else
                             [(0, hexc("c8f5ad")), (0.45, hexc("7fd257")), (0.55, hexc("4dab25")), (1, hexc("63bf38"))])
                    g = vgrad(s(fw), s(inner_y1 - inner_y0), stops)
                    fm, fd = L(int(math.ceil(fw)) + 1, inner_y1 - inner_y0)
                    fd.rounded_rectangle([0, 0, s(fw) - 1, s(inner_y1 - inner_y0) - 1], radius=s(1), fill=255)
                    im.alpha_composite(mask_fill(fm.crop((0, 0, g.size[0], g.size[1])), g), (s(inner_x0), s(inner_y0)))
            else:
                d.rounded_rectangle([s(0.5), s(0.5), s(body_w - 0.5), s(H - 0.5)], radius=s(3), outline=hexc("8e8e93"), width=s(1))
                d.rounded_rectangle([s(body_w + 0.6), s(3.6), s(body_w + 2.2), s(H - 3.6)], radius=s(0.7), fill=hexc("8e8e93"))
                fw = (body_w - 4) * level
                if fw > 0.3:
                    col = hexc("ff3b30") if (level < 0.2 and not chg) else hexc("34c759")
                    d.rounded_rectangle([s(2), s(2), s(2 + fw), s(H - 2)], radius=s(1.5), fill=col)
            if chg:
                # lightning bolt, centred on the body
                bm, bd = L(W, H)
                cx = body_w / 2.0
                pts = [(cx + 1.2, 0.5), (cx - 3.2, H / 2 + 0.6), (cx - 0.2, H / 2 + 0.6),
                       (cx - 1.2, H - 0.5), (cx + 3.2, H / 2 - 0.6), (cx + 0.2, H / 2 - 0.6)]
                bd.polygon([(s(a), s(b)) for a, b in pts], fill=255)
                outline = bm.filter(ImageFilter.MaxFilter(5))
                im.alpha_composite(mask_fill(outline, hexc("ffffff" if style == "classic" else "ffffff")))
                im.alpha_composite(mask_fill(bm, hexc("2b2f36" if style == "classic" else "1c1c1e")))
            (charge if chg else frames).append(down(im))
    return strip(frames), strip(charge)


# --------------------------------------------------------------------------
# CLASSIC
# --------------------------------------------------------------------------
CL_SEL_TOP = "7ab3f3"   # selection bar: top colour
CL_SEL_BOT = "1b5ecb"   # selection bar: bottom colour


# Classic main menu: items whose pane shows a big icon instead of the album
# art, as (icon number from apps/gui/icon.h, picture).  Frame n of
# pane_icons.bmp is entry n here; StockBox-Classic.sbs lists the same
# numbers in the same order.
CLASSIC_PANE_ICONS = [(29, "folder"), (2, "playlist"), (9, "plugins"),
                      (10, "bookmark"), (20, "gear"), (24, "info")]
PANE_ICON_BOX = (24, 18, 110)   # x, y, size of an icon frame inside the pane


def build_classic(out):
    os.makedirs(out, exist_ok=True)
    bat, chg = battery_frames("classic")
    save_bmp(bat, os.path.join(out, "battery.bmp"))
    save_bmp(chg, os.path.join(out, "battery_charge.bmp"))

    # play / pause / ff / rew status (blue gloss with dark edge), 11x12
    fr = []
    for kind in ("play", "pause", "ff", "rew"):
        m, d = L(11, 12)
        if kind == "play":
            glyph_play(d, 1.2, 0.8, 9.2, 10.4)
        elif kind == "pause":
            glyph_pause(d, 1.2, 1.0, 8.6, 10.0)
        else:
            glyph_play(d, 0.3, 1.8, 5.2, 8.4)
            glyph_play(d, 5.3, 1.8, 5.2, 8.4)
            if kind == "rew":
                m = m.transpose(Image.FLIP_LEFT_RIGHT)
        edge = m.filter(ImageFilter.MaxFilter(5))
        im = mask_fill(edge, hexc("1d4f9e"))
        g = vgrad(m.size[0], m.size[1], [(0, hexc("bfe0ff")), (0.5, hexc("5aa2ee")), (0.52, hexc("2f78d8")), (1, hexc("3f8de6"))])
        inner = m.filter(ImageFilter.MinFilter(3))
        im.alpha_composite(mask_fill(inner, g))
        fr.append(down(im))
    save_bmp(strip(fr), os.path.join(out, "status_play.bmp"))

    # hold lock, 9x12 (dark grey, like the original)
    m, d = L(9, 12)
    glyph_lock(d, 0.6, 0.6, 7.8, 10.8, stroke=1.7)
    g = vgrad(m.size[0], m.size[1], [(0, hexc("8c939c")), (1, hexc("3b4048"))])
    save_bmp(down(mask_fill(m, g)), os.path.join(out, "status_lock.bmp"))

    # chevrons 8x12 at row 6 of a 24 px row: normal (dark grey on white)
    # and selected (white, pre-blended onto the selection gradient)
    m, d = L(8, 12)
    glyph_chevron(d, 1.8, 1.6, 4.6, 8.6, stroke=1.9)
    save_bmp(flatten(down(mask_fill(m, hexc("6f747b"))), hexc("ffffff")), os.path.join(out, "chevron.bmp"))
    rows = rb_gradient_rows(CL_SEL_TOP, CL_SEL_BOT, 24)
    save_bmp(onto_rows(down(mask_fill(m, hexc("ffffff"))), rows, 6), os.path.join(out, "chevron_sel.bmp"))

    # main menu right pane without artwork, 158x218 (x 162-319)
    pane = stock_noart(158, 218, 79, 109, 92)
    save_bmp(flatten(pane, hexc("ffffff")), os.path.join(out, "pane_noart.bmp"))

    # main menu pane for items without artwork: dark charcoal gradient
    # (backdrop) and big white icons, chosen by the selected item's icon
    # number (%LI); see CLASSIC_PANE_ICONS and the sbs.
    dark = vgrad(158, 218, [(0, hexc("5d6267")), (0.55, hexc("2c3034")), (1, hexc("0f1012"))])
    glow, gd = L(158, 218)
    gd.ellipse([s(-10), s(-20), s(168), s(150)], fill=55)
    glow = downL(glow).filter(ImageFilter.GaussianBlur(28))
    dark.alpha_composite(mask_fill(glow, hexc("ffffff")))
    save_bmp(flatten(dark, hexc("000000")), os.path.join(out, "pane_dark.bmp"))
    ix, iy, iw = PANE_ICON_BOX
    fr = []
    for _, kind in CLASSIC_PANE_ICONS:
        im = dark.crop((ix, iy, ix + iw, iy + iw))
        k = 98 / 22
        m = menu_icon_mask(kind, k=k)
        off = (iw - m.width // SS) // 2
        mk = downL(m)
        sh = mk.filter(ImageFilter.GaussianBlur(2.5))
        im.alpha_composite(mask_fill(sh, hexc("000000", 150)), (off, off + 3))
        fill = vgrad(mk.width, mk.height, [(0, hexc("ffffff")), (1, hexc("cdd1d6"))])
        im.alpha_composite(mask_fill(mk, fill), (off, off))
        fr.append(im)
    save_bmp(flatten(strip(fr), hexc("000000")), os.path.join(out, "pane_icons.bmp"))

    # list scroll bar: track 8x218 and thumb 8x30
    tr = Image.new("RGBA", (8, 218), (0, 0, 0, 0))
    td = ImageDraw.Draw(tr)
    trg = vgrad(8, 218, [(0, hexc("e9ecef")), (1, hexc("f6f7f9"))])
    tr.alpha_composite(trg)
    td.line([(0, 0), (0, 217)], fill=hexc("c9ced5"))
    save_bmp(flatten(tr, hexc("ffffff")), os.path.join(out, "scroll_track.bmp"))
    th, d = big(8, 30)
    g = Image.new("RGBA", th.size)
    for x in range(th.size[0]):
        t = x / (th.size[0] - 1)
        c = lerp(hexc("9aa2ad"), hexc("5d6672"), t)
        for y in range(th.size[1]):
            g.putpixel((x, y), c)
    m, md = L(8, 30)
    md.rounded_rectangle([s(1.5), s(1), s(7.5), s(29)], radius=s(3), fill=255)
    th.alpha_composite(mask_fill(m, g))
    save_bmp(flatten(down(th), hexc("eef0f3")), os.path.join(out, "scroll_thumb.bmp"))

    # USB "Do not disconnect" icon, 96x96: grey circle with a white slash
    im, d = big(96, 96)
    g = vgrad(96 * SS, 96 * SS, [(0, hexc("f39a4b")), (0.5, hexc("e8732a")), (1, hexc("c9541a"))])
    m, md = L(96, 96)
    md.ellipse([s(4), s(4), s(92), s(92)], fill=255)
    im.alpha_composite(mask_fill(m, g))
    m2, md2 = L(96, 96)
    md2.ellipse([s(18), s(18), s(78), s(78)], outline=255, width=s(9))
    md2.line([(s(30), s(30)), (s(66), s(66))], fill=255, width=s(9))
    im.alpha_composite(mask_fill(m2, hexc("ffffff")))
    save_bmp(flatten(down(im), hexc("ffffff")), os.path.join(out, "usb.bmp"))



def build_classic_wps(out):
    os.makedirs(out, exist_ok=True)
    bat, chg = battery_frames("classic")
    save_bmp(bat, os.path.join(out, "battery.bmp"))
    save_bmp(chg, os.path.join(out, "battery_charge.bmp"))

    # no-artwork cover 130x130
    W = 130
    c = stock_noart(W, W, W / 2, W / 2, 84)
    save_bmp(flatten(c, hexc("ffffff")), os.path.join(out, "noart.bmp"))


    # progress bar 292x10 and volume bar 248x10: track (backdrop) and fill
    for prefix, PW in (("progress", 292), ("volume", 248)):
        PH = 10
        m, md = L(PW, PH)
        md.rounded_rectangle([0, 0, s(PW) - 1, s(PH) - 1], radius=s(2), fill=255)
        inner = m.filter(ImageFilter.MinFilter(SS * 2 + 1))
        track, d = big(PW, PH)
        tg = vgrad(PW * SS, PH * SS, [(0, hexc("aeb5bf")), (0.35, hexc("d7dce2")), (1, hexc("f4f5f7"))])
        track.alpha_composite(mask_fill(m, hexc("7d8591")))
        track.alpha_composite(mask_fill(inner, tg))
        save_bmp(flatten(down(track), hexc("ffffff")), os.path.join(out, prefix + "_track.bmp"))
        fill, d = big(PW, PH)
        fg = vgrad(PW * SS, PH * SS, [(0, hexc("b9dcff")), (0.48, hexc("5ea4ef")), (0.52, hexc("2c74d6")), (1, hexc("3d88e4"))])
        fill.alpha_composite(mask_fill(m, hexc("1d4f9e")))
        fill.alpha_composite(mask_fill(inner, fg))
        save_bmp(flatten(down(fill), hexc("ffffff")), os.path.join(out, prefix + "_fill.bmp"))

    # volume speakers 16x14: quiet / loud
    fr = []
    for loud in (False, True):
        m, d = L(16, 14)
        d.rectangle([s(1), s(4.5), s(4), s(9.5)], fill=255)
        d.polygon([(s(4), s(4.5)), (s(8), s(1)), (s(8), s(13)), (s(4), s(9.5))], fill=255)
        if loud:
            for r in (3.5, 6.2):
                d.arc([s(8 - r), s(7 - r), s(8 + r), s(7 + r)], -50, 50, fill=255, width=s(1.4))
        fr.append(down(mask_fill(m, hexc("4a5059"))))
    save_bmp(fr[0], os.path.join(out, "vol_low.bmp"))
    save_bmp(fr[1], os.path.join(out, "vol_high.bmp"))

    # shuffle & repeat for the title bar, 14x12, blue like the play symbol
    for name, frames in (("status_shuffle", ["shuffle"]), ("status_repeat", ["all", "one", "ab"])):
        out_fr = []
        for kind in frames:
            m, d = L(14, 12)
            if kind == "shuffle":
                d.line([(s(0.8), s(3)), (s(4), s(3)), (s(8.5), s(9)), (s(11), s(9))], fill=255, width=s(1.6))
                d.line([(s(0.8), s(9)), (s(4), s(9)), (s(8.5), s(3)), (s(11), s(3))], fill=255, width=s(1.6))
                d.polygon([(s(10.5), s(0.6)), (s(13.6), s(3)), (s(10.5), s(5.4))], fill=255)
                d.polygon([(s(10.5), s(6.6)), (s(13.6), s(9)), (s(10.5), s(11.4))], fill=255)
            else:
                d.rounded_rectangle([s(1), s(2.5), s(12.5), s(9.5)], radius=s(2.6), outline=255, width=s(1.6))
                d.polygon([(s(7), s(0)), (s(10.2), s(2.5)), (s(7), s(5))], fill=255)
                if kind == "one":
                    d.rectangle([s(6.2), s(4.2), s(7.8), s(8)], fill=255)
                    d.line([(s(6.4), s(4.4)), (s(5.2), s(5.4))], fill=255, width=s(1.2))
                if kind == "ab":
                    d.rectangle([s(4.5), s(4.6), s(9.5), s(7.4)], fill=255)
            edge = m.filter(ImageFilter.MaxFilter(3))
            im = mask_fill(edge, hexc("1d4f9e", 200))
            im.alpha_composite(mask_fill(m, vgrad(m.size[0], m.size[1], [(0, hexc("7db8f6")), (1, hexc("2a6fd3"))])))
            out_fr.append(down(im))
        save_bmp(strip(out_fr), os.path.join(out, name + ".bmp"))


# --------------------------------------------------------------------------
# MODERN
# --------------------------------------------------------------------------
MO_ACCENT = "fa2d48"   # Apple Music red
MO_SEL = "e5e5ea"      # selected row


def menu_icon_mask(kind, size=22, k=1.0):
    """Mask of a menu icon drawn on a 22-unit grid, scaled by k."""
    m, d = L(int(round(size * k)), int(round(size * k)))

    def t(v):
        return s(v * k)
    S = size
    if kind == "note":       # Database (music)
        d.rectangle([t(12.2), t(2.5), t(14.3), t(16)], fill=255)
        d.polygon([(t(12.2), t(2.5)), (t(18.5), t(4.5)), (t(18.5), t(8.5)), (t(14.3), t(7.2))], fill=255)
        e = Image.new("L", (t(10), t(8)), 0)
        ImageDraw.Draw(e).ellipse([0, 0, t(8.6), t(6.2)], fill=255)
        e = e.rotate(20, expand=True, resample=Image.BICUBIC)
        m.paste(255, (t(5.6), t(13.4)), e)
    elif kind == "folder":   # Files
        d.rounded_rectangle([t(2), t(5), t(10), t(9)], radius=t(1.5), fill=255)
        d.rounded_rectangle([t(2), t(7), t(20), t(18)], radius=t(2), fill=255)
    elif kind == "playcircle":  # Resume playback
        d.ellipse([t(1.5), t(1.5), t(20.5), t(20.5)], fill=255)
        d.polygon([(t(8.6), t(6.2)), (t(16), t(11)), (t(8.6), t(15.8))], fill=0)
    elif kind == "gear":     # Settings
        cx = cy = S / 2
        for i in range(8):
            a = i * math.pi / 4
            x, y = cx + math.cos(a) * 7.6, cy + math.sin(a) * 7.6
            d.ellipse([t(x - 2.3), t(y - 2.3), t(x + 2.3), t(y + 2.3)], fill=255)
        d.ellipse([t(cx - 7.2), t(cy - 7.2), t(cx + 7.2), t(cy + 7.2)], fill=255)
        d.ellipse([t(cx - 2.8), t(cy - 2.8), t(cx + 2.8), t(cy + 2.8)], fill=0)
    elif kind == "mic":      # Recording
        d.rounded_rectangle([t(7.5), t(1.5), t(14.5), t(13)], radius=t(3.5), fill=255)
        d.arc([t(4.5), t(5), t(17.5), t(16.5)], 0, 180, fill=255, width=t(1.8))
        d.rectangle([t(10.1), t(16.2), t(11.9), t(19.5)], fill=255)
        d.rectangle([t(7), t(19), t(15), t(20.5)], fill=255)
    elif kind == "playlist":  # Playlists
        for i, w in enumerate((12, 12, 8)):
            y = 4.5 + i * 5
            d.rounded_rectangle([t(1.5), t(y), t(1.5 + w), t(y + 2)], radius=t(1), fill=255)
        d.rectangle([t(16), t(9), t(17.8), t(18.5)], fill=255)
        d.polygon([(t(16), t(9)), (t(20.5), t(10.5)), (t(20.5), t(13)), (t(17.8), t(12.2))], fill=255)
        d.ellipse([t(11.8), t(15.6), t(17.8), t(20)], fill=255)
    elif kind == "plugins":  # Plugins: 2x2 rounded tiles
        for x0, y0 in ((2, 2), (12, 2), (2, 12), (12, 12)):
            d.rounded_rectangle([t(x0), t(y0), t(x0 + 8), t(y0 + 8)], radius=t(2.2), fill=255)
    elif kind == "info":     # System
        d.ellipse([t(1.5), t(1.5), t(20.5), t(20.5)], fill=255)
        d.ellipse([t(9.6), t(5), t(12.4), t(7.8)], fill=0)
        d.rounded_rectangle([t(9.8), t(9.4), t(12.2), t(16.8)], radius=t(1), fill=0)
    elif kind == "bookmark":  # Shortcuts / Bookmarks
        d.polygon([(t(5), t(2)), (t(17), t(2)), (t(17), t(20)), (t(11), t(15)), (t(5), t(20))], fill=255)
    elif kind == "eq":       # Equaliser / sound
        for i, (h0, h1) in enumerate(((8, 14), (4, 18), (6, 16), (2, 20), (7, 15), (9, 13))):
            x = 2.5 + i * 3.4
            d.rounded_rectangle([t(x), t(h0), t(x + 1.8), t(h1)], radius=t(0.9), fill=255)
    elif kind == "radio":
        d.ellipse([t(9), t(4), t(13), t(8)], fill=255)
        for r in (5.5, 9):
            d.arc([t(11 - r), t(6 - r), t(11 + r), t(6 + r)], 200, 340, fill=255, width=t(1.6))
        d.polygon([(t(11), t(7)), (t(15), t(20)), (t(7), t(20))], fill=255)
    elif kind == "covers":   # Cover Flow: a cover between two tilted ones
        d.polygon([(t(0.5), t(6)), (t(7), t(4.5)), (t(7), t(15.5)), (t(0.5), t(14))], fill=150)
        d.polygon([(t(21.5), t(6)), (t(15), t(4.5)), (t(15), t(15.5)), (t(21.5), t(14))], fill=150)
        d.rectangle([t(4.6), t(2.4), t(17.4), t(16.6)], fill=0)
        d.rounded_rectangle([t(6), t(3.6), t(16), t(15.4)], radius=t(1), fill=255)
        # reflection
        d.rounded_rectangle([t(6), t(16.8), t(16), t(19.4)], radius=t(0.8), fill=110)
    return m


def menu_icon(kind, size=22, col=MO_ACCENT):
    return down(mask_fill(menu_icon_mask(kind, size), hexc(col)))


# item icon number -> picture (see apps/gui/icon.h, enum themable_icons)
MODERN_ICON_MAP = {
    0: "note", 1: "folder", 2: "playlist", 9: "plugins", 10: "bookmark",
    17: "gear", 19: "gear", 20: "gear", 21: "mic", 23: "gear", 24: "info",
    25: "playcircle", 26: "gear", 28: "radio", 29: "folder", 30: "eq",
    31: "covers",  # Icon_Rockbox: the main menu's Cover Flow (StockBox firmware)
}


def build_modern(out):
    os.makedirs(out, exist_ok=True)
    bat, chg = battery_frames("modern")
    save_bmp(bat, os.path.join(out, "battery.bmp"))
    save_bmp(chg, os.path.join(out, "battery_charge.bmp"))
    # status: play/pause glyph and lock in near-black, 10x11
    fr = []
    for kind in ("play", "pause", "ff", "rew"):
        m, d = L(10, 11)
        if kind == "play":
            glyph_play(d, 1.5, 1, 8, 9)
        elif kind == "pause":
            glyph_pause(d, 1.5, 1.2, 7, 8.6)
        else:
            glyph_play(d, 0.2, 2, 4.8, 7)
            glyph_play(d, 5, 2, 4.8, 7)
            if kind == "rew":
                m = m.transpose(Image.FLIP_LEFT_RIGHT)
        fr.append(down(mask_fill(m, hexc("1c1c1e"))))
    save_bmp(strip(fr), os.path.join(out, "status_play.bmp"))
    m, d = L(9, 12)
    glyph_lock(d, 0.6, 0.6, 7.8, 10.8, stroke=1.6)
    save_bmp(down(mask_fill(m, hexc("1c1c1e"))), os.path.join(out, "status_lock.bmp"))
    # chevron 8x12 light grey: on white, and on the grey selection
    m, d = L(8, 12)
    glyph_chevron(d, 1.8, 1.5, 4.2, 9, stroke=1.5)
    chev = down(mask_fill(m, hexc("c4c4c9")))
    save_bmp(flatten(chev, hexc("ffffff")), os.path.join(out, "chevron.bmp"))
    save_bmp(flatten(chev, rgb565(hexc(MO_SEL))), os.path.join(out, "chevron_sel.bmp"))
    # menu icons strip, frame n+1 = icon number n (0..31); unused frames empty
    fr = []
    for n in range(32):
        k = MODERN_ICON_MAP.get(n)
        fr.append(menu_icon(k) if k else Image.new("RGBA", (22, 22), (0, 0, 0, 0)))
    save_bmp(flatten(strip(fr), hexc("ffffff")), os.path.join(out, "menu_icons.bmp"))
    save_bmp(flatten(strip(fr), rgb565(hexc(MO_SEL))), os.path.join(out, "menu_icons_sel.bmp"))
    # scroll thumb 4x30, rounded grey, on white
    m, d = L(4, 30)
    d.rounded_rectangle([0, 0, s(4) - 1, s(30) - 1], radius=s(2), fill=255)
    save_bmp(flatten(down(mask_fill(m, hexc("b4b4b9"))), hexc("ffffff")), os.path.join(out, "scroll_thumb.bmp"))
    # USB icon 80x80 in the accent colour
    im, d = big(80, 80)
    m, md = L(80, 80)
    md.ellipse([s(4), s(4), s(76), s(76)], outline=255, width=s(6))
    md.line([(s(19), s(19)), (s(61), s(61))], fill=255, width=s(6))
    im.alpha_composite(mask_fill(m, hexc(MO_ACCENT)))
    save_bmp(flatten(down(im), hexc("ffffff")), os.path.join(out, "usb.bmp"))


def build_modern_wps(out):
    os.makedirs(out, exist_ok=True)
    bat, chg = battery_frames("modern")
    save_bmp(bat, os.path.join(out, "battery.bmp"))
    save_bmp(chg, os.path.join(out, "battery_charge.bmp"))
    # no-artwork cover (light grey, grey note) like Apple Music: 150x150 for
    # the centred Now Playing, 140x140 for the split one
    for W, name in ((150, "noart.bmp"), (140, "noart_split.bmp")):
        c = vgrad(W, W, [(0, hexc("eeeef1")), (1, hexc("dcdce1"))])
        m, d = L(W, W)
        glyph_note(d, W / 2, W / 2 + 2, 70 * W / 150)
        c.alpha_composite(mask_fill(downL(m), hexc("b5b5bb")))
        save_bmp(flatten(c, hexc("ffffff")), os.path.join(out, name))
    # thin progress (288x4) and volume (236x4) bars: track and fill
    for prefix, PW in (("progress", 288), ("volume", 236)):
        PH = 4
        for name, col in (("_track", "e3e3e8"), ("_fill", "8e8e93")):
            m, d = L(PW, PH)
            d.rounded_rectangle([0, 0, s(PW) - 1, s(PH) - 1], radius=s(2), fill=255)
            save_bmp(flatten(down(mask_fill(m, hexc(col))), hexc("ffffff")), os.path.join(out, prefix + name + ".bmp"))
    # speakers 14x12
    for loud, name in ((False, "vol_low"), (True, "vol_high")):
        m, d = L(14, 12)
        d.rectangle([s(1), s(4), s(3.6), s(8)], fill=255)
        d.polygon([(s(3.6), s(4)), (s(7), s(1)), (s(7), s(11)), (s(3.6), s(8))], fill=255)
        if loud:
            for r in (3, 5.5):
                d.arc([s(7 - r), s(6 - r), s(7 + r), s(6 + r)], -50, 50, fill=255, width=s(1.3))
        save_bmp(down(mask_fill(m, hexc("8e8e93"))), os.path.join(out, name + ".bmp"))
    # shuffle / repeat small glyphs 12x10: frame 1 off (light grey), 2 on (accent),
    # repeat frame 3 = repeat one (accent with a "1")
    for name in ("shuffle", "repeat"):
        fr = []
        variants = [("c4c4c9", False), (MO_ACCENT, False)]
        if name == "repeat":
            variants.append((MO_ACCENT, True))
        for col, one in variants:
            m, d = L(12, 10)
            if name == "shuffle":
                d.line([(s(0.6), s(2.5)), (s(3.5), s(2.5)), (s(7.5), s(7.5)), (s(9.5), s(7.5))], fill=255, width=s(1.4))
                d.line([(s(0.6), s(7.5)), (s(3.5), s(7.5)), (s(7.5), s(2.5)), (s(9.5), s(2.5))], fill=255, width=s(1.4))
                d.polygon([(s(9), s(0.4)), (s(11.8), s(2.5)), (s(9), s(4.6))], fill=255)
                d.polygon([(s(9), s(5.4)), (s(11.8), s(7.5)), (s(9), s(9.6))], fill=255)
            else:
                d.rounded_rectangle([s(0.8), s(2), s(11), s(8.2)], radius=s(2.4), outline=255, width=s(1.4))
                d.polygon([(s(5.6), s(0)), (s(8.4), s(2)), (s(5.6), s(4))], fill=255)
                if one:
                    d.rectangle([s(5.3), s(3.6), s(6.7), s(7.4)], fill=255)
                    d.line([(s(5.5), s(3.8)), (s(4.3), s(4.8))], fill=255, width=s(1.1))
            fr.append(down(mask_fill(m, hexc(col))))
        save_bmp(strip(fr), os.path.join(out, name + ".bmp"))


# --------------------------------------------------------------------------
# fonts
# --------------------------------------------------------------------------
# (file name, ttf style, pixel size, extra rows above, extra rows below)
FONTS = [
    ("24-StockBoxSans-Bold16-List.fnt", "Bold", 16, 4, 4),     # Classic list rows (24 px)
    ("15-StockBoxSans-Bold15.fnt", "Bold", 15, 0, 0),          # Classic title bar
    ("16-StockBoxSans-Bold16.fnt", "Bold", 16, 0, 0),          # song titles
    ("14-StockBoxSans-Bold14.fnt", "Bold", 14, 0, 0),          # Classic artist / album
    ("13-StockBoxSans-Bold12.fnt", "Bold", 12, 0, 0),          # Classic small text, times
    ("29-StockBoxSans-Regular16-List.fnt", "Regular", 16, 7, 6),  # Modern list rows (29 px + 1 px line)
    ("20-StockBoxSans-Bold20.fnt", "Bold", 20, 0, 0),          # Modern large title
    ("13-StockBoxSans-Regular13.fnt", "Regular", 13, 0, 0),    # Modern secondary text
    ("13-StockBoxSans-Regular12.fnt", "Regular", 12, 0, 0),    # Modern times
    ("1-StockBoxSans-Tiny.fnt", "Regular", 1, 0, 0),           # 1 px font for hidden viewports
]


def build_fonts(convttf, ttf_dir):
    fdir = os.path.join(RB, "fonts")
    os.makedirs(fdir, exist_ok=True)
    for name, style, px, top, bottom in FONTS:
        ttf = os.path.join(ttf_dir, "LiberationSans-%s.ttf" % style)
        cmd = [convttf, "-p", str(px)]
        if top:
            cmd += ["-Ta", str(-top)]
        if bottom:
            cmd += ["-r", str(bottom)]
        cmd += ["-o", os.path.join(fdir, name), ttf]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit("convttf failed for %s:\n%s" % (name, r.stdout + r.stderr))
        print("font", name)


LIGHT_SBS_HEADER = """\
# ==========================================================================
#  GENERATED by tools/build_assets.py from StockBox-Classic.sbs: do not edit.
#  StockBox Classic with a light Cover Flow: the silver title bar stays on
#  in Cover Flow (%cs 23) too.  The dark-bar parts below are never shown.
#  Images come from StockBox-Classic/ by absolute path, so the two skins
#  share one copy of them.
# ==========================================================================
"""


def build_classic_light_sbs(wd):
    """StockBox-Classic-Light.sbs: Classic, minus the dark Cover Flow bar.

    A skin cannot read the Cover Flow colour setting itself (%St of a
    setting that stock Rockbox lacks fails to parse), so the light variant
    is a second skin, derived here so the two never drift apart.
    """
    import re
    src = open(os.path.join(wd, "StockBox-Classic.sbs"), encoding="utf-8").read()
    logic = "%?if(%cs,=,23)<%Vd(CFBar)%Vd(CFShow)%Vd(TitleCF)|%Vd(Bar)%Vd(BarShow)%Vd(Title)>"
    assert src.count(logic) == 1, "Classic sbs title-bar logic changed; update build_classic_light_sbs"
    out = src.replace(logic, "%Vd(Bar)%Vd(BarShow)%Vd(Title)")
    out, n = re.subn(r"%xl\((\w+),([^,/)]+\.bmp)", r"%xl(\1,/.rockbox/wps/StockBox-Classic/\2", out)
    assert n >= 10, "expected Classic's %xl images"
    with open(os.path.join(wd, "StockBox-Classic-Light.sbs"), "w", encoding="utf-8", newline="\n") as f:
        f.write(LIGHT_SBS_HEADER + out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts", action="store_true", help="also rebuild the fonts")
    ap.add_argument("--convttf", default="convttf")
    ap.add_argument("--ttf-dir", default="/usr/share/fonts/truetype/liberation")
    a = ap.parse_args()
    wd = os.path.join(RB, "wps")
    build_classic(os.path.join(wd, "StockBox-Classic"))
    build_modern(os.path.join(wd, "StockBox-Modern"))
    # The .wps of a theme reads its bitmaps from the folder named after the
    # .wps file; both skins of a variant share one file name, so one folder.
    build_classic_wps(os.path.join(wd, "StockBox-Classic"))
    build_modern_wps(os.path.join(wd, "StockBox-Modern"))
    build_classic_light_sbs(wd)
    # an empty iconset: %LI needs "show icons: on", but no icons are drawn
    os.makedirs(os.path.join(RB, "icons"), exist_ok=True)
    save_bmp(Image.new("RGBA", (1, 32), (0, 0, 0, 0)), os.path.join(RB, "icons", "StockBox-blank.bmp"))
    if a.fonts:
        build_fonts(a.convttf, a.ttf_dir)
    print("done")


if __name__ == "__main__":
    main()
