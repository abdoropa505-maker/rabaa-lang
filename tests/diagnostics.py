#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات موضع الخطأ: السطر والعمود في رسائل النوع والنحو.

رسالة النوع كانت بتقول السطر بس، والنحوية بتقول السطر والعمود — الاختبار
ده بيثبّت التناسق: العمود والمؤشر (^) في الاتنين، والبلوك المفتوح بيشاور
على سطر بدايته مش على آخر سطر في الملف.

    python3 tests/diagnostics.py
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")
sys.path.insert(0, ROOT)

import lang as rabaa  # noqa: E402


def run_source(source):
    path = os.path.join(tempfile.mkdtemp(prefix="rabaa_diag_"), "case.lang")
    with open(path, "w", encoding="utf-8") as f:
        f.write(source)
    proc = subprocess.run([sys.executable, LANG, path], capture_output=True,
                          text=True)
    return proc.returncode, proc.stdout + proc.stderr


def main():
    results = []

    def check(name, good, detail=""):
        results.append((name, bool(good), detail))

    # ١) خطأ نوع على اسم مش معرّف: العمود بيشاور على الاسم
    code, text = run_source("total? 0\nprint totl?\n")
    check("خطأ نوع بيقول العمود", code == 1 and "العمود: 7" in text, text[:200])
    check("خطأ نوع بيرسم المؤشر ^", "      ^" in text, text[:200])

    # ٢) خطأ نوع في الجمع: العمود بيشاور على العلامة
    code, text = run_source('count? "abc"\nprint count? + 2\n')
    check("عمود خطأ الجمع على العلامة", code == 1 and "العمود: 14" in text,
          text[:200])

    # ٣) بلوك while مفتوح: السطر والعمود بتاع بداية البلوك
    code, text = run_source("count? 1\nwhile count? < 3 do\n  count? count? + 1\n")
    check("بلوك while مفتوح بيشاور على سطر بدايته",
          code == 1 and "السطر 2:" in text and "العمود: 1" in text,
          text[:200])
    check("رسالة البلوك المفتوح زي ما هي",
          "مفتوحة في السطر 2 ومقفلة بلا end" in text, text[:200])

    # ٤) بلوك متعشّش: العمود بيعكس المسافة البادئة
    code, text = run_source(
        "count? 1\nwhile count? < 3 do\n  if count? < 2 then\n"
        "    count? count? + 1\n")
    check("بلوك متعشّش: العمود 3", code == 1 and "العمود: 3" in text,
          text[:200])

    # ٥) الخطأ النحوي لسه بيقول العمود (مفيش تراجع)
    code, text = run_source("add a and b\n  return a + b\nend\n")
    check("الخطأ النحوي لسه بيقول العمود", code == 1 and "العمود: 5" in text,
          text[:200])

    # ٦) الواجهة البرمجية: خطأ النوع فيه col عشان المحرر والأدوات
    source = "total? 0\nprint totl?\n"
    program, lines = rabaa._parse(source, "case.lang")
    errors = rabaa.TypeChecker(lines).check(program)
    check("خطأ النوع فيه col في الواجهة",
          len(errors) == 1 and errors[0].get("col") == 7,
          str(errors[0].get("col") if errors else "مفيش أخطاء"))

    failed = 0
    for name, good, detail in results:
        if not good:
            failed += 1
            print("FAIL  %s — %s" % (name, detail))
    print("المجموع: %d حالة، %d ناجح، %d فاشل"
          % (len(results), len(results) - failed, failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
