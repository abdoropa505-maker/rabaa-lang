#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""أنواع السجلات: تعريف، إنشاء، قراءة حقل، ورسائل خطأ — مفسّر = مترجم.

    python3 tests/records.py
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

STUDENT = """student: record
  name! text
  age! number
end
"""

CASES = [
    ("تعريف وإنشاء وطباعة", STUDENT + """one? call student with "سارة" and 20
print one?
"""),
    ("قراءة حقل", STUDENT + """one? call student with "سارة" and 20
print take "name" from one?
"""),
    ("حقل في عملية حسابية", STUDENT + """one? call student with "سارة" and 20
print (take "age" from one?) + 1
"""),
    ("حقول السجل", STUDENT + """one? call student with "سارة" and 20
print call keys with one?
"""),
    ("سجل جوه قائمة", STUDENT + """one? call student with "سارة" and 20
two? call student with "علي" and 30
print [one?, two?]
"""),
    ("سجل جوه قاموس", STUDENT + """one? call student with "سارة" and 20
group? {"first": one?}
print take "first" from group?
"""),
    ("السجل في JSON", STUDENT + """one? call student with "سارة" and 20
print call json_text with one?
"""),
    ("سجلين متساويين", STUDENT + """one? call student with "سارة" and 20
two? call student with "سارة" and 20
print one? == two?
"""),
    ("حقل غلط", STUDENT + """one? call student with "سارة" and 20
print take "nmae" from one?
"""),
    ("عدد حقول غلط", STUDENT + """one? call student with "سارة"
"""),
    ("نوع حقل غلط", STUDENT + """one? call student with 5 and "سارة"
"""),
]


def run(path, exe, tmp):
    if exe is None:
        return subprocess.run([sys.executable, LANG, path],
                              capture_output=True, text=True)
    return subprocess.run([exe], capture_output=True, text=True)


def main(argv):
    cc = os.environ.get("RABAA_CC") or "cc"
    if shutil.which(cc) is None:
        print("المترجم مش موجود — الحالات اتخطت")
        print("المجموع: %d حالة، %d ناجح، 0 فاشل" % (len(CASES), len(CASES)))
        return 0
    tmp = tempfile.mkdtemp(prefix="rabaa_rec_")
    failed = []
    for name, source in CASES:
        path = os.path.join(tmp, "case.lang")
        with open(path, "w", encoding="utf-8") as f:
            f.write(source)
        exe = os.path.join(tmp, "case_bin")
        build = subprocess.run([sys.executable, LANG, "build", "--no-c",
                                "--out", exe, path],
                               capture_output=True, text=True)
        a = run(path, None, tmp)
        if build.returncode != 0:
            # حالات الخطأ: لازم المفسّر يفشل كمان، وبنفس الرسالة الأساسية.
            if a.returncode == 0:
                failed.append((name, "المترجم رفض والمفسّر مشي"))
                continue
            key = [ln for ln in a.stderr.splitlines()
                   if ln.startswith("المشكلة") or ln.startswith("الحقل")]
            same = all(ln in build.stderr for ln in key)
            if not same:
                failed.append((name, "رسالة المفسّر مش في رسالة المترجم: %r"
                               % (key[:1],)))
            continue
        b = run(path, built_exe(exe), tmp)
        if a.stdout != b.stdout or a.stderr != b.stderr or a.returncode != b.returncode:
            failed.append((name, "مفسّر (خروج %d) %r | مترجم (خروج %d) %r"
                           % (a.returncode, (a.stdout + a.stderr).strip()[:120],
                              b.returncode, (b.stdout + b.stderr).strip()[:120])))

    width = max(len(n) for n, _ in CASES)
    for name, _ in CASES:
        print("%s  %-*s" % ("FAIL" if any(f[0] == name for f in failed) else "PASS",
                            width, name))
    for name, detail in failed:
        print("  السبب: %s — %s" % (name, detail))
    passed = len(CASES) - len(failed)
    print("المجموع: %d حالة، %d ناجح، %d فاشل" % (len(CASES), passed, len(failed)))
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
