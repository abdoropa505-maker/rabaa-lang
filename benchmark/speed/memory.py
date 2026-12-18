#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياس الذاكرة: المترجم مع عدّ المراجع مقابل نفس المترجم بلا تحرير.

بيبني نسختين من نفس البرنامج (examples/17_memory.lang):
  - عادي: عدّ مراجع (الافتراضي)
  - -DRABAA_NO_FREE: نفس الكود بدون أي تحرير (للمقارنة فقط)
وبيقيس ذروة الذاكرة (RSS) لكل نسخة عند أعداد لفات مختلفة.
النتيجة بتتكتب في benchmark/MEMORY.md.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

import cbackend  # noqa: E402
import lang  # noqa: E402

SOURCE = os.path.join(ROOT, "examples", "17_memory.lang")
COUNTS = (100000, 500000)

MEASURE = """
import resource, subprocess, sys
p = subprocess.run([sys.argv[1]], capture_output=True, text=True)
print(p.stdout.strip())
print(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
"""


def build(src_path, out, flags=None):
    source = open(src_path, encoding="utf-8").read()
    program, lines = lang._parse(source, src_path)
    exe, cfile, log, ok = cbackend.build(program, lines, out + ".lang",
                                         out=out, keep_c=False,
                                         extra_flags=flags)
    if not ok:
        raise SystemExit("فشل البناء: %s" % log)
    return exe


def run(exe):
    proc = subprocess.run([sys.executable, "-c", MEASURE, exe],
                          capture_output=True, text=True)
    lines = proc.stdout.strip().splitlines()
    return lines[0], int(lines[1])


def main():
    base = open(SOURCE, encoding="utf-8").read()
    rows = []
    for count in COUNTS:
        src = base.replace("from 1 to 50000", "from 1 to %d" % count)
        tmp = "/tmp/rabaa_mem_%d.lang" % count
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(src)
        ok_exe = build(tmp, "/tmp/rabaa_mem_%d_ok" % count)
        nf_exe = build(tmp, "/tmp/rabaa_mem_%d_nf" % count,
                       flags=["-DRABAA_NO_FREE"])
        out_ok, rss_ok = run(ok_exe)
        out_nf, rss_nf = run(nf_exe)
        rows.append((count, out_ok, rss_ok, out_nf, rss_nf))
        print("%7d لفة: مع التحرير %7d KB · بدون تحرير %7d KB · الناتج %s"
              % (count, rss_ok, rss_nf, out_ok if out_ok == out_nf else "مختلف!"))

    lines = ["# الذاكرة — عدّ المراجع مقابل بلا تحرير", ""]
    lines.append("البرنامج: `examples/17_memory.lang` (كل لفة بتعمل قائمة من ١٠ "
                 "عناصر ونص). النسختين من نفس كود C، الفرق بس `-DRABAA_NO_FREE`.")
    lines.append("")
    lines.append("| عدد اللفات | ذروة الذاكرة (مع التحرير) | ذروة الذاكرة (بلا تحرير) | الناتج |")
    lines.append("|---|---|---|---|")
    for count, out_ok, rss_ok, out_nf, rss_nf in rows:
        same = "متطابق" if out_ok == out_nf else "مختلف"
        lines.append("| %d | %.1f ميجا | %.1f ميجا | %s |"
                     % (count, rss_ok / 1024.0, rss_nf / 1024.0, same))
    lines.append("")
    lines.append("القراءة: مع عدّ المراجع الذاكرة بتفضل شبه ثابتة (بتبقى في حدود "
                 "حجم العملية نفسها)، وبلا تحرير بتزيد خطيًا مع عدد اللفات.")
    lines.append("")
    out_path = os.path.join(os.path.dirname(HERE), "MEMORY.md")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("كتبت", out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
