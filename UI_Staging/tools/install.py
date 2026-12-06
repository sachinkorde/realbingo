"""
Installs the approved UI images into the project and re-points GameScene.

Copies the 7 chosen PNGs from UI_Staging/out into Assets/Sprites/UI_Refresh,
writes .meta files with deterministic, collision-checked GUIDs, then changes
exactly 8 m_Sprite values in the scene. Nothing else in the scene is touched:
no GameObject, component, listener, RectTransform or fileID.

Run:  python UI_Staging/tools/install.py [--dry-run]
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
NS = "realbingo.uirefresh.v1."

SHIP = [
    "icon_menu", "icon_gear", "icon_bell", "icon_wallet",
    "box_value", "box_value_gold", "wheel_timer",
]

SCRIPT_IMAGE = "fe87c0e1cc204ed48ad3b37840f39efc"

# scene path -> sprite name
REPOINT = {
    "UICanvas/holder_Panel/Panels/Profile": "icon_menu",
    "UICanvas/holder_Panel/Panels/Setting": "icon_gear",
    "UICanvas/holder_Panel/Panels/Notifications": "icon_bell",
    "UICanvas/Upper-Left_Holder/Wallet": "icon_wallet",
    "UICanvas/Upper-Left_Holder/WalletHolder/WalletScore": "box_value",
    "UICanvas/WinningAndBet/Total Bet/Total Bet": "box_value",
    "UICanvas/WinningAndBet/Winning/WinningAmt": "box_value_gold",
    "SpinCanvas/SpinPanel/Spin/Spin/Spin_BG_1": "wheel_timer",
}

META = """fileFormatVersion: 2
guid: {guid}
TextureImporter:
  internalIDToNameTable: []
  externalObjects: {{}}
  serializedVersion: 13
  mipmaps:
    mipMapMode: 0
    enableMipMap: 0
    sRGBTexture: 1
    linearTexture: 0
    fadeOut: 0
    borderMipMap: 0
    mipMapsPreserveCoverage: 0
    alphaTestReferenceValue: 0.5
    mipMapFadeDistanceStart: 1
    mipMapFadeDistanceEnd: 3
  bumpmap:
    convertToNormalMap: 0
    externalNormalMap: 0
    heightScale: 0.25
    normalMapFilter: 0
    flipGreenChannel: 0
  isReadable: 0
  streamingMipmaps: 0
  streamingMipmapsPriority: 0
  vTOnly: 0
  ignoreMipmapLimit: 0
  grayScaleToAlpha: 0
  generateCubemap: 6
  cubemapConvolution: 0
  seamlessCubemap: 0
  textureFormat: 1
  maxTextureSize: 2048
  textureSettings:
    serializedVersion: 2
    filterMode: 1
    aniso: 1
    mipBias: 0
    wrapU: 1
    wrapV: 1
    wrapW: 0
  nPOTScale: 0
  lightmap: 0
  compressionQuality: 50
  spriteMode: 1
  spriteExtrude: 1
  spriteMeshType: 1
  alignment: 0
  spritePivot: {{x: 0.5, y: 0.5}}
  spritePixelsToUnits: 100
  spriteBorder: {{x: 0, y: 0, z: 0, w: 0}}
  spriteGenerateFallbackPhysicsShape: 0
  alphaUsage: 1
  alphaIsTransparency: 1
  spriteTessellationDetail: -1
  textureType: 8
  textureShape: 1
  singleChannelComponent: 0
  flipbookRows: 1
  flipbookColumns: 1
  maxTextureSizeSet: 0
  compressionQualitySet: 0
  textureFormatSet: 0
  ignorePngGamma: 0
  applyGammaDecoding: 0
  swizzle: 50462976
  cookieLightType: 0
  platformSettings:
  - serializedVersion: 4
    buildTarget: DefaultTexturePlatform
    maxTextureSize: 2048
    resizeAlgorithm: 0
    textureFormat: -1
    textureCompression: 1
    compressionQuality: 50
    crunchedCompression: 0
    allowsAlphaSplitting: 0
    overridden: 0
    ignorePlatformSupport: 0
    androidETC2FallbackOverride: 0
    forceMaximumCompressionQuality_BC6H_BC7: 0
  - serializedVersion: 4
    buildTarget: Standalone
    maxTextureSize: 2048
    resizeAlgorithm: 0
    textureFormat: -1
    textureCompression: 1
    compressionQuality: 50
    crunchedCompression: 0
    allowsAlphaSplitting: 0
    overridden: 0
    ignorePlatformSupport: 0
    androidETC2FallbackOverride: 0
    forceMaximumCompressionQuality_BC6H_BC7: 0
  - serializedVersion: 4
    buildTarget: Android
    maxTextureSize: 2048
    resizeAlgorithm: 0
    textureFormat: -1
    textureCompression: 1
    compressionQuality: 50
    crunchedCompression: 0
    allowsAlphaSplitting: 0
    overridden: 0
    ignorePlatformSupport: 0
    androidETC2FallbackOverride: 0
    forceMaximumCompressionQuality_BC6H_BC7: 0
  spriteSheet:
    serializedVersion: 2
    sprites: []
    outline: []
    customData:
    physicsShape: []
    bones: []
    spriteID: {spriteid}
    internalID: 0
    vertices: []
    indices:
    edges: []
    weights: []
    secondaryTextures: []
    spriteCustomMetadata:
      entries: []
    nameFileIdTable: {{}}
  mipmapLimitGroupName:
  pSDRemoveMatte: 0
  userData:
  assetBundleName:
  assetBundleVariant:
"""

FOLDER_META = """fileFormatVersion: 2
guid: {guid}
folderAsset: yes
DefaultImporter:
  externalObjects: {{}}
  userData:
  assetBundleName:
  assetBundleVariant:
"""


def guid_for(k):
    return hashlib.md5((NS + k).encode()).hexdigest()


def sprite_id_for(k):
    return hashlib.md5((NS + "sid." + k).encode()).hexdigest()[:16] + "0800000000000000"


def existing_guids():
    seen = {}
    for dp, dn, fn in os.walk(os.path.join(ROOT, "Assets")):
        if os.path.abspath(dp) == os.path.abspath(DEST):
            continue
        for f in fn:
            if not f.endswith(".meta"):
                continue
            p = os.path.join(dp, f)
            if os.path.abspath(p) == os.path.abspath(DEST + ".meta"):
                continue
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

    # ---- 1. GUIDs -------------------------------------------------------
    have = existing_guids()
    guids = {}
    for n in SHIP + ["__folder__"]:
        g = guid_for(n)
        if g in have:
            print("GUID COLLISION %s -> %s" % (n, have[g]))
            return 1
        guids[n] = g

    # ---- 2. copy art + metas -------------------------------------------
    if not dry:
        os.makedirs(DEST, exist_ok=True)
        with open(DEST + ".meta", "w", encoding="utf-8", newline="\n") as fh:
            fh.write(FOLDER_META.format(guid=guids["__folder__"]))
        for n in SHIP:
            src = os.path.join(STAGE, n + ".png")
            shutil.copy2(src, os.path.join(DEST, n + ".png"))
            with open(os.path.join(DEST, n + ".png.meta"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(META.format(guid=guids[n], spriteid=sprite_id_for(n)))
    print("art: %d png + meta -> %s" % (len(SHIP), DEST_REL))

    # ---- 3. scene repoint ----------------------------------------------
    lines, docs, order = uscene.parse(SCENE)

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

    out = list(lines)
    done, problems = [], []
    for p, sprite in REPOINT.items():
        hits = [g for g in gos if path(g) == p]
        if len(hits) != 1:
            problems.append((p, "matched %d objects" % len(hits)))
            continue
        img = None
        for c in gos[hits[0]]["comps"]:
            d = docs.get(c)
            if not d or d["class"] != 114:
                continue
            s = uscene.ref(uscene.get(d, lines, "m_Script"))
            if s and s[1] == SCRIPT_IMAGE:
                img = c
                break
        if img is None:
            problems.append((p, "no Image component"))
            continue
        d = docs[img]
        hit = False
        for i in range(d["start"] + 1, d["end"]):
            m = re.match(r"^(\s+)m_Sprite:\s*(.*)$", out[i])
            if m:
                out[i] = "%sm_Sprite: {fileID: 21300000, guid: %s, type: 3}" % (
                    m.group(1), guids[sprite])
                done.append((p, sprite, m.group(2)))
                hit = True
                break
        if not hit:
            problems.append((p, "no m_Sprite key"))

    print("repointed: %d / %d" % (len(done), len(REPOINT)))
    for p, s, old in done:
        print("   %-52s -> %s" % (p, s))
    for p, e in problems:
        print("   ! %s (%s)" % (p, e))
    if problems:
        return 1

    if dry:
        print("dry run - scene not written")
        return 0

    # structural fingerprint guard
    def fp(ls):
        return [l for l in ls if l.startswith("--- !u!") or re.match(
            r"^\s+m_(MethodName|Script|GameObject|Father|Component):", l)]

    if fp(lines) != fp(out) or len(lines) != len(out):
        print("ABORT: structure changed")
        return 2

    os.makedirs(BACKUP_DIR, exist_ok=True)
    bak = os.path.join(BACKUP_DIR, "GameScene.unity.pre-uirefresh.bak")
    if not os.path.exists(bak):
        shutil.copy2(SCENE, bak)
        print("backup -> UI_Staging/backup/%s" % os.path.basename(bak))
    with io.open(SCENE, "w", encoding="utf-8", newline="") as fh:
        fh.write("\n".join(out))
    print("GameScene.unity written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
