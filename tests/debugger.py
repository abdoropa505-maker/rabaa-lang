#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات المصحح `rabaa debug`: الأوامر، نقاط التوقف، والخروج.

المصحح بياخد out وread من بره، فالاختبار بيديه أوامر جاهزة ويقارن النص.
وفيه كمان حالتين من سطر الأوامر عشان نتأكد من كود الخروج.

    python3 tests/debugger.py
"""
import io
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")
sys.path.insert(0, ROOT)

import lang as rabaa  # noqa: E402

SOURCE = "total? 1\ntotal? total? + 2\nprint total?\n"

WITH_FUNC = """double: of value?
  return value? * 2
end
total? 0
total? call double with 5
print total?
"""


def run_debugger(answers, source=None):
    """بيشغّل البرنامج تحت المصحح بأوامر جاهزة، ويرجّع (النص، عدد الخطوات)."""
    program, lines = rabaa._parse(source or SOURCE, "test.lang")
    out = io.StringIO()
    queue = list(answers)

    def read(prompt=""):
        if not queue:
            raise EOFError()
        return queue.pop(0)

    interp = rabaa.Interp(lines)
    interp.debugger = rabaa.Debugger(lines, out=out, read=read)
    try:
        interp.run(program)
    except rabaa.DebugQuit:
        pass
    return out.getvalue(), interp.steps


def check(results, name, condition, detail=""):
    results.append((name, bool(condition), detail))


def main():
    results = []

    # ١) h بيعرض كل الأوامر
    text, _ = run_debugger(["h", "q"])
    commands = ["s", "c", "b N", "d N", "bl", "v", "l", "q"]
    check(results, "h بيعرض أوامر المصحح",
          all(c in text for c in commands), text[:120])

    # ٢) s بيعدّي جملة واحدة كل مرة
    text, steps = run_debugger(["s", "s", "s", "q"])
    lines_seen = [line for line in text.splitlines() if line.startswith("→ السطر")]
    check(results, "s بيقف على كل جملة",
          len(lines_seen) >= 3 and lines_seen[0].startswith("→ السطر 1"),
          " / ".join(lines_seen[:4]))

    # ٣) c بيكمّل لآخر البرنامج
    text, _ = run_debugger(["c"])
    check(results, "c بيكمّل لآخر البرنامج",
          "→ السطر 1" in text and text.count("→ السطر") == 1, text[:120])

    # ٤) b بيحط نقطة توقف، والبرنامج بيقف عليها
    text, _ = run_debugger(["b 3", "c", "bl", "c"])
    check(results, "b بيحط نقطة توقف على السطر 3",
          "نقطة توقف على السطر 3" in text and "→ السطر 3" in text, text[:200])

    # ٥) bl بيعرض نقاط التوقف
    text, _ = run_debugger(["b 2", "bl", "q"])
    check(results, "bl بيعرض نقاط التوقف",
          "نقاط التوقف: 2" in text, text[:160])

    # ٦) d بيشيل نقطة التوقف
    text, _ = run_debugger(["b 2", "d 2", "bl", "q"])
    check(results, "d بيشيل نقطة التوقف",
          "اتشالت نقطة التوقف من السطر 2" in text
          and "مفيش نقاط توقف" in text, text[:200])

    # ٧) v بيعرض المتغيرات وقيمها
    text, _ = run_debugger(["s", "v", "q"])
    check(results, "v بيعرض المتغير وقيمته",
          "total = 1" in text and "عام" in text, text[:200])

    # ٨) l بيعرض سطور الكود حوالين السطر الحالي
    text, _ = run_debugger(["l", "q"])
    check(results, "l بيعرض الكود حوالين السطر",
          "1  total? 1" in text and "3  print total?" in text, text[:200])

    # ٩) أمر مش معروف
    text, _ = run_debugger(["zzz", "q"])
    check(results, "أمر مش معروف بيطلع رسالة",
          "أمر مش معروف" in text and "h للأوامر" in text, text[:120])

    # ١٠) b من غير وسيط بيشرح الصيغتين
    text, _ = run_debugger(["b", "q"])
    check(results, "b من غير وسيط بيشرح الصيغتين",
          "اكتب رقم سطر أو اسم دالة" in text, text[:120])

    # ١١) b برقم بره الملف
    text, _ = run_debugger(["b 99", "q"])
    check(results, "b برقم بره الملف بيقول السطر مش موجود",
          "السطر 99 مش موجود" in text and "3 سطر" in text, text[:160])

    # ١٢) p بيقيّم تعبير في النطاق الحالي
    text, _ = run_debugger(["s", "s", "p total?", "p total? + 1", "q"])
    check(results, "p بيقيّم تعبير ويطبع نتيجته",
          "  3\n" in text and "  4\n" in text, text[:200])

    # ١٣) p بينادي دالة جوه التقييم من غير ما يوقف المصحح
    text, _ = run_debugger(["s", "s", "p call double with 3", "q"], WITH_FUNC)
    check(results, "p بينادي دالة ويرجّع النتيجة",
          "  6\n" in text and "دخلت الدالة" not in text, text[:240])

    # ١٤) p بتعبير ناقص بيطلع رسالة مفهومة
    text, _ = run_debugger(["s", "p 1 +", "q"])
    check(results, "p بتعبير ناقص بيطلع رسالة",
          "المتوقع قيمة" in text, text[:200])

    # ١٥) p باسم مش معرّف
    text, _ = run_debugger(["s", "p nope?", "q"])
    check(results, "p باسم مش معرّف بيطلع رسالة",
          "«nope?» مش معرّف" in text, text[:200])

    # ١٦) b باسم دالة: نقطة توقف عند الدخول
    text, _ = run_debugger(["b double", "c", "q"], WITH_FUNC)
    check(results, "b باسم دالة بيوقف عند الدخول",
          "نقطة توقف عند دخول الدالة «double»" in text
          and "دخلت الدالة «double»" in text, text[:240])

    # ١٧) v جوه الدالة بيورّي المعلمات
    text, _ = run_debugger(["b double", "c", "v", "q"], WITH_FUNC)
    check(results, "v جوه الدالة بيورّي المعلمة",
          "value = 5" in text and "محلي" in text, text[:240])

    # ١٨) d باسم دالة بيشيل نقطة التوقف
    text, _ = run_debugger(["b double", "d double", "bl", "q"], WITH_FUNC)
    check(results, "d باسم دالة بيشيل نقطة التوقف",
          "اتشالت نقطة توقف الدالة «double»" in text
          and "مفيش نقاط توقف" in text, text[:240])

    # ١٩) h بيشرح الأوامر الجديدة
    text, _ = run_debugger(["h", "q"])
    check(results, "h بيشرح p ونقاط توقف الدوال",
          "p تعبير" in text and "b اسم_الدالة" in text, text[:240])

    # ١٢) q بيخرج من المصحح بكود خروج 0
    path = os.path.join(HERE, "_debug_sample.lang")
    with open(path, "w", encoding="utf-8") as f:
        f.write(SOURCE)
    try:
        proc = subprocess.run([sys.executable, LANG, "debug", path],
                              input="q\n", capture_output=True, text=True)
        check(results, "q بيخرج بكود 0",
              proc.returncode == 0 and "خرجت من المصحح" in proc.stdout,
              (proc.stdout + proc.stderr).strip()[:160])

        # ١٣) c من غير نقاط توقف بيخلص البرنامج ويطبع الناتج
        proc = subprocess.run([sys.executable, LANG, "debug", path],
                              input="c\n", capture_output=True, text=True)
        check(results, "c بيكمّل ويطبع الناتج",
              proc.returncode == 0 and "3" in proc.stdout
              and "خلص البرنامج" in proc.stdout,
              (proc.stdout + proc.stderr).strip()[:160])
    finally:
        try:
            os.remove(path)
        except OSError:
            pass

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
