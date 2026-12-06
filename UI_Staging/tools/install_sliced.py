"""
Restyles the six remaining popups with the 9-sliced art.

Ships 6 PNG + .meta into Assets/Sprites/UI_Refresh (with spriteBorder set, so
Unity actually 9-slices them), then edits VALUES only in GameScene.unity and
in Assets/Prefabs/FAQItem.prefab. Nothing is added, removed or reordered.

Panels covered: How to Play, FAQ, Help & Support, Refer & Earn,
Profile Details, Bank Details - plus the FAQ row prefab, because those rows
are instantiated at runtime by FAQAccordion and so cannot be reached from
the scene.

Run:  python UI_Staging/tools/install_sliced.py [--dry-run]
"""

import hashlib
import io
import json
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
PREFAB = os.path.join(ROOT, "Assets", "Prefabs", "FAQItem.prefab")
BACKUP_DIR = os.path.join(ROOT, "UI_Staging", "backup")
NS = "realbingo.uisliced.v1."

IMAGE = "fe87c0e1cc204ed48ad3b37840f39efc"
BUTTON = "4e29b1a8efbd4b44bb3f3716e73f07ff"
TMP = "f4688fdb7df04437aeb418b961361dc5"

STATES = ("normal", "highlighted", "pressed", "disabled")
SHIP = ["card9", "well9"] + ["row9_" + s for s in STATES]

WHITE = "{r: 1, g: 1, b: 1, a: 1}"
CLEAR = "{r: 1, g: 1, b: 1, a: 0}"
SCRIM = "{r: 0.03529412, g: 0.011764706, b: 0.023529412, a: 0.8}"
GOLD_HI = "{r: 0.9882353, g: 0.9254902, b: 0.7294118, a: 1}"
GOLD = "{r: 0.9411765, g: 0.80784315, b: 0.5254902, a: 1}"
IVORY = "{r: 0.93333334, g: 0.9019608, b: 0.84705883, a: 1}"
MUTED = "{r: 0.6901961, g: 0.6117647, b: 0.54901963, a: 1}"

U = "UICanvas/"
PC = "PaymentAndProfile and BankDetails-Canvas/"


def guid_for(k):
    return hashlib.md5((NS + k).encode()).hexdigest()


def sprite_id_for(k):
    return hashlib.md5((NS + "sid." + k).encode()).hexdigest()[:16] + "0800000000000000"


def existing_guids():
    """Every GUID in the project EXCEPT this pass's own output, so that
    re-running the installer is idempotent rather than a false collision."""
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


class Doc(object):
    """One YAML asset (a scene or a prefab) being patched."""

    def __init__(self, path):
        self.path = path
        self.lines, self.docs, self.order = uscene.parse(path)
        self.out = list(self.lines)
        self.problems = []
        self.n = 0
        self._index()

    def _index(self):
        gos = {}
        for fid, d in self.docs.items():
            if d["class"] != 1:
                continue
            nm, comps = None, []
            for ln in uscene.body(d, self.lines):
                m = re.match(r"^\s+m_Name:\s*(.*)$", ln)
                if m and nm is None:
                    nm = m.group(1).strip()
                m2 = re.search(r"component:\s*\{fileID:\s*(-?\d+)\}", ln)
                if m2:
                    comps.append(int(m2.group(1)))
            gos[fid] = {"name": nm or "", "comps": comps}
        rt, gor, par = {}, {}, {}
        for fid, d in self.docs.items():
            if d["class"] not in (224, 4):
                continue
            g = uscene.ref(uscene.get(d, self.lines, "m_GameObject"))
            p = uscene.ref(uscene.get(d, self.lines, "m_Father"))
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

        self.gos, self.rt = gos, rt
        self.byp = {path(g): g for g in gos}

    def comp(self, p, script):
        g = self.byp.get(p)
        if g is None:
            self.problems.append((p, "object not found"))
            return None
        for c in self.gos[g]["comps"]:
            d = self.docs.get(c)
            if not d or d["class"] != 114:
                continue
            s = uscene.ref(uscene.get(d, self.lines, "m_Script"))
            if s and s[1] == script:
                return d
        self.problems.append((p, "no component"))
        return None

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

    def states(self, p, family, guids):
        d = self.comp(p, BUTTON)
        if d is None:
            return
        anchor = None
        for i in range(d["start"] + 1, d["end"]):
            if re.match(r"^\s+m_SpriteState:\s*$", self.out[i]):
                anchor = i
                break
        if anchor is None:
            self.problems.append((p, "no m_SpriteState"))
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
            self.problems.append((p, "m_SpriteState %d/4" % hit))

    def fingerprint_ok(self):
        def fp(ls):
            return [l for l in ls if l.startswith("--- !u!") or re.match(
                r"^\s+m_(MethodName|Script|GameObject|Father|Component):", l)]
        return len(self.lines) == len(self.out) and fp(self.lines) == fp(self.out)

    def write(self, backup_name):
        os.makedirs(BACKUP_DIR, exist_ok=True)
        bak = os.path.join(BACKUP_DIR, backup_name)
        if not os.path.exists(bak):
            shutil.copy2(self.path, bak)
        with io.open(self.path, "w", encoding="utf-8", newline="") as fh:
            fh.write("\n".join(self.out))


def closer_guids():
    """GUIDs of the circular close sprites shipped with the cash popups."""
    out = {}
    for st in STATES:
        n = "popup_close_" + st
        p = os.path.join(DEST, n + ".png.meta")
        if not os.path.exists(p):
            return None
        for line in open(p, encoding="utf-8"):
            if line.startswith("guid: "):
                out[n] = line[6:].strip()
                break
    return out


def main():
    dry = "--dry-run" in sys.argv

    import install as prev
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

    closers = closer_guids()
    if closers is None:
        print("popup_close_* not installed - run install_popups.py first")
        return 1
    guids.update(closers)

    def spr(name):
        return "{fileID: 21300000, guid: %s, type: 3}" % guids[name]

    def close_button(D, p):
        """Circular close button, fitted - never 9-sliced."""
        ci = D.comp(p, IMAGE)
        D.set(ci, "m_Sprite", spr("popup_close_normal"), p)
        D.set(ci, "m_Color", WHITE, p)
        D.set(ci, "m_Type", "0", p)
        D.set(ci, "m_PreserveAspect", "1", p)
        D.states(p, "popup_close", guids)

    # ================= scene =================
    S = Doc(SCENE)

    # the three flat-purple popups share one shape
    for panel in ("HowToPlayPanel", "FAQPanel", "HelpPanel"):
        root = U + panel
        pop = root + "/PopUp"
        S.set(S.comp(root, IMAGE), "m_Color", SCRIM, root)
        pi = S.comp(pop, IMAGE)
        S.set(pi, "m_Sprite", spr("card9"), pop)
        S.set(pi, "m_Color", WHITE, pop)
        S.set(pi, "m_Type", "1", pop)
        S.set(S.comp(pop + "/Title", TMP), "m_fontColor", GOLD_HI, pop + "/Title")

        cb = pop + "/CloseBtn"
        close_button(S, cb)
        S.set(S.comp(cb + "/X", TMP), "m_fontColor", GOLD, cb + "/X")

    for panel in ("HowToPlayPanel", "FAQPanel"):
        sv = U + panel + "/PopUp/Scroll View"
        si = S.comp(sv, IMAGE)
        S.set(si, "m_Sprite", spr("well9"), sv)
        S.set(si, "m_Color", WHITE, sv)
        S.set(si, "m_Type", "1", sv)
    S.set(S.comp(U + "HowToPlayPanel/PopUp/Scroll View/Viewport/Content", TMP),
          "m_fontColor", IVORY, "HowToPlay Content")

    # Help's three contact rows
    hp = U + "HelpPanel/PopUp/"
    S.set(S.comp(hp + "Intro", TMP), "m_fontColor", IVORY, hp + "Intro")
    S.set(S.comp(hp + "Note", TMP), "m_fontColor", MUTED, hp + "Note")
    for r in ("PhoneRow", "WhatsAppRow", "EmailRow"):
        rp = hp + r
        ri = S.comp(rp, IMAGE)
        S.set(ri, "m_Sprite", spr("row9_normal"), rp)
        S.set(ri, "m_Color", WHITE, rp)
        S.set(ri, "m_Type", "1", rp)
        S.states(rp, "row9", guids)
        S.set(S.comp(rp + "/Label", TMP), "m_fontColor", GOLD, rp + "/Label")
        S.set(S.comp(rp + "/Value", TMP), "m_fontColor", MUTED, rp + "/Value")

    # Refer & Earn
    ra = U + "ReferAndEarn"
    rai = S.comp(ra, IMAGE)
    S.set(rai, "m_Sprite", "{fileID: 0}", ra)
    S.set(rai, "m_Color", SCRIM, ra)
    for sub, art, typ in ((ra + "/PopUp", "card9", "1"),
                          (ra + "/PopUp/Panel", "well9", "1")):
        si = S.comp(sub, IMAGE)
        S.set(si, "m_Sprite", spr(art), sub)
        S.set(si, "m_Color", WHITE, sub)
        S.set(si, "m_Type", typ, sub)
    close_button(S, ra + "/PopUp/CloseBtn")
    for b in ("CopyBtn", "ShareBtn"):
        bp = ra + "/PopUp/Btns_Panel/" + b
        bi = S.comp(bp, IMAGE)
        S.set(bi, "m_Sprite", spr("row9_normal"), bp)
        S.set(bi, "m_Color", WHITE, bp)
        S.set(bi, "m_Type", "1", bp)
        S.states(bp, "row9", guids)
        S.set(S.comp(bp + "/Text (TMP)", TMP), "m_fontColor", GOLD, bp + "/Text (TMP)")
    # purple sliver between the two buttons, no longer part of the design
    S.set(S.comp(ra + "/PopUp/Btns_Panel/Image", IMAGE), "m_Color", CLEAR, "Btns_Panel/Image")
    S.set(S.comp(ra + "/PopUp/Title-holderImg/Title", TMP), "m_fontColor", GOLD_HI, "RA Title")
    for grp, lab, val in (("referalcode", "Referral Code", "referralValue"),
                          ("BonusAmt", "Bonus Anount", "BonusValue"),
                          ("totalReferred", "totalReferredText", "totalrefarrals"),
                          ("totalEarned", "totalEarnedText", "totalEarned")):
        base = ra + "/PopUp/Panel/" + grp + "/"
        S.set(S.comp(base + lab, TMP), "m_fontColor", GOLD, base + lab)
        S.set(S.comp(base + val, TMP), "m_fontColor", IVORY, base + val)

    # Profile Details / Bank Details
    for panel in ("ProfileDetails_Panel", "BankDetails_Panel"):
        root = PC + panel
        ri = S.comp(root, IMAGE)
        S.set(ri, "m_Sprite", spr("card9"), root)
        S.set(ri, "m_Color", WHITE, root)
        S.set(ri, "m_Type", "1", root)
        close_button(S, root + "/Close_Btnw")

    # ================= FAQ row prefab =================
    F = Doc(PREFAB)
    hi = F.comp("FAQItem/Header", IMAGE)
    F.set(hi, "m_Sprite", spr("row9_normal"), "FAQItem/Header")
    F.set(hi, "m_Color", WHITE, "FAQItem/Header")
    F.set(hi, "m_Type", "1", "FAQItem/Header")
    F.states("FAQItem/Header", "row9", guids)
    bi = F.comp("FAQItem/Body", IMAGE)
    F.set(bi, "m_Sprite", spr("well9"), "FAQItem/Body")
    F.set(bi, "m_Color", WHITE, "FAQItem/Body")
    F.set(bi, "m_Type", "1", "FAQItem/Body")
    F.set(F.comp("FAQItem/Header/QuestionText", TMP), "m_fontColor", GOLD, "QuestionText")
    F.set(F.comp("FAQItem/Body/AnswerText", TMP), "m_fontColor", IVORY, "AnswerText")

    print("scene edits: %d   prefab edits: %d" % (S.n, F.n))
    bad = S.problems + F.problems
    for p, e in bad:
        print("   ! %s (%s)" % (p, e))
    if bad:
        return 1
    if dry:
        print("dry run - nothing written")
        return 0
    for D, nm in ((S, "scene"), (F, "prefab")):
        if not D.fingerprint_ok():
            print("ABORT: structure changed in %s" % nm)
            return 2

    # ---- art, with spriteBorder so Unity really 9-slices -----------------
    os.makedirs(DEST, exist_ok=True)
    for n in SHIP:
        l, b, r, t = borders[n]
        meta = prev.META.format(guid=guids[n], spriteid=sprite_id_for(n)).replace(
            "spriteBorder: {x: 0, y: 0, z: 0, w: 0}",
            "spriteBorder: {x: %d, y: %d, z: %d, w: %d}" % (l, b, r, t))
        if "spriteBorder: {x: %d" % l not in meta:
            print("meta template: spriteBorder not substituted")
            return 3
        shutil.copy2(os.path.join(STAGE, n + ".png"), os.path.join(DEST, n + ".png"))
        with open(os.path.join(DEST, n + ".png.meta"), "w",
                  encoding="utf-8", newline="\n") as fh:
            fh.write(meta)
    print("art: %d png + meta (9-sliced) -> %s" % (len(SHIP), DEST_REL))

    S.write("GameScene.unity.pre-sliced.bak")
    F.write("FAQItem.prefab.pre-sliced.bak")
    print("GameScene.unity and FAQItem.prefab written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
