#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات `rabaa serve --editor`: صفحة المحرر، المفتاح، الأصل، و/check.

القاعدة الأمنية: الخدمة بتخدم المحرر من نفس الأصل، فبتقبل Origin مطابق
لأصلها هي بس. أي Origin تاني لسه مرفوض، والمفتاح مطلوب في كل الحالات.

    python3 tests/serve_editor.py
"""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")
TOKEN = "editor-test-token"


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
        with urllib.request.urlopen(request, timeout=15) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")


def main():
    results = []

    def check(name, good, detail=""):
        results.append((name, bool(good), detail))

    proc, port = start(["--editor"])
    try:
        status, _ = call(port, "/")
        check("المحرر من غير مفتاح مرفوض", status == 401, str(status))

        status, page = call(port, "/?token=%s" % TOKEN)
        check("المحرر بمفتاح صح بيوصل", status == 200 and "<html" in page,
              str(status))
        check("المفتاح اتحط في الصفحة مش في العنوان",
              TOKEN in page and "__RABAA_TOKEN__" not in page, "")
        check("الصفحة بتشيل المفتاح من العنوان",
              "history.replaceState" in page, "")
        check("المحرر فيه شريط حالة الفحص الكامل",
              'id="fullcheck"' in page, "")

        status, body = call(port, "/check", {"code": "print 1 + 1\n"},
                            {"X-Rabaa-Token": TOKEN})
        check("/check بكود سليم بيرجّع 200", status == 200, str(status))

        status, body = call(port, "/check", {"code": "total? 0\nprint totl?\n"},
                            {"X-Rabaa-Token": TOKEN})
        data = json.loads(body)
        errors = data.get("type_errors") or []
        check("/check بيرجّع سطر وعمود",
              status == 422 and errors and errors[0].get("line") == 2
              and errors[0].get("col") == 7,
              "%s %s" % (status, [(e.get("line"), e.get("col")) for e in errors]))

        status, body = call(port, "/check", {"code": "if 1 < 2 then\n"},
                            {"X-Rabaa-Token": TOKEN})
        data = json.loads(body)
        error = data.get("error") or {}
        check("/check بيرجّع خطأ النحو بموضعه",
              status == 422 and error.get("line") == 1 and error.get("col"),
              "%s %s" % (status, (error.get("line"), error.get("col"))))

        status, _ = call(port, "/check", {"code": "print 1\n"},
                         {"X-Rabaa-Token": TOKEN,
                          "Origin": "http://evil.example"})
        check("Origin غريب مرفوض", status == 403, str(status))

        status, _ = call(port, "/check", {"code": "print 1\n"},
                         {"X-Rabaa-Token": TOKEN,
                          "Origin": "http://127.0.0.1:%d" % port})
        check("Origin نفس الخدمة مقبول", status == 200, str(status))

        status, _ = call(port, "/check", {"code": "print 1\n"},
                         {"X-Rabaa-Token": "wrong"})
        check("مفتاح غلط مرفوض", status == 401, str(status))

        status, _ = call(port, "/health?token=%s" % TOKEN)
        check("/health لسه شغال", status == 200, str(status))
    finally:
        proc.terminate()
        proc.wait(timeout=10)

    # من غير --editor: نفس الأصل لسه مرفوض (مفيش أي فتح لـCORS)
    proc, port = start([])
    try:
        status, _ = call(port, "/check", {"code": "print 1\n"},
                         {"X-Rabaa-Token": TOKEN,
                          "Origin": "http://127.0.0.1:%d" % port})
        check("من غير --editor الأصل نفسه مرفوض", status == 403, str(status))
        status, _ = call(port, "/?token=%s" % TOKEN)
        check("من غير --editor مفيش صفحة محرر", status == 200, str(status))
        status, body = call(port, "/?token=%s" % TOKEN)
        check("من غير --editor / بيرجّع JSON مش HTML",
              status == 200 and '"service"' in body, body[:80])
    finally:
        proc.terminate()
        proc.wait(timeout=10)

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
