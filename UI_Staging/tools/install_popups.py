"""
Turns the three cash screens into popups and installs their art.

Ships 15 PNG + .meta into Assets/Sprites/UI_Refresh, then edits VALUES only.
Unlike the icon and side-panel passes this one does move RectTransforms -
a full-page screen cannot become a popup otherwise - but it still adds,
removes and reorders nothing: no GameObject, component, listener or fileID.

The move works because every control inside a cash panel is anchored at
0.5,0.5 of its panel root, and that root's centre is the screen centre both
before (full-screen stretch) and after (centred fixed card). So the controls
keep their screen position; only Close_Btn, anchored 1,1, follows the card's
corner - which is where a popup close belongs.

Run:  python UI_Staging/tools/install_popups.py [--dry-run]
"""

import hashlib
import io
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uscene

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
STAGE = os.path.join(ROOT, "UI_Staging", "out")
DEST_REL = "Assets/Sprites/UI_Refresh"
DEST = os.path.join(ROOT, *DEST_REL.split("/"))
SCENE = os.path.join(ROOT, "Assets", "Scenes", "GameScene.unity")
BACKUP_DIR = os.path.join(ROOT, "UI_Staging", "backup")
NS = "realbingo.uipopups.v1."

IMAGE = "fe87c0e1cc204ed48ad3b37840f39efc"
BUTTON = "4e29b1a8efbd4b44bb3f3716e73f07ff"
TMP = "f4688fdb7df04437aeb418b961361dc5"

STATES = ("normal", "highlighted", "pressed", "disabled")
SHIP = ["popup_card", "popup_card_sm", "popup_field"]
for _f in ("chip", "cta", "close"):
    for _s in STATES:
        SHIP.append("popup_%s_%s" % (_f, _s))

WHITE = "{r: 1, g: 1, b: 1, a: 1}"
GOLD = "{r: 0.9411765, g: 0.80784315, b: 0.5254902, a: 1}"   # 240,206,134
ONDARK = "{r: 0.10980392, g: 0.07450981, b: 0.023529412, a: 1}"
SCRIM = "{r: 0.03529412, g: 0.011764706, b: 0.023529412, a: 0.8}"
CLEAR = "{r: 1, g: 1, b: 1, a: 0}"

C = "PaymentAndProfile and BankDetails-Canvas/"

CHIPS = ["100", "200", "300", "400", "500", "1000", "2000", "5000", "10000"]

# panel -> (card sprite, size, centre y, cta name, input field names)
PANELS = {
    "AddCash_Panel": ("popup_card_sm", (1380, 720), -91, "AddCash_Btn",
                      ["addAmount-InputField (TMP)"]),
    "WithdrawCash_Panel": ("popup_card_sm", (1380, 720), -91, "WithdrawCash_Btn",
                           ["withdrawAmount-InputField (TMP)"]),
    "TransferCash_Panel": ("popup_card", (1380, 790), -58, "TransferCash_Btn",
                           ["InputFields/TransferAmount-InputField (TMP)",
                            "InputFields/recipientInputText"]),
}

CTA_SIZE = "{x: 596.9, y: 118.900024}"
CTA_Y = -320
FIELD_W = 1100
CLOSE_SIZE = 58
CLOSE_OFF = -52


def load_meta_template():
    import install as prev
    return prev.META


def guid_for(k):
    return hashlib.md5((NS + k).encode()).hexdigest()


def sprite_id_for(k):
    return hashlib.md5((NS + "sid." + k).encode()).hexdigest()[:16] + "0800000000000000"


def existing_guids():
    seen = {}
    for dp, dn, fn in os.walk(os.path.join(ROOT, "Assets")):
        for f in fn:
            if not f.endswith(".meta"):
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


def build(lines, docs):
    gos = {}
    for fid, d in docs.items():
        if d["class"] != 1:
            continue
        nm, comps = None, []
        for ln in uscene.body(d, lines):
            m = re.match(r"^\s+m_Name:\s*(.*)$", ln)
            if m and nm is None:
                nm = m.group(1).strip()
            m2 = re.search(r"component:\s*\{fileID:\s*(\d+)\}", ln)
            if m2:
                comps.append(int(m2.group(1)))
        gos[fid] = {"name": nm or "", "comps": comps}
    rt, gor, par = {}, {}, {}
    for fid, d in docs.items():
        if d["class"] not in (224, 4):
            continue
        g = uscene.ref(uscene.get(d, lines, "m_GameObject"))
        p = uscene.ref(uscene.get(d, lines, "m_Father"))
        if g:
            rt[g[0]] = fid
            gor[fid] = g[0]
        par[fid] = p[0] if p else 0

    def path(go):
        o, x, n = [], rt.get(go), 0
        while x and n < 24:
            o.append(gos.get(gor.get(x), {}).get("name", "?"))
            x = par.get(x) or 0
            n += 1
        return "/".join(reversed(o))

    return gos, rt, {path(g): g for g in gos}


class Patcher(object):
    def __init__(self, lines, docs, gos, rt, byp):
        self.out = list(lines)
        self.lines, self.docs, self.gos, self.rt, self.byp = lines, docs, gos, rt, byp
        self.problems = []
        self.n = 0

    def comp(self, path, script):
        g = self.byp.get(path)
        if g is None:
            self.problems.append((path, "object not found"))
            return None
        for c in self.gos[g]["comps"]:
            d = self.docs.get(c)
            if not d or d["class"] != 114:
                continue
            s = uscene.ref(uscene.get(d, self.lines, "m_Script"))
            if s and s[1] == script:
                return d
        self.problems.append((path, "no component"))
        return None

    def rect(self, path):
        g = self.byp.get(path)
        if g is None:
            self.problems.append((path, "object not found"))
            return None
        return self.docs.get(self.rt.get(g))

    def set(self, doc, key, value, where):
        if doc is None:
            return
        for i in range(doc["start"] + 1, doc["end"]):
            m = re.match(r"^(\s+)%s:\s*(.*)$" % re.escape(key), self.out[i])
            if m:
                if m.group(2).strip() != str(value).strip():
                    self.out[i] = "%s%s: %s" % (m.group(1), key, value)
                    self.n += 1
                return
        self.problems.append((where, "no %s" % key))

    def states(self, path, family, guids):
        d = self.comp(path, BUTTON)
        if d is None:
            return
        anchor = None
        for i in range(d["start"] + 1, d["end"]):
            if re.match(r"^\s+m_SpriteState:\s*$", self.out[i]):
                anchor = i
                break
        if anchor is None:
            self.problems.append((path, "no m_SpriteState"))
            return
        want = {"m_HighlightedSprite": family + "_highlighted",
                "m_PressedSprite": family + "_pressed",
                "m_SelectedSprite": family + "_normal",
                "m_DisabledSprite": family + "_disabled"}
        hit = 0
        for i in range(anchor + 1, min(anchor + 6, d["end"])):
            m = re.match(r"^(\s+)(m_\w+Sprite):\s*(.*)$", self.out[i])
            if not m or m.group(2) not in want:
                continue
            self.out[i] = "%s%s: {fileID: 21300000, guid: %s, type: 3}" % (
                m.group(1), m.group(2), guids[want[m.group(2)]])
            hit += 1
            self.n += 1
        if hit != 4:
            self.problems.append((path, "m_SpriteState %d/4" % hit))


def main():
    dry = "--dry-run" in sys.argv
    meta_tpl = load_meta_template()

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

    def spr(name):
        return "{fileID: 21300000, guid: %s, type: 3}" % guids[name]

    lines, docs, order = uscene.parse(SCENE)
    gos, rt, byp = build(lines, docs)
    P = Patcher(lines, docs, gos, rt, byp)

    # --- shared backdrop becomes the scrim -------------------------------
    P.set(P.comp(C + "Panel", IMAGE), "m_Color", SCRIM, C + "Panel")

    # --- logo shrinks and lifts so it clears the card top ----------------
    lg = C + "Panel/Logo"
    P.set(P.rect(lg), "m_SizeDelta", "{x: 300, y: 132}", lg)
    P.set(P.rect(lg), "m_AnchoredPosition", "{x: 0, y: -30}", lg)

    for panel, (card, (cw, ch), cy, cta, fields) in PANELS.items():
        base = C + panel

        # --- root: full-screen stretch -> centred card -------------------
        r = P.rect(base)
        P.set(r, "m_AnchorMin", "{x: 0.5, y: 0.5}", base)
        P.set(r, "m_AnchorMax", "{x: 0.5, y: 0.5}", base)
        P.set(r, "m_Pivot", "{x: 0.5, y: 0.5}", base)
        P.set(r, "m_SizeDelta", "{x: %d, y: %d}" % (cw, ch), base)
        P.set(r, "m_AnchoredPosition", "{x: 0, y: %d}" % cy, base)
        im = P.comp(base, IMAGE)
        P.set(im, "m_Sprite", spr(card), base)
        P.set(im, "m_Color", WHITE, base)
        P.set(im, "m_Type", "0", base)

        # --- close button follows the card corner ------------------------
        cb = base + "/Close_Btn"
        P.set(P.rect(cb), "m_SizeDelta", "{x: %d, y: %d}" % (CLOSE_SIZE, CLOSE_SIZE), cb)
        P.set(P.rect(cb), "m_AnchoredPosition",
              "{x: %d, y: %d}" % (CLOSE_OFF, CLOSE_OFF), cb)
        cbi = P.comp(cb, IMAGE)
        P.set(cbi, "m_Sprite", spr("popup_close_normal"), cb)
        P.set(cbi, "m_Color", WHITE, cb)
        P.set(cbi, "m_Type", "0", cb)
        P.states(cb, "popup_close", guids)

        # --- action button ------------------------------------------------
        cp = base + "/" + cta
        P.set(P.rect(cp), "m_SizeDelta", CTA_SIZE, cp)
        P.set(P.rect(cp), "m_AnchoredPosition", "{x: 0, y: %d}" % CTA_Y, cp)
        ci = P.comp(cp, IMAGE)
        P.set(ci, "m_Sprite", spr("popup_cta_normal"), cp)
        P.set(ci, "m_Color", WHITE, cp)
        P.states(cp, "popup_cta", guids)
        P.set(P.comp(cp + "/Text (TMP)", TMP), "m_fontColor", ONDARK, cp + "/Text (TMP)")

        # --- input fields --------------------------------------------------
        for f in fields:
            fp = base + "/" + f
            fr = P.rect(fp)
            P.set(fr, "m_SizeDelta", "{x: %d, y: 125}" % FIELD_W, fp)
            fi = P.comp(fp, IMAGE)
            P.set(fi, "m_Sprite", spr("popup_field"), fp)
            P.set(fi, "m_Color", WHITE, fp)
            # the decorative underline child would double the new field's rule
            P.set(P.comp(fp + "/Image", IMAGE), "m_Color", CLEAR, fp + "/Image")

        # --- chips -----------------------------------------------------------
        for ch_name in CHIPS:
            cpth = base + "/Panel/" + ch_name
            chi = P.comp(cpth, IMAGE)
            P.set(chi, "m_Sprite", spr("popup_chip_normal"), cpth)
            P.set(chi, "m_Color", WHITE, cpth)
            P.states(cpth, "popup_chip", guids)
            P.set(P.comp(cpth + "/Text (TMP)", TMP), "m_fontColor", GOLD,
                  cpth + "/Text (TMP)")

    # Transfer's field pair sits too high for the card; drop the container.
    tf = C + "TransferCash_Panel/InputFields"
    P.set(P.rect(tf), "m_AnchoredPosition", "{x: 0, y: 200}", tf)

    print("value edits: %d" % P.n)
    for p, e in P.problems:
        print("   ! %s (%s)" % (p, e))
    if P.problems:
        return 1

    if dry:
        print("dry run - nothing written")
        return 0

    def fp(ls):
        return [l for l in ls if l.startswith("--- !u!") or re.match(
            r"^\s+m_(MethodName|Script|GameObject|Father|Component):", l)]

    if len(lines) != len(P.out) or fp(lines) != fp(P.out):
        print("ABORT: structure changed")
        return 2

    os.makedirs(DEST, exist_ok=True)
    for n in SHIP:
        shutil.copy2(os.path.join(STAGE, n + ".png"), os.path.join(DEST, n + ".png"))
        with open(os.path.join(DEST, n + ".png.meta"), "w",
                  encoding="utf-8", newline="\n") as fh:
            fh.write(meta_tpl.format(guid=guids[n], spriteid=sprite_id_for(n)))
    print("art: %d png + meta -> %s" % (len(SHIP), DEST_REL))

    os.makedirs(BACKUP_DIR, exist_ok=True)
    bak = os.path.join(BACKUP_DIR, "GameScene.unity.pre-popups.bak")
    if not os.path.exists(bak):
        shutil.copy2(SCENE, bak)
        print("backup -> UI_Staging/backup/%s" % os.path.basename(bak))
    with io.open(SCENE, "w", encoding="utf-8", newline="") as fh:
        fh.write("\n".join(P.out))
    print("GameScene.unity written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
