"""
Renders BEFORE / AFTER previews of the three cash popups at the canvas
reference resolution (1920x1080), using the real RectTransform numbers.

BEFORE is drawn from the values currently in GameScene; AFTER is drawn from
the values install_popups.py would write. Nothing here touches the project.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "UI_Staging", "out")
SPR = os.path.join(ROOT, "Assets", "Sprites")

W, H = 1920, 1080
CX, CY = W / 2.0, H / 2.0


def ref(x, y, w, h):
    """reference-space centre (y up) -> PIL box (y down)."""
    return (int(round(CX + x - w / 2.0)), int(round(CY - y - h / 2.0)),
            int(round(w)), int(round(h)))


def paste(canvas, img, box, fit=False):
    x, y, w, h = box
    if fit:
        s = min(w / img.width, h / img.height)
        nw, nh = max(1, int(round(img.width * s))), max(1, int(round(img.height * s)))
        im = img.resize((nw, nh), Image.LANCZOS)
        x += (w - nw) // 2
        y += (h - nh) // 2
    else:
        im = img.resize((max(1, w), max(1, h)), Image.LANCZOS)
    canvas.alpha_composite(im.convert("RGBA"), (x, y))


def font(sz, bold=True):
    for n in (("segoeuib.ttf" if bold else "segoeui.ttf"), "arialbd.ttf", "arial.ttf"):
        p = os.path.join("C:/Windows/Fonts", n)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, sz)
            except OSError:
                pass
    return ImageFont.load_default()


def text(canvas, s, cx, cy, sz, col, bold=True):
    d = ImageDraw.Draw(canvas)
    f = font(sz, bold)
    b = d.textbbox((0, 0), s, font=f)
    d.text((cx - (b[2] - b[0]) / 2 - b[0], cy - (b[3] - b[1]) / 2 - b[1]), s, font=f,
           fill=col + (255,) if len(col) == 3 else col)


def game_backdrop():
    """Stand-in for the live game behind the modal, so the dim level reads."""
    im = Image.new("RGBA", (W, H), (10, 26, 18, 255))
    d = ImageDraw.Draw(im)
    for i in range(H):
        t = i / H
        d.line([(0, i), (W, i)], fill=(int(12 + 26 * (1 - t)), int(34 + 34 * (1 - t)),
                                       int(22 + 20 * (1 - t)), 255))
    d.ellipse([CX - 300, CY - 300, CX + 300, CY + 300], outline=(120, 92, 40), width=18)
    d.ellipse([CX - 150, CY - 150, CX + 150, CY + 150], outline=(96, 74, 32), width=10)
    for i in range(10):
        d.rectangle([120 + i * 165, 60, 240 + i * 165, 140], outline=(80, 70, 50), width=4)
        d.rectangle([120 + i * 165, H - 160, 240 + i * 165, H - 80], outline=(80, 70, 50), width=4)
    return im


AMOUNTS = [("100", -500, 63), ("200", -250, 63), ("300", 0, 63),
           ("400", 250, 63), ("500", 500, 63),
           ("1000", -393, -62), ("2000", -143, -62), ("5000", 107, -62),
           ("10000", 357, -62)]
CHIP_PANEL_Y = -125


def draw_before(title, fields, cta_text, cta_size):
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    c.alpha_composite(game_backdrop())
    # Panel: full-screen opaque #3A0000  -> the "full page" look
    c.alpha_composite(Image.new("RGBA", (W, H), (58, 0, 0, 255)))
    logo = Image.open(os.path.join(OUT, "_logo_cut.png")).convert("RGBA")
    paste(c, logo, ref(0, CY - 50 - 215 / 2.0, 485, 215), fit=True)

    old_chip = Image.open(os.path.join(
        SPR, "Final_Sprite", "Update 2", "Asset 70@2x.png")).convert("RGBA")
    for label, fy in fields:
        d = ImageDraw.Draw(c)
        x0, y0, w, h = ref(0, fy, 805, 125)
        d.line([(x0 + 10, y0 + h - 18), (x0 + w - 10, y0 + h - 18)],
               fill=(196, 150, 68, 255), width=3)
        text(c, label, CX, y0 + h / 2 - 10, 34, (176, 140, 72))
    for label, x, y in AMOUNTS:
        paste(c, old_chip, ref(x, CHIP_PANEL_Y + y, 225, 100))
        text(c, label, CX + x, CY - (CHIP_PANEL_Y + y), 34, (58, 24, 6))
    old_cta = Image.open(os.path.join(
        SPR, "GamePlay", "template_Final", "Rectangle 18.png")).convert("RGBA")
    paste(c, old_cta, ref(0, -383, *cta_size), fit=True)
    text(c, cta_text, CX, CY + 383, 34, (236, 220, 170))
    # close button, screen top-right
    oc = Image.open(os.path.join(SPR, "Button_Square04.png")).convert("RGBA")
    paste(c, oc, ref(W / 2 - 75, H / 2 - 75, 49, 53), fit=True)
    text(c, "x", CX + W / 2 - 75, CY - (H / 2 - 75), 30, (255, 255, 255))
    return c


# ---- AFTER geometry -------------------------------------------------------
CARD_W, CARD_H, CARD_Y = 1380, 790, -58
LOGO_W, LOGO_H, LOGO_TOP = 300, 132, -30
CTA_Y = -320
CTA_W, CTA_H = 596.9, 118.9
CLOSE = 58
FIELD_W = 1100


def draw_after(title, fields, cta_text, card=(1380, 790, -58)):
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    c.alpha_composite(game_backdrop())
    # Panel becomes the scrim: the game stays faintly visible behind
    c.alpha_composite(Image.new("RGBA", (W, H), (9, 3, 6, 204)))
    logo = Image.open(os.path.join(OUT, "_logo_cut.png")).convert("RGBA")
    paste(c, logo, ref(0, CY + LOGO_TOP - LOGO_H / 2.0, LOGO_W, LOGO_H), fit=True)

    cw, ch, cy = card
    nm = "popup_card.png" if ch == 790 else "popup_card_sm.png"
    cardimg = Image.open(os.path.join(OUT, nm)).convert("RGBA")
    paste(c, cardimg, ref(0, cy, cw, ch))

    fld = Image.open(os.path.join(OUT, "popup_field.png")).convert("RGBA")
    for label, fy in fields:
        paste(c, fld, ref(0, fy, FIELD_W, 125))
        text(c, label, CX, CY - fy, 34, (178, 158, 142))

    chip = Image.open(os.path.join(OUT, "popup_chip_normal.png")).convert("RGBA")
    hot = Image.open(os.path.join(OUT, "popup_chip_highlighted.png")).convert("RGBA")
    for i, (label, x, y) in enumerate(AMOUNTS):
        paste(c, hot if label == "500" else chip, ref(x, CHIP_PANEL_Y + y, 225, 100))
        text(c, label, CX + x, CY - (CHIP_PANEL_Y + y), 36, (240, 206, 134))

    cta = Image.open(os.path.join(OUT, "popup_cta_normal.png")).convert("RGBA")
    paste(c, cta, ref(0, CTA_Y, CTA_W, CTA_H), fit=True)
    text(c, cta_text, CX, CY - CTA_Y, 40, (28, 19, 6))

    cb = Image.open(os.path.join(OUT, "popup_close_normal.png")).convert("RGBA")
    cxp = cw / 2.0 - 52
    cyp = cy + ch / 2.0 - 52
    paste(c, cb, ref(cxp, cyp, CLOSE, CLOSE), fit=True)
    text(c, "x", CX + cxp, CY - cyp - 2, 34, (236, 206, 150))
    return c


SCREENS = [
    ("ADD CASH", [("ENTER AMOUNT", 135)], "ADD CASH", (400, 100)),
    ("WITHDRAW CASH", [("ENTER AMOUNT", 135)], "WITHDRAW CASH", (596.9, 118.9)),
    ("TRANSFER CASH", [("RECIPIENT USERNAME / MOBILE", 200),
                       ("SELECT AMOUNT", 75)], "TRANSFER CASH", (596.9, 118.9)),
]

BEFORE_FIELDS = {
    "TRANSFER CASH": [("RECIPIENT USERNAME / MOBILE", 256), ("SELECT AMOUNT", 131)],
}


def main():
    # cut the logo out of the shared sheet once
    cutp = os.path.join(OUT, "_logo_cut.png")
    if not os.path.exists(cutp):
        sheet = Image.open(os.path.join(
            SPR, "updated", "Gold-Purple Casino UI Asset Sheet.png")).convert("RGBA")
        # sub-sprite 'Gold-Purple Casino UI Asset Sheet_9', rect from the .meta
        x, y, w_, h_ = 431, 722, 628, 281
        sheet.crop((x, sheet.height - y - h_, x + w_, sheet.height - y)).save(cutp)

    sc = 0.46
    tiles = []
    for title, fields, cta_text, cta_size in SCREENS:
        bf = BEFORE_FIELDS.get(title, fields)
        b = draw_before(title, bf, cta_text, cta_size)
        cardspec = (1380, 790, -58) if title == "TRANSFER CASH" else (1380, 720, -91)
        a = draw_after(title, fields, cta_text, cardspec)
        tiles.append((title, b, a))

    tw, th = int(W * sc), int(H * sc)
    pad, head, lab = 14, 54, 30
    sheet = Image.new("RGBA", (pad + (tw + pad) * 2, head + (th + lab + pad) * 3),
                      (18, 18, 22, 255))
    text(sheet, "BEFORE  -  full page", pad + tw / 2, head / 2 + 6, 24, (236, 204, 140))
    text(sheet, "AFTER  -  popup over the dimmed game", pad * 2 + tw * 1.5,
         head / 2 + 6, 24, (236, 204, 140))
    for i, (title, b, a) in enumerate(tiles):
        y = head + i * (th + lab + pad)
        text(sheet, title, pad + tw / 2, y + lab / 2, 20, (190, 190, 200))
        text(sheet, title, pad * 2 + tw * 1.5, y + lab / 2, 20, (190, 190, 200))
        sheet.alpha_composite(b.resize((tw, th), Image.LANCZOS), (pad, y + lab))
        sheet.alpha_composite(a.resize((tw, th), Image.LANCZOS), (pad * 2 + tw, y + lab))
    sheet.convert("RGB").save(os.path.join(OUT, "_review_popups.png"))

    # one full-size AFTER so the detail is judgeable
    draw_after(SCREENS[2][0], SCREENS[2][1], SCREENS[2][2]).convert("RGB").save(
        os.path.join(OUT, "_review_popup_full.png"))
    print("wrote _review_popups.png and _review_popup_full.png")


if __name__ == "__main__":
    main()
