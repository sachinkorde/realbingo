"""
Three fresh game-screen backgrounds. Not derived from the old one.

The old background put a near-black disc where the wheel sits. On screen that
reads as a hole punched through the artwork, because the wheel is a bright
gold object and the thing behind it is the darkest point in the frame - the
eye reads the gap, not the wheel. All three concepts here do the opposite:
the wheel sits in the LIGHTEST part of the frame, so the background supports
it instead of fighting it.

  A  deco      gold sunburst behind the wheel on oxblood - classic casino
  B  velvet    overhead spotlight onto a velvet table, warm and soft
  C  bokeh     night-floor depth: out-of-focus gold lights on near-black

Common to all three: warm brass/burgundy only (no blue anywhere), a near
black bottom strip so the red 0-9 tiles read against it, and a heavy vignette
so the corners stay out of the way of the HUD.

Writes into UI_Staging/out/background/ only.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import art as A

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "UI_Staging", "out", "background")
os.makedirs(OUT, exist_ok=True)

W, H = 2560, 1440
WX, WY = 0.492, 0.300          # where the wheel sits


# --------------------------------------------------------------- helpers ---
def fbm(size, octaves=5, seed=1, persistence=0.55):
    rnd = random.Random(seed)
    acc, total, amp = None, 0.0, 1.0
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


def radial(size, cx, cy, r, softness=1.0, s=8):
    w, h = size
    m = Image.new("L", (w // s, h // s), 0)
    R = r * w / s
    ImageDraw.Draw(m).ellipse([cx * w / s - R, cy * h / s - R,
                               cx * w / s + R, cy * h / s + R], fill=255)
    return m.filter(ImageFilter.GaussianBlur(R * 0.42 * softness)).resize(size, Image.BILINEAR)


def tint(size, mask, colour, strength=1.0):
    lay = Image.new("RGBA", size, tuple(colour) + (0,))
    lay.putalpha(A.scale_alpha(mask, strength))
    return lay


def sunburst(size, cx, cy, rays=26, spread=0.86, phase=0.0, s=4):
    """Alternating wedges from a point - drawn small, blurred, upscaled."""
    w, h = size
    m = Image.new("L", (w // s, h // s), 0)
    d = ImageDraw.Draw(m)
    R = spread * w / s * 1.6
    step = 360.0 / rays
    for i in range(rays):
        a0 = phase + i * step
        d.pieslice([cx * w / s - R, cy * h / s - R, cx * w / s + R, cy * h / s + R],
                   a0, a0 + step * 0.46, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(w / s * 0.012))
    return m.resize(size, Image.BILINEAR)


def cone(size, apex_x, half_w_top, half_w_bot, soften=0.06, s=4):
    """A spotlight cone widening from the top edge to the bottom."""
    w, h = size
    m = Image.new("L", (w // s, h // s), 0)
    ImageDraw.Draw(m).polygon([
        ((apex_x - half_w_top) * w / s, 0),
        ((apex_x + half_w_top) * w / s, 0),
        ((apex_x + half_w_bot) * w / s, h / s),
        ((apex_x - half_w_bot) * w / s, h / s)], fill=255)
    return m.filter(ImageFilter.GaussianBlur(w / s * soften)).resize(size, Image.BILINEAR)


def bokeh(size, n=46, seed=5, rmin=0.012, rmax=0.060):
    """Out-of-focus lights: a soft disc with a slightly brighter rim."""
    w, h = size
    s = 4
    m = Image.new("L", (w // s, h // s), 0)
    d = ImageDraw.Draw(m)
    rnd = random.Random(seed)
    for _ in range(n):
        cx, cy = rnd.random(), rnd.random() ** 0.8
        r = (rmin + (rmax - rmin) * rnd.random() ** 2) * w / s
        box = [cx * w / s - r, cy * h / s - r, cx * w / s + r, cy * h / s + r]
        d.ellipse(box, fill=int(60 + 120 * rnd.random()))
        d.ellipse(box, outline=int(150 + 90 * rnd.random()), width=max(1, int(r * 0.16)))
    return m.filter(ImageFilter.GaussianBlur(w / s * 0.006)).resize(size, Image.BILINEAR)


def auto_expose(rgb, target_mean, lo=1.0, hi=5.0, iters=18):
    """
    Pull the frame down to a measured brightness with a gamma curve.

    Measured, not eyeballed: the original background has a mean luminance of
    5.6 and never exceeds 62, and the first pass at these concepts came out
    at 35-52 with highlights at 134 - six to nine times too bright, which is
    why the dark brass UI disappeared into them. A gamma curve is used rather
    than a flat multiply so the few real highlights survive while the broad
    mid-tone wash, which is what actually swamps the UI, is crushed.
    """
    from PIL import ImageStat

    def apply(g):
        lut = [min(255, int(255.0 * (i / 255.0) ** g + 0.5)) for i in range(256)]
        return rgb.point(lut * len(rgb.getbands()))

    for _ in range(iters):
        mid = (lo + hi) / 2.0
        m = ImageStat.Stat(apply(mid).convert("L")).mean[0]
        if m > target_mean:
            lo = mid
        else:
            hi = mid
    return apply((lo + hi) / 2.0)


def finish(base, floor_from=150, floor_to=170, vig=0.92, target_mean=12.0):
    """Bottom strip, vignette, corner knock-down, grain - shared by all three."""
    size = base.size
    f = Image.new("RGBA", size, (0, 0, 0, 255))
    f.putalpha(Image.linear_gradient("L").resize(size).point(
        lambda v: 0 if v < floor_from else int((v - floor_from) / (255.0 - floor_from) * floor_to)))
    base.alpha_composite(f)

    v = radial(size, 0.5, 0.52, 0.66, softness=1.7)
    dk = Image.new("RGBA", size, (0, 0, 0, 255))
    dk.putalpha(v.point(lambda t: int((255 - t) * vig)))
    base.alpha_composite(dk)

    for cx, cy in ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0), (1.0, 1.0)):
        c = Image.new("RGBA", size, (0, 0, 0, 255))
        c.putalpha(A.scale_alpha(radial(size, cx, cy, 0.30), 0.55))
        base.alpha_composite(c)
    return A.add_grain(auto_expose(base.convert("RGB"), target_mean), 3, 31)


# ------------------------------------------------------------- concept A ---
def concept_deco():
    size = (W, H)
    base = Image.new("RGBA", size, (10, 4, 8, 255))
    # oxblood field, warmest at the wheel
    base.alpha_composite(tint(size, radial(size, WX, WY + 0.08, 0.52, 1.1), (112, 28, 38), 0.95))
    base.alpha_composite(tint(size, radial(size, WX, WY + 0.02, 0.26, 0.9), (168, 54, 52), 0.75))

    # the rays, fading out with distance so they never reach the HUD
    rays = sunburst(size, WX, WY, rays=28, phase=3.0)
    rays = ImageChops.multiply(rays, radial(size, WX, WY, 0.42, 1.3))
    base.alpha_composite(tint(size, rays, (226, 180, 96), 0.34))

    # halo so the wheel rim has something bright to sit on
    base.alpha_composite(tint(size, radial(size, WX, WY, 0.175, 0.75), (248, 214, 150), 0.30))
    return finish(base)


# ------------------------------------------------------------- concept B ---
def concept_velvet():
    size = (W, H)
    base = Image.new("RGBA", size, (14, 6, 10, 255))
    base.alpha_composite(tint(size, radial(size, 0.5, 0.74, 0.62, 1.2), (72, 18, 26), 0.95))

    # velvet: fine noise, low contrast, only where there is light
    nap = fbm(size, octaves=7, seed=11, persistence=0.66)
    lit = radial(size, WX, 0.46, 0.60, 1.3)
    base.alpha_composite(tint(size, ImageChops.multiply(nap, lit), (150, 60, 58), 0.30))

    # the spotlight itself
    c = cone(size, WX, 0.055, 0.46, soften=0.055)
    c = ImageChops.multiply(c, Image.linear_gradient("L").resize(size).point(
        lambda v: 255 - int(v * 0.72)))
    base.alpha_composite(tint(size, c, (252, 226, 176), 0.22))

    # pool of light where the wheel sits, and a softer one on the table
    base.alpha_composite(tint(size, radial(size, WX, WY, 0.21, 0.85), (255, 226, 178), 0.26))
    base.alpha_composite(tint(size, radial(size, WX, 0.60, 0.40, 1.1), (190, 96, 74), 0.22))

    base.alpha_composite(tint(size, bokeh(size, 22, seed=17, rmin=0.010, rmax=0.034),
                              (240, 200, 130), 0.12))
    return finish(base)


# ------------------------------------------------------------- concept C ---
def concept_bokeh():
    size = (W, H)
    base = Image.new("RGBA", size, (8, 4, 7, 255))
    base.alpha_composite(tint(size, radial(size, WX, 0.40, 0.58, 1.25), (74, 20, 30), 0.90))

    big = bokeh(size, 30, seed=3, rmin=0.030, rmax=0.085)
    base.alpha_composite(tint(size, big.filter(ImageFilter.GaussianBlur(W * 0.006)),
                              (196, 132, 58), 0.26))
    small = bokeh(size, 70, seed=9, rmin=0.006, rmax=0.022)
    base.alpha_composite(tint(size, small, (246, 208, 138), 0.30))

    # keep the wheel area the brightest thing in the frame
    base.alpha_composite(tint(size, radial(size, WX, WY, 0.23, 0.95), (210, 112, 76), 0.30))
    base.alpha_composite(tint(size, radial(size, WX, WY, 0.125, 0.7), (252, 224, 170), 0.26))
    return finish(base)


def main():
    for name, fn in (("deco", concept_deco), ("velvet", concept_velvet),
                     ("bokeh", concept_bokeh)):
        from PIL import ImageStat
        p = os.path.join(OUT, "bg_%s.png" % name)
        img = fn().convert("RGB")
        img.save(p, optimize=True)
        g = img.convert("L")
        print("   bg_%-8s %dx%d  %4d KB   mean %4.1f  max %3d" % (
            name, W, H, os.path.getsize(p) // 1024,
            ImageStat.Stat(g).mean[0], max(i for i, v in enumerate(g.histogram()) if v)))


if __name__ == "__main__":
    main()
