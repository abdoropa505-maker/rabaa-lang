#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياس سرعة: المفسّر مقابل المترجم لـ C مقابل بايثون.

كل حالة بتتشغّل ٣ مرات وبناخد أسرع زمن، وبنقارن المخرجات الأول.
النتيجة بتتكتب في benchmark/SPEED.md.
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LANG = os.path.join(ROOT, "lang.py")
RABAA = os.path.join(ROOT, "rabaa")
RUNS = 2

CASES = [
    ("fib30", "فيبوناتشي 30 (استدعاء ذاتي، ٢.٦ مليون استدعاء)"),
    ("primes20000", "الأعداد الأولية من 1 لـ 20000"),
    ("map_tally", "عدّ ١٠٠٠٠٠ كلمة على قاموس فيه ٣٠٠ مفتاح"),
]


def run_once(cmd):
    start = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    elapsed = time.perf_counter() - start
    return elapsed, proc.returncode, proc.stdout, proc.stderr


def best_of(cmd):
    times = []
    out = ""
    for _ in range(RUNS):
        elapsed, code, stdout, stderr = run_once(cmd)
        if code != 0:
            return None, stdout, stderr
        times.append(elapsed)
        out = stdout
    return min(times), out, ""


def main():
    lines = ["# السرعة — المفسّر مقابل المترجم مقابل بايثون", ""]
    lines.append("كل حالة اتشغّلت %d مرات، والرقم أسرع زمن. المخرجات اتقارنت الأول."
                 % RUNS)
    lines.append("")
    lines.append("| الحالة | المفسّر | المترجم (C) | بايثون | المترجم أسرع من المفسّر |")
    lines.append("|---|---|---|---|---|")
    ok = True
    detail = []
    for name, desc in CASES:
        src = os.path.join(HERE, name + ".lang")
        py = os.path.join(HERE, name + ".py")
        exe = os.path.join(HERE, name + "_bin")
        build = subprocess.run([RABAA, "build", "--no-c", "--out", exe, src],
                               capture_output=True, text=True)
        if build.returncode != 0:
            print("فشل البناء:", build.stderr)
            return 1
        t_interp, out_interp, err_interp = best_of([sys.executable, LANG, src])
        t_comp, out_comp, err_comp = best_of([exe])
        t_py, out_py, err_py = best_of([sys.executable, py])
        if t_interp is None or t_comp is None or t_py is None:
            print("فشل تشغيل:", name, err_interp, err_comp, err_py)
            return 1
        if not (out_interp == out_comp == out_py):
            ok = False
            print("المخرجات مختلفة في", name)
            print(repr(out_interp), repr(out_comp), repr(out_py))
        ratio = t_interp / t_comp if t_comp else 0
        lines.append("| %s | %.3f ث | %.3f ث | %.3f ث | ×%.0f |"
                     % (name, t_interp, t_comp, t_py, ratio))
        detail.append((name, desc, t_interp, t_comp, t_py, ratio))
        print("%-14s مفسّر %.3fs · مترجم %.3fs · بايثون %.3fs · ×%.0f"
              % (name, t_interp, t_comp, t_py, ratio))
    lines.append("")
    for name, desc, ti, tc, tp, ratio in detail:
        lines.append("- **%s** — %s: المترجم أسرع من المفسّر ×%.0f، ومن بايثون ×%.1f."
                     % (name, desc, ratio, (tp / tc) if tc else 0))
    lines.append("")
    lines.append("الجهاز: %s" % os.uname().machine)
    out_path = os.path.join(os.path.dirname(HERE), "SPEED.md")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("كتبت", out_path)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
