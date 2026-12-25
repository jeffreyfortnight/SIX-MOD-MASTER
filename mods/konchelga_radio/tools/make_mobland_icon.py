#!/usr/bin/env python3
"""Generate the Mobland station icon (512x512 RGBA PNG) for the ttdb_ui store.

Session 117 (v0.47.0): the owner asked for a second station "Mobland" and left the icon
to us ("Ее иконку сгенерируй сам").  The image is drawn here from scratch (no third-party
artwork, no game assets): deep burgundy-black field, antique-gold double frame, a gold
crest ring with a stylised "M" monogram and crown, and the station name "MOBLAND" set in
Cinzel Black (SIL OFL font installed on this machine, C:/Windows/Fonts/Cinzel-Black.ttf).

Output: mods/konchelga_radio/assets/icons/icon-mobland.png (512x512 RGBA)
        (the builder copies it to data/ttdb/ui/ttdb_ui.ttpf/radio_mobland.png)
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
MOD = HERE.parent
DEFAULT_OUT = MOD / "assets/icons/icon-mobland.png"
FONT_BLACK = Path(r"C:\Windows\Fonts\Cinzel-Black.ttf")
FONT_BOLD = Path(r"C:\Windows\Fonts\Cinzel-Bold.ttf")
S = 512          # output size
SS = 4           # supersampling factor

GOLD_HI = (246, 224, 150)
GOLD_MID = (206, 166, 78)
GOLD_LO = (132, 96, 32)
BG_TOP = (40, 13, 19)
BG_BOT = (14, 6, 9)
CRIMSON = (150, 26, 38)


def lerp(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def vertical_gradient(w: int, h: int, top: tuple[int, int, int], bot: tuple[int, int, int]) -> Image.Image:
    img = Image.new("RGB", (1, h))
    px = img.load()
    for y in range(h):
        px[0, y] = lerp(top, bot, y / max(1, h - 1))
    return img.resize((w, h))


def gold_text_mask(size: tuple[int, int], draw_fn) -> Image.Image:
    """Draw text/graphics into an L mask."""
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    draw_fn(d)
    return m


def tracked_text(draw: ImageDraw.ImageDraw, xy: tuple[float, float], text: str, font: ImageFont.FreeTypeFont,
                 tracking: int, fill) -> float:
    """Draw text with letter spacing; returns total width."""
    x, y = xy
    total = sum(draw.textlength(ch, font=font) for ch in text) + tracking * (len(text) - 1)
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + tracking
    return total


def text_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, tracking: int) -> float:
    return sum(draw.textlength(ch, font=font) for ch in text) + tracking * (len(text) - 1)


def make_icon(out: Path) -> dict:
    W = H = S * SS
    # 1. background gradient + soft radial glow behind the crest
    base = vertical_gradient(W, H, BG_TOP, BG_BOT).convert("RGBA")
    glow = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(glow)
    cx, cy = W // 2, int(H * 0.40)
    gd.ellipse((cx - W * 0.34, cy - H * 0.30, cx + W * 0.34, cy + H * 0.30), fill=90)
    glow = glow.filter(ImageFilter.GaussianBlur(W * 0.07))
    crimson = Image.new("RGBA", (W, H), CRIMSON + (0,))
    crimson.putalpha(glow)
    base = Image.alpha_composite(base, crimson)
    # subtle vignette
    vig = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vig)
    vd.rectangle((0, 0, W, H), fill=255)
    alpha = Image.new("L", (W, H), 0)
    ad = ImageDraw.Draw(alpha)
    # darken edges by compositing black with radial alpha
    import math
    step = 8
    small = Image.new("L", (W // step, H // step), 0)
    sp = small.load()
    for y in range(H // step):
        for x in range(W // step):
            dx = (x * step - W / 2) / (W / 2)
            dy = (y * step - H / 2) / (H / 2)
            r = min(1.0, math.hypot(dx, dy) / 1.25)
            sp[x, y] = int(150 * r * r)
    alpha = small.resize((W, H), Image.BICUBIC)
    black = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    black.putalpha(alpha)
    base = Image.alpha_composite(base, black)

    gold_grad = vertical_gradient(W, H, GOLD_HI, GOLD_LO).convert("RGBA")

    def paint(mask: Image.Image):
        nonlocal base
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        layer.paste(gold_grad, (0, 0), mask)
        base = Image.alpha_composite(base, layer)

    d0 = ImageDraw.Draw(base)
    # 2. double frame
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    o = int(W * 0.035)
    d.rectangle((o, o, W - o, H - o), outline=255, width=int(W * 0.011))
    o2 = int(W * 0.060)
    d.rectangle((o2, o2, W - o2, H - o2), outline=255, width=max(2, int(W * 0.0035)))
    paint(m)

    # 3. crest ring
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    R = int(W * 0.205)
    cx, cy = W // 2, int(H * 0.395)
    ring_w = int(W * 0.022)
    d.ellipse((cx - R, cy - R, cx + R, cy + R), outline=255, width=ring_w)
    R2 = int(W * 0.232)
    d.ellipse((cx - R2, cy - R2, cx + R2, cy + R2), outline=255, width=max(2, int(W * 0.004)))
    paint(m)

    # 4. crown above the monogram (inside the ring, top): band + five tapering points + pearls
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    cw = int(W * 0.115)          # half width of the crown band
    cy0 = cy - int(R * 0.56)     # top of the band
    band_h = int(W * 0.016)
    d.rectangle((cx - cw, cy0, cx + cw, cy0 + band_h), fill=255)
    peak_specs = [(-1.00, 0.42), (-0.55, 0.68), (0.00, 1.00), (0.55, 0.68), (1.00, 0.42)]
    max_h = int(R * 0.46)
    tips = []
    for fx, fh in peak_specs:
        bx = cx + int(fx * cw)
        tipx = cx + int(fx * cw * 1.08)
        tipy = cy0 - int(max_h * fh)
        half_b = int(cw * 0.11)
        d.polygon([(bx - half_b * 2, cy0 + 1), (tipx, tipy), (bx + half_b * 2, cy0 + 1)], fill=255)
        tips.append((tipx, tipy))
    paint(m)
    # pearls on the three tallest tips + tiny ones on the outer two (drawn in the gold layer)
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    for i, (tx, ty) in enumerate(tips):
        rj = int(W * (0.011 if i in (1, 2, 3) else 0.008))
        d.ellipse((tx - rj, ty - rj * 2 - rj // 2, tx + rj, ty - rj // 2 + rj), fill=255)
    paint(m)

    # 5. "M" monogram inside the ring
    f_m = ImageFont.truetype(str(FONT_BLACK), int(W * 0.195))
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    tw = d.textlength("M", font=f_m)
    d.text((cx - tw / 2, cy - int(H * 0.070)), "M", font=f_m, fill=255)
    paint(m)

    # small crimson diamond accents at ring left/right
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    for sx in (-1, 1):
        x1 = cx + sx * (R + R2) // 2
        rj = int(W * 0.011)
        d.polygon([(x1, cy - rj), (x1 + rj, cy), (x1, cy + rj), (x1 - rj, cy)], fill=255)
    layer = Image.new("RGBA", (W, H), CRIMSON + (255,))
    base = Image.alpha_composite(base, Image.composite(layer, Image.new("RGBA", (W, H), (0, 0, 0, 0)), m))

    # 6. divider with diamonds below the crest
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    y_div = int(H * 0.655)
    half = int(W * 0.21)
    d.line((cx - half, y_div, cx - int(W * 0.035), y_div), fill=255, width=max(3, int(W * 0.005)))
    d.line((cx + int(W * 0.035), y_div, cx + half, y_div), fill=255, width=max(3, int(W * 0.005)))
    rd = int(W * 0.015)
    d.polygon([(cx, y_div - rd), (cx + rd, y_div), (cx, y_div + rd), (cx - rd, y_div)], fill=255)
    paint(m)

    # 7. station name "MOBLAND" (Cinzel Black, tracked, gold)
    f_name = ImageFont.truetype(str(FONT_BLACK), int(W * 0.105))
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    tracking = int(W * 0.016)
    tw = text_width(d, "MOBLAND", f_name, tracking)
    tracked_text(d, (cx - tw / 2, int(H * 0.700)), "MOBLAND", f_name, tracking, 255)
    paint(m)

    # 8. subtle sheen line under the name + small "FM" style dots? keep minimal: tiny diamonds
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    y_sub = int(H * 0.842)
    half = int(W * 0.085)
    d.line((cx - half, y_sub, cx - int(W * 0.022), y_sub), fill=200, width=max(2, int(W * 0.003)))
    d.line((cx + int(W * 0.022), y_sub, cx + half, y_sub), fill=200, width=max(2, int(W * 0.003)))
    rd = int(W * 0.008)
    d.polygon([(cx, y_sub - rd), (cx + rd, y_sub), (cx, y_sub + rd), (cx - rd, y_sub)], fill=230)
    paint(m)

    # 9. downsample and save
    final = base.resize((S, S), Image.LANCZOS).convert("RGBA")
    out.parent.mkdir(parents=True, exist_ok=True)
    final.save(out, "PNG", optimize=True)
    raw = out.read_bytes()
    im = Image.open(out)
    return dict(path=str(out), size=im.size, mode=im.mode, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    a = ap.parse_args()
    info = make_icon(a.out)
    print(info)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
