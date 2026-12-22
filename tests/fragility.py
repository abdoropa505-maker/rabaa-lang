#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""المتانة: باقي القسمة بالسالب، وحد عمق الاستدعاء في المترجم.

    python3 tests/fragility.py
"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")

from harness import built_exe  # noqa: E402

MOD = """print 7 % 3
print (0 - 7) % 3
print 7 % (0 - 3)
print (0 - 7) % (0 - 3)
print 7.5 % 2
print (0 - 7.5) % 2
"""

RECURSE = """countdown: of depth? number gives number
  if depth? <= 0 then
    return 0
  end
  return call countdown with depth? - 1
end
print call countdown with 100000
"""


def peak_rss_kb(exe):
    """أقصى ذاكرة استخدمها الملف التنفيذي، بالكيلو، ومخرَجه (لينكس بس)."""
    import time
    proc = subprocess.Popen([exe], stdout=subprocess.PIPE, text=True)
    peak = 0
    while proc.poll() is None:
        try:
            with open("/proc/%d/status" % proc.pid, encoding="utf-8") as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        peak = max(peak, int(line.split()[1]))
                        break
        except OSError:
            break
        time.sleep(0.01)
    out, _ = proc.communicate()
    return out, (peak or None)


def main(argv):
    tmp = tempfile.mkdtemp(prefix="rabaa_frag_")
    results = []

    def case(name, ok, detail=""):
        results.append((name, ok, detail))

    def write(name, source):
        path = os.path.join(tmp, name + ".lang")
        with open(path, "w", encoding="utf-8") as f:
            f.write(source)
        return path

    cc = os.environ.get("RABAA_CC") or "cc"
    have_cc = shutil.which(cc) is not None

    def interp(path, env=None):
        e = dict(os.environ)
        if env:
            e.update(env)
        return subprocess.run([sys.executable, LANG, "run", path],
                              capture_output=True, text=True, env=e)

    def compile_and_run(path, env=None):
        exe = os.path.join(tmp, "bin_" + os.path.basename(path))
        build = subprocess.run([sys.executable, LANG, "build", "--no-c",
                                "--out", exe, path],
                               capture_output=True, text=True)
        if build.returncode != 0:
            return None, build
        e = dict(os.environ)
        if env:
            e.update(env)
        return subprocess.run([built_exe(exe)], capture_output=True, text=True,
                              env=e), build

    # ١) باقي القسمة بالسالب: إشارة الناتج زي إشارة المقام (زي بايثون)
    mod_path = write("mod", MOD)
    a = interp(mod_path)
    case("باقي القسمة بالسالب: المفسّر",
         a.stdout == "1\n2\n-2\n-1\n1.5\n0.5\n",
         "مخرَج %r" % a.stdout)
    if have_cc:
        run, build = compile_and_run(mod_path)
        if run is None:
            case("باقي القسمة بالسالب: المترجم", False,
                 "البناء فشل: " + build.stderr.strip()[-120:])
        else:
            case("باقي القسمة بالسالب: المترجم", run.stdout == a.stdout,
                 "مفسّر %r / مترجم %r" % (a.stdout, run.stdout))
    else:
        case("باقي القسمة بالسالب: المترجم", True, "اتخطى — مفيش مترجم C")

    # ٢) حد عمق الاستدعاء: المترجم بيقف بنفس رسالة المفسّر
    deep = write("deep", RECURSE)
    env = {"RABAA_MAX_DEPTH": "50"}
    a = interp(deep, env)
    case("حد العمق: المفسّر بيقف",
         a.returncode != 0 and "عمق الاستدعاء عدّى الحد (50" in a.stderr,
         "خروج %d، خطأ %r" % (a.returncode, a.stderr[-140:]))
    if have_cc:
        run, build = compile_and_run(deep, env)
        if run is None:
            case("حد العمق: المترجم", False,
                 "البناء فشل: " + build.stderr.strip()[-120:])
        else:
            case("حد العمق: المترجم بيقف بنفس الرسالة",
                 run.returncode != 0 and run.stderr == a.stderr,
                 "مفسّر %r / مترجم %r" % (a.stderr[-160:], run.stderr[-160:]))
    else:
        case("حد العمق: المترجم بيقف بنفس الرسالة", True,
             "اتخطى — مفيش مترجم C")

    # ٣) العمق مش بيتسرّب: نداءات متتابعة أقل من الحد ما بتفشلش
    loop = write("loop", """add_one: of value? number gives number
  return value? + 1
end
total? 0
i? 0
while i? < 200 do
  total? call add_one with total?
  i? i? + 1
end
print total?
""")
    a = interp(loop, env)
    case("نداءات متتابعة: المفسّر", a.stdout == "200\n", "مخرَج %r" % a.stdout)
    if have_cc:
        run, build = compile_and_run(loop, env)
        if run is None:
            case("نداءات متتابعة: المترجم", False,
                 "البناء فشل: " + build.stderr.strip()[-120:])
        else:
            case("نداءات متتابعة: المترجم",
                 run.returncode == 0 and run.stdout == a.stdout,
                 "خروج %d، مفسّر %r / مترجم %r"
                 % (run.returncode, a.stdout, run.stdout))
    else:
        case("نداءات متتابعة: المترجم", True, "اتخطى — مفيش مترجم C")

    # ٤) تسريب الذاكرة في try/catch: حلقة خطأ متكررة ما بتزوّدش الذاكرة
    leak_src = """make_text: of rounds? number gives text
  try
    inside? call repeat with "abcdefghij" and 200
    other? call repeat with "klmnopqrst" and 200
    bad? (call count with inside?) / 0
    return inside?
  catch problem?
    return take "kind" from problem?
  end
end

count? 0
last? ""
while count? < 100000 do
  last? call make_text with count?
  count? count? + 1
end
print last?
"""
    leak = write("leak", leak_src)
    if have_cc and os.path.exists("/proc/self/status"):
        exe = os.path.join(tmp, "leak_bin")
        build = subprocess.run([sys.executable, LANG, "build", "--no-c",
                                "--out", exe, leak],
                               capture_output=True, text=True)
        if build.returncode != 0:
            case("تسريب try: الذاكرة مش بتزيد", False,
                 "البناء فشل: " + build.stderr.strip()[-120:])
        else:
            out, peak = peak_rss_kb(built_exe(exe))
            case("تسريب try: الذاكرة مش بتزيد",
                 out == "math\n" and peak is not None and peak < 60000,
                 "مخرَج %r، أقصى ذاكرة %s كيلو (الحد 60000)" % (out, peak))
    else:
        case("تسريب try: الذاكرة مش بتزيد", True,
             "اتخطى — محتاج مترجم C و/proc")

    width = max(len(n) for n, _, _ in results)
    failed = [r for r in results if not r[1]]
    for name, ok, detail in results:
        print("%s  %-*s" % ("PASS" if ok else "FAIL", width, name))
        if not ok:
            print("      السبب: %s" % detail)
    print("المجموع: %d حالة، %d ناجح، %d فاشل"
          % (len(results), len(results) - len(failed), len(failed)))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
