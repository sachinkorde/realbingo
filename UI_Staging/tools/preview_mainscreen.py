"""
Shows the new main-screen art in context and as a labelled contact sheet.

The result boxes and the 0-9 row sit under HorizontalLayoutGroups, so their
stored anchoredPosition is {0,0} for every sibling and real positions only
exist at runtime. The context frame below therefore reproduces the layout
from the screenshot, at the real RECT SIZES read from the scene:

    action button 115x55   result box 55x55   number 64x64   bet slot 117x52
    menu 75   bell 95   gear 128   wallet 115x125
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
import art as A

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "UI_Staging", "out", "mainscreen")
W, H = 1920, 1080
IV = (242, 235, 220, 255); GD = (240, 206, 134, 255); MUT = (168, 150, 128, 255)

def font(sz, bold=True):
    for f in ((r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf") if bold
              else (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf")):
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default()

def put(base, name, cx, cy, w, h):
    im = Image.open(os.path.join(OUT, name + ".png")).convert("RGBA")
    im = im.resize((int(round(w)), int(round(h))), Image.LANCZOS)
    base.alpha_composite(im, (int(round(cx - w/2)), int(round(cy - h/2))))
    return (cx, cy, w, h)

def ctext(dr, box, s, col, sz, bold=True):
    cx, cy, w, h = box
    f = font(sz, bold)
    bb = dr.textbbox((0,0), s, font=f)
    dr.text((cx-(bb[2]-bb[0])/2-bb[0], cy-(bb[3]-bb[1])/2-bb[1]), s, font=f, fill=col)

def frame(bg_path=None):
    base = Image.new("RGBA", (W, H), (0,0,0,255))
    if bg_path:
        base.alpha_composite(Image.open(bg_path).convert("RGBA").resize((W,H), Image.LANCZOS))
    else:
        base.alpha_composite(A.radial_rgb((W,H), [(0.0,(48,13,19)),(0.55,(22,7,12)),(1.0,(6,3,6))],
                                          0.5, 0.40, 0.80).convert("RGBA"))
    dr = ImageDraw.Draw(base)

    # ---- top left: wallet icon + readouts -----------------------------
    put(base, "hud_icon_wallet_normal", 115, 118, 115, 125)
    dr.text((210, 78), "Wallet", font=font(38), fill=IV)
    dr.text((1480, 78), "Winning", font=font(38), fill=IV)
    dr.text((1480, 222), "Total Bet", font=font(38), fill=IV)

    # ---- top right icon stack (menu / gear / bell) --------------------
    put(base, "hud_icon_menu_normal",   1820, 118, 75, 75)
    put(base, "hud_icon_gear_normal",   1820, 242, 128, 128)
    put(base, "hud_icon_bell_normal",   1820, 372, 95, 95)

    # ---- last 10 results ----------------------------------------------
    dr.text((55, 352), "Last 10 Results", font=font(34), fill=GD)
    pat = ["black","red","black","red","black","red","black","red","black","red"]
    vals = ["3","7","0","5","8","1","4","9","2","6"]
    for i in range(10):
        b = put(base, "result_"+pat[i], 82 + i*62, 418, 55, 55)
        ctext(dr, b, vals[i], IV, 26)

    # ---- action buttons: ONE sprite, four labels ----------------------
    for i,(lbl,st) in enumerate([("Repeat","normal"),("Undo","normal")]):
        b = put(base, "btn_action_"+st, 95 + i*140, 530, 115, 55)
        ctext(dr, b, lbl, GD, 25)
    for i,(lbl,st) in enumerate([("Cancel","normal"),("OK","highlighted")]):
        b = put(base, "btn_action_"+st, 1690 + i*140, 530, 115, 55)
        ctext(dr, b, lbl, GD, 25)

    # ---- bottom: bet slot above each number, 0-4 J 5-9 ----------------
    order = [("0","black",""),("1","red",""),("2","black",""),("3","red",""),
             ("4","black",""),("J","green","250"),("5","red",""),("6","black",""),
             ("7","red",""),("8","black",""),("9","red","")]
    n = len(order)
    x0, x1 = 120, 1800
    for i,(lbl,col,bet) in enumerate(order):
        cx = x0 + (x1-x0)*i/(n-1)
        b = put(base, "betbar_filled" if bet else "betbar_empty", cx, 820, 117, 52)
        if bet: ctext(dr, b, bet, (44,22,10,255), 26)
        t = put(base, "num_%s_normal"%col, cx, 920, 64, 64)
        ctext(dr, t, lbl, IV, 31)
        if lbl == "J":
            ctext(dr, (cx, 944, 64, 64), "20x", IV, 15)

    # ---- states strip --------------------------------------------------
    dr.text((120, 1000), "Button states", font=font(24), fill=MUT)
    for i,st in enumerate(["normal","highlighted","pressed","disabled"]):
        b = put(base, "btn_action_"+st, 300 + i*135, 1012, 115, 55)
        ctext(dr, b, st[:4].title(), GD if st!="disabled" else (140,140,146,255), 20)
    dr.text((900, 1000), "Number pressed", font=font(24), fill=MUT)
    for i,c in enumerate(["red","black","green"]):
        put(base, "num_%s_pressed"%c, 1070 + i*78, 1012, 64, 64)
    dr.text((1330, 1000), "Icon pressed", font=font(24), fill=MUT)
    for i,k in enumerate(["menu","gear","bell"]):
        put(base, "hud_icon_%s_pressed"%k, 1490 + i*86, 1012, 70, 70)
    return base

def sheet():
    items = sorted(f[:-4] for f in os.listdir(OUT)
                   if f.endswith(".png") and not f.startswith("_"))
    cols, cell, pad = 6, 230, 34
    rows = (len(items)+cols-1)//cols
    w, h = cols*cell, rows*(cell+pad)+40
    base = Image.new("RGBA", (w,h), (16,8,12,255))
    dr = ImageDraw.Draw(base)
    for i,n in enumerate(items):
        cx = (i%cols)*cell + cell//2
        cy = (i//cols)*(cell+pad) + cell//2 + 20
        im = Image.open(os.path.join(OUT, n+".png")).convert("RGBA")
        k = min((cell-70)/im.width, (cell-70)/im.height, 1.0)
        im = im.resize((max(1,int(im.width*k)), max(1,int(im.height*k))), Image.LANCZOS)
        base.alpha_composite(im, (int(cx-im.width/2), int(cy-im.height/2)))
        f = font(15, False)
        bb = dr.textbbox((0,0), n, font=f)
        dr.text((cx-(bb[2]-bb[0])/2, cy+cell//2-26), n, font=f, fill=MUT)
    return base

frame().convert("RGB").save(os.path.join(OUT, "_preview_context.png"), quality=95)
sheet().convert("RGB").save(os.path.join(OUT, "_preview_sheet.png"), quality=95)
print("wrote _preview_context.png and _preview_sheet.png")
