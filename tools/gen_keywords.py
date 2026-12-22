#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يولّد keywords_tables.py من keywords/*.json.

الكاش ده بيخلّي بدء التشغيل أسرع: بدل ما نقرا JSON ونحلّله في كل تشغيل،
بنستورد موديول بايثون متخزّن بايت كود. ملفات JSON هي المصدر الوحيد،
والكاش بيتولّد منها. بعد أي تعديل على القواميس:

    python3 tools/gen_keywords.py

و`tests/keywords.py` بيتأكد إن الكاش مطابق للملفات.
"""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYWORDS = os.path.join(ROOT, "keywords")
TARGET = os.path.join(ROOT, "keywords_tables.py")


def build():
    """(جدول لكل لغة، جدول مدموج) من ملفات JSON."""
    tables = {}
    merged = {}
    for name in sorted(os.listdir(KEYWORDS)):
        if not name.endswith(".json"):
            continue
        with io.open(os.path.join(KEYWORDS, name), encoding="utf-8") as f:
            data = json.load(f)
        code = str(data.get("code") or name[:-5])
        words = data.get("keywords") or {}
        mapping = {}
        for canonical, surface in words.items():
            if not canonical or not surface:
                continue
            mapping[str(surface)] = str(canonical)
        tables[code] = {"name": str(data.get("name") or code),
                        "to_canonical": mapping}
        for surface, canonical in mapping.items():
            merged.setdefault(surface, canonical)
    return tables, merged


def render(tables, merged):
    """نص ملف الكاش."""
    out = ["# -*- coding: utf-8 -*-",
           '"""كاش متولّد من keywords/*.json — ما تعدّلهوش بإيدك.',
           "",
           "التوليد: python3 tools/gen_keywords.py",
           '"""',
           "",
           "TABLES = {"]
    for code in sorted(tables):
        out.append("    %r: {" % code)
        out.append("        'name': %r," % tables[code]["name"])
        out.append("        'to_canonical': {")
        for surface in sorted(tables[code]["to_canonical"]):
            out.append("            %r: %r,"
                       % (surface, tables[code]["to_canonical"][surface]))
        out.append("        },")
        out.append("    },")
    out.append("}")
    out.append("")
    out.append("MERGED = {")
    for surface in sorted(merged):
        out.append("    %r: %r," % (surface, merged[surface]))
    out.append("}")
    out.append("")
    return "\n".join(out)


def main(argv):
    check = "--check" in argv
    text = render(*build())
    old = ""
    if os.path.exists(TARGET):
        with io.open(TARGET, encoding="utf-8") as f:
            old = f.read()
    if check:
        if old != text:
            print("مشكلة: keywords_tables.py مش مطابق لملفات JSON — "
                  "شغّل python3 tools/gen_keywords.py")
            return 1
        print("الكاش مطابق لملفات JSON")
        return 0
    with io.open(TARGET, "w", encoding="utf-8") as f:
        f.write(text)
    print("كتبت keywords_tables.py")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
