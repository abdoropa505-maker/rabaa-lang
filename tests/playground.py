#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات الملعب وصفحة الإطلاق: `rabaa serve --playground`.

الصفحة بتخدم من نفس الأصل، والملعب بيبعت /run. القاعدة الأمنية زي المحرر:
المفتاح مطلوب في كل الحالات، واللي بيتقبل Origin الخدمة نفسه بس.

    python3 tests/playground.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")
TOKEN = "playground-test-token"


def start(extra_args):
    """بيشغّل الخدمة على بورت عشوائي ويرجّع (العملية، البورت)."""
    proc = subprocess.Popen(
        [sys.executable, LANG, "serve", "--port", "0", "--token", TOKEN]
        + extra_args,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    deadline = time.time() + 20
    while time.time() < deadline:
        line = proc.stdout.readline()
        if not line:
            break
        if "شغالة على" in line:
            return proc, int(line.rsplit(":", 1)[1])
    proc.terminate()
    raise RuntimeError("الخدمة ما اشتغلتش")


def call(port, path, payload=None, headers=None):
    url = "http://127.0.0.1:%d%s" % (port, path)
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=data,
                                     method="POST" if data else "GET")
    for key, value in (headers or {}).items():
        request.add_header(key, value)
    if data is not None:
        request.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")


def demo_programs(page):
    """بيستخرج برامج الأمثلة من الصفحة نفسها: اللي الزائر بيشوفه هو اللي بيتفحص."""
    blocks = re.findall(
        r'<script type="text/plain" class="demo"[^>]*>(.*?)</script>', page, re.S)
    return [block.strip() + "\n" for block in blocks]


def main():
    results = []

    def check(name, good, detail=""):
        results.append((name, bool(good), detail))

    proc, port = start(["--playground"])
    try:
        status, _ = call(port, "/")
        check("الصفحة من غير مفتاح مرفوضة", status == 401, str(status))

        status, page = call(port, "/?token=%s" % TOKEN)
        check("الصفحة بمفتاح صح بتوصل",
              status == 200 and "<html" in page and "رِباع" in page, str(status))
        check("المفتاح بيتحط في الصفحة مش في العنوان",
              TOKEN in page and "__RABAA_TOKEN__" not in page, "")
        check("الصفحة بتشيل المفتاح من العنوان",
              "history.replaceState" in page, "")
        check("أول حاجة الزائر يشوفها ملعب شغال",
              'id="code"' in page and 'id="out"' in page
              and 'id="run"' in page, "")
        check("الصفحة بتشغّل مثال تلقائيًا أول ما تفتح",
              "pick(0);" in page, "")
        check("الصفحة بتقول إن الخدمة لو وقفت التشغيل بيتوقف",
              "الخدمة المحلية مش شغالة" in page, "")
        for label in ("شغال", "قريب", "مش موجود"):
            check("قسم الحالة فيه «%s»" % label, label in page, "")

        demos = demo_programs(page)
        check("الصفحة فيها ٣ أمثلة قابلة للاستخراج", len(demos) == 3,
              str(len(demos)))
        for index, source in enumerate(demos, 1):
            status, body = call(port, "/run", {"code": source},
                                {"X-Rabaa-Token": TOKEN,
                                 "Origin": "http://127.0.0.1:%d" % port})
            data = json.loads(body)
            out = (data.get("output") or "").strip()
            check("المثال %d بيشتغل في الملعب" % index,
                  status == 200 and data.get("ok") and out, out[:60])
            sample = os.path.join(tempfile.mkdtemp(prefix="pg_"), "demo.lang")
            with open(sample, "w", encoding="utf-8") as f:
                f.write(source)
            proc_run = subprocess.run(
                [sys.executable, LANG, sample], capture_output=True,
                text=True, cwd=ROOT)
            if proc_run.returncode == 0:
                check("المثال %d: الملعب = سطر الأوامر" % index,
                      proc_run.stdout.strip() == out,
                      "%r != %r" % (proc_run.stdout.strip()[:40], out[:40]))

        status, body = call(port, "/run", {"code": "total? 0\nprint totl?\n"},
                            {"X-Rabaa-Token": TOKEN,
                             "Origin": "http://127.0.0.1:%d" % port})
        data = json.loads(body)
        errors = data.get("type_errors") or []
        check("خطأ في الملعب بيرجّع سطر وعمود",
              status == 422 and errors and errors[0].get("line") == 2
              and errors[0].get("col"), "%s %s" % (status, errors[:1]))

        status, body = call(port, "/run", {"code": "print 1\n"},
                            {"X-Rabaa-Token": TOKEN,
                             "Origin": "http://evil.example"})
        check("/run من Origin غريب مرفوض", status == 403, str(status))

        status, _ = call(port, "/run", {"code": "print 1\n"},
                         {"X-Rabaa-Token": "wrong"})
        check("/run بمفتاح غلط مرفوض", status == 401, str(status))

        # حلقة لانهائية: حد اللفات بيوقفها بدل ما الخدمة تتعلّق
        started = time.time()
        status, body = call(
            port, "/run",
            {"code": "count? 0\nwhile true do\n  add 1 to count?\nend\n"},
            {"X-Rabaa-Token": TOKEN, "Origin": "http://127.0.0.1:%d" % port})
        data = json.loads(body)
        check("الحلقة اللانهائية بتتوقف بحد اللفات",
              status == 422 and not data.get("ok")
              and time.time() - started < 25,
              "%s %.1fs" % (status, time.time() - started))

        # سقف الخرج
        status, body = call(
            port, "/run",
            {"code": 'each step? in from 1 to 20000 do\n  print "سطر طويل بيتكرر"\nend\n'},
            {"X-Rabaa-Token": TOKEN, "Origin": "http://127.0.0.1:%d" % port})
        data = json.loads(body)
        check("الخرج الكبير بيتقص عند السقف",
              status == 200 and data.get("truncated")
              and len(data.get("output") or "") <= 100000,
              "%s %s" % (status, len(data.get("output") or "")))
    finally:
        proc.terminate()
        proc.wait(timeout=10)

    # من غير --playground: مفيش صفحة، والأصل نفسه لسه مرفوض
    proc, port = start([])
    try:
        status, body = call(port, "/?token=%s" % TOKEN)
        check("من غير --playground مفيش صفحة",
              status == 200 and '"service"' in body, body[:60])
        status, _ = call(port, "/run", {"code": "print 1\n"},
                         {"X-Rabaa-Token": TOKEN,
                          "Origin": "http://127.0.0.1:%d" % port})
        check("من غير --playground الأصل نفسه مرفوض", status == 403, str(status))
    finally:
        proc.terminate()
        proc.wait(timeout=10)

    # --editor و--playground مع بعض: مرفوض
    proc = subprocess.run(
        [sys.executable, LANG, "serve", "--port", "0",
         "--editor", "--playground"],
        capture_output=True, text=True)
    check("--editor و--playground مع بعض مرفوض", proc.returncode == 2,
          str(proc.returncode))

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
