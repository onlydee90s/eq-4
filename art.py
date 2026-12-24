#!/usr/bin/env python3
"""EQ-4 artwork: AI-generated comic panel composited for the skin.

v1.1.1 knobs-only, ONE page: regenerated flat panel (no baked-in
grid display, no dark plate - user: "ta przyciemniona ramka chyba
nie potrzebnie tam jest"), knobs stand directly on the MAG panel.
Four band rows (GAIN/FREQ/Q knobs + ON/OFF each) and a right rail
with HPF / HPF ON-OFF / OUTPUT. No XY pad, no graph, generous gaps
between every control. BYPASS/ON-OFF pills and the chunky knob film
strip (same generated knob as MAG). No orange tick rings.

Run from the SDK root:  python3 plugins/EQ-4/art.py
"""
import glob
import math
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SDK = os.path.abspath(os.path.join(HERE, "..", ".."))
SKINS = os.path.join(HERE, "skins")
SRC = os.path.join(HERE, "art_src")
FONTS = os.path.join(SDK, "tools", "fonts")
SS = 2
INK = (16, 20, 24)
ORANGE = (245, 130, 31)
CREAM = (242, 242, 242)

# Layout shared with make_skin.py (1280x628), one page, no overlaps.
ROW_Y = [235, 325, 415, 505]         # band row centres
COL_X = [400, 590, 780]              # Gain, Freq, Q knob centres
RAIL_X = 1115                        # HPF / Output knob centre
BANDS = [("LOW", (201, 58, 46), "LOW-SHELF"),
         ("MID 1", (217, 164, 31), "BELL"),
         ("MID 2", (63, 143, 122), "BELL"),
         ("HIGH", (184, 74, 110), "HIGH-SHELF")]


def panel_path():
    # v1.1.1 flat panel without the recessed grid display
    return os.path.join(
        SRC, "media-generation-edit-the-first-image-a-wide-2-0-"
             "3b5f1b90-6a2c-40d9-a145-75cfaeab1b95.webp")


def load_panel():
    img = Image.open(panel_path()).convert("RGB")
    return img.resize((1280 * SS, 628 * SS), Image.LANCZOS)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), int(size * SS))


def plate(d, box, fill=(16, 22, 28, 175), outline=None, width=2):
    d.rounded_rectangle([box[0] * SS, box[1] * SS, box[2] * SS, box[3] * SS],
                        radius=16 * SS, fill=fill,
                        outline=outline + (255,) if outline else None,
                        width=width * SS)


def text(d, xy, s, size, fill=CREAM, anchor="ma", bold=True):
    d.text((xy[0] * SS, xy[1] * SS), s,
           font=font("TitilliumWeb-Bold.ttf" if bold else "TitilliumWeb-Regular.ttf", size),
           fill=fill + (255,), anchor=anchor,
           stroke_width=2 * SS, stroke_fill=(10, 14, 18, 255))


def markers(d, cx, cy, r):
    # Tick dots only: no shadow/darkening under the knob (user rule).
    for deg in (-135, 0, 135):
        a = math.radians(deg)
        x, y = cx + math.sin(a) * (r + 12), cy - math.cos(a) * (r + 12)
        d.ellipse([(x - 3) * SS, (y - 3) * SS, (x + 3) * SS, (y + 3) * SS],
                  fill=(130, 140, 150, 170))


def shrink_logo(img):
    """Shrink the EQ-4 logo a little (feathered paste-back) so the
    LOW band title below it has clear space. No plate, no frame:
    controls stand directly on the flat generated panel."""
    # erase the original full-size logo with a feathered gradient patch,
    # then paste the logo back smaller, keyed by letter brightness so
    # no rectangular crop edge shows (otherwise it doubles: "EQ-44")
    patch = Image.new("RGBA", img.size, (0, 0, 0, 0))
    pd = ImageDraw.Draw(patch)
    for yy in range(0, 270 * SS):
        t = yy / (270 * SS)
        pd.line([(0, yy), (380 * SS, yy)],
                fill=(int(40 - 14 * t), int(50 - 16 * t),
                      int(57 - 16 * t), 255))
    pmask = Image.new("L", img.size, 0)
    ImageDraw.Draw(pmask).rounded_rectangle(
        [4 * SS, 20 * SS, 368 * SS, 256 * SS], radius=28 * SS, fill=255)
    pmask = pmask.filter(ImageFilter.GaussianBlur(16 * SS))
    img.paste(patch, (0, 0), pmask)
    d = ImageDraw.Draw(img, "RGBA")
    for gy in range(36, 248, 22):
        for gx in range(20, 356, 22):
            d.ellipse([(gx - 2) * SS, (gy - 2) * SS, (gx + 2) * SS,
                       (gy + 2) * SS], fill=(255, 255, 255, 7))
    src = load_panel()
    crop = src.crop((0, 30 * SS, 345 * SS, 275 * SS)).convert("RGBA")
    px = crop.load()
    alpha = Image.new("L", crop.size, 0)
    ap = alpha.load()
    for y in range(crop.height):
        for x in range(crop.width):
            r, g, b, _a = px[x, y]
            ap[x, y] = max(0, min(255, (r - 52) * 4))
    alpha = alpha.filter(ImageFilter.GaussianBlur(1.2 * SS))
    crop.putalpha(alpha)
    crop = crop.resize((int(345 * SS * 0.80), int(245 * SS * 0.80)),
                       Image.LANCZOS)
    # dark silhouette first so the black ink outline survives the key
    sil = Image.new("RGBA", crop.size, (8, 10, 12, 255))
    sil.putalpha(crop.getchannel("A").filter(ImageFilter.MaxFilter(7)))
    img.paste(sil, (6 * SS, 24 * SS), sil)
    img.paste(crop, (6 * SS, 24 * SS), crop)
    return ImageDraw.Draw(img, "RGBA")


def main_bg():
    img = load_panel()
    d = shrink_logo(img)
    # band rows: strip, colour bar, title; markers under every knob
    for i, ((name, colour, kind), cy) in enumerate(zip(BANDS, ROW_Y)):
        if i:
            d.line([(170 * SS, (cy - 45) * SS), (1048 * SS, (cy - 45) * SS)],
                   fill=(255, 255, 255, 26), width=1 * SS)
        d.rounded_rectangle([178 * SS, (cy - 34) * SS, 190 * SS,
                             (cy + 34) * SS], radius=5 * SS,
                            fill=colour + (255,))
        text(d, (202, cy - 30), name, 29, fill=colour, anchor="la")
        text(d, (204, cy + 4), kind, 17, fill=(185, 192, 199), anchor="la")
        for x in COL_X:
            markers(d, x, cy, 42)
    # right rail: HPF / HPF ON-OFF / OUTPUT directly on the panel,
    # separated from the band rows by one faint vertical line
    d.line([(1058 * SS, 168 * SS), (1058 * SS, 592 * SS)],
           fill=(255, 255, 255, 26), width=1 * SS)
    markers(d, RAIL_X, 240, 42)
    markers(d, RAIL_X, 472, 42)
    return img.resize((1280, 628), Image.LANCZOS)


def pill(name, label, on, w=190, h=58):
    img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([2 * SS, 2 * SS, (w - 2) * SS, (h - 2) * SS],
                        radius=14 * SS,
                        fill=ORANGE + (255,) if on else (46, 57, 66, 255),
                        outline=INK + (255,), width=3 * SS)
    d.text((w * SS / 2, h * SS / 2), label,
           font=font("TitilliumWeb-Black.ttf", 30),
           fill=(20, 16, 10, 255) if on else (185, 192, 199, 255), anchor="mm")
    img.resize((w, h), Image.LANCZOS).save(os.path.join(SKINS, name))
    print(name)


def knob_canvas():
    src = Image.open(os.path.join(SRC, "knob_source.webp")).convert("RGB")
    w, h = src.size
    px = src.load()
    alpha = Image.new("L", (w, h), 0)
    ap = alpha.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            dom = g - max(r, b)
            ap[x, y] = 0 if dom > 90 else 255 if dom < 25 else int(255 * (90 - dom) / 65)
    alpha = alpha.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.5))
    knob = src.convert("RGBA")
    knob.putalpha(alpha)
    data = knob.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = data[x, y]
            if a and g > max(r, b):
                data[x, y] = (r, max(r, b), b, a)
    knob = knob.crop(alpha.getbbox())
    side = max(knob.size)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(knob, ((side - knob.width) // 2, (side - knob.height) // 2))
    return canvas


def make_knob(canvas, size, name, frames=127):
    strip = Image.new("RGBA", (size, size * frames), (0, 0, 0, 0))
    for i in range(frames):
        ang = -135 + 270 * i / (frames - 1)
        frame = canvas.rotate(-ang, resample=Image.BICUBIC)
        frame = frame.resize((size, size), Image.LANCZOS)
        strip.paste(frame, (0, i * size))
    strip = strip.quantize(colors=256, method=Image.FASTOCTREE)
    strip.save(os.path.join(SKINS, name), optimize=True)
    print(name, strip.size)


def main():
    os.makedirs(SKINS, exist_ok=True)
    canvas = knob_canvas()
    make_knob(canvas, 84, "knob_big.png")
    pill("bypass_on.png", "BYPASS", True)
    pill("bypass_off.png", "BYPASS", False)
    pill("on_on.png", "ON", True, w=120, h=48)
    pill("on_off.png", "OFF", False, w=120, h=48)
    main_bg().save(os.path.join(SKINS, "main_bg.jpg"), quality=90)
    print("main_bg.jpg")


if __name__ == "__main__":
    main()
