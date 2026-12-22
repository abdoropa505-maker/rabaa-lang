#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""التأكيدات وأمر `rabaa test`: نجاح، فشل، ملف من غير تأكيدات، والمترجم.

    python3 tests/checks.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")

from harness import built_exe  # noqa: E402

PASSING = """x? 2 + 2
call check with (x? == 4) and "2 + 2 = 4"
name? "رباع"
call check with ((call count with name?) == 4) and "الاسم ٤ حروف"
items? [1, 2, 3]
call check with ((call count with items?) == 3) and "٣ عناصر"
print "خلصت"
"""

FAILING = """x? 2 + 2
call check with (x? == 4) and "الأول صح"
call check with (x? == 5) and "التاني لازم يفشل"
"""

NO_CHECKS = """print "مفيش تأكيدات هنا"
"""


def run(args, path=None):
    return subprocess.run([sys.executable, LANG] + args, capture_output=True,
                          text=True)


def main(argv):
    tmp = tempfile.mkdtemp(prefix="rabaa_checks_")
    results = []

    def case(name, ok, detail=""):
        results.append((name, ok, detail))

    def write(name, source):
        path = os.path.join(tmp, name + ".lang")
        with open(path, "w", encoding="utf-8") as f:
            f.write(source)
        return path

    # ١) ملف تأكيداته كلها ناجحة: خروج 0، والعدد مكتوب
    good = write("good", PASSING)
    proc = run(["test", good])
    case("test: تأكيدات ناجحة",
         proc.returncode == 0 and "3 تأكيد" in proc.stdout
         and "خلصت" in proc.stdout,
         "خروج %d، مخرَج %r" % (proc.returncode, proc.stdout[:80]))

    # ٢) تأكيد فاشل: خروج 1، والرسالة والعدد
    bad = write("bad", FAILING)
    proc = run(["test", bad])
    case("test: تأكيد فاشل",
         proc.returncode == 1 and "تأكيد فشل: التاني لازم يفشل" in proc.stderr
         and "1 تأكيد نجح" in proc.stderr,
         "خروج %d، خطأ %r" % (proc.returncode, proc.stderr[-120:]))

    # ٣) ملف من غير أي تأكيد: خروج 1 برسالة تقول إزاي تكتب تأكيد
    none = write("none", NO_CHECKS)
    proc = run(["test", none])
    case("test: ملف من غير تأكيدات",
         proc.returncode == 1 and "مفيش تأكيدات" in proc.stderr,
         "خروج %d، خطأ %r" % (proc.returncode, proc.stderr[-120:]))

    # ٤) خطأ أنواع في الملف: الاختبارات ما بتشتغلش
    broken = write("broken", "x? 1\ncall check with x? and \"مش شرط\"\n")
    proc = run(["test", broken])
    case("test: خطأ أنواع قبل التشغيل",
         proc.returncode == 1 and "خطأ" in proc.stderr,
         "خروج %d، خطأ %r" % (proc.returncode, proc.stderr[:120]))

    # ٥) المترجم: نفس الملف الناجح بيبني وبيرجع 0
    cc = os.environ.get("RABAA_CC") or "cc"
    if shutil.which(cc) is None:
        case("المترجم: تأكيدات ناجحة", True, "اتخطى — مفيش مترجم C")
    else:
        exe = os.path.join(tmp, "good_bin")
        build = run(["build", "--no-c", "--out", exe, good])
        if build.returncode != 0:
            case("المترجم: تأكيدات ناجحة", False,
                 "البناء فشل: " + build.stderr.strip()[-120:])
        else:
            runp = subprocess.run([built_exe(exe)], capture_output=True,
                                  text=True)
            case("المترجم: تأكيدات ناجحة",
                 runp.returncode == 0 and "خلصت" in runp.stdout,
                 "خروج %d، مخرَج %r" % (runp.returncode, runp.stdout[:80]))

        # ٦) المترجم: التأكيد الفاشل بيوقف البرنامج بنفس الرسالة
        exe = os.path.join(tmp, "bad_bin")
        build = run(["build", "--no-c", "--out", exe, bad])
        if build.returncode != 0:
            case("المترجم: تأكيد فاشل", False,
                 "البناء فشل: " + build.stderr.strip()[-120:])
        else:
            runp = subprocess.run([built_exe(exe)], capture_output=True,
                                  text=True)
            case("المترجم: تأكيد فاشل",
                 runp.returncode != 0
                 and "تأكيد فشل: التاني لازم يفشل" in runp.stderr
                 and "السطر 3" in runp.stderr,
                 "خروج %d، خطأ %r" % (runp.returncode, runp.stderr[-160:]))

    width = max(len(n) for n, _, _ in results)
    failed = [r for r in results if not r[1]]
    for name, ok, detail in results:
        print("%s  %-*s" % ("PASS" if ok else "FAIL", width, name))
        if not ok:
            print("      السبب: %s" % detail)
    print("المجموع: %d حالة، %d ناجح، %d فاشل"
          % (len(results), len(results) - len(failed), len(failed)))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
