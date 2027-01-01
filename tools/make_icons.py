#!/usr/bin/env python3
"""「지원ON」 아이콘 생성 — 딥 네이비 + 로열 골드.
사용: python3 tools/make_icons.py  (저장소 루트 기준)
"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "icons")
FONT = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
os.makedirs(OUT, exist_ok=True)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient(size, c1, c2, vertical=True):
    img = Image.new("RGB", (size, size), c1)
    px = img.load()
    for y in range(size):
        for x in range(size):
            t = (y if vertical else x) / max(1, size - 1)
            px[x, y] = lerp(c1, c2, t)
    return img


def rounded_mask(size, radius):
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return m


def font(size):
    return ImageFont.truetype(FONT, size)


def centered_text(draw, cx, cy, text, fnt, fill, stroke=0, stroke_fill=None):
    bb = draw.textbbox((0, 0), text, font=fnt, stroke_width=stroke)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    draw.text((cx - w / 2 - bb[0], cy - h / 2 - bb[1]), text, font=fnt, fill=fill,
              stroke_width=stroke, stroke_fill=stroke_fill)


def make_icon(size, maskable=False, simple=False):
    S = size * 4  # supersample
    bg = gradient(S, (16, 38, 72), (8, 20, 38), vertical=True).convert("RGBA")

    # soft gold glow top-right
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    r = int(S * 0.62)
    gd.ellipse([S - r, -r, S + r, r], fill=(228, 198, 129, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(S * 0.08))
    bg = Image.alpha_composite(bg, glow)

    d = ImageDraw.Draw(bg)

    if simple:
        # small favicon: just gold ON
        centered_text(d, S * 0.5, S * 0.5, "ON", font(int(S * 0.58)), (228, 198, 129, 255))
    else:
        pad = S * (0.20 if maskable else 0.10)
        inner = S - pad * 2
        cx, cy = S / 2, S / 2

        # gold ring
        ring_w = max(4, int(S * 0.022))
        rr = inner * 0.47
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(201, 162, 75, 255), width=ring_w)
        rr2 = rr - ring_w * 2.4
        d.ellipse([cx - rr2, cy - rr2, cx + rr2, cy + rr2], outline=(228, 198, 129, 90), width=max(2, ring_w // 3))

        # 지원 (gold)
        f1 = font(int(inner * 0.36))
        centered_text(d, cx, cy - inner * 0.13, "지원", f1, (243, 227, 188, 255), stroke=max(1, int(S * 0.004)), stroke_fill=(201, 162, 75, 255))

        # ON gold pill (navy text)
        pw, ph = inner * 0.52, inner * 0.25
        px0, py0 = cx - pw / 2, cy + inner * 0.13
        d.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=ph / 2,
                            fill=(228, 198, 129, 255))
        f2 = font(int(ph * 0.70))
        centered_text(d, cx, py0 + ph * 0.52, "ON", f2, (11, 27, 51, 255))

    if maskable:
        out = bg.convert("RGB").resize((size, size), Image.LANCZOS)
    else:
        mask = rounded_mask(S, int(S * 0.22))
        out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        out.paste(bg, (0, 0), mask)
        out = out.resize((size, size), Image.LANCZOS)
    return out


def main():
    sizes = {
        "icon-512.png": (512, False, False),
        "icon-192.png": (192, False, False),
        "icon-192-maskable.png": (192, True, False),
        "icon-512-maskable.png": (512, True, False),
        "apple-touch-icon.png": (180, True, False),
        "favicon-32.png": (32, False, True),
        "icon-16.png": (16, False, True),
        "favicon.png": (64, False, False),
    }
    for name, (sz, maskable, simple) in sizes.items():
        im = make_icon(sz, maskable=maskable, simple=simple)
        im.save(os.path.join(OUT, name))
        print("wrote", name, sz)
    # favicon.ico (16/32/48)
    base = make_icon(64, maskable=False, simple=False)
    base.save(os.path.join(OUT, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
    print("wrote favicon.ico")


if __name__ == "__main__":
    main()
