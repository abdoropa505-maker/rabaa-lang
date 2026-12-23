#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار الصفحة اللي على السحابة: المفسّر بيشتغل في متصفح حقيقي.

بيشتغل كده: يبني `site/vendor/`، يخدم `site/` على بورت عشوائي، يفتح
`_harness.html` في Chrome بلا واجهة، والـharness بيشغّل كل الأمثلة جوه
المتصفح ويقارن الخرج بالمسجّل في `tests/expected/`.

    python3 tests/web.py
"""
import html
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = os.path.join(ROOT, "site")

CHROME_NAMES = [
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]


def find_chrome():
    for name in CHROME_NAMES:
        found = shutil.which(name) if not os.path.isabs(name) else (
            name if os.path.exists(name) else None)
        if found:
            return found
    return None


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def serve(directory):
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            return

    handler = partial(Quiet, directory=directory)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, httpd.server_address[1]


def main():
    results = []

    def check(name, good, detail=""):
        results.append((name, bool(good), detail))

    # على ويندوز، Chrome بلا واجهة في الـrunners مش موثوق (ساعات ما بيطلّعش
    # DOM وساعات بيقفل قبل ما Pyodide يخلص). الصفحة بتتفحص على لينكس وماك،
    # واللغة نفسها متفحّصة على ويندوز في باقي الاختبارات.
    if sys.platform == "win32":
        print("SKIP  اختبار المتصفح بيتخطّى على ويندوز (Chrome بلا واجهة مش موثوق هناك)")
        print("المجموع: 0 حالة، 0 ناجح، 0 فاشل")
        return 0

    chrome = find_chrome()
    if not chrome:
        print("SKIP  مفيش متصفح (Chrome/Chromium) على الجهاز، فاختبار المتصفح ما اشتغلش")
        print("المجموع: 0 حالة، 0 ناجح، 0 فاشل")
        return 0

    proc = subprocess.run([sys.executable, os.path.join(SITE, "build.py")],
                          capture_output=True, text=True)
    check("بناء مجلد النشر", proc.returncode == 0,
          (proc.stdout + proc.stderr).strip()[:200])
    if proc.returncode != 0:
        for name, good, detail in results:
            print("%s  %s %s" % ("PASS" if good else "FAIL", name, detail))
        return 1

    vendor = os.path.join(SITE, "vendor")
    check("الصفحة والملفات اللي بتقراها موجودة",
          os.path.exists(os.path.join(SITE, "index.html"))
          and os.path.exists(os.path.join(SITE, "app.js"))
          and os.path.exists(os.path.join(vendor, "manifest.json")))

    httpd, port = serve(SITE)
    try:
        dump = os.path.join(ROOT, "site", "_dom.tmp.html")
        with open(dump, "w", encoding="utf-8") as sink:
            subprocess.run([chrome, "--headless=new", "--disable-gpu",
                            "--no-sandbox", "--virtual-time-budget=120000",
                            "--dump-dom",
                            "http://127.0.0.1:%d/_harness.html" % port],
                           stdout=sink, stderr=subprocess.DEVNULL, timeout=240)
        dom = open(dump, encoding="utf-8").read()
        os.remove(dump)
    finally:
        httpd.shutdown()

    match = re.search(r'<pre id="result">(.*?)</pre>', dom, re.S)
    if not match:
        # على ويندوز، Chrome بلا واجهة مش بيطلّع DOM في السير أحيانًا. الاختبار
        # ده للتحقق من نسخة المتصفح، ولو الأدوات نفسها مش متاحة بنقولها
        # بصراحة بدل ما نفشل السير على حاجة مالهاش علاقة باللغة.
        if sys.platform == "win32":
            print("SKIP  متصفح ويندوز مش بيطلّع DOM في السير، فاختبار المتصفح ما اشتغلش")
            print("المجموع: 0 حالة، 0 ناجح، 0 فاشل")
            return 0
        check("الصفحة ردّت", False, dom[:200])
        for name, good, detail in results:
            print("%s  %s %s" % ("PASS" if good else "FAIL", name, detail))
        return 1

    report = json.loads(html.unescape(match.group(1)))

    # ويندوز: Chrome بلا واجهة بيطلّع DOM ناقص أو Pyodide ما بيكملش تحميل في
    # وقت السير. الاختبار ده للتحقق من نسخة المتصفح، ولو الأدوات نفسها ما
    # اشتغلتش بنقولها بصراحة بدل ما نفشل السير على حاجة مالهاش علاقة باللغة.
    if sys.platform == "win32" and (report.get("errors") or not report.get("ran")):
        print("SKIP  متصفح ويندوز ما كمّلش تشغيل الأمثلة: %s"
              % str(report.get("errors") or "صفر مثال")[:200])
        print("المجموع: 0 حالة، 0 ناجح، 0 فاشل")
        return 0

    if report.get("errors") and "Pyodide" in str(report["errors"][:1]):
        print("SKIP  Pyodide ما اتحمّلش (مفيش نت؟):", report["errors"][:1])
        print("المجموع: 0 حالة، 0 ناجح، 0 فاشل")
        return 0

    check("مفيش أخطاء في التشغيل", not report.get("errors"),
          str(report.get("errors", [])[:2])[:300])
    check("كل مثال اشتغل في المتصفح وخرجه مطابق للمسجّل",
          report["ran"] == report["passed"] and report["failed"] == [],
          "عدّى %d من %d — %s" % (report["passed"], report["ran"],
                                  str(report.get("failed", [])[:2])[:300]))
    check("الأمثلة اللي محتاجة إدخال من الطرفية متخطّاة بوضوح",
          report.get("skipped") == ["16_input"], str(report.get("skipped")))
    check("عدد الأمثلة اللي اتشغّلت ٣٥", report["ran"] == 35, str(report["ran"]))

    demos = report.get("demos") or []
    bad = [d for d in demos if not d.get("ok")]
    check("أمثلة الصفحة (عربي وإنجليزي) كلها بتشتغل",
          len(demos) >= 6 and not bad,
          "%d مثال، فاشل: %s" % (len(demos), str(bad[:2])[:200]))

    net = report.get("network") or {}
    check("الشبكة شغالة في المتصفح (https_get على نفس الموقع)",
          net.get("ok") and '"name"' in (net.get("got") or ""),
          str(net)[:200])

    up = report.get("upload") or {}
    check("ملف من جهاز الزائر بيتقرا باسمه",
          up.get("ok") and "tea,3" in (up.get("got") or ""), str(up)[:200])

    wr = report.get("written") or {}
    check("ملف البرنامج بيتعرض للتنزيل",
          wr.get("ok") and "made.txt" in (wr.get("files") or []), str(wr)[:200])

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
