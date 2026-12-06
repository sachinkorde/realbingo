"""Drawing primitives for the Real Bingo UI refresh (staging)."""

import math
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

SS = 4

# palette -------------------------------------------------------------------
INK = (8, 10, 15)
CHARCOAL_DK = (14, 18, 27)
CHARCOAL = (22, 28, 41)
CHARCOAL_LT = (34, 43, 61)
BRASS_DK = (74, 50, 18)
BRASS = (150, 110, 46)
BRASS_LT = (196, 150, 68)
GOLD = (214, 172, 90)
GOLD_LT = (240, 206, 134)
GOLD_HI = (252, 236, 186)
IVORY = (242, 235, 220)


def _lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def vgrad(size, stops):
    w, h = size
    stops = sorted(stops, key=lambda s: s[0])
    col = Image.new("RGB", (1, h))
    px = col.load()
    for y in range(h):
        t = y / max(1, h - 1)
        c = stops[-1][1]
        if t <= stops[0][0]:
            c = stops[0][1]
        else:
            for i in range(len(stops) - 1):
                p0, c0 = stops[i]
                p1, c1 = stops[i + 1]
                if p0 <= t <= p1:
                    c = _lerp(c0, c1, (t - p0) / max(1e-6, p1 - p0))
                    break
        px[0, y] = c
    return col.resize((w, h), Image.BILINEAR)


def radial_rgb(size, stops, cx=0.5, cy=0.5, radius=0.5, ss=2):
    """Radially symmetric gradient. stops = [(0..1 of radius, rgb)]."""
    w, h = size
    sw, sh = max(2, w // ss), max(2, h // ss)
    img = Image.new("RGB", (sw, sh))
    px = img.load()
    stops = sorted(stops, key=lambda s: s[0])
    ccx, ccy = cx * sw, cy * sh
    rad = radius * max(sw, sh)
    for y in range(sh):
        for x in range(sw):
            t = min(1.0, (((x - ccx) ** 2 + (y - ccy) ** 2) ** 0.5) / rad)
            c = stops[-1][1]
            if t <= stops[0][0]:
                c = stops[0][1]
            else:
                for i in range(len(stops) - 1):
                    p0, c0 = stops[i]
                    p1, c1 = stops[i + 1]
                    if p0 <= t <= p1:
                        c = _lerp(c0, c1, (t - p0) / max(1e-6, p1 - p0))
                        break
            px[x, y] = c
    return img.resize((w, h), Image.BICUBIC)


def scale_alpha(mask, k):
    return mask.point(lambda v: max(0, min(255, int(v * k))))


def shifted(mask, dx, dy):
    out = Image.new("L", mask.size, 0)
    out.paste(mask, (dx, dy))
    return out


def rrect_mask(size, radius, inset=0, ss=SS):
    w, h = size
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).rounded_rectangle(
        [inset * ss, inset * ss, (w - inset) * ss - 1, (h - inset) * ss - 1],
        radius=max(0, radius - inset) * ss,
        fill=255,
    )
    return m.resize((w, h), Image.LANCZOS)


def disc_mask(size, inset=0, ss=SS):
    w, h = size
    m = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw.Draw(m).ellipse(
        [inset * ss, inset * ss, (w - inset) * ss - 1, (h - inset) * ss - 1], fill=255
    )
    return m.resize((w, h), Image.LANCZOS)


def ring_mask(size, r_out, r_in, ss=SS):
    """Concentric ring, radii in pixels of the final image."""
    w, h = size
    m = Image.new("L", (w * ss, h * ss), 0)
    d = ImageDraw.Draw(m)
    cx, cy = w * ss / 2, h * ss / 2
    d.ellipse([cx - r_out * ss, cy - r_out * ss, cx + r_out * ss, cy + r_out * ss], fill=255)
    if r_in > 0:
        d.ellipse([cx - r_in * ss, cy - r_in * ss, cx + r_in * ss, cy + r_in * ss], fill=0)
    return m.resize((w, h), Image.LANCZOS)


def inner_shadow(mask, dx, dy, blur, color=INK, strength=0.75):
    inv = ImageOps.invert(mask)
    s = shifted(inv, dx, dy).filter(ImageFilter.GaussianBlur(blur))
    s = ImageChops.multiply(s, mask)
    lay = Image.new("RGBA", mask.size, color + (0,))
    lay.putalpha(scale_alpha(s, strength))
    return lay


def outer_glow(mask, blur, color=GOLD, strength=0.55, spread=1.6):
    g = scale_alpha(mask.filter(ImageFilter.GaussianBlur(blur)), spread)
    g = ImageChops.subtract(g, mask)
    lay = Image.new("RGBA", mask.size, color + (0,))
    lay.putalpha(scale_alpha(g, strength))
    return lay


def drop_shadow(mask, dy, blur, strength=0.6):
    s = shifted(mask, 0, dy).filter(ImageFilter.GaussianBlur(blur))
    s = ImageChops.subtract(s, mask)
    lay = Image.new("RGBA", mask.size, INK + (0,))
    lay.putalpha(scale_alpha(s, strength))
    return lay


def edge_ring(mask, width):
    return ImageChops.subtract(mask, mask.filter(ImageFilter.MinFilter(max(3, width * 2 + 1))))


def grain(size, amount=5, seed=11):
    rnd = random.Random(seed)
    w, h = size
    n = Image.new("L", (w, h))
    n.putdata([128 + rnd.randint(-amount, amount) for _ in range(w * h)])
    return n


def add_grain(rgb, amount=5, seed=11):
    return ImageChops.overlay(rgb, grain(rgb.size, amount, seed).convert("RGB"))


BRASS_FACE = [
    (0.00, BRASS_DK),
    (0.07, BRASS_LT),
    (0.27, GOLD_HI),
    (0.42, GOLD),
    (0.60, BRASS),
    (0.82, BRASS_LT),
    (1.00, (56, 37, 13)),
]

FRAME_BRASS = [(0.00, GOLD_LT), (0.18, BRASS_LT), (0.55, BRASS), (1.00, BRASS_DK)]

# Pressed frame: lit from below, but never darker than mid brass - a fully
# reversed frame makes the top edge vanish on a dark plate.
FRAME_BRASS_PRESSED = [(0.00, BRASS), (0.30, BRASS_DK), (0.72, BRASS), (1.00, BRASS_LT)]

DEAD_DK = (38, 40, 44)
DEAD = (74, 74, 78)


def colorize(mask, stops, size=None):
    """Fill a mask with a vertical gradient."""
    size = size or mask.size
    lay = vgrad(size, stops).convert("RGBA")
    lay.putalpha(mask)
    return lay


def plate(size, radius, face_stops, frame_stops=FRAME_BRASS, border=6, pad=8,
          glow=None, glow_blur=16, glow_strength=0.4, grain_amount=5, seed=11,
          circle=False, bevel=True):
    w, h = size
    mk = (lambda s, i=0: disc_mask(s, i)) if circle else (lambda s, i=0: rrect_mask(s, radius, i))
    outer = mk(size, pad)
    inner = mk(size, pad + border)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.alpha_composite(drop_shadow(outer, max(2, h // 36), max(3, h // 22), 0.55))
    if glow:
        out.alpha_composite(outer_glow(outer, glow_blur, glow, glow_strength))
    frame = add_grain(vgrad(size, frame_stops), 3, seed).convert("RGBA")
    frame.putalpha(outer)
    out.alpha_composite(frame)
    face = add_grain(vgrad(size, face_stops), grain_amount, seed + 3).convert("RGBA")
    face.putalpha(inner)
    out.alpha_composite(face)
    if bevel:
        out.alpha_composite(inner_shadow(inner, 0, max(2, h // 34), max(2, h // 40), GOLD_HI, 0.38))
        out.alpha_composite(inner_shadow(inner, 0, -max(2, h // 30), max(2, h // 26), INK, 0.55))
        rim = edge_ring(outer, max(1, w // 320))
        rl = Image.new("RGBA", size, GOLD_LT + (0,))
        rl.putalpha(scale_alpha(rim, 0.5))
        out.alpha_composite(rl)
    return out


# ---------------------------------------------------------------- glyphs ---
# Each glyph draws into a square mask of side S, in a -0.5..0.5 unit box.
def _u(d, S, pts):
    return [(S * (0.5 + x), S * (0.5 + y)) for x, y in pts]


def glyph_menu(S):
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    bar_h = S * 0.115
    for y in (-0.255, 0.0, 0.255):
        top = S * (0.5 + y) - bar_h / 2
        d.rounded_rectangle(
            [S * 0.11, top, S * 0.89, top + bar_h], radius=bar_h / 2, fill=255
        )
    return m


def glyph_gear(S):
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    cx = cy = S / 2
    teeth, base, amp = 8, S * 0.320, S * 0.062
    pts = []
    for i in range(1440):
        a = i / 1440 * 2 * math.pi
        # tanh of a sine gives flat-topped trapezoidal teeth - a cog, not a
        # sunburst (a hard clamp leaves spikes, a raw sine leaves a flower)
        k = math.tanh(math.sin(teeth * a) * 3.2)
        r = base + amp * k
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=255)
    hole = S * 0.118
    d.ellipse([cx - hole, cy - hole, cx + hole, cy + hole], fill=0)
    return m


def glyph_bell(S):
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    # dome
    d.pieslice(_u(d, S, [(-0.285, -0.40), (0.285, 0.18)])[0]
               + _u(d, S, [(-0.285, -0.40), (0.285, 0.18)])[1], 180, 360, fill=255)
    d.rectangle(_u(d, S, [(-0.285, -0.11), (0.285, 0.10)]), fill=255)
    # flared skirt
    d.polygon(_u(d, S, [(-0.285, 0.02), (-0.40, 0.21), (0.40, 0.21), (0.285, 0.02)]), fill=255)
    # rim
    d.rounded_rectangle(_u(d, S, [(-0.435, 0.17), (0.435, 0.275)]), radius=S * 0.052, fill=255)
    # top knob
    d.ellipse(_u(d, S, [(-0.072, -0.475), (0.072, -0.33)]), fill=255)
    # clapper
    d.ellipse(_u(d, S, [(-0.085, 0.295), (0.085, 0.455)]), fill=255)
    return m


def glyph_wallet(S):
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle(_u(d, S, [(-0.44, -0.30), (0.44, 0.30)]), radius=S * 0.095, fill=255)
    # card slot cut on the right
    d.rounded_rectangle(_u(d, S, [(0.13, -0.085), (0.52, 0.125)]), radius=S * 0.055, fill=0)
    d.rounded_rectangle(_u(d, S, [(0.175, -0.04), (0.52, 0.08)]), radius=S * 0.035, fill=255)
    # clasp dot
    d.ellipse(_u(d, S, [(0.225, -0.005), (0.295, 0.065)]), fill=0)
    # fold line at the top
    d.rounded_rectangle(_u(d, S, [(-0.30, -0.225), (0.05, -0.17)]), radius=S * 0.028, fill=0)
    return m


GLYPHS = {"menu": glyph_menu, "gear": glyph_gear, "bell": glyph_bell, "wallet": glyph_wallet}


def brass_glyph(mask, S):
    """Give a glyph mask brass shading, a dark contact shadow and a top sheen."""
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    sh = Image.new("RGBA", (S, S), INK + (0,))
    sh.putalpha(scale_alpha(shifted(mask, 0, max(1, S // 44)).filter(
        ImageFilter.GaussianBlur(max(1, S / 70))), 0.75))
    out.alpha_composite(sh)
    body = colorize(mask, [
        (0.00, GOLD_HI), (0.20, GOLD_LT), (0.45, GOLD),
        (0.70, BRASS), (1.00, BRASS_DK)], (S, S))
    out.alpha_composite(body)
    out.alpha_composite(inner_shadow(mask, 0, -max(1, S // 50), max(1, S // 60), INK, 0.45))
    return out
