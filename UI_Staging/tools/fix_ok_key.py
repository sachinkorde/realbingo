"""
The OK button shows "Cancel" at runtime.

UICanvas/Btns_Repeat&Undo/OK/Text (TMP) carries a LocalizedText whose key is
common.cancel - copied from the Cancel button beside it and never changed.
The baked text says OK, so it looks right in the editor; LocalizedText
overwrites it with the value for common.cancel on Awake.

common.ok already exists in strings.csv (line 20: OK / ठीक है / ठीक आहे),
so this is a one-field fix and no new string is needed.

Values only. Nothing added, removed or reordered.

Run:  python UI_Staging/tools/fix_ok_key.py [--dry-run]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from install_sliced import Doc, SCENE

TARGET = "UICanvas/Btns_Repeat&Undo/OK/Text (TMP)"


def localized_text_guid():
    for dp, dn, fn in os.walk("Assets"):
        if "LocalizedText.cs.meta" in fn:
            for line in open(os.path.join(dp, "LocalizedText.cs.meta"), encoding="utf-8"):
                if line.startswith("guid: "):
                    return line[6:].strip()
    return None


def main():
    dry = "--dry-run" in sys.argv
    guid = localized_text_guid()
    if guid is None:
        print("LocalizedText.cs.meta not found")
        return 1

    D = Doc(SCENE)
    d = D.comp(TARGET, guid)
    if d is None:
        print("no LocalizedText on %s" % TARGET)
        for p, e in D.problems:
            print("   ! %s (%s)" % (p, e))
        return 1

    D.set(d, "key", "common.ok", TARGET)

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

    D.write("GameScene.unity.pre-okkey.bak")
    print("GameScene.unity written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
