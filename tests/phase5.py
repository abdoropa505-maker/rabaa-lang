#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات الطريق لـ ١.٠.

- crashes: مسارات كانت بتطلع Traceback بايثون بدل رسالة لغة.
- counter: عدّاد اللفات، ونفس المعنى في المفسّر والمترجم.
- depth: عمق الاستدعاء.
- serve: الخدمة المحلية (مفتاح، منع الطلبات من صفحات تانية).
- version: رقم إصدار واحد من ملف VERSION.

    python3 tests/phase5.py            (كل المجموعات)
    python3 tests/phase5.py crashes    (مجموعة واحدة)
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")

from harness import built_exe  # noqa: E402


def env(**extra):
    e = dict(os.environ)
    e.update(extra)
    return e


def run_lang(args, env_extra=None, cwd=None, timeout=40):
    return subprocess.run([sys.executable, LANG] + list(args),
                          capture_output=True, text=True,
                          env=env(**(env_extra or {})),
                          cwd=cwd or ROOT, timeout=timeout)


def tmp_dir():
    return tempfile.mkdtemp(prefix="rabaa_p5_")


def write_file(folder, name, text):
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


# ------------------------------------------------------- ١) الأعطال
def run_crashes():
    results = []
    tmp = tmp_dir()
    missing = os.path.join(tmp, "مش-موجود.lang")

    # ١) build على ملف مش موجود
    proc = run_lang(["build", missing])
    text = proc.stdout + proc.stderr
    good = (proc.returncode == 1 and "Traceback" not in text
            and "مش قادر أقرأ الملف" in text)
    results.append(("build على ملف مش موجود", good, text.strip()[-160:]))

    # ٢) debug على ملف مش موجود
    proc = run_lang(["debug", missing])
    text = proc.stdout + proc.stderr
    good = (proc.returncode == 1 and "Traceback" not in text
            and "مش قادر أقرأ الملف" in text)
    results.append(("debug على ملف مش موجود", good, text.strip()[-160:]))

    # ٣) فلاج لوحده من غير ملف (--strict)
    proc = run_lang(["--strict"])
    text = proc.stdout + proc.stderr
    good = (proc.returncode == 2 and "Traceback" not in text
            and "محتاج مسار ملف" in text)
    results.append(("--strict لوحده", good, text.strip()[-160:]))

    # ٤) مترجم C مش موجود
    src = write_file(tmp, "hello.lang", 'print "أهلاً"\n')
    proc = run_lang(["build", src, "--cc", "cc-مش-موجود"])
    text = proc.stdout + proc.stderr
    good = (proc.returncode == 1 and "Traceback" not in text
            and "مفيش مترجم C" in text and "الإصلاح" in text)
    results.append(("build بمترجم C مش موجود", good, text.strip()[-160:]))

    # ٥) مترجم C موجود وبيقف بالفشل: رسالة، مش Traceback
    if shutil.which("false"):
        proc = run_lang(["build", src, "--cc", "false"])
        text = proc.stdout + proc.stderr
        good = (proc.returncode == 1 and "Traceback" not in text
                and "فشل بناء C" in text)
    else:
        good = True
        text = "false مش موجود — اتخطى"
    results.append(("build بفشل مترجم", good, text.strip()[-160:]))
    return results


# --------------------------------------------- ٢) عدّاد اللفات
SUM_LOOP = """total? 0
index? 1
while index? <= 1500 do
  add index? to total?
  set index? index? + 1
end
print total?
"""

EMPTY_LOOP = """while true do
end
"""

EACH_LOOP = """total? 0
each number_value? in from 1 to 2000 do
  set total? total? + 1
end
print total?
"""


def run_counter():
    results = []
    tmp = tmp_dir()
    src = write_file(tmp, "sum.lang", SUM_LOOP)

    # ١) ١٥٠٠ لفة بحد ٢٠٠٠: بتخلص. (قبل كده العدّ كان لكل جملة فكانت بتقف)
    proc = run_lang([src], env_extra={"RABAA_MAX_STEPS": "2000"})
    text = proc.stdout + proc.stderr
    good = proc.returncode == 0 and proc.stdout.strip() == "1125750"
    results.append(("١٥٠٠ لفة بحد ٢٠٠٠ بتخلص", good, text.strip()[-160:]))

    # ٢) نفس البرنامج بحد ١٠٠٠: المفسّر والمترجم بيقفوا بنفس الرسالة بالحرف
    if shutil.which("cc") is None:
        results.append(("المفسّر والمترجم بنفس الحد", True, "cc مش موجود — اتخطى"))
    else:
        exe = os.path.join(tmp, "sum.bin")
        build = run_lang(["build", "--no-c", "--out", exe, src])
        if build.returncode != 0:
            results.append(("المفسّر والمترجم بنفس الحد", False,
                            "البناء فشل: " + build.stderr.strip()[-120:]))
        else:
            low = {"RABAA_MAX_STEPS": "1000"}
            interp = run_lang([src], env_extra=low)
            binary = subprocess.run([built_exe(exe)], capture_output=True, text=True,
                                    env=env(**low), timeout=40)
            same = (interp.returncode == binary.returncode == 1
                    and interp.stderr.strip() == binary.stderr.strip()
                    and "الحد الأقصى (1000 لفة)" in interp.stderr)
            results.append(("المفسّر والمترجم بنفس الحد", same,
                            (interp.stderr + " ||| " + binary.stderr)[-200:]))

    # ٣) while بجسم فاضي: بتقف. (قبل كده كانت بتلف للأبد في المفسّر)
    empty = write_file(tmp, "empty.lang", EMPTY_LOOP)
    try:
        proc = run_lang([empty], env_extra={"RABAA_MAX_STEPS": "500"}, timeout=15)
        text = proc.stdout + proc.stderr
        good = proc.returncode == 1 and "الحد الأقصى (500 لفة)" in text
    except subprocess.TimeoutExpired:
        good, text = False, "لفّ للأبد"
    results.append(("while بجسم فاضي بتقف", good, text.strip()[-160:]))

    # ٤) each على ٢٠٠٠ عنصر بحد ٢٥٠٠: بتخلص
    each_src = write_file(tmp, "each.lang", EACH_LOOP)
    proc = run_lang([each_src], env_extra={"RABAA_MAX_STEPS": "2500"})
    good = proc.returncode == 0 and proc.stdout.strip() == "2000"
    results.append(("each على ٢٠٠٠ عنصر بحد ٢٥٠٠ بتخلص", good,
                    (proc.stdout + proc.stderr).strip()[-160:]))
    return results


# ------------------------------------------ ٣) عمق الاستدعاء
DEEP = """count_down: of remaining? number gives number
  if remaining? <= 0 then
    return 0
  end
  return call count_down with remaining? - 1
end
print call count_down with %d
"""


def run_depth():
    results = []
    tmp = tmp_dir()

    # ١) عمق ١٠٠٠: بيشتغل. (قبل كده كان بيقف عند ٢٠٠)
    path = write_file(tmp, "deep1000.lang", DEEP % 1000)
    proc = run_lang([path])
    good = proc.returncode == 0 and proc.stdout.strip() == "0"
    results.append(("عمق ١٠٠٠ بيشتغل", good,
                    (proc.stdout + proc.stderr).strip()[-160:]))

    # ٢) فوق الحد: رسالة تقول الحد الحقيقي، وتوضّح إنها مش بالضرورة حلقة
    path = write_file(tmp, "deep6000.lang", DEEP % 6000)
    proc = run_lang([path])
    text = proc.stdout + proc.stderr
    good = (proc.returncode == 1 and "Traceback" not in text
            and "عمق الاستدعاء عدّى الحد (5000" in text
            and "بلا نهاية" in text and "RABAA_MAX_DEPTH" in text)
    results.append(("فوق الحد: رسالة صادقة", good, text.strip()[-200:]))

    # ٣) الحد بيتغيّر من البيئة
    proc = run_lang([path], env_extra={"RABAA_MAX_DEPTH": "100"})
    text = proc.stdout + proc.stderr
    good = proc.returncode == 1 and "عمق الاستدعاء عدّى الحد (100" in text
    results.append(("RABAA_MAX_DEPTH بيغيّر الحد", good, text.strip()[-160:]))

    # ٤) البرنامج اللي بيعدّي الحد ما بيطلّعش خطأ داخلي
    good = "خطأ داخلي" not in text
    results.append(("مفيش خطأ داخلي عند الحد", good, text.strip()[-160:]))
    return results


# ------------------------------------------------ ٤) الخدمة المحلية
def http_call(port, method, path, headers=None, body=b""):
    """طلب HTTP خام، عشان نتحكم في كل هيدر بالظبط (Host وOrigin وغيره)."""
    head = dict(headers or {})
    head.setdefault("Host", "127.0.0.1:%d" % port)
    head.setdefault("Connection", "close")
    head.setdefault("Content-Length", str(len(body)))
    lines = ["%s %s HTTP/1.1" % (method, path)]
    lines += ["%s: %s" % (k, v) for k, v in head.items()]
    raw = ("\r\n".join(lines) + "\r\n\r\n").encode("utf-8") + body
    sock = socket.create_connection(("127.0.0.1", port), timeout=10)
    try:
        sock.sendall(raw)
        chunks = []
        while True:
            part = sock.recv(65536)
            if not part:
                break
            chunks.append(part)
    finally:
        sock.close()
    data = b"".join(chunks)
    status = int(data.split(b" ", 2)[1])
    text = data.split(b"\r\n\r\n", 1)[1].decode("utf-8", "replace") if b"\r\n\r\n" in data else ""
    return status, text


def free_port():
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def run_serve():
    results = []
    port = free_port()
    token = "test-key-123"
    proc = subprocess.Popen([sys.executable, LANG, "serve", "--port", str(port),
                             "--token", token],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True)
    up = False
    for _ in range(100):
        try:
            sock = socket.create_connection(("127.0.0.1", port), timeout=0.2)
            sock.close()
            up = True
            break
        except OSError:
            time.sleep(0.05)
    try:
        body = b'{"code": "print 1 + 1"}'
        if not up:
            results.append(("الخدمة قامت", False, "الخدمة مش شغالة"))
            return results
        results.append(("الخدمة قامت", True, ""))

        # ١) من غير مفتاح
        st, _ = http_call(port, "POST", "/run",
                          {"Content-Type": "application/json"}, body)
        results.append(("طلب من غير مفتاح مرفوض", st == 401, "status=%d" % st))

        # ٢) بالمفتاح الصح
        st, txt = http_call(port, "POST", "/run",
                            {"Content-Type": "application/json",
                             "X-Rabaa-Token": token}, body)
        good = st == 200 and '"output": "2' in txt
        results.append(("طلب بالمفتاح بينفّذ", good, "status=%d %s" % (st, txt[:120])))

        # ٣) مفتاح غلط
        st, _ = http_call(port, "POST", "/run",
                          {"Content-Type": "application/json",
                           "X-Rabaa-Token": "غلط"}, body)
        results.append(("مفتاح غلط مرفوض", st == 401, "status=%d" % st))

        # ٤) طلب من صفحة ويب (Origin)
        st, _ = http_call(port, "POST", "/run",
                          {"Content-Type": "application/json",
                           "X-Rabaa-Token": token,
                           "Origin": "https://example.invalid"}, body)
        results.append(("طلب من صفحة ويب مرفوض", st == 403, "status=%d" % st))

        # ٥) جسم مش JSON (نموذج HTML بسيط)
        st, _ = http_call(port, "POST", "/run",
                          {"Content-Type": "text/plain",
                           "X-Rabaa-Token": token}, body)
        results.append(("جسم مش JSON مرفوض", st == 415, "status=%d" % st))

        # ٦) اسم مضيف غريب (إعادة توجيه نطاق)
        st, _ = http_call(port, "POST", "/run",
                          {"Host": "evil.invalid",
                           "Content-Type": "application/json",
                           "X-Rabaa-Token": token}, body)
        results.append(("مضيف مش مسموح مرفوض", st == 403, "status=%d" % st))

        # ٧) فحص مسبق من المتصفح
        st, _ = http_call(port, "OPTIONS", "/run", {"X-Rabaa-Token": token})
        results.append(("طلبات المتصفح المسبقة مرفوضة", st == 403, "status=%d" % st))

        # ٨) /health بالمفتاح
        st, txt = http_call(port, "GET", "/health", {"X-Rabaa-Token": token})
        results.append(("/health بيشتغل بالمفتاح",
                        st == 200 and '"rabaa"' in txt, "status=%d" % st))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()

    # ٩) خيار الشبكة اتشال
    proc2 = run_lang(["serve", "--host", "0.0.0.0"])
    text = proc2.stdout + proc2.stderr
    good = proc2.returncode == 2 and "127.0.0.1" in text and "Traceback" not in text
    results.append(("خيار --host اتشال", good,
                    "rc=%s %s" % (proc2.returncode, text.strip()[:120])))
    return results


# ------------------------------------------------- ٥) رقم الإصدار
def run_version():
    results = []
    with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as f:
        version = f.read().strip()

    # ١) الأمر --version بيطبع اللي في الملف
    proc = run_lang(["--version"])
    good = proc.returncode == 0 and version in proc.stdout
    results.append(("--version بيطبع ملف VERSION", good,
                    (proc.stdout + proc.stderr).strip()[:120]))

    # ٢) الواجهة البرمجية بتقول نفس الرقم
    code = "import lang; print(lang.api_info()['version'])"
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True,
                          text=True, cwd=ROOT)
    good = proc.returncode == 0 and proc.stdout.strip() == version
    results.append(("api_info بيقول نفس الرقم", good,
                    (proc.stdout + proc.stderr).strip()[:120]))

    # ٣) مفيش رقم إصدار مكتوب بالإيد في الواجهة
    # (الفحص على الكود نفسه، مش على الرقم: «0.21.0» فيه «1.0» فالنص بيتلبّس)
    with open(os.path.join(ROOT, "lang.py"), encoding="utf-8") as f:
        source = f.read()
    good = '"version": "1.0"' not in source
    results.append(("مفيش 1.0 مكتوب بالإيد", good, proc.stdout.strip()[:120]))

    # ٤) VERSION وسجل التغييرات متفقين على نفس الرقم
    with open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8") as f:
        first = ""
        for line in f:
            if line.startswith("## "):
                first = line[3:].strip().split()[0]
                break
    good = first == version
    results.append(("VERSION وCHANGELOG متفقين", good,
                    "VERSION=%s CHANGELOG=%s" % (version, first)))
    return results


# --------------------------------------- ٦) التثبيت بأمر واحد
def run_install():
    results = []
    pyproject = os.path.join(ROOT, "pyproject.toml")
    exists = os.path.isfile(pyproject)
    text = open(pyproject, encoding="utf-8").read() if exists else ""
    results.append(("pyproject.toml موجود", exists, pyproject))

    # نقطة الدخول rabaa = lang:cli_main
    good = 'rabaa = "lang:cli_main"' in text
    results.append(("أمر rabaa متعرّف في التثبيت", good, text[:160]))

    # الرقم من VERSION مش مكتوب في pyproject
    good = 'version = { file = ["VERSION"] }' in text and "version = \"" not in text
    results.append(("الإصدار في التثبيت من VERSION", good, ""))

    # بعد pip install ملف VERSION مش موجود جنب الموديول، فالرقم لازم ييجي
    # من بيانات الحزمة نفسها مش 0.0.0.
    installed = tmp_dir()
    for name in ("lang.py", "keywords_tables.py"):
        shutil.copyfile(os.path.join(ROOT, name), os.path.join(installed, name))
    info = os.path.join(installed, "rabaa-9.9.9.dist-info")
    os.makedirs(info)
    with open(os.path.join(info, "METADATA"), "w", encoding="utf-8") as sink:
        sink.write("Metadata-Version: 2.1\nName: rabaa\nVersion: 9.9.9\n")
    # sys.path لازم فيه مسار مطلق: بايثون 3.8 مش بيدوّر في '' (المجلد الحالي)
    # لما بيدوّر على بيانات الحزمة، فالمسار النسبي بيرجّع 0.0.0.
    code = ("import sys; sys.path.insert(0, %r);"
            "import lang; print(lang.VERSION)" % installed)
    proc = subprocess.run([sys.executable, "-c", code],
                          capture_output=True, text=True, cwd=installed)
    good = proc.stdout.strip() == "9.9.9"
    results.append(("الإصدار بعد pip install من بيانات الحزمة", good,
                    (proc.stdout + proc.stderr).strip()[:160]))

    # نفس الحكاية للكلمات: مجلد keywords/ مش بيتحط في site-packages، والبرنامج
    # العربي لازم يشتغل من الموديولات لوحدها.
    with open(os.path.join(installed, "hello.lang"), "w", encoding="utf-8") as sink:
        sink.write('عدد؟ 3\nاطبع "الجمع: " + (call text with (عدد؟ + 4))\n')
    code = ("import sys; sys.path.insert(0, %r);"
            "import lang;"
            "sys.exit(lang.cli_main(['lang.py', 'hello.lang']))" % installed)
    proc = subprocess.run([sys.executable, "-c", code],
                          capture_output=True, text=True, cwd=installed)
    good = proc.returncode == 0 and "الجمع: 7" in proc.stdout
    results.append(("اللغة بتشتغل من الموديولات بس (زي pip install)", good,
                    (proc.stdout + proc.stderr).strip()[:200]))

    # cli_main موجود وبيرجّع كود خروج
    code = ("import lang;"
            "print(type(lang.cli_main(['lang.py','--version'])).__name__)")
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True,
                          text=True, cwd=ROOT)
    last = (proc.stdout.strip().splitlines() or [""])[-1]
    good = proc.returncode == 0 and last == "int"
    results.append(("cli_main بيرجّع كود خروج", good,
                    (proc.stdout + proc.stderr).strip()[:120]))

    # غلاف لكل نظام
    posix = os.path.isfile(os.path.join(ROOT, "rabaa"))
    windows = os.path.isfile(os.path.join(ROOT, "rabaa.cmd"))
    results.append(("غلاف لينكس/ماك وغلاف ويندوز", posix and windows,
                    "rabaa=%s rabaa.cmd=%s" % (posix, windows)))

    # RABAA_CC بيتقرا فعلاً
    tmp = tmp_dir()
    src = write_file(tmp, "hello.lang", 'print 1\n')
    proc = run_lang(["build", src, "--out", os.path.join(tmp, "bin")],
                    env_extra={"RABAA_CC": "cc-مش-موجود-خالص"})
    text2 = proc.stdout + proc.stderr
    good = (proc.returncode == 1 and "Traceback" not in text2
            and "cc-مش-موجود-خالص" in text2)
    results.append(("RABAA_CC بيتقرا", good, text2.strip()[-160:]))
    return results


# ------------------------------------------- ٧) سير الاختبارات
def run_ci():
    results = []
    wf = os.path.join(ROOT, ".github", "workflows", "tests.yml")
    exists = os.path.isfile(wf)
    text = open(wf, encoding="utf-8").read() if exists else ""
    results.append(("ملف سير الاختبارات موجود", exists, wf))

    good = "ubuntu-latest" in text and "windows-latest" in text
    results.append(("لينكس وويندوز الاتنين", good, ""))

    good = "tests/run_tests.py" in text
    results.append(("بيشغّل الاختبارات", good, ""))

    good = ("mingw" in text or "gcc" in text) and "PYTHONUTF8" in text
    results.append(("بيثبّت مترجم C وبيظبط الترميز", good, ""))

    good = "secrets." not in text
    results.append(("مفيش أسرار مطلوبة", good, ""))

    good = "pip install ." in text and "rabaa --version" in text
    results.append(("بيتأكد من التثبيت بأمر واحد", good, ""))

    # سير أندرويد: بناء بمترجم الـNDK وتشغيل على محاكي، الاتنين في السير.
    android = os.path.join(ROOT, ".github", "workflows", "android.yml")
    atext = open(android, encoding="utf-8").read() if os.path.isfile(android) else ""
    low = atext.lower()
    good = "ndk" in low and "emulator" in low and "android_build.py" in low
    results.append(("سير أندرويد: NDK + تشغيل على محاكي", good, android))
    return results


GROUPS = {
    "crashes": run_crashes,
    "counter": run_counter,
    "depth": run_depth,
    "serve": run_serve,
    "version": run_version,
    "install": run_install,
    "ci": run_ci,
}


def main(argv):
    names = argv or list(GROUPS)
    results = []
    for name in names:
        if name not in GROUPS:
            sys.stderr.write("مجموعة مش معروفة: %s\n" % name)
            return 2
        results.extend(GROUPS[name]())
    passed = sum(1 for _, ok, _ in results if ok)
    width = max(len(n) for n, _, _ in results) if results else 10
    for name, ok, detail in results:
        print("%s  %-*s %s" % ("PASS" if ok else "FAIL", width, name,
                               detail if not ok else ""))
    print("المجموع: %d حالة، %d ناجح، %d فاشل" %
          (len(results), passed, len(results) - passed))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
