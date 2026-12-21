#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات الحماية والتنسيق والأخطاء.

- loops: حماية من الحلقة اللانهائية في المفسّر والمترجم (حد لفات + رسالة).
- fmt: المنسّق و--check و--write، وإن التنسيق ما بيغيّرش السلوك.
- errors: رقم العمود واقتراح التصحيح.

    python3 tests/phase4.py            (كل المجموعات)
    python3 tests/phase4.py loops      (مجموعة واحدة)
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
FAST = {"RABAA_MAX_STEPS": "20000"}


def env(**extra):
    e = dict(os.environ)
    e.update(FAST)
    e.update(extra)
    return e


def run_file(source, args=(), env_extra=None, tmp=None):
    tmp = tmp or tempfile.mkdtemp(prefix="rabaa_p4_")
    path = os.path.join(tmp, "case.lang")
    with open(path, "w", encoding="utf-8") as f:
        f.write(source)
    e = env(**(env_extra or {}))
    try:
        proc = subprocess.run([sys.executable, LANG] + list(args) + [path],
                              capture_output=True, text=True, env=e, cwd=tmp,
                              timeout=30)
    except subprocess.TimeoutExpired:
        proc = subprocess.CompletedProcess([], 124, "", "لفّ من غير ما يوقف")
    return proc, path, tmp


# ------------------------------------------------------------- الحماية
LOOP = """counter? 0
while true do
  set counter? counter? + 1
end
"""



def compiler_skip():
    """سبب التخطي لو مفيش مترجم C، وإلا None.

    الاختبار اللي محتاج مترجم بيتخطى بسبب مطبوع، مش بيفشل بصمت.
    """
    cc = os.environ.get("RABAA_CC") or "cc"
    if shutil.which(cc) is None:
        return "مفيش مترجم C اسمه «%s» على الجهاز — الاختبار اتخطى" % cc
    return None

def run_loops():
    results = []

    # 1) المفسّر: رسالة الحد الأقصى وفيها سطر التكرار
    proc, _, _ = run_file(LOOP, env_extra={"RABAA_MAX_STEPS": "20000"})
    text = proc.stdout + proc.stderr
    good = (proc.returncode == 1 and "الحد الأقصى (20000 لفة)" in text
            and "التكرار اللي بدأ في السطر 2" in text
            and "Traceback" not in text)
    results.append(("المفسّر بيوقف الحلقة اللانهائية", good,
                    text.strip()[-160:] if not good else ""))

    # 2) الحد بيتغيّر من البيئة
    proc, _, _ = run_file(LOOP, env_extra={"RABAA_MAX_STEPS": "5000"})
    text = proc.stdout + proc.stderr
    good = proc.returncode == 1 and "الحد الأقصى (5000 لفة)" in text
    results.append(("الحد بيتقرأ من RABAA_MAX_STEPS", good,
                    text.strip()[-160:] if not good else ""))

    # 3) while عادي بينتهي زي ما هو
    proc, _, _ = run_file("""counter? 0
while counter? < 3 do
  print counter?
  set counter? counter? + 1
end
""")
    good = proc.returncode == 0 and proc.stdout == "0\n1\n2\n"
    results.append(("while عادي ما بيتأثرش", good, proc.stdout[:80]))

    # 4) each على مدى كبير بيتوقف برسالة
    proc, _, _ = run_file("""total? 0
each index? in from 1 to 100000 do
  set total? total? + 1
end
""", env_extra={"RABAA_MAX_STEPS": "3000"})
    text = proc.stdout + proc.stderr
    good = proc.returncode == 1 and "الحد الأقصى (3000 لفة)" in text
    results.append(("each على مدى كبير بيتوقف", good, text.strip()[-160:] if not good else ""))

    # 5) المترجم لـ C: نفس الحماية ونفس الرسالة
    skip = compiler_skip()
    if skip:
        results.append(("المترجم (اتخطى)", True, skip))
        return results
    tmp = tempfile.mkdtemp(prefix="rabaa_p4_c_")
    src = os.path.join(tmp, "loop.lang")
    with open(src, "w", encoding="utf-8") as f:
        f.write(LOOP)
    exe = os.path.join(tmp, "bin")
    build = subprocess.run([sys.executable, LANG, "build", "--no-c", "--out", exe, src],
                           capture_output=True, text=True)
    if build.returncode != 0:
        results.append(("المترجم بيوقف الحلقة اللانهائية", False,
                        "البناء فشل: " + build.stderr.strip()[-120:]))
    else:
        try:
            run = subprocess.run([built_exe(exe)], capture_output=True, text=True,
                                 env=env(RABAA_MAX_STEPS="20000"), timeout=30)
        except subprocess.TimeoutExpired:
            run = subprocess.CompletedProcess([], 124, "",
                                              "الملف التنفيذي لفّ للأبد")
        text = run.stdout + run.stderr
        good = (run.returncode == 1 and "الحد الأقصى (20000 لفة)" in text
                and "التكرار اللي بدأ في السطر 2" in text)
        results.append(("المترجم بيوقف الحلقة اللانهائية", good,
                        text.strip()[-160:] if not good else ""))
    return results


# ------------------------------------------------------------- المنسّق
MESSY = """x? 1
if x? > 0 then
print "موجب"
else
print "سالب"
end
total_of: of values? list gives number
sum? 0
each value? in values? do
set sum? sum? + value?
end
return sum?
end
print call total_of with [1, 2, 3]
"""

CLEAN = """x? 1
if x? > 0 then
  print "موجب"
else
  print "سالب"
end
total_of: of values? list gives number
  sum? 0
  each value? in values? do
    set sum? sum? + value?
  end
  return sum?
end
print call total_of with [1, 2, 3]
"""


def run_fmt():
    results = []
    tmp = tempfile.mkdtemp(prefix="rabaa_p4_fmt_")
    path = os.path.join(tmp, "messy.lang")
    with open(path, "w", encoding="utf-8") as f:
        f.write(MESSY)

    # 1) الطبع منسّق
    proc = subprocess.run([sys.executable, LANG, "fmt", path],
                          capture_output=True, text=True)
    good = proc.returncode == 0 and proc.stdout == CLEAN
    results.append(("fmt بيطبع الكود منسّق", good,
                    "المخرَج: " + repr(proc.stdout[:160])))

    # 2) idempotent
    clean_path = os.path.join(tmp, "clean.lang")
    with open(clean_path, "w", encoding="utf-8") as f:
        f.write(CLEAN)
    proc = subprocess.run([sys.executable, LANG, "fmt", clean_path],
                          capture_output=True, text=True)
    good = proc.stdout == CLEAN
    results.append(("fmt ما بيغيّرش المنسّق", good, repr(proc.stdout[:120])))

    # 3) --check على ملف مش منسّق: خروج 1 ورسالة
    proc = subprocess.run([sys.executable, LANG, "fmt", "--check", path],
                          capture_output=True, text=True)
    good = proc.returncode == 1 and "محتاج تنسيق" in proc.stdout
    results.append(("--check بيفشل على مش منسّق", good, proc.stdout[:120]))

    # 4) --check على منسّق: خروج 0
    proc = subprocess.run([sys.executable, LANG, "fmt", "--check", clean_path],
                          capture_output=True, text=True)
    good = proc.returncode == 0 and "منسّق تمامًا" in proc.stdout
    results.append(("--check بينجح على منسّق", good, proc.stdout[:120]))

    # 5) --write بيعدّل الملف، وبعده --check بينجح
    write_path = os.path.join(tmp, "write.lang")
    with open(write_path, "w", encoding="utf-8") as f:
        f.write(MESSY)
    proc = subprocess.run([sys.executable, LANG, "fmt", "--write", write_path],
                          capture_output=True, text=True)
    with open(write_path, encoding="utf-8") as f:
        written = f.read()
    check = subprocess.run([sys.executable, LANG, "fmt", "--check", write_path],
                           capture_output=True, text=True)
    good = (proc.returncode == 0 and written == CLEAN and check.returncode == 0)
    results.append(("--write بيعدّل الملف", good, repr(written[:120])))

    # 6) التنسيق ما بيغيّرش السلوك: نفس المخرَج قبل وبعد
    before, _, _ = run_file(MESSY)
    after, _, _ = run_file(CLEAN)
    good = (before.returncode == after.returncode
            and before.stdout == after.stdout and before.stdout != "")
    results.append(("التنسيق ما بيغيّرش المخرَج", good,
                    "قبل %r / بعد %r" % (before.stdout, after.stdout)))

    # 7) التعليقات بتفضل زي ما هي
    commented = """-- تعليق فوق
x? 1
-- تعليق جوه
if x? > 0 then
print x?  # تعليق بعد الكود
end
"""
    proc, _, _ = run_file(commented, args=("fmt",))
    good = ("-- تعليق فوق" in proc.stdout and "-- تعليق جوه" in proc.stdout
            and "# تعليق بعد الكود" in proc.stdout
            and "  print x?" in proc.stdout)
    results.append(("التعليقات بتفضل", good, repr(proc.stdout[:160])))

    # 8) ملف مش موجود
    proc = subprocess.run([sys.executable, LANG, "fmt", "--check",
                           os.path.join(tmp, "مش-موجود.lang")],
                          capture_output=True, text=True)
    good = proc.returncode == 2 and "مش قادر أقرأ الملف" in proc.stderr
    results.append(("fmt على ملف مش موجود", good, proc.stderr[:100]))
    return results


# ------------------------------------------------------------- الأخطاء
def run_errors():
    results = []

    # 1) كلمة مفتاحية غلط: اقتراح + عمود
    proc, _, _ = run_file("""counter? 0
whille counter? < 3 do
  set counter? counter? + 1
end
""")
    text = proc.stdout + proc.stderr
    good = (proc.returncode == 1 and "«whille»" in text and "«while»" in text
            and "العمود: 1" in text and "Traceback" not in text)
    results.append(("اقتراح الكلمة المفتاحية + العمود", good, text[:200]))

    # 2) اسم متغير غلط: اقتراح الاسم الصح
    proc, _, _ = run_file("""counter? 5
print countr?
""")
    text = proc.stdout + proc.stderr
    good = proc.returncode == 1 and "«counter»" in text
    results.append(("اقتراح اسم المتغيّر", good, text[:200]))

    # 3) اسم دالة مدمجة غلط: اقتراح
    proc, _, _ = run_file("""names? ["أ", "ب"]
print call cont with names?
""")
    text = proc.stdout + proc.stderr
    good = proc.returncode == 1 and "count" in text
    results.append(("اقتراح اسم الدالة", good, text[:200]))

    # 4) عمود دقيق: الخطأ في نص السطر
    proc, _, _ = run_file("""x? 1
print x? + ) 2
""")
    text = proc.stdout + proc.stderr
    good = (proc.returncode == 1 and "العمود:" in text
            and "^" in text and "Traceback" not in text)
    results.append(("عمود الخطأ في نص السطر", good, text[:200]))

    # 5) كل رسائل الأخطاء فيها السطر والعمود والمشكلة والإصلاح
    proc, _, _ = run_file("""x? 1
y? x? +
""")
    text = proc.stdout + proc.stderr
    parts = ["السطر", "العمود", "المشكلة", "المتوقع", "الإصلاح"]
    good = proc.returncode == 1 and all(p in text for p in parts)
    results.append(("رسالة الخطأ كاملة", good, text[:200]))
    return results


def main(argv):
    groups = {"loops": run_loops, "fmt": run_fmt, "errors": run_errors}
    names = list(groups) if not argv else [argv[0]]
    total = failed = 0
    for name in names:
        for case_name, good, detail in groups[name]():
            total += 1
            if not good:
                failed += 1
                print("FAIL  %s — %s" % (case_name, detail))
    print("المجموع: %d حالة، %d ناجح، %d فاشل" % (total, total - failed, failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
