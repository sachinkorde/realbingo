"""Stack the three concepts with the real UI on top, for comparison."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
import preview_mainscreen as P

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BG = os.path.join(ROOT, "UI_Staging", "out", "background")
NAMES = ["deco", "velvet", "bokeh"]

def font(sz):
    for f in (r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default()

tiles = []
for n in NAMES:
    src = os.path.join(BG, "bg_%s.png" % n)
    im = P.frame(src).convert("RGB")
    im.save(os.path.join(BG, "_preview_%s.png" % n), quality=95)
    tiles.append((n, im.resize((1100, 619), Image.LANCZOS)))

gap, top = 14, 34
sheet = Image.new("RGB", (1100, (619 + top) * len(tiles) + gap * (len(tiles)-1)), (18,16,18))
dr = ImageDraw.Draw(sheet)
y = 0
for n, im in tiles:
    dr.text((10, y + 7), n.upper(), font=font(22), fill=(240,206,134))
    sheet.paste(im, (0, y + top))
    y += 619 + top + gap
sheet.save(os.path.join(BG, "_concepts.png"), quality=95)
print("wrote _concepts.png and three _preview_*.png")
