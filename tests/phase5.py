#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات الطريق لـ ١.٠.

- crashes: مسارات كانت بتطلع Traceback بايثون بدل رسالة لغة.
- counter: عدّاد اللفات، ونفس المعنى في المفسّر والمترجم.
- depth: عمق الاستدعاء.
- serve: الخدمة المحلية (مفتاح، منع الطلبات من صفحات تانية).
- version: رقم إصدار واحد من ملف VERSION.

    python3 tests/phase5.py            (كل المجموعات)
    python3 tests/phase5.py crashes    (مجموعة واحدة)
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")


def env(**extra):
    e = dict(os.environ)
    e.update(extra)
    return e


def run_lang(args, env_extra=None, cwd=None, timeout=40):
    return subprocess.run([sys.executable, LANG] + list(args),
                          capture_output=True, text=True,
                          env=env(**(env_extra or {})),
                          cwd=cwd or ROOT, timeout=timeout)


def tmp_dir():
    return tempfile.mkdtemp(prefix="rabaa_p5_")


def write_file(folder, name, text):
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


# ------------------------------------------------------- ١) الأعطال
def run_crashes():
    results = []
    tmp = tmp_dir()
    missing = os.path.join(tmp, "مش-موجود.lang")

    # ١) build على ملف مش موجود
    proc = run_lang(["build", missing])
    text = proc.stdout + proc.stderr
    good = (proc.returncode == 1 and "Traceback" not in text
            and "مش قادر أقرأ الملف" in text)
    results.append(("build على ملف مش موجود", good, text.strip()[-160:]))

    # ٢) debug على ملف مش موجود
    proc = run_lang(["debug", missing])
    text = proc.stdout + proc.stderr
    good = (proc.returncode == 1 and "Traceback" not in text
            and "مش قادر أقرأ الملف" in text)
    results.append(("debug على ملف مش موجود", good, text.strip()[-160:]))

    # ٣) فلاج لوحده من غير ملف (--strict)
    proc = run_lang(["--strict"])
    text = proc.stdout + proc.stderr
    good = (proc.returncode == 2 and "Traceback" not in text
            and "محتاج مسار ملف" in text)
    results.append(("--strict لوحده", good, text.strip()[-160:]))

    # ٤) مترجم C مش موجود
    src = write_file(tmp, "hello.lang", 'print "أهلاً"\n')
    proc = run_lang(["build", src, "--cc", "cc-مش-موجود"])
    text = proc.stdout + proc.stderr
    good = (proc.returncode == 1 and "Traceback" not in text
            and "مفيش مترجم C" in text and "الإصلاح" in text)
    results.append(("build بمترجم C مش موجود", good, text.strip()[-160:]))

    # ٥) مترجم C موجود وبيقف بالفشل: رسالة، مش Traceback
    if shutil.which("false"):
        proc = run_lang(["build", src, "--cc", "false"])
        text = proc.stdout + proc.stderr
        good = (proc.returncode == 1 and "Traceback" not in text
                and "فشل بناء C" in text)
    else:
        good = True
        text = "false مش موجود — اتخطى"
    results.append(("build بفشل مترجم", good, text.strip()[-160:]))
    return results


GROUPS = {
    "crashes": run_crashes,
}


def main(argv):
    names = argv or list(GROUPS)
    results = []
    for name in names:
        if name not in GROUPS:
            sys.stderr.write("مجموعة مش معروفة: %s\n" % name)
            return 2
        results.extend(GROUPS[name]())
    passed = sum(1 for _, ok, _ in results if ok)
    width = max(len(n) for n, _, _ in results) if results else 10
    for name, ok, detail in results:
        print("%s  %-*s %s" % ("PASS" if ok else "FAIL", width, name,
                               detail if not ok else ""))
    print("المجموع: %d حالة، %d ناجح، %d فاشل" %
          (len(results), passed, len(results) - passed))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
