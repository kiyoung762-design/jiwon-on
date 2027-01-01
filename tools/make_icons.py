#!/usr/bin/env python3
"""「정책자금백서」 아이콘 생성 — 딥 네이비 + 로열 골드, 📘 펼친 백서 + 골드 엠블럼.
사용: python3 tools/make_icons.py  (저장소 루트 기준)
"""
from PIL import Image, ImageDraw, ImageFilter
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "icons")
os.makedirs(OUT, exist_ok=True)

NAVY = (11, 27, 51, 255)
GOLD = (201, 162, 75, 255)
GOLD_LIGHT = (243, 227, 188, 255)
GOLD_2 = (228, 198, 129, 255)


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


def gold_gradient(size, diag=False):
    """(247,235,203) → (217,181,102) → (169,129,51) 대각선 그라데이션."""
    img = Image.new("RGB", (size, size))
    px = img.load()
    c1, c2, c3 = (247, 235, 203), (217, 181, 102), (169, 129, 51)
    for y in range(size):
        for x in range(size):
            t = ((x + y) / (2 * (size - 1))) if diag else (y / (size - 1))
            if t < 0.55:
                c = lerp(c1, c2, t / 0.55)
            else:
                c = lerp(c2, c3, (t - 0.55) / 0.45)
            px[x, y] = c
    return img


def rounded_mask(size, radius):
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return m


def poly_mask(size, pts):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m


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
    pad = S * (0.205 if maskable else 0.10)
    inner = S - pad * 2
    cx, cy = S / 2, S / 2

    # gold ring frame (단정한 링 프레임)
    ring_w = max(4, int(S * 0.020))
    rr = inner * 0.47
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=GOLD, width=ring_w)
    rr2 = rr - ring_w * 2.6
    d.ellipse([cx - rr2, cy - rr2, cx + rr2, cy + rr2], outline=(228, 198, 129, 95), width=max(2, ring_w // 3))

    # ── 펼친 백서 (두 페이지) ──
    top = cy - inner * 0.205
    bot = cy + inner * 0.155
    w = inner * 0.315          # 한쪽 페이지 폭
    dy = inner * 0.045         # 책등 대비 페이지 바깥 모서리 낙차
    gold_img = gold_gradient(S, diag=True).convert("RGBA")

    # 왼쪽 페이지: 책등(cx, top) → 바깥 위 → 바깥 아래 → 책등 아래
    left_pts = [
        (cx, top), (cx - w * 0.35, top - dy * 0.55), (cx - w * 0.72, top - dy * 0.25),
        (cx - w, top + dy * 0.5), (cx - w, bot + dy * 0.3), (cx - w * 0.72, bot - dy * 0.25),
        (cx - w * 0.35, bot - dy * 0.55), (cx, bot),
    ]
    right_pts = [(2 * cx - x, y) for (x, y) in left_pts]
    for pts in (left_pts, right_pts):
        m = poly_mask(S, pts)
        bg.paste(gold_img, (0, 0), m)
    d = ImageDraw.Draw(bg)

    # 책등(중앙 접힘선)
    d.line([(cx, top - inner * 0.012), (cx, bot + inner * 0.012)], fill=NAVY, width=max(3, int(S * 0.018)))

    if not simple:
        # 페이지 위 글줄 (로열 골드 위 딥 네이비 잔글씨)
        lw = max(2, int(S * 0.011))
        for k, frac in enumerate((0.22, 0.42, 0.62)):
            y = top + (bot - top) * frac + dy * 0.28
            x1 = cx - w * 0.82
            x2 = cx - w * 0.18
            d.line([(x1, y), (x2, y - 0)], fill=(11, 27, 51, 140), width=lw)
            d.line([(2 * cx - x1, y), (2 * cx - x2, y - 0)], fill=(11, 27, 51, 140), width=lw)

    # 골드 엠블럼 (책 아래 다이아몬드)
    ey = cy + inner * 0.335
    es = inner * 0.072
    if simple:
        es = inner * 0.09
        ey = cy + inner * 0.30
    d.polygon([(cx, ey - es), (cx + es * 0.86, ey), (cx, ey + es), (cx - es * 0.86, ey)], fill=GOLD_LIGHT)
    d.polygon([(cx, ey - es * 0.45), (cx + es * 0.41, ey), (cx, ey + es * 0.45), (cx - es * 0.41, ey)], fill=GOLD)

    if maskable:
        out = bg.convert("RGB").resize((size, size), Image.LANCZOS)
    else:
        mask = rounded_mask(S, int(S * 0.22))
        out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        out.paste(bg, (0, 0), mask)
        out = out.resize((size, size), Image.LANCZOS)
    return out


ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" role="img" aria-label="정책자금백서">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#102648"/><stop offset="1" stop-color="#081426"/>
    </linearGradient>
    <radialGradient id="glow" cx="0.86" cy="0.08" r="0.7">
      <stop offset="0" stop-color="#E4C681" stop-opacity=".34"/><stop offset="1" stop-color="#E4C681" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="gold" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#F7EBCB"/><stop offset=".55" stop-color="#D9B566"/><stop offset="1" stop-color="#A98133"/>
    </linearGradient>
  </defs>
  <rect x="0" y="0" width="48" height="48" rx="10.5" fill="url(#bg)"/>
  <rect x="0" y="0" width="48" height="48" rx="10.5" fill="url(#glow)"/>
  <circle cx="24" cy="24" r="18.6" fill="none" stroke="#C9A24B" stroke-width="1.5"/>
  <circle cx="24" cy="24" r="16.3" fill="none" stroke="#E4C681" stroke-opacity=".38" stroke-width="0.5"/>
  <path d="M24 15.6c-4.3-2.6-9.3-2.9-13-1.3v17c3.7-1.6 8.7-1.3 13 1.3V15.6z" fill="url(#gold)"/>
  <path d="M24 15.6c4.3-2.6 9.3-2.9 13-1.3v17c-3.7-1.6-8.7-1.3-13 1.3V15.6z" fill="url(#gold)"/>
  <path d="M24 15.6v17" stroke="#0B1B33" stroke-width="1.6" stroke-linecap="round"/>
  <path d="M14.2 19.4c2.3-.5 4.5-.4 6.5.3M14.2 22.7c2.3-.5 4.5-.4 6.5.3M33.8 19.4c-2.3-.5-4.5-.4-6.5.3M33.8 22.7c-2.3-.5-4.5-.4-6.5.3" stroke="#0B1B33" stroke-opacity=".55" stroke-width="1.1" stroke-linecap="round" fill="none"/>
  <path d="M24 35.4l2.5 2.8-2.5 2.8-2.5-2.8z" fill="#E4C681"/>
  <path d="M24 36.9l1.2 1.3-1.2 1.3-1.2-1.3z" fill="#C9A24B"/>
</svg>
"""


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
    base = make_icon(64, maskable=False, simple=False)
    base.save(os.path.join(OUT, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
    print("wrote favicon.ico")
    with open(os.path.join(OUT, "icon.svg"), "w", encoding="utf-8") as f:
        f.write(ICON_SVG)
    print("wrote icon.svg")


if __name__ == "__main__":
    main()
