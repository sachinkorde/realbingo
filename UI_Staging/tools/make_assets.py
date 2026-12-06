"""
Generates the requested UI images into UI_Staging/out/ (NOT into Assets/).

Covers: the four HUD icons, the three value boxes (Wallet / Winning /
Total Bet) and a spin wheel whose hub is a readable timer dial.

Run:  python UI_Staging/tools/make_assets.py
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFilter

import art as A

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "UI_Staging", "out")
SRC = os.path.join(ROOT, "Assets", "Sprites")
os.makedirs(OUT, exist_ok=True)
made = []


def save(img, name):
    img.save(os.path.join(OUT, name + ".png"), optimize=True)
    made.append((name, img.size))


# ===========================================================================
# 1. HUD icons
# ---------------------------------------------------------------------------
# The four icons currently sit on rects of four different sizes (75, 128,
# 90.8x93.3, 115x125) which is why they look mismatched on screen. Each image
# below is rendered at 2x its own rect, but the GLYPH inside is scaled so all
# four land at the same 75px optical size - the set lines up without any
# RectTransform being touched.
ICONS = {
    #  name        canvas        plate px (= 75 on screen at 2x)
    "icon_menu":   ((150, 150), "menu",   150),
    "icon_gear":   ((256, 256), "gear",   150),
    "icon_bell":   ((182, 187), "bell",   150),
}


def plated_icon(canvas, glyph_name, plate_px, glyph_frac=0.56):
    img = Image.new("RGBA", canvas, (0, 0, 0, 0))
    P = plate_px
    disc = Image.new("RGBA", (P, P), (0, 0, 0, 0))
    # dark disc with a brass bezel
    disc = A.plate(
        (P, P), 0,
        face_stops=[(0.0, A.CHARCOAL_LT), (0.45, A.CHARCOAL), (1.0, (10, 13, 20))],
        frame_stops=A.FRAME_BRASS, border=max(3, P // 26), pad=max(3, P // 22),
        glow=None, grain_amount=4, seed=17, circle=True,
    )
    g = int(P * glyph_frac)
    gm = A.GLYPHS[glyph_name](g)
    gl = A.brass_glyph(gm, g)
    disc.alpha_composite(gl, ((P - g) // 2, (P - g) // 2))
    img.alpha_composite(disc, ((canvas[0] - P) // 2, (canvas[1] - P) // 2))
    return img


def bare_icon(canvas, glyph_name, optical_px):
    img = Image.new("RGBA", canvas, (0, 0, 0, 0))
    g = optical_px
    gm = A.GLYPHS[glyph_name](g)
    gl = A.brass_glyph(gm, g)
    # soft halo so the glyph survives the busy background
    halo = A.outer_glow(gm, max(4, g // 16), A.BRASS, 0.5, 1.4)
    tmp = Image.new("RGBA", (g, g), (0, 0, 0, 0))
    tmp.alpha_composite(halo)
    tmp.alpha_composite(gl)
    img.alpha_composite(tmp, ((canvas[0] - g) // 2, (canvas[1] - g) // 2))
    return img


def gen_icons():
    for name, (canvas, glyph, plate_px) in ICONS.items():
        frac = {"menu": 0.56, "gear": 0.80, "bell": 0.64}[glyph]
        save(plated_icon(canvas, glyph, plate_px, frac), name)
        save(bare_icon(canvas, glyph, int(plate_px * 0.92)), name + "_bare")

    # Wallet keeps the original 168x227 portrait aspect so it drops straight
    # onto the existing 115x125 rect without shifting. The word "Wallet" that
    # was baked into the old art is dropped - there is already a TMP "Wallet"
    # label right above it.
    # 336x454 keeps Asset 7's aspect. With PreserveAspect the sprite is
    # height-limited in the 115x125 rect (scale 125/454 = 0.2753), so the
    # disc must be 272 px here to land at the same 75 px as the other three.
    canvas = (336, 454)
    img = Image.new("RGBA", canvas, (0, 0, 0, 0))
    P = 272
    disc = A.plate(
        (P, P), 0,
        face_stops=[(0.0, A.CHARCOAL_LT), (0.45, A.CHARCOAL), (1.0, (10, 13, 20))],
        frame_stops=A.FRAME_BRASS, border=11, pad=9, glow=None,
        grain_amount=4, seed=17, circle=True,
    )
    g = int(P * 0.64)
    disc.alpha_composite(A.brass_glyph(A.GLYPHS["wallet"](g), g), ((P - g) // 2, (P - g) // 2))
    img.alpha_composite(disc, ((canvas[0] - P) // 2, 34))
    save(img, "icon_wallet")

    img2 = Image.new("RGBA", canvas, (0, 0, 0, 0))
    g2 = 280
    gm = A.GLYPHS["wallet"](g2)
    tmp = Image.new("RGBA", (g2, g2), (0, 0, 0, 0))
    tmp.alpha_composite(A.outer_glow(gm, 16, A.BRASS, 0.5, 1.4))
    tmp.alpha_composite(A.brass_glyph(gm, g2))
    img2.alpha_composite(tmp, ((canvas[0] - g2) // 2, 70))
    save(img2, "icon_wallet_bare")


# ===========================================================================
# 2. Value boxes - Wallet / Total Bet (neutral) and Winning (gold)
#    rect is 275x85 for all three, rendered at 2x.
# ===========================================================================
def value_box(gold=False):
    size = (550, 170)
    if gold:
        face = [(0.00, (52, 42, 24)), (0.40, (34, 27, 16)), (1.00, (15, 12, 8))]
        frame = [(0.0, A.GOLD_LT), (0.3, A.BRASS_LT), (1.0, A.BRASS)]
        glow = A.GOLD
    else:
        face = [(0.00, A.CHARCOAL_LT), (0.40, A.CHARCOAL), (1.00, (11, 14, 22))]
        frame = A.FRAME_BRASS
        glow = None

    img = A.plate(size, 34, face, frame_stops=frame, border=7, pad=9,
                  glow=glow, glow_blur=18, glow_strength=0.34,
                  grain_amount=5, seed=71 if not gold else 73)

    # inner recess line so the number looks inset into the plate
    inner = A.rrect_mask(size, 34, 9 + 7)
    img.alpha_composite(A.inner_shadow(inner, 0, 6, 7, A.INK, 0.55))

    # faint centre lift keeps long numbers legible against the dark face
    lift = A.radial_rgb(size, [(0.0, (30, 38, 54) if not gold else (58, 47, 28)),
                               (1.0, (0, 0, 0))], 0.5, 0.5, 0.62)
    ll = lift.convert("RGBA")
    ll.putalpha(A.scale_alpha(lift.convert("L"), 0.5))
    img.alpha_composite(Image.composite(ll, Image.new("RGBA", size, (0, 0, 0, 0)),
                                        inner))
    return img


def gen_boxes():
    save(value_box(False), "box_value")       # Wallet + Total Bet
    save(value_box(True), "box_value_gold")   # Winning


# ===========================================================================
# 3. Spin wheel with a readable timer dial
#    Spin_BG_1 is the transform SpinManager rotates, so the dial is drawn
#    perfectly concentric - no directional light, nothing that would appear
#    to turn while the wheel spins.
# ===========================================================================
HUB_R = 196.0  # measured: hub ends here, green peg ring starts at ~198


def timer_dial(size=(972, 972), r_out=HUB_R, bezel=26.0):
    """Concentric recessed dial. Transparent outside r_out."""
    w, h = size
    img = Image.new("RGBA", size, (0, 0, 0, 0))

    face_r = r_out - bezel

    # dial face: lighter in the middle so the digits read, darker at the rim
    face_rgb = A.radial_rgb(
        size,
        [(0.00, (34, 42, 58)), (0.45, (20, 26, 38)), (0.80, (12, 16, 24)), (1.00, (7, 9, 14))],
        0.5, 0.5, face_r / max(w, h),
    )
    face_rgb = A.add_grain(face_rgb, 4, 23)
    face = face_rgb.convert("RGBA")
    face.putalpha(A.disc_mask(size, (w / 2) - face_r))
    img.alpha_composite(face)

    # fine concentric guilloche - symmetric, so invisible under rotation
    tex = Image.new("L", size, 0)
    td = ImageDraw.Draw(tex)
    cx, cy = w / 2, h / 2
    rr = face_r - 10
    while rr > 18:
        td.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=26, width=1)
        rr -= 9
    tex = tex.filter(ImageFilter.GaussianBlur(0.6))
    tl = Image.new("RGBA", size, A.BRASS + (0,))
    tl.putalpha(Image.composite(tex, Image.new("L", size, 0), A.disc_mask(size, (w / 2) - face_r)))
    img.alpha_composite(tl)

    # recess shadow hugging the inside of the bezel (radial, not directional)
    rec = A.radial_rgb(size, [(0.72, (0, 0, 0)), (1.0, (255, 255, 255))],
                       0.5, 0.5, face_r / max(w, h)).convert("L")
    rl = Image.new("RGBA", size, A.INK + (0,))
    rl.putalpha(A.scale_alpha(Image.composite(rec, Image.new("L", size, 0),
                                              A.disc_mask(size, (w / 2) - face_r)), 0.85))
    img.alpha_composite(rl)

    # brass bezel ring
    bez = A.ring_mask(size, r_out, face_r)
    bez_rgb = A.radial_rgb(
        size,
        [(0.00, A.BRASS_DK), (0.62, A.BRASS), (0.80, A.GOLD_LT), (0.90, A.BRASS_LT), (1.00, (52, 34, 12))],
        0.5, 0.5, r_out / max(w, h),
    )
    bl = A.add_grain(bez_rgb, 3, 29).convert("RGBA")
    bl.putalpha(bez)
    img.alpha_composite(bl)

    # crisp hairlines either side of the bezel
    for r, col, a in ((r_out, A.GOLD_HI, 0.55), (face_r, A.INK, 0.8)):
        hair = A.ring_mask(size, r, r - 2.5)
        hl = Image.new("RGBA", size, col + (0,))
        hl.putalpha(A.scale_alpha(hair, a))
        img.alpha_composite(hl)

    # soft warm halo spilling onto the dial from the bezel
    halo = A.ring_mask(size, face_r, face_r - 26).filter(ImageFilter.GaussianBlur(14))
    hl = Image.new("RGBA", size, A.BRASS + (0,))
    hl.putalpha(A.scale_alpha(halo, 0.22))
    img.alpha_composite(hl)
    return img


def gen_spin():
    wheel = Image.open(os.path.join(SRC, "Final_Sprite", "2x", "Asset 78@2x.png")).convert("RGBA")
    dial = timer_dial(wheel.size, HUB_R, 26.0)
    save(dial, "timer_dial_only")

    # drop-in replacement for Asset 78: everything outside the hub untouched
    out = wheel.copy()
    hub = A.disc_mask(wheel.size, (wheel.size[0] / 2) - HUB_R)
    cleared = Image.new("RGBA", wheel.size, (0, 0, 0, 0))
    out = Image.composite(cleared, out, hub)
    out.alpha_composite(dial)
    save(out, "wheel_timer")

    # preview of how the countdown will actually read
    for label, col in (("60", (255, 255, 255)), ("3", (255, 92, 92))):
        p = out.copy()
        try:
            from PIL import ImageFont
            f = ImageFont.truetype(os.path.join(ROOT, "Assets", "fonts", "clock", "digital-7.ttf"), 300)
        except Exception:
            f = None
        d = ImageDraw.Draw(p)
        if f:
            b = d.textbbox((0, 0), label, font=f)
            d.text(((p.width - (b[2] - b[0])) / 2 - b[0], (p.height - (b[3] - b[1])) / 2 - b[1]),
                   label, font=f, fill=col + (255,))
        save(p, "preview_wheel_%s" % label)


def main():
    gen_icons()
    gen_boxes()
    gen_spin()
    print("wrote %d images to UI_Staging/out/" % len(made))
    for n, s in made:
        print("   %-24s %sx%s" % (n, s[0], s[1]))


if __name__ == "__main__":
    main()
