#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""البرنامج كأداة: وسايط من سطر الأوامر، كود خروج، وstderr.

نفس السلوك من المفسّر ومن الملف التنفيذي.

    python3 tests/cli.py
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


def write(tmp, name, source):
    path = os.path.join(tmp, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(source)
    return path


def interp(path, args, tmp):
    return subprocess.run([sys.executable, LANG, path] + args,
                          capture_output=True, text=True)


def compiled(exe, args):
    return subprocess.run([exe] + args, capture_output=True, text=True)


def main(argv):
    tmp = tempfile.mkdtemp(prefix="rabaa_cli_")
    results = []

    def check(name, ok, detail=""):
        results.append((name, ok, detail))

    args_src = write(tmp, "args.lang", "print call args\n")

    # ١) المفسّر: الوسايط بتوصل زي ما هي
    p = interp(args_src, ["a", "b"], tmp)
    check("المفسّر: وسايط البرنامج", p.returncode == 0 and p.stdout.strip() == "[a, b]",
          (p.stdout + p.stderr).strip()[:120])

    # ٢) من غير وسايط: قائمة فاضية
    p = interp(args_src, [], tmp)
    check("المفسّر: من غير وسايط", p.returncode == 0 and p.stdout.strip() == "[]",
          (p.stdout + p.stderr).strip()[:120])

    # ٣) الوسيط اللي فيه مسافة بيفضل وسيط واحد
    p = interp(args_src, ["نص فيه مسافة"], tmp)
    check("المفسّر: وسيط فيه مسافة",
          p.returncode == 0 and p.stdout.strip() == "[نص فيه مسافة]",
          (p.stdout + p.stderr).strip()[:120])

    # ٤) كود الخروج بيتحدد من البرنامج، واللي بعده ما بيتنفذش
    exit_src = write(tmp, "exit.lang", """print "قبل"
call exit with 3
print "بعد"
""")
    p = interp(exit_src, [], tmp)
    check("المفسّر: كود خروج 3 واللي بعده ما اتنفذش",
          p.returncode == 3 and p.stdout.strip() == "قبل",
          "خروج %d، stdout %r" % (p.returncode, p.stdout))

    # ٥) خروج بصفر
    zero_src = write(tmp, "zero.lang", 'call exit with 0\n')
    p = interp(zero_src, [], tmp)
    check("المفسّر: خروج بصفر", p.returncode == 0, "خروج %d" % p.returncode)

    # ٦) stderr منفصل عن stdout
    err_src = write(tmp, "err.lang", """print "على stdout"
call write_stderr with "على stderr"
""")
    p = interp(err_src, [], tmp)
    check("المفسّر: stderr منفصل",
          p.stdout.strip() == "على stdout" and p.stderr.strip() == "على stderr",
          "stdout %r، stderr %r" % (p.stdout, p.stderr))

    # ٧) الملف التنفيذي: نفس السلوك
    cc = os.environ.get("RABAA_CC") or "cc"
    if shutil.which(cc) is None:
        check("المترجم مش موجود — حالات الملف التنفيذي اتخطت", True, "")
    else:
        for name, src, args, want_out, want_err, want_code in (
            ("args", args_src, ["x", "y"], "[x, y]", "", 0),
            ("exit", exit_src, [], "قبل", "", 3),
            ("err", err_src, [], "على stdout", "على stderr", 0),
        ):
            exe = os.path.join(tmp, name + "_bin")
            build = subprocess.run([sys.executable, LANG, "build", "--no-c",
                                    "--out", exe, src],
                                   capture_output=True, text=True)
            if build.returncode != 0:
                check("الملف التنفيذي: %s" % name, False,
                      "البناء فشل: " + (build.stderr.strip().splitlines() or [""])[-1][:120])
                continue
            r = compiled(built_exe(exe), args)
            check("الملف التنفيذي: %s" % name,
                  r.stdout.strip() == want_out and r.stderr.strip() == want_err
                  and r.returncode == want_code,
                  "خروج %d، stdout %r، stderr %r"
                  % (r.returncode, r.stdout, r.stderr))

    width = max(len(n) for n, _, _ in results)
    for name, ok, detail in results:
        print("%s  %-*s %s" % ("PASS" if ok else "FAIL", width, name,
                               "" if ok else detail))
    passed = sum(1 for _, ok, _ in results if ok)
    print("المجموع: %d حالة، %d ناجح، %d فاشل"
          % (len(results), passed, len(results) - passed))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
