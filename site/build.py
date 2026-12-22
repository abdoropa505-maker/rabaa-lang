#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يبني مجلد النشر `site/vendor/` اللي الصفحة بتقرا منه.

بينسخ: المفسّر وجدول الكلمات، ملفات الكلمات، الأمثلة، ملفات بيانات الأمثلة،
والنتايج المسجّلة (عشان اختبار المتصفح يقارن بيها). وبيكتب `files.json`
(كل ملف بيتحط في نظام ملفات بايثون جوه المتصفح) و`manifest.json`.

    python3 site/build.py
"""
import io
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
VENDOR = os.path.join(SITE, "vendor")


def copy(source, target):
    os.makedirs(os.path.dirname(target), exist_ok=True)
    shutil.copyfile(source, target)


def main():
    if os.path.isdir(VENDOR):
        shutil.rmtree(VENDOR)
    os.makedirs(os.path.join(VENDOR, "keywords"), exist_ok=True)

    for name in ("lang.py", "keywords_tables.py"):
        copy(os.path.join(ROOT, name), os.path.join(VENDOR, name))
    for name in sorted(os.listdir(os.path.join(ROOT, "keywords"))):
        if name.endswith(".json"):
            copy(os.path.join(ROOT, "keywords", name),
                 os.path.join(VENDOR, "keywords", name))

    examples = os.path.join(ROOT, "examples")
    for name in sorted(os.listdir(examples)):
        if name.endswith(".lang") or name.endswith(".rab"):
            copy(os.path.join(examples, name),
                 os.path.join(VENDOR, "examples", name))
    data = os.path.join(examples, "data")
    for name in sorted(os.listdir(data)):
        copy(os.path.join(data, name),
             os.path.join(VENDOR, "examples", "data", name))

    expected_dir = os.path.join(ROOT, "tests", "expected")
    manifest = []
    for name in sorted(os.listdir(examples)):
        if not name.endswith(".lang"):
            continue
        stem = name[:-5]
        expected = os.path.join(expected_dir, stem + ".out")
        if not os.path.exists(expected):
            continue
        copy(expected, os.path.join(VENDOR, "tests", "expected", stem + ".out"))
        manifest.append({"name": stem, "source": "examples/" + name,
                         "expected": "tests/expected/" + stem + ".out"})

    files = []
    for base, _, names in os.walk(os.path.join(VENDOR, "examples")):
        for name in names:
            full = os.path.join(base, name)
            files.append(os.path.relpath(full, VENDOR).replace(os.sep, "/"))
    files.sort()
    with io.open(os.path.join(VENDOR, "files.json"), "w", encoding="utf-8") as f:
        json.dump(files, f, ensure_ascii=False, indent=1)
    with io.open(os.path.join(VENDOR, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print("site/vendor: %d ملف، %d مثال" % (len(files), len(manifest)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
