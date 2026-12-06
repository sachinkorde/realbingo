"""
Restyles the Settings panel and gives the three Help & Support rows real
call / WhatsApp / email icons.

Ships 7 PNG + .meta into Assets/Sprites/UI_Refresh, then edits VALUES only in
GameScene.unity. Nothing is added, removed or reordered. The four setting-row
pictograms (bell, vibrate, speaker, music note) and the language title icon
are deliberately left alone - they are content, not chrome.

Reuses, rather than re-shipping: card9, well9, row9_* and popup_close_* from
the earlier passes, looked up by GUID from their installed .meta files.

Run:  python UI_Staging/tools/install_settings.py [--dry-run]
"""

import hashlib
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import install as base_install
import install_sliced as S9
from install_sliced import Doc, IMAGE, TMP, STATES

ROOT = S9.ROOT
STAGE = S9.STAGE
DEST = S9.DEST
DEST_REL = S9.DEST_REL
SCENE = S9.SCENE
NS = "realbingo.uisettings.v1."

WHITE = S9.WHITE
SCRIM = S9.SCRIM
GOLD = S9.GOLD
GOLD_HI = S9.GOLD_HI
IVORY = S9.IVORY

SHIP = ["icon_phone", "icon_email", "icon_whatsapp",
        "toggle_track", "toggle_knob", "slider_track9", "slider_fill9"]
# the ones that must be 9-sliced
SLICED = {"slider_track9", "slider_fill9"}

REUSE = ["card9", "well9", "row9_normal", "row9_highlighted", "row9_pressed",
         "row9_disabled", "popup_close_normal", "popup_close_highlighted",
         "popup_close_pressed", "popup_close_disabled"]

SP = "UICanvas/SettingPanel/"
POP = SP + "Popup/"
HELP = "UICanvas/HelpPanel/PopUp/"

ROWS = ("Notification", "Vibrations", "Sound.fx", "Music.BGM")
TOGGLES = (("Notification", "Notification_Btn", "Knob_Notification"),
           ("Vibrations", "Vibrations_Btn", "Vibrations_Knob"),
           ("Sound.fx", "Sound.fx_Btn", "Sound.fx_Knob"))

ICONS = ((HELP + "PhoneRow/Icon", "icon_phone"),
         (HELP + "WhatsAppRow/WhatsAppIcon", "icon_whatsapp"),
         (HELP + "EmailRow/Icon", "icon_email"))


def guid_for(k):
    return hashlib.md5((NS + k).encode()).hexdigest()


def sprite_id_for(k):
    return hashlib.md5((NS + "sid." + k).encode()).hexdigest()[:16] + "0800000000000000"


def installed_guid(name):
    p = os.path.join(DEST, name + ".png.meta")
    if not os.path.exists(p):
        return None
    for line in open(p, encoding="utf-8"):
        if line.startswith("guid: "):
            return line[6:].strip()
    return None


def existing_guids():
    mine = {n + ".png.meta" for n in SHIP}
    seen = {}
    for dp, dn, fn in os.walk(os.path.join(ROOT, "Assets")):
        for f in fn:
            if not f.endswith(".meta"):
                continue
            if os.path.abspath(dp) == os.path.abspath(DEST) and f in mine:
                continue
            p = os.path.join(dp, f)
            try:
                with open(p, encoding="utf-8", errors="replace") as fh:
                    for line in fh:
                        if line.startswith("guid: "):
                            seen[line[6:].strip()] = p
                            break
            except OSError:
                pass
    return seen


def main():
    dry = "--dry-run" in sys.argv
    borders = json.load(open(os.path.join(STAGE, "_borders.json")))

    have = existing_guids()
    guids = {}
    for n in SHIP:
        g = guid_for(n)
        if g in have:
            print("GUID COLLISION %s -> %s" % (n, have[g]))
            return 1
        guids[n] = g
        if not os.path.exists(os.path.join(STAGE, n + ".png")):
            print("MISSING ART: %s.png" % n)
            return 1
    for n in REUSE:
        g = installed_guid(n)
        if g is None:
            print("MISSING: %s is not installed - run the earlier passes first" % n)
            return 1
        guids[n] = g

    def spr(n):
        return "{fileID: 21300000, guid: %s, type: 3}" % guids[n]

    D = Doc(SCENE)

    def img(p, sprite, typ, pa=None, color=WHITE):
        i = D.comp(p, IMAGE)
        D.set(i, "m_Sprite", spr(sprite) if sprite else "{fileID: 0}", p)
        D.set(i, "m_Color", color, p)
        D.set(i, "m_Type", typ, p)
        if pa is not None:
            D.set(i, "m_PreserveAspect", pa, p)

    # ---- Settings ------------------------------------------------------
    root = SP.rstrip("/")
    ri = D.comp(root, IMAGE)
    D.set(ri, "m_Sprite", "{fileID: 0}", root)
    D.set(ri, "m_Color", SCRIM, root)

    img(POP.rstrip("/"), "card9", "1")
    img(POP + "Lagn_Holder", "well9", "1")

    cb = POP + "CloseBtn"
    img(cb, "popup_close_normal", "0", "1")
    D.states(cb, "popup_close", guids)
    D.set(D.comp(cb + "/Text (TMP)", TMP), "m_fontColor", GOLD, cb)

    for i in range(1, 8):
        lb = POP + "Lagn_Holder/Lang_%d" % i
        img(lb, "row9_normal", "1")
        D.states(lb, "row9", guids)

    for r in ROWS:
        img(POP + "Setting_Panel/" + r, "row9_normal", "1")
        D.set(D.comp(POP + "Setting_Panel/%s/%s_Text (TMP)" % (r, r), TMP),
              "m_fontColor", IVORY, r)

    # toggles: one track sprite for every state - a toggle that changes
    # colour on hover reads as a second state and confuses the real one
    for r, btn, knob in TOGGLES:
        img(POP + "Setting_Panel/%s/%s" % (r, btn), "toggle_track", "0", "1")
        img(POP + "Setting_Panel/%s/%s/%s" % (r, btn, knob), "toggle_knob", "0", "1")

    sl = POP + "Setting_Panel/Music.BGM/Music.BGM_Slider/"
    img(sl + "Background", "slider_track9", "1")
    img(sl + "Fill Area/Fill", "slider_fill9", "1")
    img(sl + "Handle Slide Area/Handle", "toggle_knob", "0", "1")

    D.set(D.comp(POP + "TitleSet/Setting_Title", TMP), "m_fontColor", GOLD_HI, "title")

    # ---- Help icons -----------------------------------------------------
    for p, art in ICONS:
        img(p, art, "0", "1")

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

    os.makedirs(DEST, exist_ok=True)
    for n in SHIP:
        meta = base_install.META.format(guid=guids[n], spriteid=sprite_id_for(n))
        if n in SLICED:
            l, b, r, t = borders[n]
            meta = meta.replace("spriteBorder: {x: 0, y: 0, z: 0, w: 0}",
                                "spriteBorder: {x: %d, y: %d, z: %d, w: %d}" % (l, b, r, t))
        shutil.copy2(os.path.join(STAGE, n + ".png"), os.path.join(DEST, n + ".png"))
        with open(os.path.join(DEST, n + ".png.meta"), "w",
                  encoding="utf-8", newline="\n") as fh:
            fh.write(meta)
    print("art: %d png + meta -> %s" % (len(SHIP), DEST_REL))

    D.write("GameScene.unity.pre-settings.bak")
    print("GameScene.unity written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
