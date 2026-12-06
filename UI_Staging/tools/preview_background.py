"""New background with the new main-screen UI on top, one frame per variant."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import preview_mainscreen as P

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BG = os.path.join(ROOT, "UI_Staging", "out", "background")

for v in ("brass", "plum"):
    src = os.path.join(BG, "bg_game_%s.png" % v)
    out = os.path.join(BG, "_preview_%s.png" % v)
    P.frame(src).convert("RGB").save(out, quality=95)
    print("wrote", os.path.basename(out))

# side-by-side with the current background for comparison
cur = os.path.join(ROOT, "Assets/Sprites/Final_Sprite/2x/Asset 35@2x.png")
a = P.frame(cur).convert("RGB").resize((960, 540), Image.LANCZOS)
b = P.frame(os.path.join(BG, "bg_game_brass.png")).convert("RGB").resize((960, 540), Image.LANCZOS)
cmp = Image.new("RGB", (960, 1086), (20, 20, 22))
cmp.paste(a, (0, 0)); cmp.paste(b, (0, 546))
cmp.save(os.path.join(BG, "_preview_compare.png"), quality=95)
print("wrote _preview_compare.png  (top = current, bottom = new brass)")
