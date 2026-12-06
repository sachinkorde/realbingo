"""
Art for the Settings panel and the three Help & Support row icons.

Generated into UI_Staging/out/ only - nothing is written into Assets/.

Sizes
-----
  icon_phone / icon_whatsapp / icon_email   120x120  rects are 60x60, 2x
  toggle_track      320x146   the toggle rects are 160x73, 2x, PreserveAspect
  toggle_knob       158x158   knob rects are 80x79, near enough square
  slider_track9     160x160   9-sliced, border 34 - the slider background is
                              265x65 today but sliders get resized, so slice it
  slider_fill9      160x160   9-sliced, border 34, gold

The four setting-row icons (bell, vibrate, speaker, music note) and the
language title icon are left alone: they are content, not chrome, and they
already read as coloured pictograms rather than purple UI furniture.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFilter

import art as A

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "UI_Staging", "out")
os.makedirs(OUT, exist_ok=True)
made = []
BORDERS = {}

SS = 4  # supersample, same as the other generators
WHATSAPP = (37, 211, 102)


def save(img, name, border=None):
    img.save(os.path.join(OUT, name + ".png"), optimize=True)
    if border:
        BORDERS[name] = border
    made.append((name, img.size, border))


def _rr(d, box, r, fill):
    d.rounded_rectangle(box, radius=r, fill=fill)


# ===========================================================================
# glyph masks - drawn at SS scale then downsampled, like the HUD icons
# ===========================================================================
def glyph_phone(size):
    """
    Handset = a thick arch with a flared pad at each end, rotated.

    An arch (half of an annulus) is what gives it the handset's curve; two
    discs at the ends of that arch are the ear and mouth pieces. A plain bar
    with blobs on it reads as a bone, which is what the first attempt did.
    """
    S = size * SS
    c = S / 2.0
    R, r = S * 0.470, S * 0.345
    mid, cap = (R + r) / 2.0, S * 0.150

    outer = Image.new("L", (S, S), 0)
    ImageDraw.Draw(outer).ellipse([c - R, c - R, c + R, c + R], fill=255)
    inner = Image.new("L", (S, S), 0)
    ImageDraw.Draw(inner).ellipse([c - r, c - r, c + r, c + r], fill=255)
    ring = Image.composite(Image.new("L", (S, S), 0), outer, inner)

    # Keep only a 120 degree arc, not the whole upper half: a half-circle
    # with pads on it reads as a headset. A shallow arc whose end discs are
    # WIDER than the arch is thick is what reads as a telephone handset.
    wedge = Image.new("L", (S, S), 0)
    ImageDraw.Draw(wedge).pieslice([c - R, c - R, c + R, c + R], 212, 328, fill=255)
    m = Image.composite(ring, Image.new("L", (S, S), 0), wedge)

    d = ImageDraw.Draw(m)
    for deg in (212, 328):
        a = math.radians(deg)
        x, y = c + mid * math.cos(a), c + mid * math.sin(a)
        d.ellipse([x - cap, y - cap, x + cap, y + cap], fill=255)

    m = m.rotate(-45, resample=Image.BICUBIC, center=(c, c))
    return m.resize((size, size), Image.LANCZOS)


def glyph_email(size):
    """Outline envelope with a V flap."""
    S = size * SS
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    w = S * 0.055
    box = [S * 0.10, S * 0.245, S * 0.90, S * 0.755]
    d.rounded_rectangle(box, radius=S * 0.075, outline=255, width=int(w))
    d.line([(S * 0.145, S * 0.295), (S * 0.50, S * 0.555), (S * 0.855, S * 0.295)],
           fill=255, width=int(w), joint="curve")
    return m.resize((size, size), Image.LANCZOS)


def glyph_whatsapp(size):
    """Speech bubble with a tail and a handset inside."""
    S = size * SS
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    d.ellipse([S * 0.08, S * 0.06, S * 0.92, S * 0.90], fill=255)
    # tail at the lower left
    d.polygon([(S * 0.20, S * 0.92), (S * 0.34, S * 0.70), (S * 0.46, S * 0.86)],
              fill=255)
    # punch the handset out of the bubble
    h = glyph_phone(size).resize((S, S), Image.LANCZOS)
    hole = Image.new("L", (S, S), 0)
    hs = int(S * 0.60)
    hole.paste(h.resize((hs, hs), Image.LANCZOS),
               (int((S - hs) / 2), int((S - hs) / 2 - S * 0.03)))
    m = Image.composite(Image.new("L", (S, S), 0), m, hole.point(lambda v: 255 if v > 100 else 0))
    return m.resize((size, size), Image.LANCZOS)


def icon(glyph, size, colour=None):
    g = glyph(size)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    if colour is None:
        img.alpha_composite(A.outer_glow(g, max(3, size // 18), A.BRASS, 0.45, 1.4))
        img.alpha_composite(A.brass_glyph(g, size))
    else:
        img.alpha_composite(A.outer_glow(g, max(3, size // 18), colour, 0.45, 1.4))
        lay = Image.new("RGBA", (size, size), colour + (0,))
        lay.putalpha(g)
        img.alpha_composite(lay)
    return img


# ===========================================================================
# toggle + slider
# ===========================================================================
def toggle_track(size=(320, 146)):
    """Dark recessed pill - the knob is a separate object the script moves."""
    w, h = size
    img = A.plate(size, h // 2, [(0.0, (14, 6, 9)), (0.55, (24, 11, 14)),
                                 (1.0, (36, 18, 21))],
                  frame_stops=[(0.0, A.BRASS_DK), (0.6, A.BRASS), (1.0, A.BRASS_LT)],
                  border=5, pad=7, glow=None, grain_amount=3, seed=191)
    inner = A.rrect_mask(size, h // 2, 12)
    img.alpha_composite(A.inner_shadow(inner, 0, 9, 12, A.INK, 0.9))
    return img


def toggle_knob(size=(158, 158)):
    return A.plate(size, 0,
                   face_stops=A.BRASS_FACE, frame_stops=A.FRAME_BRASS,
                   border=6, pad=6, glow=A.GOLD, glow_blur=12, glow_strength=0.45,
                   grain_amount=3, seed=193, circle=True)


def slider_track(size=(160, 160), b=34):
    h = size[1]
    img = A.plate(size, 34, [(0.0, (14, 6, 9)), (0.5, (22, 10, 13)), (1.0, (32, 16, 19))],
                  frame_stops=[(0.0, A.BRASS_DK), (0.7, A.BRASS), (1.0, A.BRASS_LT)],
                  border=4, pad=5, glow=None, grain_amount=3, seed=197)
    img.alpha_composite(A.inner_shadow(A.rrect_mask(size, 34, 9), 0, 8, 10, A.INK, 0.9))
    return img


def slider_fill(size=(160, 160), b=34):
    img = A.plate(size, 34, A.BRASS_FACE,
                  frame_stops=[(0.0, A.GOLD_HI), (0.5, A.GOLD), (1.0, A.BRASS)],
                  border=3, pad=5, glow=A.GOLD, glow_blur=10, glow_strength=0.40,
                  grain_amount=3, seed=199)
    return img


def main():
    save(icon(glyph_phone, 120), "icon_phone")
    save(icon(glyph_email, 120), "icon_email")
    save(icon(glyph_whatsapp, 120, WHATSAPP), "icon_whatsapp")
    save(toggle_track(), "toggle_track")
    save(toggle_knob(), "toggle_knob")
    save(slider_track(), "slider_track9", (34, 34, 34, 34))
    save(slider_fill(), "slider_fill9", (34, 34, 34, 34))

    import json
    p = os.path.join(OUT, "_borders.json")
    cur = json.load(open(p)) if os.path.exists(p) else {}
    cur.update(BORDERS)
    json.dump(cur, open(p, "w"), indent=1)

    print("wrote %d settings images to UI_Staging/out/" % len(made))
    for n, s, b in made:
        print("   %-18s %sx%s%s" % (n, s[0], s[1], ("  border %s" % (b,)) if b else ""))


if __name__ == "__main__":
    main()
