"""
Main game screen art: HUD icons, one shared action button, the red/black
result boxes, the 0-9 + J number buttons and the bet slot above each number.

Generated into UI_Staging/out/mainscreen/ only - nothing is written into
Assets/, and no name collides with a sprite already installed in UI_Refresh.

Sizes come from the real RectTransforms in GameScene.unity, at 2x:

  Repeat / Undo / Cancel / OK   115 x 55   all four identical -> ONE sprite
  result box                     55 x 55
  number button 0-9 and J        64 x 64
  bet slot  (stretch 0,0..1,1 of a 64 box, sizeDelta 53,-12)  117 x 52
  menu icon                      75 x 75
  bell icon                      95 x 95
  gear icon                     128 x 128
  wallet icon                   115 x 125

Icon alignment
--------------
The four icon rects are four different sizes, which is why the gear reads as
bigger than the bell and the bell bigger than the menu. The rects cannot be
changed here, so every icon is drawn with its disc at the SAME on-screen
diameter (75 px, the largest that fits the smallest rect) and transparent
padding out to its own rect. Dropped in as-is they line up.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFilter

import art as A

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "UI_Staging", "out", "mainscreen")
os.makedirs(OUT, exist_ok=True)
made = []

SS = 4
DISC = 150          # every icon disc, in 2x pixels (= 75 on screen)

RED = [(196, 40, 40), (158, 22, 26), (96, 11, 17)]
BLACK = [(48, 52, 62), (24, 27, 34), (9, 10, 14)]
GREEN = [(52, 192, 104), (26, 140, 70), (12, 84, 44)]


def save(img, name):
    img.save(os.path.join(OUT, name + ".png"), optimize=True)
    made.append((name, img.size))


# ===========================================================================
# shared: a glossy rounded tile - the red/black boxes and the number buttons
# ===========================================================================
def tile(size, cols, pressed=False, radius_f=0.26, rim=None):
    """
    Rounded square with a lit top, a dark foot and a thin brass rim.

    The gloss is an ellipse clipped to the upper half of the face, not a
    straight gradient: a flat gradient reads as paper, a clipped ellipse
    reads as moulded plastic, which is what a casino chip-tile should be.
    """
    w, h = size
    r = int(min(w, h) * radius_f)
    top, mid, bot = cols
    if pressed:
        top, mid, bot = (tuple(int(v * 0.62) for v in c) for c in (top, mid, bot))

    face_stops = ([(0.0, bot), (0.45, mid), (1.0, top)] if pressed
                  else [(0.0, top), (0.52, mid), (1.0, bot)])
    frame = rim or (A.FRAME_BRASS_PRESSED if pressed else A.FRAME_BRASS)

    img = A.plate(size, r, face_stops, frame_stops=frame,
                  border=max(3, h // 26), pad=max(3, h // 22),
                  glow=None, grain_amount=3, seed=211, bevel=True)

    inset = max(3, h // 26) + max(3, h // 22)
    inner = A.rrect_mask(size, r, inset)

    if not pressed:
        # moulded gloss across the top third
        g = Image.new("L", (w, h), 0)
        ImageDraw.Draw(g).ellipse([-w * 0.18, -h * 0.62, w * 1.18, h * 0.46], fill=255)
        g = Image.composite(g, Image.new("L", (w, h), 0), inner)
        g = g.filter(ImageFilter.GaussianBlur(h / 26.0))
        lay = Image.new("RGBA", (w, h), (255, 255, 255, 0))
        lay.putalpha(A.scale_alpha(g, 0.20))
        img.alpha_composite(lay)
        img.alpha_composite(A.inner_shadow(inner, 0, -max(2, h // 18), max(2, h // 15),
                                           A.INK, 0.55))
    else:
        img.alpha_composite(A.inner_shadow(inner, 0, max(2, h // 13), max(2, h // 12),
                                           A.INK, 1.0))
        img.alpha_composite(A.inner_shadow(inner, 0, -max(1, h // 30), max(2, h // 26),
                                           A.GOLD_LT, 0.18))
    return img


# ===========================================================================
# one action button for Repeat / Undo / Cancel / OK  (all are 115x55)
# ===========================================================================
def action_button(size=(230, 110), state="normal"):
    pressed, dead, hot = (state == "pressed", state == "disabled",
                          state == "highlighted")
    w, h = size
    face = [(72, 28, 30), (44, 16, 20), (24, 9, 13)]
    frame, glow = A.FRAME_BRASS, None
    if dead:
        face = [(42, 34, 36), (29, 23, 25), (18, 14, 16)]
        frame = [(0.0, A.DEAD), (1.0, A.DEAD_DK)]
    elif hot:
        face = [tuple(min(255, int(v * 1.30)) for v in c) for c in face]
        frame = [(0.0, A.GOLD_HI), (0.35, A.GOLD), (1.0, A.BRASS)]
        glow = A.GOLD
    elif pressed:
        face = [tuple(int(v * 0.52) for v in c) for c in face]
        frame = A.FRAME_BRASS_PRESSED

    img = A.plate(size, 26, [(0.0, face[0]), (0.52, face[1]), (1.0, face[2])],
                  frame_stops=frame, border=6, pad=7,
                  glow=glow, glow_blur=14, glow_strength=0.55,
                  grain_amount=3, seed=223)
    inner = A.rrect_mask(size, 26, 13)
    if pressed:
        img.alpha_composite(A.inner_shadow(inner, 0, 13, 15, A.INK, 1.0))
        img.alpha_composite(A.inner_shadow(inner, 0, -4, 5, A.GOLD_LT, 0.20))
    else:
        img.alpha_composite(A.inner_shadow(inner, 0, -6, 8, A.INK, 0.50))
    return img


# ===========================================================================
# bet slot that sits above each number
# ===========================================================================
def bet_slot(size=(234, 104), filled=False):
    if filled:
        img = A.plate(size, 22, A.BRASS_FACE,
                      frame_stops=[(0.0, A.GOLD_HI), (0.45, A.GOLD), (1.0, A.BRASS)],
                      border=5, pad=6, glow=A.GOLD, glow_blur=14,
                      glow_strength=0.45, grain_amount=3, seed=227)
    else:
        img = A.plate(size, 22,
                      [(0.0, (16, 8, 11)), (0.5, (26, 13, 16)), (1.0, (38, 20, 23))],
                      frame_stops=[(0.0, A.BRASS_DK), (0.65, A.BRASS), (1.0, A.BRASS_LT)],
                      border=4, pad=6, glow=None, grain_amount=3, seed=229)
        img.alpha_composite(A.inner_shadow(A.rrect_mask(size, 22, 10),
                                           0, 9, 12, A.INK, 0.9))
    return img


# ===========================================================================
# HUD icons - every disc the same on-screen size, padded to its own rect
# ===========================================================================
def hud_icon(kind, rect, pressed=False):
    """rect is the 2x canvas; the disc inside is always DISC px across."""
    w, h = rect
    disc = (DISC, DISC)

    face = A.BRASS_FACE if not pressed else [
        (0.00, (46, 32, 12)), (0.45, (74, 52, 20)), (1.00, (120, 88, 36))]
    frame = A.FRAME_BRASS if not pressed else A.FRAME_BRASS_PRESSED

    d = A.plate(disc, 0, face_stops=[(0.0, (34, 14, 17)), (0.5, (22, 9, 12)),
                                     (1.0, (14, 6, 9))] if not pressed else
                [(0.0, (12, 5, 8)), (0.5, (18, 8, 10)), (1.0, (28, 12, 15))],
                frame_stops=frame, border=7, pad=8,
                glow=A.BRASS if not pressed else None,
                glow_blur=14, glow_strength=0.35,
                grain_amount=3, seed=233, circle=True)

    g = A.GLYPHS[kind](DISC)
    # Shrink the glyph so it sits inside the disc's frame, not on it. The
    # factor is per glyph, not shared: the cog's spokes are thin, so at the
    # bar glyph's scale it reads a size smaller than the hamburger next to it.
    k = {"menu": 0.52, "gear": 0.62, "bell": 0.54, "wallet": 0.56}[kind]
    gs = int(DISC * k)
    small = g.resize((gs, gs), Image.LANCZOS)
    gm = Image.new("L", disc, 0)
    gm.paste(small, ((DISC - gs) // 2, (DISC - gs) // 2))
    d.alpha_composite(A.brass_glyph(gm, DISC))

    out = Image.new("RGBA", rect, (0, 0, 0, 0))
    out.alpha_composite(d, ((w - DISC) // 2, (h - DISC) // 2))
    return out


def main():
    # one button for all four actions
    for st in ("normal", "highlighted", "pressed", "disabled"):
        save(action_button(state=st), "btn_action_" + st)

    # result boxes (static) - 55x55 rect
    save(tile((128, 128), RED), "result_red")
    save(tile((128, 128), BLACK), "result_black")

    # number buttons 0-9 and J - 64x64 rect
    for nm, cols in (("red", RED), ("black", BLACK), ("green", GREEN)):
        save(tile((128, 128), cols), "num_%s_normal" % nm)
        save(tile((128, 128), cols, pressed=True), "num_%s_pressed" % nm)

    # bet slot above each number
    save(bet_slot(filled=False), "betbar_empty")
    save(bet_slot(filled=True), "betbar_filled")

    # HUD icons, discs all the same on-screen size
    for kind, rect in (("menu", (150, 150)), ("bell", (190, 190)),
                       ("gear", (256, 256)), ("wallet", (230, 250))):
        save(hud_icon(kind, rect), "hud_icon_%s_normal" % kind)
        save(hud_icon(kind, rect, pressed=True), "hud_icon_%s_pressed" % kind)

    print("wrote %d images to UI_Staging/out/mainscreen/" % len(made))
    for n, s in made:
        print("   %-26s %sx%s" % (n, s[0], s[1]))


if __name__ == "__main__":
    main()
