#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
اختبارات لغة النحو.

بيشغّل كل برامج examples/*.lang ويقارن الناتج بالملف المسجّل في
tests/expected/*.out، وبيتأكد إن برامج الأخطاء بتطلع الرسالة الصح،
وبيتأكد إن check و trace و rules شغالين.

    python3 tests/run_tests.py
    python3 tests/run_tests.py --record     (يسجّل الناتج الحالي كمرجع)
"""
import atexit
import os
import shutil
import subprocess
import tempfile
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")
EXAMPLES = os.path.join(ROOT, "examples")
EXPECTED = os.path.join(HERE, "expected")
ERRORS = os.path.join(HERE, "errors")

from harness import built_exe  # noqa: E402

# مجلد بناء مؤقت حقيقي. المسار "/tmp" كان مكتوب بالحرف، وهو مش موجود
# على ويندوز، فاختبارات المترجم كانت بتفشل من غير سبب ظاهر.
BUILD_DIR = tempfile.mkdtemp(prefix="rabaa_build_")
atexit.register(shutil.rmtree, BUILD_DIR, True)

# برامج الأخطاء: (الملف، الأمر، نصوص لازم تكون في الرسالة، كود الخروج)
ERROR_CASES = [
    ("e01_missing_marker.lang", "run", ["علامة إعراب", "السطر 2"], 1),
    ("e02_const_reassign.lang", "run", ["ثابت", "السطر 3"], 1),
    ("e03_missing_end.lang", "run", ["بلا end", "السطر 2"], 1),
    ("e04_type_mismatch.lang", "run", ["نوعه number", "السطر 3"], 1),
    ("e05_wrong_arity.lang", "run", ["بعتّلها 1", "السطر 5"], 1),
    ("e06_rule_violation.lang", "check", ["R2", "R3", "مخالفة"], 1),
    ("e07_type_mismatch.lang", "run", ["خطأ في الأنواع", "نوعها text", "السطر 3"], 1),
    ("e08_bad_argument.lang", "run", ["خطأ في الأنواع", "المعلمة", "السطر 5"], 1),
    ("e09_name_typo.lang", "run", ["لو كنت تقصد", "total"], 1),
    ("e10_missing_module.lang", "run", ["مش لاقي الوحدة"], 1),
    ("circular_a.lang", "run", ["استيراد دائري"], 1),
]


# برامج محتاجة إدخال من المستخدم
STDIN = {"16_input.lang": "أحمد\n7\n8\n"}


CC_NAME = os.environ.get("RABAA_CC") or "cc"
HAVE_COMPILER = shutil.which(CC_NAME) is not None
COMPILER_REASON = ("مفيش مترجم C اسمه «%s» على الجهاز — الاختبار اتخطى" % CC_NAME)


def run_lang(args, stdin_text=None):
    proc = subprocess.run([sys.executable, LANG] + args,
                          input=stdin_text if stdin_text is not None else "",
                          capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr



def group_detail(proc):
    """تفصيل نتيجة مجموعة: آخر سطر لو نجحت، وحالات الفشل نفسها لو فشلت.

    السطر الأخير لوحده بيقول "2 فاشل" من غير ما يقول أنهي حالتين، واللوج
    بيبقى محتاج قراءة كود عشان تعرف السبب.
    """
    lines = [ln for ln in proc.stdout.strip().splitlines() if ln.strip()]
    fails = [ln for ln in lines if ln.startswith("FAIL")]
    if fails:
        return " | ".join(fails[:3])
    return lines[-1] if lines else ""


def example_files():
    return sorted(f for f in os.listdir(EXAMPLES) if f.endswith(".lang"))


def record():
    os.makedirs(EXPECTED, exist_ok=True)
    for name in example_files():
        code, out, err = run_lang([os.path.join(EXAMPLES, name)],
                                  stdin_text=STDIN.get(name))
        if code != 0:
            sys.stderr.write("مش قادر أسجّل %s:\n%s\n" % (name, err))
            return 1
        with open(os.path.join(EXPECTED, name[:-5] + ".out"), "w",
                  encoding="utf-8") as f:
            f.write(out)
        print("سجّلت %s (%d سطر)" % (name, len(out.splitlines())))
    return 0


def main(argv):
    if "--record" in argv:
        return record()

    results = []

    skipped = []

    def add(name, ok, detail=""):
        results.append((name, ok, detail))

    def add_skip(name, reason):
        """اختبار محتاج حاجة مش على الجهاز: بيتحسب ناجح، وبيطبع السبب."""
        skipped.append((name, reason))
        results.append((name, True, ""))

    # 1) كل البرامج التجريبية بتشتغل والناتج مطابق للمسجّل
    for name in example_files():
        path = os.path.join(EXAMPLES, name)
        code, out, err = run_lang([path], stdin_text=STDIN.get(name))
        exp_path = os.path.join(EXPECTED, name[:-5] + ".out")
        if code != 0:
            add("تشغيل " + name, False, err.strip().splitlines()[-1] if err.strip() else "")
            continue
        if not os.path.exists(exp_path):
            add("تشغيل " + name, False, "مفيش ملف ناتج مسجّل")
            continue
        with open(exp_path, encoding="utf-8") as f:
            want = f.read()
        add("تشغيل " + name, out == want,
            "الناتج مختلف عن المسجّل" if out != want else "")

    # 2) check على كل البرامج التجريبية: صفر مخالفة
    for name in example_files():
        code, out, err = run_lang(["check", os.path.join(EXAMPLES, name)])
        ok = code == 0 and "0 مخالفة" in out
        add("فحص قواعد الدالة " + name, ok, (out.strip().splitlines() or [""])[-1] if not ok else "")

    # 3) عدّاد القواعد على برنامج كامل
    code, out, err = run_lang(["rules", os.path.join(EXAMPLES, "10_fizzbuzz.lang")])
    add("عدّاد القواعد (10_fizzbuzz)", code == 0 and "المجموع" in out,
        (out.strip().splitlines() or [""])[-1] if code != 0 else "")

    # 4) التتبع بيطبع كل جملة اتنفذت
    code, out, err = run_lang(["trace", os.path.join(EXAMPLES, "07_fibonacci.lang")])
    ok = (code == 0 and "[تتبع]" in err and "نهاية التنفيذ" in err
          and err.count("[تتبع] السطر") > 20)
    add("التتبع (07_fibonacci)", ok, "التتبع مش كامل" if not ok else "")

    # 5) برامج الأخطاء
    for name, cmd, phrases, want_code in ERROR_CASES:
        path = os.path.join(ERRORS, name)
        args = [path] if cmd == "run" else [cmd, path]
        code, out, err = run_lang(args)
        text = out + err
        missing = [p for p in phrases if p not in text]
        add("خطأ %s (%s)" % (name, cmd), code == want_code and not missing,
            "ناقص: " + " / ".join(missing) if missing else "كود الخروج %d" % code)

    # 6) --strict بيرفض التشغيل لو فيه مخالفة
    code, out, err = run_lang(["run", "--strict",
                               os.path.join(ERRORS, "e06_rule_violation.lang")])
    add("رفض --strict للمخالفات", code == 1 and "اتوقف" in err, "")

    # 7) explain: وصف شكلي
    code, out, err = run_lang(["explain", os.path.join(EXAMPLES, "07_fibonacci.lang")])
    ok = code == 0 and "وصف شكلي" in out and "خطوة خطوة" in out and "نية غير واضحة" in out
    add("explain (07_fibonacci)", ok, "")

    # 8) explain --prompt: برومبت جاهز للموديل
    code, out, err = run_lang(["explain", "--prompt", os.path.join(EXAMPLES, "08_average.lang")])
    ok = code == 0 and "[الكود]" in out and "[المطلوب منك]" in out
    add("explain --prompt (08_average)", ok, "")

    # 9) why: برومبت الخطأ
    code, out, err = run_lang(["why", os.path.join(ERRORS, "e04_type_mismatch.lang")])
    ok = code == 0 and "[الخطأ]" in out and "السطر 3" in out and "المطلوب منك" in out
    add("why على خطأ (e04)", ok, "")

    # 10) why على برنامج سليم
    code, out, err = run_lang(["why", os.path.join(EXAMPLES, "01_hello.lang")])
    add("why على برنامج سليم", code == 0 and "مفيش خطأ" in out, "")

    # 10ب) الأنواع: الفحص بيوقف التشغيل قبل أي سطر
    code, out, err = run_lang([os.path.join(ERRORS, "e07_type_mismatch.lang")])
    add("الأنواع بتمنع التشغيل", code == 1 and out == ""
        and "التشغيل اتوقف" in err, "فيه مخرج قبل الخطأ")

    # 10ج) الأنواع: فحص سليم على برنامج فيه أنواع صريحة
    code, out, err = run_lang(["check", os.path.join(EXAMPLES, "13_types.lang")])
    add("فحص الأنواع سليم (13_types)", code == 0 and "فحص الأنواع: سليم" in out, "")

    # 11) الواجهة البرمجية: استيراد lang.py واستخدامه من برنامج تاني
    api_script = (
        "import lang\n"
        "r = lang.run_source('total? 5\\nprint total? + 1\\n')\n"
        "a = lang.analyze_source('noisy: of value?\\n  print value?\\nend\\n')\n"
        "e = lang.explain_source('print 5\\n')\n"
        "w = lang.why_source('print x\\n')\n"
        "assert r['ok'] and r['output'] == '6\\n', r\n"
        "assert [v['rule'] for v in a['violations']] == ['R2', 'R3'], a\n"
        "assert e['text'].startswith('وصف شكلي'), e\n"
        "assert '[الخطأ]' in w['prompt'], w\n"
        "print('API-OK')\n"
    )
    proc = subprocess.run([sys.executable, "-c", api_script], cwd=ROOT,
                          capture_output=True, text=True)
    add("الواجهة البرمجية (import lang)", proc.returncode == 0 and "API-OK" in proc.stdout,
        (proc.stderr.strip().splitlines() or [""])[-1])

    # 12) خدمة serve: /health و /check و /run و /explain
    import socket
    import time
    import urllib.request
    import json as jsonlib
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    serve_token = "run-tests-key"
    server = subprocess.Popen([sys.executable, LANG, "serve", "--port", str(port),
                               "--token", serve_token],
                              cwd=ROOT, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True)
    serve_ok = False
    detail = "الخدمة ما ردتش"
    try:
        base = "http://127.0.0.1:%d" % port
        ready = False
        auth = {"X-Rabaa-Token": serve_token}
        for _ in range(40):
            try:
                req = urllib.request.Request(base + "/health", headers=auth)
                urllib.request.urlopen(req, timeout=1).read()
                ready = True
                break
            except Exception:
                time.sleep(0.15)
        if not ready:
            detail = "الخدمة ما اشتغلتش"
        else:
            def post(route, payload):
                headers = {"Content-Type": "application/json",
                           "X-Rabaa-Token": serve_token}
                req = urllib.request.Request(
                    base + route, data=jsonlib.dumps(payload).encode("utf-8"),
                    headers=headers, method="POST")
                try:
                    resp = urllib.request.urlopen(req, timeout=5)
                    return resp.status, jsonlib.loads(resp.read().decode("utf-8"))
                except urllib.error.HTTPError as e:
                    return e.code, jsonlib.loads(e.read().decode("utf-8"))

            s1, health = post("/check", {"code": "total? 5\nprint total?\n"})
            s2, run = post("/run", {"code": "total? 5\nprint total? + 1\n"})
            s3, bad = post("/run", {"code": "print missing?\n"})
            s4, expl = post("/explain", {"code": "print 5\n"})
            serve_ok = (s1 == 200 and health["ok"]
                        and s2 == 200 and run["output"] == "6\n"
                        and s3 == 422 and bad["error"]["line"] == 1
                        and s4 == 200 and expl["text"].startswith("وصف شكلي"))
            if not serve_ok:
                detail = "ردود الخدمة مش زي المتوقع: %s %s %s %s" % (s1, s2, s3, s4)
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
    add("خدمة serve (JSON)", serve_ok, detail)

    # 12ب) المترجم: كل الأمثلة بتتبني وبتطلع نفس الناتج المسجّل
    compiler_failures = []
    for name in example_files():
        src_path = os.path.join(EXAMPLES, name)
        exe = os.path.join(BUILD_DIR, "rabaa_bin_" + name[:-5])
        proc = subprocess.run([sys.executable, LANG, "build", "--no-c",
                               "--out", exe, src_path],
                              capture_output=True, text=True)
        if proc.returncode != 0:
            # رسالة المترجم نفسها لازم تبان، وإلا الفشل بيقول "build" وبس.
            said = (proc.stderr or proc.stdout or "").strip()
            last = (said.splitlines() or ["المترجم مطلعش رسالة"])[-1]
            compiler_failures.append("%s: build — %s" % (name, last[:160]))
            continue
        runp = subprocess.run([built_exe(exe)], input=STDIN.get(name, ""),
                              capture_output=True, text=True)
        with open(os.path.join(EXPECTED, name[:-5] + ".out"), encoding="utf-8") as f:
            want = f.read()
        if runp.stdout != want:
            # السبب لازم يبان: كود الخروج والمخرَج الفعلي، مش "output" وبس.
            compiler_failures.append(
                "%s: output (خروج %d، stderr %r، الفعل %r، المتوقع %r)"
                % (name, runp.returncode, runp.stderr.strip()[-100:],
                   runp.stdout[:100], want[:100]))
    if HAVE_COMPILER:
        add("المترجم: كل الأمثلة (%d)" % len(example_files()), not compiler_failures,
            ", ".join(compiler_failures[:4]))
    else:
        add_skip("المترجم: كل الأمثلة (%d)" % len(example_files()), COMPILER_REASON)

    # 12ج) المترجم بيرفض أخطاء الأنواع قبل ما يبني
    proc = subprocess.run([sys.executable, LANG, "build", "--out", os.path.join(BUILD_DIR, "rabaa_x"),
                           os.path.join(ERRORS, "e07_type_mismatch.lang")],
                          capture_output=True, text=True)
    if HAVE_COMPILER:
        add("المترجم بيرفض أخطاء الأنواع", proc.returncode == 1
            and "البناء اتوقف" in proc.stderr, proc.stderr[:80])
    else:
        add_skip("المترجم بيرفض أخطاء الأنواع", COMPILER_REASON)

    # 12د) رسائل الأخطاء: نفس المخرَج بالحرف من المفسّر ومن المترجم
    mismatch = []
    checked = 0
    for name in sorted(os.listdir(ERRORS)):
        if not name.endswith(".lang") or name == "e06_rule_violation.lang":
            continue
        path = os.path.join(ERRORS, name)
        code_i, out_i, err_i = run_lang([path])
        exe = os.path.join(BUILD_DIR, "rabaa_err_" + name[:-5])
        build = subprocess.run([sys.executable, LANG, "build", "--no-c",
                                "--out", exe, path],
                               capture_output=True, text=True)
        if build.returncode != 0:
            code_c, out_c, err_c = build.returncode, build.stdout, build.stderr
        else:
            runp = subprocess.run([built_exe(exe)], capture_output=True,
                                  text=True, input="")
            code_c, out_c, err_c = runp.returncode, runp.stdout, runp.stderr
        checked += 1

        def normalize(text):
            # سطر الحالة بيختلف بالكلمة بس: «التشغيل اتوقف» مقابل «البناء اتوقف»
            lines = text.splitlines()
            if lines and lines[0].startswith("فحص الأنواع:"):
                lines = lines[1:]
            return "\n".join(lines).strip()

        if (normalize(out_i + err_i) != normalize(out_c + err_c)
                or code_i != code_c):
            mismatch.append(name)
    if HAVE_COMPILER:
        add("رسائل الأخطاء: مفسّر = مترجم (%d برنامج)" % checked,
            not mismatch, ", ".join(mismatch[:3]))
    else:
        add_skip("رسائل الأخطاء: مفسّر = مترجم (%d برنامج)" % checked,
                 COMPILER_REASON)

    # 12هـ) REPL: سطر سطر، والحالة بتفضل
    repl_input = ("count? number 5\nset count? 10\nprint count? + 1\n2 + 3\n"
                  ".vars\n.quit\n")
    proc = subprocess.run([sys.executable, LANG], input=repl_input,
                          capture_output=True, text=True)
    ok = (proc.returncode == 0
          and "count = 5" in proc.stdout
          and "count = 10" in proc.stdout
          and "11" in proc.stdout
          and "  count = 10" in proc.stdout)
    add("REPL: تعريف وطباعة وحساب", ok, proc.stdout[-120:])

    # 12و) REPL: الأخطاء بتطلع مفصلة + .load
    repl_input = "print x\n.load examples/01_hello.lang\n.quit\n"
    proc = subprocess.run([sys.executable, LANG], input=repl_input,
                          capture_output=True, text=True)
    ok = ("علامة إعراب" in proc.stdout and "أهلاً بلغة النحو" in proc.stdout
          and "اتحمّل" in proc.stdout)
    add("REPL: خطأ مفصل + .load", ok, proc.stdout[-120:])

    # 12ز) المصحح: خطوة + متغيرات
    debug_input = "s\nv\ns\nv\nc\n"
    proc = subprocess.run([sys.executable, LANG, "debug",
                           os.path.join(EXAMPLES, "19_debug.lang")],
                          input=debug_input, capture_output=True, text=True)
    ok = (proc.returncode == 0 and "→ السطر 3" in proc.stdout
          and "total = 0" in proc.stdout and "index = 1" in proc.stdout
          and "خلص البرنامج" in proc.stdout)
    add("المصحح: خطوة ومتغيرات", ok, proc.stdout[-120:])

    # 12ح) المصحح: نقطة توقف + عرض الكود
    debug_input = "b 4\nc\nl\nq\n"
    proc = subprocess.run([sys.executable, LANG, "debug",
                           os.path.join(EXAMPLES, "19_debug.lang")],
                          input=debug_input, capture_output=True, text=True)
    ok = (proc.returncode == 0 and "نقطة توقف على السطر 4" in proc.stdout
          and "→ السطر 4" in proc.stdout and "خرجت من المصحح" in proc.stdout)
    add("المصحح: نقطة توقف", ok, proc.stdout[-120:])

    # 12ط) مدير الحزم: init → add → use → list → install
    project = os.path.join(tempfile.gettempdir(), "rabaa_pkg_test")
    if os.path.isdir(project):
        shutil.rmtree(project)
    package = os.path.join(project, "mathkit_src")
    os.makedirs(package)
    with open(os.path.join(package, "mathkit.rab"), "w", encoding="utf-8") as f:
        f.write("square: of value? number gives number\n"
                "  return value? * value?\n"
                "end\n")
    with open(os.path.join(package, "rabaa.json"), "w", encoding="utf-8") as f:
        f.write('{"name": "mathkit", "version": "1.2.0", "packages": {}}')
    project_dir = os.path.join(project, "app")
    os.makedirs(project_dir)

    def pkg(*args):
        return subprocess.run([sys.executable, LANG, "pkg"] + list(args),
                              cwd=project_dir, capture_output=True, text=True)

    pkg("init", "app")
    pkg("add", "mathkit", "--from", package)
    with open(os.path.join(project_dir, "main.lang"), "w", encoding="utf-8") as f:
        f.write("use mathkit\n\nprint call square with 9\n")
    ran = subprocess.run([sys.executable, LANG, "main.lang"],
                         cwd=project_dir, capture_output=True, text=True)
    listed = pkg("list")
    ok = (ran.stdout.strip() == "81" and "mathkit" in listed.stdout
          and "مركّبة" in listed.stdout)
    shutil.rmtree(os.path.join(project_dir, "rabaa_modules"))
    installed = pkg("install")
    ran_again = subprocess.run([sys.executable, LANG, "main.lang"],
                               cwd=project_dir, capture_output=True, text=True)
    ok = ok and "اتركّبت" in installed.stdout and ran_again.stdout.strip() == "81"
    add("مدير الحزم: add/use/list/install", ok, ran.stdout[-80:])

    # 13ب) الأرقام: صحيح ٦٤ بت أو عشري، والمفسّر والمترجم لازم يطلعوا نفس النص
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "numbers.py")],
        capture_output=True, text=True)
    add("الأرقام: مفسّر = مترجم", proc.returncode == 0, group_detail(proc))

    # 13ج) البرنامج كأداة: وسايط، كود خروج، stderr — في المفسّر والملف التنفيذي
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "cli.py")],
        capture_output=True, text=True)
    add("سطر الأوامر: وسايط وخروج وstderr", proc.returncode == 0,
        group_detail(proc))

    # 13ج-٢) التأكيدات وأمر test
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "checks.py")],
        capture_output=True, text=True)
    add("تأكيدات: rabaa test وكود الخروج", proc.returncode == 0,
        group_detail(proc))

    # 13ج-٣) المتانة: باقي القسمة بالسالب وحد العمق في المترجم
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "fragility.py")],
        capture_output=True, text=True)
    add("المتانة: باقي القسمة وحد العمق", proc.returncode == 0,
        group_detail(proc))

    # 13ج-٤) لغات الكلمات: القواميس والمرادفات العربية
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "keywords.py")],
        capture_output=True, text=True)
    add("لغات الكلمات: عربي وإنجليزي ومخلوط", proc.returncode == 0,
        group_detail(proc))

    # 13د) التوثيق: المرجع متولّد من الكود، وأمثلة صفحة البداية شغالة
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "docs.py")],
        capture_output=True, text=True)
    add("التوثيق مطابق للكود", proc.returncode == 0, group_detail(proc))

    # 13هـ) أنواع السجلات: مفسّر = مترجم
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "records.py")],
        capture_output=True, text=True)
    add("السجلات: مفسّر = مترجم", proc.returncode == 0, group_detail(proc))

    # 14) ميزات 0.11.0 و 0.12.0: القوائم والقاموس والنصوص والمترجم
    for group, label in (("lists", "تعديل القوائم"), ("maps", "القاموس"),
                         ("texts", "دوال النصوص"),
                         ("files", "الملفات بمقبض"),
                         ("net", "الشبكة"),
                         ("https", "الشبكة المؤمّنة"),
                         ("limits", "الحدود والحماية"),
                         ("c_call", "نداء مكتبات C"),
                         ("compiled", "المترجم مع الميزات"),
                         ("compiled_maps", "القاموس في المترجم")):
        proc = subprocess.run(
            [sys.executable, os.path.join(HERE, "features.py"), group],
            capture_output=True, text=True)
        last = group_detail(proc)
        add("ميزات 0.11: %s" % label, proc.returncode == 0, last)

    # 15) المرحلة ١: else if، المكتبة القياسية، معالجة الأخطاء
    for group, label in (("elseif", "else if"), ("stdlib", "المكتبة القياسية"),
                         ("safe", "معالجة الأخطاء"),
                         ("compiled", "المترجم مع المرحلة ١")):
        proc = subprocess.run(
            [sys.executable, os.path.join(HERE, "phase1.py"), group],
            capture_output=True, text=True)
        last = group_detail(proc)
        add("مرحلة ١: %s" % label, proc.returncode == 0, last)

    # 16) المرحلة ٢: الوحدات، النصوص الكاملة، الأنواع الصريحة
    for group, label in (("modules", "الوحدات"), ("strings", "النصوص الكاملة"),
                         ("types", "الأنواع الصريحة"),
                         ("compiled", "المترجم مع المرحلة ٢")):
        proc = subprocess.run(
            [sys.executable, os.path.join(HERE, "phase2.py"), group],
            capture_output=True, text=True)
        last = group_detail(proc)
        add("مرحلة ٢: %s" % label, proc.returncode == 0, last)

    # 17) المرحلة ٣: الإعراب الكامل
    for group, label in (("nominal", "الإعراب: الجمل الاسمية"),
                         ("verbal", "الإعراب: الجمل الفعلية"),
                         ("hard", "الإعراب: الحالات الصعبة"),
                         ("unsupported", "الإعراب: مش مدعومة والواجهة")):
        proc = subprocess.run(
            [sys.executable, os.path.join(HERE, "phase3.py"), group],
            capture_output=True, text=True)
        last = group_detail(proc)
        add("مرحلة ٣: %s" % label, proc.returncode == 0, last)

    # 18) الحماية من الحلقة اللانهائية، المنسّق، والأخطاء
    for group, label in (("loops", "الحماية من الحلقة اللانهائية"),
                         ("fmt", "المنسّق"),
                         ("errors", "العمود واقتراح التصحيح")):
        proc = subprocess.run(
            [sys.executable, os.path.join(HERE, "phase4.py"), group],
            capture_output=True, text=True)
        last = group_detail(proc)
        add("0.16: %s" % label, proc.returncode == 0, last)

    # 19) المحرر: التلوين والإكمال والفحص والتنسيق
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "editor.py")],
        capture_output=True, text=True)
    last = group_detail(proc)
    add("0.17: المحرر (editor.html)", proc.returncode == 0, last)

    # 19ب) المصحح: الأوامر ونقاط التوقف
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "debugger.py")],
        capture_output=True, text=True)
    last = group_detail(proc)
    add("0.21: المصحح (debug)", proc.returncode == 0, last)

    # 19ج) موضع الخطأ: السطر والعمود
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "diagnostics.py")],
        capture_output=True, text=True)
    last = group_detail(proc)
    add("0.21: السطر والعمود في الرسائل", proc.returncode == 0, last)

    # 19د) بناء AddressSanitizer: أخطاء الذاكرة في الكود المولَّد بتعدّي
    # محليًا وبتظهر على glibc أحدث، فبنبني ونجرّي تحت ASan على لينكس.
    if sys.platform.startswith("linux"):
        proc = subprocess.run(
            [sys.executable, os.path.join(HERE, "sanitize.py")],
            capture_output=True, text=True)
        last = group_detail(proc)
        add("0.21: بناء AddressSanitizer", proc.returncode == 0, last)

    # 19هـ) الخدمة في وضع المحرر: same-origin والمفتاح و/check
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "serve_editor.py")],
        capture_output=True, text=True)
    last = group_detail(proc)
    add("0.23: serve --editor", proc.returncode == 0, last)

    # 19و) الملعب وصفحة الإطلاق: نفس الأصل، والملعب بيشغّل الكود فعلًا
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "playground.py")],
        capture_output=True, text=True)
    add("0.24: الملعب وصفحة الإطلاق", proc.returncode == 0,
        group_detail(proc))

    # 19ز) الصفحة على السحابة: المفسّر بيشتغل في متصفح حقيقي (Pyodide)
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "web.py")],
        capture_output=True, text=True)
    add("0.28: المفسّر في المتصفح", proc.returncode == 0,
        group_detail(proc))

    # 19ح) العربية أول-class: كل كلمة عربية ليها برنامج كامل
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "arabic.py")],
        capture_output=True, text=True)
    add("0.29: العربية أول-class", proc.returncode == 0,
        group_detail(proc))

    # 20) الطريق لـ ١.٠: الأعطال، العدّاد، العمق، الخدمة، الإصدار
    for group, label in (("crashes", "أعطال بترجع رسالة لغة"),
                         ("counter", "عدّاد لفات واحد"),
                         ("depth", "عمق الاستدعاء"),
                         ("serve", "الخدمة المحلية مقفولة"),
                         ("version", "رقم إصدار واحد"),
                         ("install", "التثبيت بأمر واحد"),
                         ("ci", "سير الاختبارات"),):
        proc = subprocess.run(
            [sys.executable, os.path.join(HERE, "phase5.py"), group],
            capture_output=True, text=True)
        last = group_detail(proc)
        add("١.٠: %s" % label, proc.returncode == 0, last)

    # 13) الملف مش موجود
    code, out, err = run_lang(["run", "/tmp/ملف-مش-موجود.lang"])
    add("ملف مش موجود", code == 1 and "مش قادر أقرأ الملف" in err, "")

    # التقرير
    width = max(len(n) for n, _, _ in results)
    passed = 0
    print("=" * (width + 12))
    for name, ok, detail in results:
        print("%s  %-*s %s" % ("PASS" if ok else "FAIL", width, name,
                               detail if not ok else ""))
        passed += 1 if ok else 0
    print("=" * (width + 12))
    print("المجموع: %d اختبار، %d ناجح، %d فاشل" %
          (len(results), passed, len(results) - passed))
    if skipped:
        print("متخطى: %d اختبار (السبب مطبوع فوق)" % len(skipped))
        for name, reason in skipped:
            print("  - %s: %s" % (name, reason))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
