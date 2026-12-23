#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""لغات الكلمات المفتاحية: القواميس، والمرادفات العربية، والبنية القابلة للتوسع.

    python3 tests/keywords.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")
KEYWORDS = os.path.join(ROOT, "keywords")

sys.path.insert(0, ROOT)
import lang  # noqa: E402

from harness import built_exe  # noqa: E402

ENGLISH = """count? 3
if count? > 2 then
  print "big"
else
  print "small"
end
items? [1, 2, 3]
print call sum with items?
book? {"a": 1}
set 2 at "b" in book?
print call count with book?
"""

ARABIC = """عدد? 3
لو عدد? > 2 إذن
  اطبع "big"
وإلا
  اطبع "small"
نهاية
قائمة? [1, 2, 3]
اطبع call sum with قائمة?
كتاب? {"a": 1}
ضع 2 عند "b" في كتاب?
اطبع call count with كتاب?
"""

MIXED = """count? 3
لو count? > 2 إذن
  print "big"
وإلا
  اطبع "small"
نهاية
"""

# لغة وهمية: الكلمات مالهاش أي علاقة بأي لغة حقيقية. الغرض إثبات إن إضافة
# لغة = ملف JSON بس، من غير أي تعديل في المفسّر ولا المترجم.
FAKE = {
    "code": "xx",
    "name": "لغة وهمية",
    "keywords": {
        "print": "blah",
        "if": "zap",
        "then": "zop",
        "else": "zep",
        "end": "zup",
        "number": "numnum",
        "text": "textum",
        "truth": "truthum",
        "list": "listum",
        "map": "mapum",
        "any": "anyum",
        "each": "eech",
        "do": "doo",
        "while": "whyle",
        "try": "trye",
        "catch": "catchy",
        "gives": "giveth",
        "use": "useth",
        "export": "exporteth",
        "for": "foreth",
        "in": "inn",
        "from": "fromm",
        "to": "too",
        "with": "witth",
        "of": "off",
        "at": "att",
        "and": "andd",
        "or": "orr",
        "not": "nott",
        "set": "sett",
        "add": "addd",
        "put": "putt",
        "take": "takk",
        "call": "kall",
        "return": "returrn",
        "delete": "delette",
        "insert": "insertt",
        "pop": "popp",
        "true": "yesum",
        "false": "nosum",
    },
}

FAKE_PROGRAM = """thing? 3
zap thing? > 2 zop
  blah "big"
zep
  blah "small"
zup
blah kall textum with thing?
"""


def run_file(path, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    return subprocess.run([sys.executable, LANG, "run", path],
                          capture_output=True, text=True, env=e)


def build_and_run(path, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    exe = path + ".bin"
    build = subprocess.run([sys.executable, LANG, "build", "--no-c",
                            "--out", exe, path],
                           capture_output=True, text=True, env=e)
    if build.returncode != 0:
        return None, build
    return subprocess.run([built_exe(exe)], capture_output=True, text=True,
                          env=e), build


def main(argv):
    tmp = tempfile.mkdtemp(prefix="rabaa_kw_")
    results = []

    def case(name, ok, detail=""):
        results.append((name, ok, detail))

    def write(name, source):
        path = os.path.join(tmp, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(source)
        return path

    # ١) كل كلمة محجوزة ليها ترجمة في كل قاموس
    missing = []
    for name in sorted(os.listdir(KEYWORDS)):
        if not name.endswith(".json"):
            continue
        with open(os.path.join(KEYWORDS, name), encoding="utf-8") as f:
            data = json.load(f)
        words = set((data.get("keywords") or {}).keys())
        for word in sorted(set(lang.RESERVED) - words):
            missing.append("%s: %s" % (name, word))
    case("كل كلمة محجوزة عندها ترجمة في كل قاموس", not missing,
         "ناقص: " + ", ".join(missing[:6]))

    # ٢) برنامج إنجليزي وبرنامج عربي: نفس المخرَج بالحرف
    en = write("prog.lang", ENGLISH)
    ar = write("prog.ar.lang", ARABIC)
    a = run_file(en)
    b = run_file(ar)
    case("عربي = إنجليزي (المفسّر)",
         a.returncode == 0 and a.stdout == b.stdout,
         "إنجليزي %r / عربي %r" % (a.stdout, b.stdout))

    # ٣) المترجم: نفس الناتج للاتنين
    run_en, build_en = build_and_run(en)
    run_ar, build_ar = build_and_run(ar)
    if run_en is None or run_ar is None:
        case("عربي = إنجليزي (المترجم)", False,
             "البناء فشل: " + (build_en.stderr or build_ar.stderr).strip()[-120:])
    else:
        case("عربي = إنجليزي (المترجم)",
             run_en.stdout == run_ar.stdout == a.stdout,
             "مفسّر %r / مترجم إنجليزي %r / مترجم عربي %r"
             % (a.stdout, run_en.stdout, run_ar.stdout))

    # ٤) برنامج مخلوط
    mixed = write("mixed.lang", MIXED)
    m = run_file(mixed)
    run_m, build_m = build_and_run(mixed)
    case("المخلوط شغال (مفسّر = مترجم)",
         m.returncode == 0 and run_m is not None and run_m.stdout == m.stdout,
         "مفسّر %r / مترجم %r" % (m.stdout, run_m.stdout if run_m else "فشل"))

    # ٥) لغة جديدة بملف JSON بس، من غير أي كود
    fake_dir = os.path.join(tmp, "keywords")
    os.makedirs(fake_dir, exist_ok=True)
    for name in ("en.json", "ar.json"):
        shutil.copy(os.path.join(KEYWORDS, name), fake_dir)
    with open(os.path.join(fake_dir, "xx.json"), "w", encoding="utf-8") as f:
        json.dump(FAKE, f, ensure_ascii=False)
    env = {"RABAA_KEYWORDS_DIR": fake_dir}
    fake = write("fake.xx.lang", FAKE_PROGRAM)
    fr = run_file(fake, env)
    run_f, build_f = build_and_run(fake, env)
    case("لغة جديدة من ملف قاموس بس (مفسّر = مترجم)",
         fr.returncode == 0 and fr.stdout == "big\n3\n"
         and run_f is not None and run_f.stdout == fr.stdout,
         "مفسّر %r (خروج %d) / مترجم %r"
         % (fr.stdout, fr.returncode, run_f.stdout if run_f else "فشل"))

    # ٦) المنسّق: برنامج عربي بيفضل عربي وبيتنسّق صح
    messy = write("messy.ar.lang", 'عدد? 3\nلو عدد? > 2 إذن\nاطبع "كبير"\nنهاية\n')
    fmt = subprocess.run([sys.executable, LANG, "fmt", messy],
                         capture_output=True, text=True)
    case("المنسّق بيفهم العربي",
         fmt.returncode == 0 and '  اطبع "كبير"' in fmt.stdout,
         "مخرَج %r" % fmt.stdout)

    # ٧) كاش القواميس المتولّد مطابق لملفات JSON (سرعة بدء التشغيل)
    check = subprocess.run(
        [sys.executable, os.path.join(ROOT, "tools", "gen_keywords.py"), "--check"],
        capture_output=True, text=True)
    case("كاش القواميس مطابق لملفات JSON",
         check.returncode == 0, (check.stdout + check.stderr).strip()[:160])

    # ٨) التثبيت بـpip ما بيحطش مجلد keywords/، فالقواميس لازم تيجي من الكاش
    installed_tables, installed_merged = lang.load_keyword_tables(
        os.path.join(ROOT, "مجلد-مش-موجود"))
    case("القواميس بتشتغل من غير مجلد keywords (تثبيت pip)",
         "ar" in installed_tables
         and installed_merged.get("اطبع") == "print"
         and installed_merged.get("print") == "print",
         "الجداول: %s" % (sorted(installed_tables),))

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
