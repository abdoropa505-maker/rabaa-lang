#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بيقرا results.json ويكتب COMPARE.md (جدول + إعدادات التشغيل)."""
import json
import os
import platform
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RESULTS = os.path.join(HERE, "results.json")
OUT = os.path.join(HERE, "COMPARE.md")


def cmd_out(cmd):
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return (proc.stdout or proc.stderr).strip().splitlines()[0]
    except Exception:
        return "?"


def main():
    with open(RESULTS, encoding="utf-8") as f:
        data = json.load(f)
    lines = ["# مقارنة الأداء — رِباع (مفسّر/مترجم) مقابل بايثون و C", ""]
    lines.append("كل برنامج نفس المنطق بالظبط في الأربع لغات، ونفس المخرج بالحرف "
                 "(القياس بيرفض يسجّل لو المخرجات اختلفت).")
    lines.append("")
    lines.append("| البرنامج | رِباع (مفسّر) | رِباع (مترجم C) | بايثون | C | "
                 "المفسّر ÷ C | المترجم ÷ C | بايثون ÷ C |")
    lines.append("|---|---|---|---|---|---|---|---|")
    rows = []
    for name in sorted(data):
        item = data[name]
        t = item["times"]
        interp = t["رباع-مفسر"]
        rabaa_c = t["رباع-مترجم"]
        py = t["بايثون"]
        c = t["سي"]
        rows.append((item["label"], interp, rabaa_c, py, c))
        lines.append("| %s | %.3f ث | %.3f ث | %.3f ث | %.4f ث | ×%.0f | ×%.1f | ×%.1f |"
                     % (item["label"], interp, rabaa_c, py, c,
                        interp / c, rabaa_c / c, py / c))
    lines.append("")
    lines.append("أسرع زمن من محاولتين لكل حالة، على نفس الجهاز، ونفس الملفات "
                 "اللي في المجلد ده.")
    lines.append("")
    lines.append("## إعدادات التشغيل")
    lines.append("")
    lines.append("- المعالج: %s" % cmd_out(["sh", "-c", "grep -m1 'model name' /proc/cpuinfo | cut -d: -f2"]))
    lines.append("- المعمارية: %s، عدد الأنوية: %s" % (platform.machine(), os.cpu_count()))
    lines.append("- نظام التشغيل: %s" % cmd_out(["uname", "-sr"]))
    lines.append("- المترجم C: %s، بالخيارات `-O2 -lm`" % cmd_out(["cc", "--version"]))
    lines.append("- بايثون: %s" % cmd_out([sys.executable, "--version"]))
    with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as f:
        lines.append("- رِباع: %s (مفسّر بايثون 3، ومترجم C بنفس `-O2`)" % f.read().strip())
    lines.append("- كل حالة اتشغّلت مرتين، والرقم أسرع زمن (زمن العملية كله، "
                 "بما فيه بدء التشغيل).")
    lines.append("")
    lines.append("## الملفات")
    lines.append("")
    lines.append("| الملف | إيه فيه |")
    lines.append("|---|---|")
    for name in sorted(data):
        lines.append("| `%s.lang` · `%s.py` · `%s.c` | %s |"
                     % (name, name, name, data[name]["label"]))
    lines.append("| `run_compare.py` | بيشغّل ويقيس ويكتب `results.json` |")
    lines.append("| `report_compare.py` | بيكتب الملف ده من `results.json` |")
    lines.append("")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("كتبت", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
