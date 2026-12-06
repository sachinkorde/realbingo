"""
9-sliced art for the remaining popups: How to Play, FAQ, Help, Refer & Earn,
Profile Details and Bank Details.

Generated into UI_Staging/out/ only - nothing is written into Assets/.

Why 9-slice this time
---------------------
The cash popups were two fixed sizes, so a 1:1 texture was the sharp choice.
These six are six different sizes:

    HowToPlay / FAQ PopUp   1200x800
    Help PopUp               900x620
    ReferAndEarn PopUp      1175x635
    ProfileDetails root     1430x786   (screen inset)
    BankDetails root        1430x810   (screen inset)

One stretched texture would smear the corners and thin the frame differently
on each. One texture per size would be ~4.1M px on top of the 6.8 MB already
in UI_Refresh. A 9-slice costs 0.18M px total and is pixel-correct at every
size, so that is what these get.

The centre band of each sprite is deliberately FLAT. In a 9-slice the middle
region stretches on both axes, so a gradient there would change rate between
the stretched middle and the unstretched top/bottom borders and show a kink.
The vertical shading lives entirely inside the 132 px top and bottom borders,
which never stretch - that reads as a soft vignette at the head and foot of
the card with a calm flat middle, and it is correct at any height.

Unity spriteBorder order is {x: left, y: bottom, z: right, w: top}.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFilter

import art as A

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "UI_Staging", "out")
os.makedirs(OUT, exist_ok=True)
made = []

STATES = ("normal", "highlighted", "pressed", "disabled")
EMBER = (176, 58, 48)
EMBER_LT = (214, 96, 78)

# name -> (left, bottom, right, top) border in px, for the .meta
BORDERS = {}


def save(img, name, border):
    img.save(os.path.join(OUT, name + ".png"), optimize=True)
    BORDERS[name] = border
    made.append((name, img.size, border))


def flat_centre(top_col, mid_col, bot_col, size, b):
    """Gradient confined to the unstretched top/bottom borders."""
    h = size[1]
    return [(0.0, top_col), (b / float(h), mid_col),
            ((h - b) / float(h), mid_col), (1.0, bot_col)]


# ===========================================================================
# the card - replaces the flat purple PopUp rects and the two detail panels
# ===========================================================================
def card9(size=(420, 420), b=132):
    img = A.plate(
        size, 54,
        face_stops=flat_centre((68, 19, 21), (36, 11, 15), (19, 6, 10), size, b),
        frame_stops=A.FRAME_BRASS, border=8, pad=14,
        glow=A.BRASS, glow_blur=18, glow_strength=0.26,
        grain_amount=3, seed=151,
    )
    inner = A.rrect_mask(size, 54, 14 + 8)
    img.alpha_composite(A.inner_shadow(inner, 0, 8, 12, A.INK, 0.5))
    img.alpha_composite(A.inner_shadow(inner, 0, -3, 4, A.GOLD_LT, 0.20))
    return img


# ===========================================================================
# recessed well - the Scroll View backgrounds and Refer & Earn's inner panel
# ===========================================================================
def well9(size=(240, 240), b=36):
    img = A.plate(
        size, 28,
        face_stops=flat_centre((12, 5, 8), (20, 8, 11), (26, 11, 14), size, b),
        frame_stops=[(0.0, A.BRASS_DK), (0.6, A.BRASS), (1.0, A.BRASS_LT)],
        border=3, pad=5, glow=None, grain_amount=3, seed=167,
    )
    inner = A.rrect_mask(size, 28, 5 + 3)
    # a well is lit from below, the opposite of a button
    img.alpha_composite(A.inner_shadow(inner, 0, 11, 14, A.INK, 0.9))
    return img


# ===========================================================================
# row plate - Help's contact rows, FAQ accordion rows, Refer & Earn buttons
# ===========================================================================
def row9(size=(220, 220), b=32, state="normal"):
    pressed, dead, hot = state == "pressed", state == "disabled", state == "highlighted"
    radius, pad, border = 26, 6, 5

    face = [(68, 26, 28), (42, 15, 19), (23, 8, 12)]
    frame = A.FRAME_BRASS
    glow = None
    if dead:
        face = [(40, 32, 34), (28, 22, 24), (18, 14, 16)]
        frame = [(0.0, A.DEAD), (1.0, (38, 40, 44))]
    elif hot:
        face = [tuple(min(255, int(v * 1.26)) for v in c) for c in face]
        frame = [(0.0, A.GOLD_HI), (0.35, A.GOLD), (1.0, A.BRASS)]
        glow = A.GOLD
    elif pressed:
        face = [tuple(int(v * 0.52) for v in c) for c in face]
        frame = A.FRAME_BRASS_PRESSED

    img = A.plate(size, radius,
                  face_stops=flat_centre(face[0], face[1], face[2], size, b),
                  frame_stops=frame, border=border, pad=pad,
                  glow=glow, glow_blur=12, glow_strength=0.50,
                  grain_amount=3, seed=173)
    if pressed:
        inner = A.rrect_mask(size, radius, pad + border)
        img.alpha_composite(A.inner_shadow(inner, 0, 14, 16, A.INK, 1.0))
        img.alpha_composite(A.inner_shadow(inner, 0, -4, 5, A.GOLD_LT, 0.20))
    return img


def main():
    save(card9(), "card9", (132, 132, 132, 132))
    save(well9(), "well9", (36, 36, 36, 36))
    for st in STATES:
        save(row9(state=st), "row9_" + st, (32, 32, 32, 32))

    import json
    with open(os.path.join(OUT, "_borders.json"), "w") as fh:
        json.dump(BORDERS, fh, indent=1)

    print("wrote %d sliced images to UI_Staging/out/" % len(made))
    for n, s, b in made:
        print("   %-18s %sx%s  border l%d b%d r%d t%d" % (n, s[0], s[1], *b))


if __name__ == "__main__":
    main()
