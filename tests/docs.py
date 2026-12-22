#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""التوثيق مطابق للكود: المرجع متولّد، وأمثلة صفحة البداية بتشتغل فعلًا.

    python3 tests/docs.py
"""
import io
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")
sys.path.insert(0, os.path.join(ROOT, "tools"))

import gen_docs  # noqa: E402


def main(argv):
    results = []

    # ١) المرجع متولّد من الكود ومطابق له
    problems = []
    # الأسماء الكانونية بس: الأسماء العربية بدائل لنفس الدوال
    missing = sorted(set(gen_docs.lang.BUILTIN_ARABIC)
                     - set(gen_docs.BUILTIN_DOCS))
    if missing:
        problems.append("دوال من غير شرح: " + ", ".join(missing))
    for path, text in gen_docs.targets().items():
        old = ""
        if os.path.exists(path):
            with io.open(path, encoding="utf-8") as f:
                old = f.read()
        if old != text:
            problems.append("مش مطابق للكود: " + os.path.relpath(path, ROOT))
    results.append(("المرجع متولّد من الكود ومطابق",
                    not problems, " | ".join(problems)))

    # ٢) أمثلة صفحة البداية بتشتغل زي ما هي مكتوبة
    tmp = tempfile.mkdtemp(prefix="rabaa_docs_")
    for page in ("docs/start.ar.md", "docs/start.en.md",
                 "docs/guide.ar.md", "course/lesson-01.md"):
        path = os.path.join(ROOT, page)
        if not os.path.exists(path):
            results.append((page + " موجود", False, "الملف مش موجود"))
            continue
        with io.open(path, encoding="utf-8") as f:
            text = f.read()
        blocks = re.findall(r"```rabaa\n(.*?)```\s*\n```out\n(.*?)```", text, re.S)
        bad = []
        for index, (source, want) in enumerate(blocks, 1):
            prog = os.path.join(tmp, "example_%d.lang" % index)
            with open(prog, "w", encoding="utf-8") as f:
                f.write(source)
            proc = subprocess.run([sys.executable, LANG, prog],
                                  capture_output=True, text=True, cwd=ROOT)
            if proc.stdout.strip() != want.strip():
                bad.append("مثال %d: الفعل %r والمتوقع %r"
                           % (index, proc.stdout.strip()[:40], want.strip()[:40]))
        results.append(("%s: أمثلة شغالة (%d)" % (page, len(blocks)),
                        not bad, " | ".join(bad[:3])))

    width = max(len(n) for n, _, _ in results)
    for name, ok, detail in results:
        print("%s  %-*s %s" % ("PASS" if ok else "FAIL", width, name,
                               "" if ok else detail))
    passed = sum(1 for _, ok, _ in results if ok)
    print("المجموع: %d حالة، %d ناجح، %d فاشل"
          % (len(results), passed, len(results) - passed))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
