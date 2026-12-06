"""
Installs the approved side-panel art and re-points GameScene.

Covers the two drawers (Profile / Wallet) and the 13 plate buttons on them.
Writes 18 PNG + .meta into Assets/Sprites/UI_Refresh, then changes only
VALUES on components that already exist:

  * Image.m_Sprite          (13 buttons + 2 panel roots)
  * Image.m_Color           gold #E2BA01 tint / #3A0000 -> white, so the new
                            art renders as drawn instead of through a filter
  * Image.m_Type            BankDetails_Btn 1 (Sliced) -> 0 (Simple); the new
                            sprite has no 9-slice border and the rect is
                            exactly 3:1, so a uniform stretch is correct
  * Button.m_SpriteState    highlighted / pressed / selected / disabled, which
                            are {fileID: 0} on every button in the scene today
  * TMP.m_fontColor         dark-red / navy / grey labels -> gold, ember or
                            near-black, so they stay legible on the new plates

No GameObject, component, listener, fileID or RectTransform is added, removed
or reordered. Guarded by a structural fingerprint before anything is written.

Run:  python UI_Staging/tools/install_panels.py [--dry-run]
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
NS = "realbingo.uipanels.v1."

SCRIPT_IMAGE = "fe87c0e1cc204ed48ad3b37840f39efc"
SCRIPT_BUTTON = "4e29b1a8efbd4b44bb3f3716e73f07ff"
SCRIPT_TMP = "f4688fdb7df04437aeb418b961361dc5"

STATES = ("normal", "highlighted", "pressed", "disabled")
KINDS = [("menu", "standard"), ("menu", "danger"),
         ("wallet", "primary"), ("wallet", "standard")]

SHIP = ["panel_drawer_right", "panel_drawer_left"]
for _tag, _kind in KINDS:
    for _st in STATES:
        SHIP.append("pnlbtn_%s_%s_%s" % (_tag, _kind, _st))

WHITE = "{r: 1, g: 1, b: 1, a: 1}"
GOLD = "{r: 0.9411765, g: 0.80784315, b: 0.5254902, a: 1}"    # 240,206,134
EMBER = "{r: 0.9411765, g: 0.6901961, b: 0.6117647, a: 1}"    # 240,176,156
ONDARK = "{r: 0.10980392, g: 0.07450981, b: 0.023529412, a: 1}"  # 28,19,6

P = "UICanvas/Profile Panel/Content/"
W = "UICanvas/WalletPanel/Panel/"

# path -> (sprite family or None, label colour or None)
PANELS = {
    "UICanvas/Profile Panel": "panel_drawer_right",
    "UICanvas/WalletPanel": "panel_drawer_left",
}

BUTTONS = {
    P + "Profile":      ("pnlbtn_menu_standard", GOLD),
    P + "Refer & Earn": ("pnlbtn_menu_standard", GOLD),
    P + "My Referrals": ("pnlbtn_menu_standard", GOLD),
    P + "Commission":   ("pnlbtn_menu_standard", GOLD),
    P + "How to Play":  ("pnlbtn_menu_standard", GOLD),
    P + "F&Q":          ("pnlbtn_menu_standard", GOLD),
    P + "Help":         ("pnlbtn_menu_standard", GOLD),
    P + "BalanceDisplay/BankDetails_Btn": ("pnlbtn_menu_standard", GOLD),
    P + "logout":       ("pnlbtn_menu_danger", EMBER),
    W + "Add Cash":        ("pnlbtn_wallet_primary", ONDARK),
    W + "withdraw Money":  ("pnlbtn_wallet_standard", GOLD),
    W + "Transfer Money":  ("pnlbtn_wallet_standard", GOLD),
    W + "Refer Friends":   ("pnlbtn_wallet_standard", GOLD),
}

# Sliced -> Simple; its new sprite carries no 9-slice border.
FORCE_SIMPLE = [P + "BalanceDisplay/BankDetails_Btn"]

META = open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "_meta_template.txt"), encoding="utf-8").read() \
    if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "_meta_template.txt")) else None


def load_meta_template():
    """Reuse the exact importer template the icon pass already shipped with."""
    import install as prev
    return prev.META, prev.FOLDER_META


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


def build_index(lines, docs):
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

    return gos, {path(g): g for g in gos}


def comp_of(gos, docs, lines, go, script):
    for c in gos[go]["comps"]:
        d = docs.get(c)
        if not d or d["class"] != 114:
            continue
        s = uscene.ref(uscene.get(d, lines, "m_Script"))
        if s and s[1] == script:
            return c
    return None


def set_key(out, doc, key, value, problems, where):
    for i in range(doc["start"] + 1, doc["end"]):
        m = re.match(r"^(\s+)%s:\s*(.*)$" % re.escape(key), out[i])
        if m:
            out[i] = "%s%s: %s" % (m.group(1), key, value)
            return True
    problems.append((where, "no %s key" % key))
    return False


def sprite_ref(guids, name):
    return "{fileID: 21300000, guid: %s, type: 3}" % guids[name]


def main():
    dry = "--dry-run" in sys.argv
    meta_tpl, folder_tpl = load_meta_template()

    have = existing_guids()
    guids = {}
    for n in SHIP:
        g = guid_for(n)
        if g in have:
            print("GUID COLLISION %s -> %s" % (n, have[g]))
            return 1
        guids[n] = g

    for n in SHIP:
        if not os.path.exists(os.path.join(STAGE, n + ".png")):
            print("MISSING ART: %s.png" % n)
            return 1

    lines, docs, order = uscene.parse(SCENE)
    gos, byp = build_index(lines, docs)
    out = list(lines)
    problems, done = [], []

    # ---- panel roots ----------------------------------------------------
    for p, sprite in PANELS.items():
        g = byp.get(p)
        if g is None:
            problems.append((p, "not found"))
            continue
        im = comp_of(gos, docs, lines, g, SCRIPT_IMAGE)
        if im is None:
            problems.append((p, "no Image"))
            continue
        set_key(out, docs[im], "m_Sprite", sprite_ref(guids, sprite), problems, p)
        set_key(out, docs[im], "m_Color", WHITE, problems, p)
        done.append((p, sprite))

    # ---- buttons --------------------------------------------------------
    for p, (fam, label) in BUTTONS.items():
        g = byp.get(p)
        if g is None:
            problems.append((p, "not found"))
            continue
        im = comp_of(gos, docs, lines, g, SCRIPT_IMAGE)
        bt = comp_of(gos, docs, lines, g, SCRIPT_BUTTON)
        if im is None or bt is None:
            problems.append((p, "no Image/Button"))
            continue

        set_key(out, docs[im], "m_Sprite", sprite_ref(guids, fam + "_normal"), problems, p)
        set_key(out, docs[im], "m_Color", WHITE, problems, p)
        if p in FORCE_SIMPLE:
            set_key(out, docs[im], "m_Type", "0", problems, p)

        # state sprites: the four lines directly under m_SpriteState
        db = docs[bt]
        anchor = None
        for i in range(db["start"] + 1, db["end"]):
            if re.match(r"^\s+m_SpriteState:\s*$", out[i]):
                anchor = i
                break
        if anchor is None:
            problems.append((p, "no m_SpriteState"))
        else:
            want = {
                "m_HighlightedSprite": fam + "_highlighted",
                "m_PressedSprite": fam + "_pressed",
                "m_SelectedSprite": fam + "_normal",   # no sticky tap state
                "m_DisabledSprite": fam + "_disabled",
            }
            hit = 0
            for i in range(anchor + 1, min(anchor + 6, db["end"])):
                m = re.match(r"^(\s+)(m_\w+Sprite):\s*(.*)$", out[i])
                if not m or m.group(2) not in want:
                    continue
                out[i] = "%s%s: %s" % (m.group(1), m.group(2),
                                       sprite_ref(guids, want[m.group(2)]))
                hit += 1
            if hit != 4:
                problems.append((p, "m_SpriteState filled %d/4" % hit))

        # label colour on the child TMP
        lab = None
        for cand in byp:
            if cand.startswith(p + "/"):
                t = comp_of(gos, docs, lines, byp[cand], SCRIPT_TMP)
                if t is not None:
                    lab = (cand, t)
                    break
        if lab is None:
            problems.append((p, "no child TMP"))
        else:
            set_key(out, docs[lab[1]], "m_fontColor", label, problems, lab[0])

        done.append((p, fam))

    print("panels + buttons repointed: %d / %d" % (len(done), len(PANELS) + len(BUTTONS)))
    for p, s in done:
        print("   %-54s -> %s" % (p.replace("UICanvas/", ""), s))
    for p, e in problems:
        print("   ! %s (%s)" % (p, e))
    if problems:
        return 1

    if dry:
        print("dry run - nothing written")
        return 0

    # ---- structural guard ----------------------------------------------
    def fp(ls):
        return [l for l in ls if l.startswith("--- !u!") or re.match(
            r"^\s+m_(MethodName|Script|GameObject|Father|Component):", l)]

    if len(lines) != len(out) or fp(lines) != fp(out):
        print("ABORT: structure changed")
        return 2

    # ---- write art ------------------------------------------------------
    os.makedirs(DEST, exist_ok=True)
    for n in SHIP:
        shutil.copy2(os.path.join(STAGE, n + ".png"), os.path.join(DEST, n + ".png"))
        with open(os.path.join(DEST, n + ".png.meta"), "w",
                  encoding="utf-8", newline="\n") as fh:
            fh.write(meta_tpl.format(guid=guids[n], spriteid=sprite_id_for(n)))
    print("art: %d png + meta -> %s" % (len(SHIP), DEST_REL))

    os.makedirs(BACKUP_DIR, exist_ok=True)
    bak = os.path.join(BACKUP_DIR, "GameScene.unity.pre-panels.bak")
    if not os.path.exists(bak):
        shutil.copy2(SCENE, bak)
        print("backup -> UI_Staging/backup/%s" % os.path.basename(bak))
    with io.open(SCENE, "w", encoding="utf-8", newline="") as fh:
        fh.write("\n".join(out))
    print("GameScene.unity written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
