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


def run_debugger(answers):
    """بيشغّل البرنامج تحت المصحح بأوامر جاهزة، ويرجّع (النص، عدد الخطوات)."""
    program, lines = rabaa._parse(SOURCE, "test.lang")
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

    # ١٠) b برقم مش رقم
    text, _ = run_debugger(["b x", "q"])
    check(results, "b برقم غلط بيطلب رقم سطر",
          "اكتب رقم سطر" in text, text[:120])

    # ١١) b برقم بره الملف
    text, _ = run_debugger(["b 99", "q"])
    check(results, "b برقم بره الملف بيقول السطر مش موجود",
          "السطر 99 مش موجود" in text and "3 سطر" in text, text[:160])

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
