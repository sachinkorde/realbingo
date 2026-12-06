"""
Art for the three cash popups (Add Cash / Withdraw Cash / Transfer Cash).

Generated into UI_Staging/out/ only - nothing is written into Assets/.

Why these exact sizes
---------------------
The canvas reference is 1920x1080, so 1 sprite px = 1 reference px at 1x.

  popup_card    1380x880   the modal card itself. All three panels get the
                           same card, so it is ONE texture, not three. Drawn
                           1:1 at reference size - no scaling blur - with the
                           drop shadow baked inside the rect.
  chip_*        450x200    chips are 225x100, PreserveAspect 0 -> stretched.
                           2.250:1 exactly, so nothing distorts.
  cta_*        1194x238    the action buttons are 596.9x118.9, PreserveAspect
                           1 -> fitted. 5.0202:1 matches, so it fills exactly.
                           (AddCash_Btn is 400x100 today and gets resized to
                           match its two siblings - see install_popups.py.)
  popup_field  2200x250    input fields get widened from 805x125 to 1100x125
                           so they balance the 1225-wide chip row instead of
                           floating in the middle of the card. 8.8:1.
  close_*       116x116    close button, PreserveAspect 1, fitted into a
                           square rect. The X glyph stays a separate child.

Hierarchy: chips become dark brass-framed plates and the CTA stays gold, so
each popup has exactly one gold element - the action. Eleven gold chips plus
a gold CTA would have no hierarchy at all.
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

STATES = ("normal", "highlighted", "pressed", "disabled")

EMBER = (176, 58, 48)
EMBER_LT = (214, 96, 78)


def save(img, name):
    img.save(os.path.join(OUT, name + ".png"), optimize=True)
    made.append((name, img.size))


# ===========================================================================
# the modal card
# ===========================================================================
def popup_card(size=(1380, 790)):
    w, h = size
    pad = 26          # room for the outer shadow / glow
    radius = 46
    border = 9

    img = A.plate(
        size, radius,
        face_stops=[
            (0.00, (72, 20, 22)),
            (0.16, (54, 12, 16)),
            (0.58, (34, 8, 12)),
            (1.00, (18, 5, 9)),
        ],
        frame_stops=A.FRAME_BRASS,
        border=border, pad=pad,
        glow=A.BRASS, glow_blur=22, glow_strength=0.26,
        grain_amount=4, seed=131,
    )

    inner = A.rrect_mask(size, radius, pad + border)

    # warm lift behind the controls so the chip grid does not float on black
    lift = A.radial_rgb(size, [(0.0, (74, 26, 24)), (1.0, (0, 0, 0))],
                        0.5, 0.46, 0.70)
    ll = lift.convert("RGBA")
    ll.putalpha(A.scale_alpha(lift.convert("L"), 0.42))
    img.alpha_composite(Image.composite(ll, Image.new("RGBA", size, (0, 0, 0, 0)), inner))

    # recess the face a touch inside the frame
    img.alpha_composite(A.inner_shadow(inner, 0, 7, 11, A.INK, 0.55))
    # single hairline of light along the top inside edge
    img.alpha_composite(A.inner_shadow(inner, 0, -3, 4, A.GOLD_LT, 0.22))

    # thin brass rule under the header area, where the input fields begin
    rule_y = pad + border + 10
    rule = Image.new("L", size, 0)
    ImageDraw.Draw(rule).rectangle(
        [pad + border + 54, rule_y, w - pad - border - 54, rule_y + 1], fill=130)
    rl = Image.new("RGBA", size, A.BRASS + (0,))
    rl.putalpha(rule.filter(ImageFilter.GaussianBlur(0.7)))
    img.alpha_composite(rl)

    return img


# ===========================================================================
# chips, CTA, field, close
# ===========================================================================
def chip(size, state):
    pressed, dead, hot = state == "pressed", state == "disabled", state == "highlighted"
    radius = int(size[1] * 0.26)
    pad = max(5, size[1] // 20)
    border = max(4, size[1] // 26)

    face = [(0.00, (62, 28, 28)), (0.38, (44, 17, 20)), (1.00, (24, 9, 12))]
    frame = A.FRAME_BRASS
    glow = None
    if dead:
        face = [(0.0, (38, 30, 32)), (1.0, (20, 16, 18))]
        frame = [(0.0, A.DEAD), (1.0, (38, 40, 44))]
    elif hot:
        face = [(p, tuple(min(255, int(v * 1.26)) for v in c)) for p, c in face]
        frame = [(0.0, A.GOLD_HI), (0.35, A.GOLD), (1.0, A.BRASS)]
        glow = A.GOLD

    img = A.plate(size, radius, face, frame_stops=frame, border=border, pad=pad,
                  glow=glow, glow_blur=14, glow_strength=0.50,
                  grain_amount=4, seed=97)
    if pressed:
        img = A.plate(size, radius,
                      [(p, tuple(int(v * 0.52) for v in c)) for p, c in face],
                      frame_stops=A.FRAME_BRASS_PRESSED, border=border, pad=pad,
                      glow=None, grain_amount=4, seed=97)
        inner = A.rrect_mask(size, radius, pad + border)
        img.alpha_composite(A.inner_shadow(inner, 0, max(4, size[1] // 11),
                                           max(4, size[1] // 14), A.INK, 1.0))
        img.alpha_composite(A.inner_shadow(inner, 0, -max(2, size[1] // 40),
                                           max(2, size[1] // 34), A.GOLD_LT, 0.20))
    return img


def cta(size, state):
    pressed, dead, hot = state == "pressed", state == "disabled", state == "highlighted"
    radius = int(size[1] * 0.30)
    pad = max(6, size[1] // 20)
    border = max(5, size[1] // 24)

    face = A.BRASS_FACE
    frame = A.FRAME_BRASS
    glow = A.GOLD
    if dead:
        face = [(0.0, (38, 30, 32)), (1.0, (20, 16, 18))]
        frame = [(0.0, A.DEAD), (1.0, (38, 40, 44))]
        glow = None
    elif hot:
        face = [(p, tuple(min(255, int(v * 1.10)) for v in c)) for p, c in A.BRASS_FACE]

    img = A.plate(size, radius, face, frame_stops=frame, border=border, pad=pad,
                  glow=glow, glow_blur=22, glow_strength=0.62 if hot else 0.44,
                  grain_amount=4, seed=53)
    if pressed:
        img = A.plate(size, radius,
                      [(p, tuple(int(v * 0.58) for v in c)) for p, c in A.BRASS_FACE],
                      frame_stops=A.FRAME_BRASS_PRESSED, border=border, pad=pad,
                      glow=None, grain_amount=4, seed=53)
        inner = A.rrect_mask(size, radius, pad + border)
        img.alpha_composite(A.inner_shadow(inner, 0, max(4, size[1] // 11),
                                           max(4, size[1] // 14), A.INK, 1.0))
    return img


def field(size=(2200, 250)):
    """Recessed dark input well with a brass base rule."""
    w, h = size
    radius = int(h * 0.26)
    pad = 6
    img = A.plate(size, radius,
                  face_stops=[(0.00, (16, 10, 12)), (0.50, (26, 17, 19)),
                              (1.00, (38, 26, 28))],
                  frame_stops=[(0.0, A.BRASS_DK), (0.55, A.BRASS), (1.0, A.BRASS_LT)],
                  border=4, pad=pad, glow=None, grain_amount=4, seed=61)
    inner = A.rrect_mask(size, radius, pad + 4)
    # light comes from below in a well, the opposite of a button
    img.alpha_composite(A.inner_shadow(inner, 0, 10, 14, A.INK, 0.95))
    # brass rule along the bottom, echoing the underlines already in the design
    rule = Image.new("L", size, 0)
    ImageDraw.Draw(rule).rectangle([pad + 26, h - pad - 10, w - pad - 26, h - pad - 7],
                                   fill=200)
    rl = Image.new("RGBA", size, A.BRASS_LT + (0,))
    rl.putalpha(Image.composite(rule.filter(ImageFilter.GaussianBlur(1.0)),
                                Image.new("L", size, 0), inner))
    img.alpha_composite(rl)
    return img


def close_btn(size=(116, 116), state="normal"):
    pressed, dead, hot = state == "pressed", state == "disabled", state == "highlighted"
    face = [(0.0, (62, 24, 24)), (0.45, (40, 14, 17)), (1.0, (20, 7, 10))]
    frame = A.FRAME_BRASS
    glow = None
    if dead:
        face = [(0.0, (38, 30, 32)), (1.0, (20, 16, 18))]
        frame = [(0.0, A.DEAD), (1.0, (38, 40, 44))]
    elif hot:
        face = [(0.00, (118, 36, 30)), (0.45, (82, 24, 22)), (1.00, (44, 12, 13))]
        frame = [(0.0, EMBER_LT), (0.4, EMBER), (1.0, (92, 28, 22))]
        glow = EMBER
    elif pressed:
        face = [(p, tuple(int(v * 0.55) for v in c)) for p, c in face]
        frame = A.FRAME_BRASS_PRESSED

    return A.plate(size, 0, face, frame_stops=frame, border=7, pad=7,
                   glow=glow, glow_blur=12, glow_strength=0.55,
                   grain_amount=4, seed=41, circle=True)


def main():
    # Transfer has two input fields, Add/Withdraw have one, so a single card
    # height leaves one of them with dead space. Two cards, one each.
    save(popup_card((1380, 790)), "popup_card")      # TransferCash
    save(popup_card((1380, 720)), "popup_card_sm")   # AddCash / WithdrawCash
    for st in STATES:
        save(chip((450, 200), st), "popup_chip_" + st)
        save(cta((1194, 238), st), "popup_cta_" + st)
        save(close_btn((116, 116), st), "popup_close_" + st)
    save(field(), "popup_field")
    print("wrote %d popup images to UI_Staging/out/" % len(made))
    for n, s in made:
        print("   %-26s %sx%s" % (n, s[0], s[1]))


if __name__ == "__main__":
    main()
