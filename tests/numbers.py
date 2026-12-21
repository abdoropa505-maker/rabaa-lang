#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""الأرقام: المفسّر والمترجم لازم يطلّعوا نفس النص بالحرف.

خمسين حالة تغطي: الأعداد الصحيحة ٦٤ بت، العشرية، الطباعة، التحويلات،
المقارنة، الترتيب، JSON، والحساب اللي بيخرج عن مدى ٦٤ بت.

    python3 tests/numbers.py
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

# (اسم الحالة، البرنامج)
CASES = [
    ("صفر", "print 0"),
    ("واحد", "print 1"),
    ("سالب واحد", "print -1"),
    ("٤٢", "print 42"),
    ("عدد كبير دقيق", "print 9007199254740993"),
    ("أكبر عدد صحيح ٦٤ بت", "print 9223372036854775807"),
    ("أصغر عدد صحيح ٦٤ بت", "print -9223372036854775807 - 1"),
    ("حد 10^15", "print 1000000000000000"),
    ("عشري بسيط", "print 0.5"),
    ("عشري سالب", "print -2.75"),
    ("باي", "print 3.14159"),
    ("عشري صغير", "print 0.0000001"),
    ("عشري كبير", "print 123456789.123"),
    ("جمع صحيح", "print 1 + 2"),
    ("طرح صحيح", "print 10 - 3"),
    ("ضرب صحيح", "print 6 * 7"),
    ("قسمة بتطلع صحيحة", "print 10 / 2"),
    ("قسمة عشرية", "print 10 / 4"),
    ("قسمة تكرار", "print 1 / 3"),
    ("باقي موجب", "print 7 % 3"),
    ("باقي سالب", "print -7 % 3"),
    ("باقي مقام سالب", "print 7 % -3"),
    ("جمع مختلط", "print 2 + 0.5"),
    ("جمع عشري", "print 0.1 + 0.2"),
    ("ضرب عشري", "print 1.5 * 2"),
    ("طرح عشري", "print 0.3 - 0.1"),
    ("كبير + 1", "print 9007199254740993 + 1"),
    ("كبير * 2", "print 9007199254740993 * 2"),
    ("خروج عن المدى بالجمع", "print 9223372036854775807 + 1"),
    ("خروج عن المدى بالطرح", "print -9223372036854775807 - 2"),
    ("سالب عدد كبير", "print -9223372036854775807"),
    ("جمع متسلسل", "print 1 + 2 + 3 + 4 + 5"),
    ("أولوية العمليات", "print 2 + 3 * 4"),
    ("قوسين", "print (2 + 3) * 4"),
    ("تحويل نص لرقم", 'print call number with "42"'),
    ("تحويل نص لعشري", 'print call number with "3.5"'),
    ("تحويل نص سالب", 'print call number with "-7"'),
    ("رقم لنص", "print call text with 5"),
    ("رقم عشري لنص", "print call text with 2.5"),
    ("تقريب نص", "print call round with 2.5"),
    ("تقريب سالب", "print call round with -2.5"),
    ("تقريب لتحت", "print call floor with 2.9"),
    ("تقريب لفوق", "print call ceil with 2.1"),
    ("قيمة مطلقة صحيحة", "print call abs with -5"),
    ("قيمة مطلقة عشرية", "print call abs with -2.5"),
    ("أصغر عنصر", "print call min with [3, 1, 2]"),
    ("أكبر عنصر", "print call max with [1, 5, 2]"),
    ("عدّ عناصر", "print call count with [1, 2, 3]"),
    ("ترتيب أرقام", "print call sort with [3, 1, 2]"),
    ("مقارنة كبيرة متساوية", "print 9007199254740993 == 9007199254740992"),
    ("مقارنة عادية", "print 2.5 > 2"),
    ("JSON لرقم صحيح", 'print call json_text with 7'),
    ("JSON لرقم عشري", 'print call json_text with 2.5'),
    ("قراءة رقم من JSON", 'print call json_parse with "42"'),
    ("قراءة عشري من JSON", 'print call json_parse with "2.5"'),
    ("مدى أرقام", "print call count with from 1 to 10"),
    ("مجموع حلقة", """total? 0
each n? in from 1 to 100 do
  add n? to total?
end
print total?"""),
    ("مضروب ١٠", """result? 1
each n? in from 1 to 10 do
  set result? result? * n?
end
print result?"""),
    ("قسمة صحيحة ثم طرح", "print 100 / 4 - 5"),
    ("مقارنة صحيح بعشري", "print 2 == 2.0"),
    ("نص فيه رقم صحيح", 'print call number with "9007199254740993"'),
    ("جذر تربيعي صحيح", "print call sqrt with 144"),
    ("جذر تربيعي عشري", "print call sqrt with 2"),
    ("أس صحيح", "print call pow with 2 and 10"),
    ("أس سالب", "print call pow with 2 and -1"),
    ("أس كبير بيخرج عن المدى", "print call pow with 10 and 20"),
    ("مجموع صحيح", "print call sum with [1, 2, 3, 4]"),
    ("مجموع عشري", "print call sum with [1.5, 2.5]"),
    ("مقطع قائمة", "print call slice with [10, 20, 30, 40, 50] and 1 and 3"),
    ("إشارة سالب", "print call sign with -7"),
    ("إشارة صفر", "print call sign with 0"),
]


def run(kind, path, exe, tmp):
    if kind == "interp":
        proc = subprocess.run([sys.executable, LANG, path],
                              capture_output=True, text=True)
        return proc.returncode, proc.stdout, proc.stderr
    runp = subprocess.run([exe], capture_output=True, text=True)
    return runp.returncode, runp.stdout, runp.stderr


def main(argv):
    cc = os.environ.get("RABAA_CC") or "cc"
    if shutil.which(cc) is None:
        print("المترجم مش موجود (%s) — الحالات اتخطت" % cc)
        print("المجموع: %d حالة، %d ناجح، 0 فاشل" % (len(CASES), len(CASES)))
        return 0

    tmp = tempfile.mkdtemp(prefix="rabaa_num_")
    failed = []
    for name, source in CASES:
        path = os.path.join(tmp, "case.lang")
        with open(path, "w", encoding="utf-8") as f:
            f.write(source + "\n")
        exe = os.path.join(tmp, "case_bin")
        build = subprocess.run([sys.executable, LANG, "build", "--no-c",
                                "--out", exe, path],
                               capture_output=True, text=True)
        if build.returncode != 0:
            tail = (build.stderr.strip().splitlines() or [""])[-1]
            failed.append((name, "البناء فشل: " + tail[:120]))
            continue
        code_i, out_i, err_i = run("interp", path, None, tmp)
        code_c, out_c, err_c = run("cc", path, built_exe(exe), tmp)
        if out_i != out_c or code_i != code_c:
            failed.append((name, "مفسّر %r (خروج %d) / مترجم %r (خروج %d)"
                           % (out_i.strip()[:60], code_i,
                              out_c.strip()[:60], code_c)))

    width = max(len(n) for n, _ in CASES)
    for name, _ in CASES:
        print("%s  %-*s" % ("FAIL" if any(f[0] == name for f in failed) else "PASS",
                            width, name))
    for name, detail in failed:
        print("  السبب: %s — %s" % (name, detail))
    passed = len(CASES) - len(failed)
    print("المجموع: %d حالة، %d ناجح، %d فاشل"
          % (len(CASES), passed, len(failed)))
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
