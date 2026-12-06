"""
Fixes the two close buttons the editor script built for MyReferralsPanel and
CommissionPanel.

Both were left as Image m_Type: 1 (Sliced) on row9_normal, whose spriteBorder
is 32 px on every side. The rects are 58x58, so 64 px of non-stretching slices
are forced into 58 px: the slices overlap and the frame renders squashed. Every
other popup in the project uses the circular popup_close_* art as Simple with
PreserveAspect, which is correct at any size - these two now match.

Values only. Nothing is added, removed or reordered.

Run:  python UI_Staging/tools/install_closebtn_fix.py [--dry-run]
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import install_sliced as S9
from install_sliced import Doc, IMAGE, TMP

SCENE = S9.SCENE
DEST = S9.DEST
WHITE = S9.WHITE
GOLD = S9.GOLD

C = "PaymentAndProfile and BankDetails-Canvas/"
BUTTONS = [C + "MyReferralsPanel/PopUp/CloseBtn",
           C + "CommissionPanel/PopUp/CloseBtn"]

FAMILY = ["popup_close_normal", "popup_close_highlighted",
          "popup_close_pressed", "popup_close_disabled"]


def installed_guid(name):
    p = os.path.join(DEST, name + ".png.meta")
    if not os.path.exists(p):
        return None
    for line in open(p, encoding="utf-8"):
        if line.startswith("guid: "):
            return line[6:].strip()
    return None


def main():
    dry = "--dry-run" in sys.argv

    guids = {}
    for n in FAMILY:
        g = installed_guid(n)
        if g is None:
            print("MISSING: %s is not installed" % n)
            return 1
        guids[n] = g

    def spr(n):
        return "{fileID: 21300000, guid: %s, type: 3}" % guids[n]

    D = Doc(SCENE)

    for p in BUTTONS:
        i = D.comp(p, IMAGE)
        D.set(i, "m_Sprite", spr("popup_close_normal"), p)
        D.set(i, "m_Color", WHITE, p)
        D.set(i, "m_Type", "0", p)             # Simple, never 9-sliced
        D.set(i, "m_PreserveAspect", "1", p)   # circular art stays circular
        D.states(p, "popup_close", guids)
        # the 'x' glyph sits on a child label - keep it brass like every other
        D.set(D.comp(p + "/X", TMP), "m_fontColor", GOLD, p + "/X")

    print("scene edits: %d" % D.n)
    for p, e in D.problems:
        print("   ! %s (%s)" % (p, e))
    if D.problems:
        return 1
    if dry:
        print("dry run - nothing written")
        return 0
    if not D.fingerprint_ok():
        print("ABORT: structure changed")
        return 2

    D.write("GameScene.unity.pre-closebtn.bak")
    print("GameScene.unity written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
