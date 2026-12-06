"""
Game-screen background, rebuilt to sit under the brass/burgundy UI.

The original (Assets/Sprites/Final_Sprite/2x/Asset 35@2x.png, 3848x2166) is
black with a dark circular void where the wheel sits, BLUE smoke arcing over
the top of that void, and two saturated red pools low-left and low-right.

The structure is worth keeping - it frames the wheel and pushes light to the
corners where the chips and buttons live. The blue is the part that fights the
new UI: there is no blue anywhere else on the screen any more, so it reads as
a leftover from the old theme. Here the same arc is brass, and the reds drop
from pure saturated red to a deeper burgundy, which is what the popups, rows
and buttons are built from.

The Bg Image is a full-screen stretch (anchors 0,0..1,1, Simple, PreserveAspect
off), so only the aspect matters, not the pixel size. 2560x1440 is the same
1.78:1 and a quarter of the original's pixels.

Writes into UI_Staging/out/background/ only.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import math
import random

from PIL import Image, ImageDraw, ImageFilter, ImageChops

import art as A

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "UI_Staging", "out", "background")
os.makedirs(OUT, exist_ok=True)

W, H = 2560, 1440

# where the wheel sits, in fractions of the frame
WX, WY, WR = 0.492, 0.300, 0.148


def fbm(size, octaves=5, seed=1, persistence=0.55):
    """
    Fractal value noise, built by upscaling small random fields.

    Octaves are combined with a running weighted blend rather than an additive
    accumulator: PIL's chop_add refuses float images, and blending keeps every
    intermediate in 8-bit L, which is all the smoke mask needs.
    """
    rnd = random.Random(seed)
    acc, total = None, 0.0
    amp = 1.0
    for o in range(octaves):
        n = 2 ** (o + 2)
        small = Image.new("L", (n, max(2, int(n / 1.78))))
        small.putdata([rnd.randrange(256) for _ in range(small.width * small.height)])
        up = small.resize(size, Image.BICUBIC)
        if acc is None:
            acc, total = up, amp
        else:
            total += amp
            acc = Image.blend(acc, up, amp / total)
        amp *= persistence
    return acc


def radial(size, cx, cy, r, softness=1.0):
    """Soft radial falloff mask, drawn small then blurred for speed."""
    w, h = size
    s = 8
    m = Image.new("L", (w // s, h // s), 0)
    d = ImageDraw.Draw(m)
    R = r * w / s
    d.ellipse([cx * w / s - R, cy * h / s - R * (w / float(h)) * (h / float(w)),
               cx * w / s + R, cy * h / s + R], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(R * 0.38 * softness))
    return m.resize(size, Image.BILINEAR)


def tint(size, mask, colour, strength=1.0):
    lay = Image.new("RGBA", size, tuple(colour) + (0,))
    lay.putalpha(A.scale_alpha(mask, strength))
    return lay


def mod(mask, noise, floor=110):
    """
    Break a mask up with a noise field.

    A radial blob and a drawn arc are both perfectly smooth, which is what
    made the first attempts read as airbrush blobs rather than smoke and
    table light. `floor` is how much of the mask survives untouched: high for
    the pools (they should stay pools, just uneven), zero for the smoke (it
    should be torn into wisps).
    """
    n = noise.point(lambda v: floor + (255 - floor) * v // 255)
    return ImageChops.multiply(mask, n)


def arc_mask(size, cx, cy, r, width, a0, a1, blur):
    """A thick arc above the wheel - the smoke band follows it."""
    w, h = size
    s = 4
    m = Image.new("L", (w // s, h // s), 0)
    d = ImageDraw.Draw(m)
    R = r * w / s
    box = [cx * w / s - R, cy * h / s - R, cx * w / s + R, cy * h / s + R]
    d.arc(box, a0, a1, fill=255, width=int(width * w / s))
    m = m.filter(ImageFilter.GaussianBlur(blur * w / s))
    return m.resize(size, Image.BILINEAR)


def build(variant="brass"):
    """
    The original is mostly black with the light pushed into a few places, and
    what light there is is uneven. Everything here is small, dark and broken
    up with noise for that reason: wide smooth glows turn the lower half into
    a flat maroon wall and the arc into a mustard stripe.
    """
    size = (W, H)
    base = Image.new("RGBA", size, (5, 3, 5, 255))

    coarse = fbm(size, octaves=4, seed=3)          # slow, for the table light
    fine = fbm(size, octaves=7, seed=7, persistence=0.62)   # fast, for smoke

    # ---- deep burgundy floor glow, low and contained -------------------
    base.alpha_composite(tint(size, mod(radial(size, 0.50, 0.82, 0.28), coarse, 120),
                              (78, 17, 25), 0.55))

    # ---- the two pools the original has, low-left and low-right --------
    for cx in (0.25, 0.76):
        base.alpha_composite(tint(size, mod(radial(size, cx, 0.84, 0.140), coarse, 130),
                                  (164, 33, 37), 0.80))
    # the mid-band either side of the wheel, where the chips sit
    for cx in (0.20, 0.81):
        base.alpha_composite(tint(size, mod(radial(size, cx, 0.54, 0.130), coarse, 120),
                                  (100, 21, 27), 0.50))

    # ---- smoke arc over the wheel, brass instead of blue ---------------
    band = arc_mask(size, WX, WY + 0.015, WR * 1.72, 0.090, 194, 346, 0.020)
    smoke = mod(band, fine, 0)
    smoke = smoke.filter(ImageFilter.GaussianBlur(W * 0.009))
    # a second, looser pass so the arc has depth instead of one flat edge
    puff = mod(arc_mask(size, WX, WY - 0.01, WR * 2.10, 0.13, 188, 352, 0.034),
               fbm(size, octaves=6, seed=19), 0)
    puff = puff.filter(ImageFilter.GaussianBlur(W * 0.020))

    if variant == "brass":
        base.alpha_composite(tint(size, smoke, (196, 144, 60), 0.60))
        base.alpha_composite(tint(size, puff, (140, 98, 36), 0.45))
    else:  # plum - same arc, cooler shoulder, still no blue
        # The plum shoulder has to be clearly stronger than the brass pass
        # or the two variants are indistinguishable at full size, which is
        # not a choice worth offering.
        base.alpha_composite(tint(size, smoke, (176, 122, 52), 0.42))
        base.alpha_composite(tint(size, puff, (124, 44, 96), 0.85))
        wide = mod(arc_mask(size, WX, WY - 0.03, WR * 2.60, 0.17, 182, 358, 0.045),
                   fbm(size, octaves=5, seed=23), 0)
        base.alpha_composite(tint(size, wide.filter(
            ImageFilter.GaussianBlur(W * 0.028)), (96, 32, 86), 0.55))

    # ---- the dark void the wheel sits in -------------------------------
    void = radial(size, WX, WY, WR * 0.94, softness=0.85)
    hole = Image.new("RGBA", size, (4, 2, 4, 0))
    hole.putalpha(A.scale_alpha(void, 0.96))
    base.alpha_composite(hole)

    # the faintest warm lift just outside the void, so the wheel rim has
    # something to sit against without drawing a visible ring
    base.alpha_composite(tint(size, arc_mask(size, WX, WY, WR * 1.22, 0.055,
                                             0, 360, 0.030), (170, 120, 54), 0.16))

    # ---- vignette -------------------------------------------------------
    vig = radial(size, 0.5, 0.58, 0.62, softness=1.7)
    dark = Image.new("RGBA", size, (0, 0, 0, 255))
    dark.putalpha(vig.point(lambda v: int((255 - v) * 0.95)))
    base.alpha_composite(dark)

    # The bet row and the 0-9 row sit across the bottom, and half those
    # tiles are red. Without this the red tiles land on warm red background
    # and stop reading as separate objects, which is the one thing the
    # original's near-black bottom strip got right.
    floor = Image.new("RGBA", size, (0, 0, 0, 255))
    floor.putalpha(Image.linear_gradient("L").resize(size).point(
        lambda v: 0 if v < 150 else int((v - 150) / 105.0 * 165)))
    base.alpha_composite(floor)

    # corners knocked down further - the UI lives there
    for cx, cy in ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0)):
        c = Image.new("RGBA", size, (0, 0, 0, 255))
        c.putalpha(A.scale_alpha(radial(size, cx, cy, 0.30), 0.60))
        base.alpha_composite(c)

    return A.add_grain(base.convert("RGB"), 3, 31)


def main():
    for v in ("brass", "plum"):
        img = build(v)
        p = os.path.join(OUT, "bg_game_%s.png" % v)
        img.convert("RGB").save(p, optimize=True)
        print("   bg_game_%-6s %dx%d  %d KB" % (v, W, H, os.path.getsize(p) // 1024))


if __name__ == "__main__":
    main()
