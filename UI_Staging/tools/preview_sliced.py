"""
Previews for the remaining popups, drawn with a real 9-slice compositor so
what you see is what Unity will render at each panel's own size.

Six are restyles of panels that exist. Two - My Referrals and Commission -
do not exist in the scene at all (their buttons in the Profile drawer have
no onClick listeners), so those two are mockups of panels that would have to
be built.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "UI_Staging", "out")
SPR = os.path.join(ROOT, "Assets", "Sprites")

GOLD = (240, 206, 134)
GOLD_HI = (252, 236, 186)
IVORY = (238, 230, 216)
MUTED = (176, 156, 140)
ONDARK = (28, 19, 6)

_cache = {}


def load(name):
    if name not in _cache:
        _cache[name] = Image.open(os.path.join(OUT, name + ".png")).convert("RGBA")
    return _cache[name]


BORDERS = json.load(open(os.path.join(OUT, "_borders.json")))


def nine(name, w, h):
    """Composite a 9-sliced sprite at an arbitrary size, as Unity would."""
    src = load(name)
    l, b, r, t = BORDERS[name]
    sw, sh = src.size
    w, h = max(w, l + r + 1), max(h, t + b + 1)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    xs_s = [(0, l), (l, sw - r), (sw - r, sw)]
    ys_s = [(0, t), (t, sh - b), (sh - b, sh)]
    xs_d = [(0, l), (l, w - r), (w - r, w)]
    ys_d = [(0, t), (t, h - b), (h - b, h)]

    for (sy0, sy1), (dy0, dy1) in zip(ys_s, ys_d):
        for (sx0, sx1), (dx0, dx1) in zip(xs_s, xs_d):
            piece = src.crop((sx0, sy0, sx1, sy1))
            dw, dh = dx1 - dx0, dy1 - dy0
            if dw <= 0 or dh <= 0:
                continue
            if piece.size != (dw, dh):
                piece = piece.resize((dw, dh), Image.LANCZOS)
            out.alpha_composite(piece, (dx0, dy0))
    return out


def font(sz, bold=True):
    for n in (("segoeuib.ttf" if bold else "segoeui.ttf"), "arialbd.ttf", "arial.ttf"):
        p = os.path.join("C:/Windows/Fonts", n)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, sz)
            except OSError:
                pass
    return ImageFont.load_default()


def txt(c, s, x, y, sz, col, anchor="c", bold=True):
    d = ImageDraw.Draw(c)
    f = font(sz, bold)
    bb = d.textbbox((0, 0), s, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    if anchor == "c":
        pos = (x - tw / 2 - bb[0], y - th / 2 - bb[1])
    elif anchor == "l":
        pos = (x - bb[0], y - th / 2 - bb[1])
    else:
        pos = (x - tw - bb[0], y - th / 2 - bb[1])
    d.text(pos, s, font=f, fill=col + (255,))


def card(c, cx, cy, w, h):
    c.alpha_composite(nine("card9", w, h), (int(cx - w / 2), int(cy - h / 2)))


def close_at(c, x, y, s=58):
    im = load("popup_close_normal").resize((s, s), Image.LANCZOS)
    c.alpha_composite(im, (int(x - s / 2), int(y - s / 2)))
    txt(c, "x", x, y - 2, int(s * 0.44), GOLD)


def row(c, cx, cy, w, h, state="normal"):
    c.alpha_composite(nine("row9_" + state, w, h), (int(cx - w / 2), int(cy - h / 2)))


def well(c, cx, cy, w, h):
    c.alpha_composite(nine("well9", w, h), (int(cx - w / 2), int(cy - h / 2)))


def cta(c, cx, cy, w, h, label):
    im = load("popup_cta_normal")
    s = min(w / im.width, h / im.height)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    c.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    txt(c, label, cx, cy, int(im.height * 0.34), ONDARK)


def base(scrim=204):
    c = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    bg = Image.new("RGBA", (1920, 1080), (12, 30, 20, 255))
    d = ImageDraw.Draw(bg)
    d.ellipse([660, 240, 1260, 840], outline=(110, 86, 38), width=16)
    for i in range(10):
        d.rectangle([120 + i * 165, 60, 240 + i * 165, 140], outline=(70, 62, 46), width=4)
    c.alpha_composite(bg)
    c.alpha_composite(Image.new("RGBA", (1920, 1080), (9, 3, 6, scrim)))
    return c


def logo(c, cy=92, w=300, h=132):
    p = os.path.join(OUT, "_logo_cut.png")
    if os.path.exists(p):
        im = Image.open(p).convert("RGBA")
        s = min(w / im.width, h / im.height)
        im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
        c.alpha_composite(im, (int(960 - im.width / 2), int(cy - im.height / 2)))


# ===========================================================================
PAIRS = [("Account Owner", "Ravi Sharma"), ("Mobile", "+91 90000 00000"),
         ("Email", "ravi.sharma@example.com"), ("Referral Code", "BINGO-7K4Q"),
         ("Verification Badge", "Verified")]

BANK = [("Account Holder", "Ravi Sharma"), ("Bank Name", "State Bank of India"),
        ("Branch", "Pune - Camp"), ("Account Number", "XXXX XXXX 4821"),
        ("IFSC Code", "SBIN0001234"), ("UPI id", "ravi@okaxis")]


def details_panel(title, pairs, h):
    c = base()
    logo(c)
    cy = 560
    card(c, 960, cy, 1430, h)
    txt(c, title, 960, cy - h / 2 + 62, 44, GOLD_HI)
    close_at(c, 960 + 1430 / 2 - 56, cy - h / 2 + 56)
    top = cy - h / 2 + 150
    step = (h - 230) / max(1, len(pairs))
    for i, (k, v) in enumerate(pairs):
        y = top + step * i + step / 2
        row(c, 960, y, 1180, int(step * 0.78))
        txt(c, k, 960 - 520, y, 32, MUTED, "l")
        txt(c, v, 960 + 520, y, 34, IVORY, "r")
    return c


def refer_panel():
    c = base()
    logo(c)
    cy = 560
    card(c, 960, cy, 1175, 635)
    txt(c, "Refer And Earn", 960, cy - 240, 46, GOLD_HI)
    close_at(c, 960 + 1175 / 2 - 56, cy - 635 / 2 + 56)
    well(c, 960, cy - 10, 900, 330)
    items = [("Referral Code", "BINGO-7K4Q"), ("Bonus Amount", "50"),
             ("Total Referred", "12"), ("Total Earned", "600")]
    for i, (k, v) in enumerate(items):
        y = cy - 130 + i * 78
        txt(c, k + " :", 960 - 390, y, 32, GOLD, "l")
        txt(c, v, 960 + 390, y, 32, IVORY, "r")
    row(c, 960 - 130, cy + 230, 230, 84)
    txt(c, "Copy Code", 960 - 130, cy + 230, 28, GOLD)
    row(c, 960 + 130, cy + 230, 230, 84)
    txt(c, "Share", 960 + 130, cy + 230, 28, GOLD)
    return c


HOWTO = [
    ("The idea", "Each round the wheel stops on one of eleven targets: 0 to 9, or J, the Joker."),
    ("1. Pick a chip", "The chips run along the bottom. Tap one to select it."),
    ("2. Place your bets", "Tap a number from 0 to 9, or J. The stake leaves your wallet."),
    ("3. Watch the timer", "A round runs about 60 seconds. Betting closes before the wheel starts."),
    ("4. The spin", "The wheel settles on the winning target, added to Last 10 Results."),
    ("5. Getting paid", "A winning number pays 9x your stake. J pays 20x."),
]

FAQ = ["How do I place a bet?", "What is J?", "How much do I win?",
       "How long does a round last?", "Can I take a bet back?"]


def howto_panel():
    c = base()
    logo(c)
    cy = 560
    card(c, 960, cy, 1200, 800)
    txt(c, "How to Play", 960, cy - 330, 46, GOLD_HI)
    close_at(c, 960 + 1200 / 2 - 56, cy - 800 / 2 + 56)
    well(c, 960, cy + 40, 1080, 620)
    y = cy - 230
    for head, body in HOWTO:
        txt(c, head, 960 - 500, y, 30, GOLD, "l")
        txt(c, body, 960 - 500, y + 36, 25, (196, 184, 172), "l", bold=False)
        y += 98
    return c


def faq_panel():
    c = base()
    logo(c)
    cy = 560
    card(c, 960, cy, 1200, 800)
    txt(c, "FAQ", 960, cy - 330, 46, GOLD_HI)
    close_at(c, 960 + 1200 / 2 - 56, cy - 800 / 2 + 56)
    y = cy - 240
    for i, q in enumerate(FAQ):
        open_ = (i == 2)
        row(c, 960, y, 1080, 86, "highlighted" if open_ else "normal")
        txt(c, q, 960 - 500, y, 30, GOLD if open_ else IVORY, "l")
        txt(c, "^" if open_ else "v", 960 + 500, y, 24, MUTED, "r")
        y += 96
        if open_:
            well(c, 960, y + 28, 1080, 92)
            txt(c, "A winning number pays 9x your stake on it, and J pays 20x.",
                960 - 500, y + 16, 25, (196, 184, 172), "l", bold=False)
            txt(c, "The game reads these rates from the server at the start of a round.",
                960 - 500, y + 46, 25, (196, 184, 172), "l", bold=False)
            y += 112
    return c


def help_panel():
    c = base()
    logo(c)
    cy = 560
    card(c, 960, cy, 900, 620)
    txt(c, "Help & Support", 960, cy - 240, 44, GOLD_HI)
    close_at(c, 960 + 900 / 2 - 56, cy - 620 / 2 + 56)
    txt(c, "Stuck on something? Get in touch and we will help.", 960, cy - 182, 26,
        MUTED, "c", bold=False)
    rows = [("Call us", "+91 90000 00000"), ("Chat on WhatsApp", "+91 90000 00000"),
            ("Email us", "support@realbingo.example")]
    for i, (k, v) in enumerate(rows):
        y = cy - 90 + i * 112
        row(c, 960, y, 780, 96)
        txt(c, k, 960 - 320, y - 15, 28, GOLD, "l")
        txt(c, v, 960 - 320, y + 16, 24, MUTED, "l", bold=False)
    txt(c, "Support hours and response times go here.", 960, cy + 250, 22, (140, 126, 118),
        "c", bold=False)
    return c


REFERRALS = [("Amit K.", "12 Mar", "50"), ("Priya S.", "09 Mar", "50"),
             ("Rahul M.", "02 Mar", "50"), ("Sneha T.", "28 Feb", "50"),
             ("Vikram R.", "21 Feb", "50")]

COMMISSION = [("Week 10", "4,200", "210"), ("Week 09", "3,100", "155"),
              ("Week 08", "5,640", "282"), ("Week 07", "2,980", "149"),
              ("Week 06", "6,310", "315")]


def list_panel(title, cols, rows_data, total_label, total_value):
    c = base()
    logo(c)
    cy = 560
    w, h = 1200, 760
    card(c, 960, cy, w, h)
    txt(c, title, 960, cy - h / 2 + 62, 46, GOLD_HI)
    close_at(c, 960 + w / 2 - 56, cy - h / 2 + 56)
    xs = [960 - 480, 960 + 60, 960 + 480]
    hy = cy - h / 2 + 140
    for x, lbl, an in zip(xs, cols, ("l", "c", "r")):
        txt(c, lbl, x, hy, 26, MUTED, an)
    y = hy + 56
    for a, b, v in rows_data:
        row(c, 960, y + 40, 1080, 76)
        txt(c, a, xs[0], y + 40, 30, IVORY, "l")
        txt(c, b, xs[1], y + 40, 28, MUTED, "c")
        txt(c, v, xs[2], y + 40, 30, GOLD, "r")
        y += 86
    well(c, 960, cy + h / 2 - 96, 1080, 92)
    txt(c, total_label, 960 - 480, cy + h / 2 - 96, 30, GOLD, "l")
    txt(c, total_value, 960 + 480, cy + h / 2 - 96, 34, GOLD_HI, "r")
    return c


def main():
    shots = [
        ("Profile Details   (restyle)", details_panel("Profile Details", PAIRS, 786)),
        ("Bank Details   (restyle)", details_panel("Bank Details", BANK, 810)),
        ("Refer & Earn   (restyle)", refer_panel()),
        ("How to Play   (restyle)", howto_panel()),
        ("FAQ   (restyle)", faq_panel()),
        ("Help & Support   (restyle)", help_panel()),
        ("My Referrals   (NEW - does not exist)",
         list_panel("My Referrals", ("PLAYER", "JOINED", "EARNED"), REFERRALS,
                    "Total earned", "250")),
        ("Commission   (NEW - does not exist)",
         list_panel("Commission", ("PERIOD", "VOLUME", "COMMISSION"), COMMISSION,
                    "Total commission", "1,111")),
    ]
    sc = 0.40
    tw, th = int(1920 * sc), int(1080 * sc)
    pad, lab = 14, 34
    cols = 2
    rows_n = (len(shots) + cols - 1) // cols
    sheet = Image.new("RGBA", (pad + (tw + pad) * cols,
                               pad + (th + lab + pad) * rows_n), (18, 18, 22, 255))
    for i, (name, im) in enumerate(shots):
        cx, ry = i % cols, i // cols
        x = pad + cx * (tw + pad)
        y = pad + ry * (th + lab + pad)
        txt(sheet, name, x + tw / 2, y + lab / 2, 20, (236, 204, 140))
        sheet.alpha_composite(im.resize((tw, th), Image.LANCZOS), (x, y + lab))
    sheet.convert("RGB").save(os.path.join(OUT, "_review_sliced.png"))

    faq_panel().convert("RGB").save(os.path.join(OUT, "_review_faq_full.png"))
    list_panel("My Referrals", ("PLAYER", "JOINED", "EARNED"), REFERRALS,
               "Total earned", "250").convert("RGB").save(
        os.path.join(OUT, "_review_referrals_full.png"))
    print("wrote _review_sliced.png, _review_faq_full.png, _review_referrals_full.png")


if __name__ == "__main__":
    main()
