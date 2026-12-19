#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""قياس أداء: رِباع (مفسّر) مقابل رِباع (مترجم C) مقابل بايثون مقابل C.

كل برنامج نفس المنطق بالظبط في الأربع لغات، ونفس المخرج بالحرف.
كل تشغيل بيتكرر RUNS مرات، وبناخد أسرع زمن.

    python3 run_compare.py            (كل البرامج)
    python3 run_compare.py 03_text    (برنامج واحد)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LANG = os.path.join(ROOT, "lang.py")
RESULTS = os.path.join(HERE, "results.json")
RUNS = 2
CFLAGS = ["-O2"]

PROGRAMS = [
    ("01_loop_sum", "حلقة كبيرة + جمع (1,500,000 لفة)"),
    ("02_sort_list", "ترتيب قائمة (100,000 رقم)"),
    ("03_text", "نصوص: تقسيم وعدّ وبحث (100,000 كلمة)"),
    ("04_maps", "قواميس: 100,000 إدخال و100,000 قراءة"),
    ("05_math_func", "حسابات رياضية في دالة (25,000 استدعاء)"),
]

ENGINES = ["رباع-مفسر", "رباع-مترجم", "بايثون", "سي"]


def best_of(cmd):
    best = None
    out = ""
    for _ in range(RUNS):
        start = time.perf_counter()
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        elapsed = time.perf_counter() - start
        if proc.returncode != 0:
            return None, "", proc.stderr[-400:]
        out = proc.stdout
        if best is None or elapsed < best:
            best = elapsed
    return best, out, ""


def main(argv):
    names = argv or [p[0] for p in PROGRAMS]
    data = {}
    if os.path.exists(RESULTS):
        with open(RESULTS, encoding="utf-8") as f:
            data = json.load(f)
    for name, label in PROGRAMS:
        if name not in names:
            continue
        src = os.path.join(HERE, name + ".lang")
        py = os.path.join(HERE, name + ".py")
        csrc = os.path.join(HERE, name + ".c")
        # بننسخ البرنامج لمجلد مؤقت: المترجم بيكتب ملف C جنب المصدر،
        # وده بيصطدم مع ملف C اليدوي اللي جنبنا.
        tmp = tempfile.mkdtemp(prefix="rabaa_cmp_")
        tmp_src = os.path.join(tmp, name + ".lang")
        shutil.copyfile(src, tmp_src)
        exe_rabaa = os.path.join(tmp, name + "_rabaa")
        exe_c = os.path.join("/tmp", name + "_c")
        build = subprocess.run([sys.executable, LANG, "build", "--no-c",
                                "--out", exe_rabaa, tmp_src],
                               capture_output=True, text=True)
        if build.returncode != 0:
            print("فشل بناء رِباع:", name, build.stderr[-300:])
            return 1
        cc = subprocess.run(["cc"] + CFLAGS + ["-o", exe_c, csrc, "-lm"],
                            capture_output=True, text=True)
        if cc.returncode != 0:
            print("فشل بناء C:", name, cc.stderr[-300:])
            return 1
        cmds = {
            "رباع-مفسر": [sys.executable, LANG, tmp_src],
            "رباع-مترجم": [exe_rabaa],
            "بايثون": [sys.executable, py],
            "سي": [exe_c],
        }
        times = {}
        outputs = {}
        for engine in ENGINES:
            t, out, err = best_of(cmds[engine])
            if t is None:
                print("فشل تشغيل", engine, name, err)
                return 1
            times[engine] = t
            outputs[engine] = out
        if len(set(outputs.values())) != 1:
            print("المخرجات مختلفة في", name)
            for engine in ENGINES:
                print(" ", engine, repr(outputs[engine][:80]))
            return 1
        data[name] = {"label": label, "times": times,
                      "output": outputs["سي"].strip().replace("\n", " / ")}
        print("%-14s مفسّر %.3fs · مترجم %.3fs · بايثون %.3fs · سي %.4fs"
              % (name, times["رباع-مفسر"], times["رباع-مترجم"],
                 times["بايثون"], times["سي"]))
    with open(RESULTS, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
