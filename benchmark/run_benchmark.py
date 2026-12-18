#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بيشغّل كل ملف مكسور ويسجّل رسالة الخطأ بالحرف من اللغة ومن بايثون."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")
BROKEN = os.path.join(HERE, "broken")


def run(path):
    if path.endswith(".lang"):
        cmd = [sys.executable, LANG, path]
    else:
        cmd = [sys.executable, path]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=120,
                           cwd=HERE)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "(timeout)"


def main():
    results = []
    for name in sorted(os.listdir(BROKEN)):
        path = os.path.join(BROKEN, name)
        if not (name.endswith(".lang") or name.endswith(".py")):
            continue
        code, out, err = run(path)
        stem = name.rsplit(".", 1)[0]
        language = "rabaa" if name.endswith(".lang") else "python"
        results.append({
            "case": stem,
            "program": stem.split("__")[0],
            "kind": stem.split("__")[1].rsplit("_", 1)[0],
            "variant": int(stem.rsplit("_", 1)[1]),
            "language": language,
            "file": name,
            "exit_code": code,
            "stdout": out,
            "stderr": err,
            "message": err.strip() or "(مفيش رسالة — البرنامج اشتغل من غير خطأ)",
        })
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print("سجّلت %d نتيجة في results.json" % len(results))
    for r in results:
        lines = r["message"].splitlines()
        head = lines[0] if lines else ""
        tail = lines[-1] if len(lines) > 1 else ""
        print("%-28s %-6s %s" % (r["case"], r["language"], (head + " | " + tail)[:110]))


if __name__ == "__main__":
    main()
