#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بناء بـAddressSanitizer: بيكشف أخطاء الذاكرة في الكود المولَّد.

السبب: خطأ زي تسليم ذاكرة malloc لـtext_alloc (اللي بيحسب Header قبل النص)
بيعدّي محليًا وبيظهر على glibc أحدث في السير برسالة
«malloc(): invalid next->prev_inuse». البناء ده بيمسكه بدري.

بيشتغل على لينكس وماك (المترجم لازم يدعم -fsanitize=address)؛ لو مش مدعوم
بيتخطى بسبب مطبوع، مش بيفشل بصمت.

    python3 tests/sanitize.py
"""
import http.server
import os
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import cbackend  # noqa: E402
import lang as rabaa  # noqa: E402

CERT = os.path.join(HERE, "https", "cert.pem")
KEY = os.path.join(HERE, "https", "key.pem")

PROGRAM = '''total? 0
round? 0
while round? < 20 do
  root? call call_c with "libm.so.6" and "sqrt" and "number(number)" and [round? + 1]
  total? total? + root?
  body? call https_get with "https://127.0.0.1:%d/hello.txt"
  total? total? + (call count with body?)
  round? round? + 1
end
print total?
'''


def main():
    cc = os.environ.get("RABAA_CC") or "cc"
    if shutil.which(cc) is None:
        print("مفيش مترجم C اسمه «%s» — الاختبار اتخطى" % cc)
        return 0

    # سيرفر https محلي بشهادة الاختبار
    doc = tempfile.mkdtemp(prefix="rabaa_san_")
    with open(os.path.join(doc, "hello.txt"), "w", encoding="utf-8",
              newline="") as f:
        f.write("مرحبا\n")


    class Quiet(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=doc, **k)

        def log_message(self, *a):
            pass

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(CERT, KEY)
    httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    source = PROGRAM % port
    tmp = tempfile.mkdtemp(prefix="rabaa_san_build_")
    path = os.path.join(tmp, "sanitize.lang")
    with open(path, "w", encoding="utf-8") as f:
        f.write(source)

    program, lines = rabaa._parse(source, path)
    exe = os.path.join(tmp, "sanitize_bin")
    built, cfile, log, good = cbackend.build(
        program, lines, path, out=exe, keep_c=False,
        extra_flags=["-fsanitize=address", "-g"])
    if not good:
        if "sanitize" in log.lower() or "unrecognized" in log.lower():
            print("المترجم مش بيدعم -fsanitize=address — الاختبار اتخطى")
            return 0
        print("FAIL  البناء بـASan فشل: %s" % log.strip()[:300])
        return 1

    env = dict(os.environ, RABAA_CA_FILE=CERT, RABAA_HTTP_ALLOW_PRIVATE="1")
    run = subprocess.run([exe], capture_output=True, text=True, env=env)
    interp = subprocess.run([sys.executable, os.path.join(ROOT, "lang.py"),
                             path], capture_output=True, text=True, env=env)
    problems = []
    if run.returncode != 0:
        problems.append("كود الخروج %d" % run.returncode)
    if "AddressSanitizer" in run.stderr or "LeakSanitizer" in run.stderr:
        problems.append("تقرير ASan: " + run.stderr.strip().splitlines()[0][:160])
    if run.stdout != interp.stdout:
        problems.append("المخرَج مختلف عن المفسّر: %r / %r"
                        % (run.stdout[:80], interp.stdout[:80]))
    if problems:
        print("FAIL  " + " | ".join(problems))
        return 1
    print("PASS  بناء ASan شغال والناتج مطابق للمفسّر (%s)" % run.stdout.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
