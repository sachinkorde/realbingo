"""
Side-panel art: the Profile (right) and Wallet (left) drawers.

Generated into UI_Staging/out/ only - nothing is written into Assets/.

Why these exact sizes
---------------------
Profile Panel buttons: rect 225x75, PreserveAspect 0 -> the sprite is
stretched to fill, so the art is drawn at 3.000:1 and nothing distorts.

Wallet Panel buttons: rect 234.2x110, PreserveAspect 1 -> the sprite is
fitted inside. Asset 70 is 307x113 (2.717:1), so today those buttons
actually render 234.2x86.2 with a gap below. The replacements keep that
same 2.717:1 aspect, so the footprint and the spacing stay exactly as they
are now.

Panel backgrounds are a pure vertical gradient plus one vertical brass edge
- no horizontal detail - because the panel rect stretches to the screen
height and anything horizontal would smear.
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

# brand burgundy the panels use today: #3A0000
BRAND = (58, 0, 0)
EMBER = (176, 58, 48)
EMBER_LT = (214, 96, 78)


def save(img, name):
    img.save(os.path.join(OUT, name + ".png"), optimize=True)
    made.append((name, img.size))


# ===========================================================================
# panel drawer background
# ===========================================================================
def panel_bg(inner_edge="left", size=(890, 1600)):
    """inner_edge = the side that faces the game board."""
    w, h = size
    # vertical gradient only - this stretches to any screen height cleanly
    base = A.vgrad(size, [
        (0.00, (74, 16, 18)),
        (0.18, (58, 11, 14)),
        (0.55, (40, 8, 11)),
        (1.00, (22, 5, 8)),
    ])
    base = A.add_grain(base, 4, 37)
    img = base.convert("RGBA")

    # soft darkening toward the outer edge so the drawer reads as curved
    shade = Image.new("L", size, 0)
    sd = ImageDraw.Draw(shade)
    for i in range(w):
        t = i / (w - 1)
        v = t if inner_edge == "left" else 1 - t
        sd.line([(i, 0), (i, h)], fill=int(170 * (v ** 2.2)))
    dark = Image.new("RGBA", size, (6, 2, 4, 0))
    dark.putalpha(shade)
    img.alpha_composite(dark)

    # brass edge on the inner side
    edge_w = 10
    x0 = 0 if inner_edge == "left" else w - edge_w
    edge = Image.new("L", size, 0)
    ImageDraw.Draw(edge).rectangle([x0, 0, x0 + edge_w - 1, h], fill=255)
    bar = A.vgrad(size, [
        (0.00, A.GOLD_LT), (0.22, A.BRASS_LT), (0.55, A.BRASS),
        (0.80, A.BRASS_DK), (1.00, (48, 30, 10)),
    ]).convert("RGBA")
    bar.putalpha(edge)
    img.alpha_composite(bar)

    # inward glow from that edge
    glow = Image.new("L", size, 0)
    gd = ImageDraw.Draw(glow)
    span = 150
    for i in range(span):
        x = (x0 + edge_w + i) if inner_edge == "left" else (x0 - 1 - i)
        if 0 <= x < w:
            gd.line([(x, 0), (x, h)], fill=int(86 * (1 - i / span) ** 2.0))
    gl = Image.new("RGBA", size, A.BRASS + (0,))
    gl.putalpha(glow)
    img.alpha_composite(gl)
    return img


def gen_panels():
    save(panel_bg("left"), "panel_drawer_right")   # right-hand drawer, edge on its left
    save(panel_bg("right"), "panel_drawer_left")   # left-hand drawer, edge on its right


# ===========================================================================
# panel buttons
# ===========================================================================
MENU = (450, 150)    # 3.000 : 1  - Profile Panel (stretched into 225x75)
WALLET = (614, 226)  # 2.717 : 1  - Wallet Panel (fitted into 234.2x110)


def panel_button(size, kind, state):
    pressed = state == "pressed"
    dead = state == "disabled"
    hot = state == "highlighted"
    radius = int(size[1] * 0.30)
    pad = max(6, size[1] // 22)
    border = max(5, size[1] // 24)

    if dead:
        face = [(0.0, (38, 30, 32)), (1.0, (20, 16, 18))]
        frame = [(0.0, A.DEAD if hasattr(A, "DEAD") else (74, 74, 78)), (1.0, (38, 40, 44))]
        glow = None
    elif kind == "primary":
        face = A.BRASS_FACE if not hot else [
            (p, tuple(min(255, int(v * 1.10)) for v in c)) for p, c in A.BRASS_FACE]
        frame = A.FRAME_BRASS
        glow = A.GOLD
    elif kind == "danger":
        face = [(0.00, (72, 26, 24)), (0.40, (52, 17, 17)), (1.00, (28, 9, 10))]
        if hot:
            face = [(p, tuple(min(255, int(v * 1.22)) for v in c)) for p, c in face]
        frame = [(0.0, EMBER_LT), (0.35, EMBER), (1.0, (92, 28, 22))]
        glow = EMBER if hot else None
    else:  # standard
        face = [(0.00, (58, 24, 26)), (0.38, (40, 15, 18)), (1.00, (22, 8, 11))]
        if hot:
            face = [(p, tuple(min(255, int(v * 1.22)) for v in c)) for p, c in face]
        frame = ([(0.0, A.GOLD_HI), (0.35, A.GOLD), (1.0, A.BRASS)] if hot
                 else A.FRAME_BRASS)
        glow = A.GOLD if hot else None

    img = A.plate(
        size, radius, face, frame_stops=frame, border=border, pad=pad,
        glow=glow, glow_blur=16, glow_strength=0.52 if hot else 0.40,
        grain_amount=4, seed=83,
    )
    if pressed:
        # Redraw sunken: darker face, light from below. The frame keeps its own
        # colour family (brass stays brass, ember stays ember) and is only
        # re-lit bottom-up - a pressed button must not change hue, or the
        # danger button reads as a different control for the 0.1s it is held.
        if kind == "danger":
            pframe = [(0.0, (104, 32, 26)), (0.30, (70, 22, 18)),
                      (0.72, EMBER), (1.00, EMBER_LT)]
        else:
            pframe = A.FRAME_BRASS_PRESSED
        img = A.plate(
            size, radius,
            [(p, tuple(int(v * 0.52) for v in c)) for p, c in face],
            frame_stops=pframe,
            border=border, pad=pad, glow=None, grain_amount=4, seed=83,
        )
        inner = A.rrect_mask(size, radius, pad + border)
        img.alpha_composite(A.inner_shadow(inner, 0, max(4, size[1] // 11), max(4, size[1] // 14), A.INK, 1.0))
        img.alpha_composite(A.inner_shadow(inner, 0, -max(2, size[1] // 40), max(2, size[1] // 34), A.GOLD_LT, 0.20))
    return img


def gen_buttons():
    for tag, size in (("menu", MENU), ("wallet", WALLET)):
        for kind in ("standard", "primary", "danger"):
            for st in STATES:
                nm = "pnlbtn_%s_%s_%s" % (tag, kind, st)
                save(panel_button(size, kind, st), nm)


def main():
    gen_panels()
    gen_buttons()
    print("wrote %d panel images to UI_Staging/out/" % len(made))
    for n, s in made:
        print("   %-34s %sx%s" % (n, s[0], s[1]))


if __name__ == "__main__":
    main()
