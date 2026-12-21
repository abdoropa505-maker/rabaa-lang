#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات المرحلة ٢: الوحدات، النصوص الكاملة، والأنواع الصريحة.

كل حالة برنامج صغير (ومعاه ملفات وحدات لو محتاج) وناتج متوقع بالحرف،
أو كلمات لازم تكون في رسالة الخطأ. القاعدة: أي حالة لازم تفشل لو الميزة
اتخربت أو اتغيّر معناها.

    python3 tests/phase2.py            (كل المجموعات)
    python3 tests/phase2.py modules    (مجموعة واحدة)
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

CASES = []


def ok(group, name, source, out, files=None):
    CASES.append({"group": group, "name": name, "source": source,
                  "out": out, "code": 0, "need": (), "files": files or {},
                  "forbid": ("Traceback",)})


def bad(group, name, source, need, files=None, code=1):
    CASES.append({"group": group, "name": name, "source": source,
                  "out": None, "code": code, "need": need, "files": files or {},
                  "forbid": ("Traceback",)})


# ------------------------------------------------------------------ الوحدات
HELPERS = """double: of value? number gives number
  return value? * 2
end
label! "مساعد"
"""

ok("modules", "وحدة من غير export بتصدّر كل حاجة", """use helpers
print call double with 4
print label!
""", "8\nمساعد\n", files={"helpers.rab": HELPERS})

ok("modules", "use for بيستورد الأسماء المطلوبة بس", """use helpers for double
print call double with 5
""", "10\n", files={"helpers.rab": HELPERS})

ok("modules", "use for بأكتر من اسم", """use helpers for double and label!
print call double with 3
print label!
""", "6\nمساعد\n", files={"helpers.rab": HELPERS})

EXPORTED = """export add_two and base!

add_two: of value? number gives number
  return value? + 2
end

secret: of value? number gives number
  return value? * 100
end

base! 10
"""

ok("modules", "export بيحدد المصدَّر", """use lib for add_two and base!
print call add_two with 1
print base!
""", "3\n10\n", files={"lib.rab": EXPORTED})

bad("modules", "الاسم اللي مش مصدَّر مينفعش يتستورد",
    """use lib for secret
print call secret with 1
""", ["مش بتصدّر", "secret"], files={"lib.rab": EXPORTED})

bad("modules", "export لاسم مش معرّف بيطلع رسالة واضحة", """use broken
print 1
""", ["مش معرّف", "ghost"], files={"broken.rab": """export ghost

real_one: of value? number gives number
  return value?
end
"""})

bad("modules", "وحدة مش موجودة", """use nothere
print 1
""", ["مش لاقي الوحدة", "nothere"])

bad("modules", "استيراد دائري", """use first_mod
print 1
""", ["دائري"], files={
    "first_mod.rab": """use second_mod
a: of value? number gives number
  return value?
end
""",
    "second_mod.rab": """use first_mod
b: of value? number gives number
  return value?
end
"""})

bad("modules", "نفس الاسم في وحدتين", """use one_mod
use two_mod
print 1
""", ["موجود في", "same_name"], files={
    "one_mod.rab": """same_name: of value? number gives number
  return value?
end
""",
    "two_mod.rab": """same_name: of value? number gives number
  return value? + 1
end
"""})

ok("modules", "مسار متداخل lib/math2", """use lib/math2
print call triple with 3
""", "9\n", files={"lib/math2.rab": """triple: of value? number gives number
  return value? * 3
end
"""})

ok("modules", "دالة الوحدة بتستخدم دالة تانية في نفس الوحدة", """use stack
print call quadruple with 2
""", "8\n", files={"stack.rab": """double_it: of value? number gives number
  return value? * 2
end

quadruple: of value? number gives number
  return call double_it with call double_it with value?
end
"""})

ok("modules", "متغير الوحدة بيتقرأ في البرنامج", """use config
print name!
print call limit with 5
""", "رباع\n15\n", files={"config.rab": """name! "رباع"
step! 3

limit: of value? number gives number
  return value? * step!
end
"""})

ok("modules", "نفس الوحدة مرتين بالأسماء الكاملة", """use helpers for double and label!
use helpers for double and label!
print call double with 1
print label!
""", "2\nمساعد\n", files={"helpers.rab": HELPERS})

bad("modules", "نفس الوحدة مرتين بأسماء ناقصة",
    """use helpers for double
use helpers for label!
print label!
""", ["اتستوردت قبل كده", "use helpers for"], files={"helpers.rab": HELPERS})

ok("modules", "الوحدة بتشتغل في المترجم كمان", """use helpers for double and label!
print call double with 6
print label!
""", "12\nمساعد\n", files={"helpers.rab": HELPERS})

# الـ REPL: use محتاجة ملف، والرسالة لازم تقول كده بوضوح
REPL_CASES = [
    ("use في الـ REPL بيشرح إنها محتاجة ملف", "use anything\nprint 1\n",
     ["محتاجة ملف برنامج"], ["Traceback"]),
]


# ------------------------------------------------------------------ النصوص
ok("strings", "trim بيشيل المسافات", """raw? "  نص  "
print "[" + (call trim with raw?) + "]"
""", "[نص]\n")

ok("strings", "replace بيبدّل كل التكرارات", """phrase? "a-b-c"
print call replace with phrase? and "-" and "+"
""", "a+b+c\n")

ok("strings", "starts_with و ends_with", """name? "rabaa.lang"
print call starts_with with name? and "rabaa"
print call ends_with with name? and ".lang"
print call starts_with with name? and "lang"
""", "true\ntrue\nfalse\n")

ok("strings", "index_of بيرجّع مكان الحرف", """word? "رباع"
print call index_of with word? and "ا"
print call index_of with word? and "ز"
""", "2\n-1\n")

ok("strings", "repeat بتكرر النص", """piece? "ab"
print call repeat with piece? and 3
print call repeat with piece? and 0
""", "ababab\n\n")

ok("strings", "lines بتقسم النص لسطور", """break! call chr with 10
block? "أول" + break! + "تاني" + break! + "تالت"
all? call lines with block?
print call count with all?
print take 1 from all?
""", "3\nتاني\n")

ok("strings", "each على النص بيمشي حرف حرف", """word? "رباع"
count_chars? 0
each letter? in word? do
  set count_chars? count_chars? + 1
end
print count_chars?
""", "4\n")

ok("strings", "each على النص بجمع الحروف", """word? "abc"
built? ""
each letter? in word? do
  set built? letter? + built?
end
print built?
""", "cba\n")

ok("strings", "each على النص بيمشي على الحروف العربية صح", """word? "مصري"
each letter? in word? do
  print letter?
end
""", "م\nص\nر\nي\n")

bad("strings", "trim على رقم", """print call trim with 5
""", ["trim", "text"])

bad("strings", "repeat بعدد سالب", """print call repeat with "a" and -1
""", ["repeat"])

bad("strings", "index_of على قائمة", """values? [1, 2]
print call index_of with values? and "1"
""", ["index_of", "text"])

# ------------------------------------------------------------------ الأنواع
ok("types", "list of number بتقبل أرقام", """items? list of number [1, 2, 3]
put 4 in items?
print items?
""", "[1, 2, 3, 4]\n")

ok("types", "take من list of number بترجّع رقم", """items? list of number [10, 20]
first? take 0 from items?
print first? + 5
""", "15\n")

ok("types", "list of text بتقبل نصوص", """names? list of text
put "أحمد" in names?
put "سارة" in names?
print names?
""", "[أحمد, سارة]\n")

bad("types", "put بنوع غلط", """items? list of number [1]
put "نص" in items?
""", ["مينفعش", "number", "text"])

bad("types", "قيمة ابتدائية بنوع غلط", """items? list of number [1, "a"]
""", ["العنصر", "text"])

bad("types", "set at بنوع غلط", """items? list of number [1, 2]
set "x" at 0 in items?
""", ["مينفعش", "text"])

bad("types", "insert بنوع غلط", """items? list of number [1, 2]
insert "x" at 1 in items?
""", ["insert"])

bad("types", "add لعنصر بنوع غلط", """items? list of number [1]
add "x" to items?
""", ["add"])

ok("types", "list of any بتاخد أي حاجة", """mixed? list of any
put 1 in mixed?
put "نص" in mixed?
put true in mixed?
print mixed?
""", "[1, نص, true]\n")

ok("types", "دالة بمعلمة list of number", """total: of numbers? list of number gives number
  total_value? 0
  each item? in numbers? do
    set total_value? total_value? + item?
  end
  return total_value?
end
print call total with [1, 2, 3]
""", "6\n")

ok("types", "دالة بترجّع list of text", """labels: of size? number gives list of text
  result? list of text
  each index? in from 1 to size? do
    put "بند" in result?
  end
  return result?
end
print call labels with 2
""", "[بند, بند]\n")

bad("types", "وسيط list فيه عنصر بنوع غلط", """total: of numbers? list of number gives number
  total_value? 0
  each item? in numbers? do
    set total_value? total_value? + item?
  end
  return total_value?
end
print call total with ["a"]
""", ["المعلمة", "list of number"])

ok("types", "قائمة عامة بتوافق list of number", """numbers? [1, 2, 3]
total: of values? list of number gives number
  total_value? 0
  each item? in values? do
    set total_value? total_value? + item?
  end
  return total_value?
end
print call total with numbers?
""", "6\n")

ok("types", "list of map", """rows? list of map
row? map
set "أحمد" at "name" in row?
put row? in rows?
print (call count with rows?)
""", "1\n")

# ------------------------------------------------------- نفس السلوك في C
PARITY_PROGRAMS = [
    ("strings", """phrase? "  a,b,c  "
clean? call trim with phrase?
print clean?
print call replace with clean? and "," and "|"
print call starts_with with clean? and "a"
print call ends_with with clean? and "c"
print call index_of with clean? and "b"
print call repeat with "xy" and 2
break! call chr with 10
parts? call lines with "one" + break! + "two"
print call count with parts?
print take 0 from parts?
"""),
    ("types", """items? list of number [3, 1, 2]
put 4 in items?
print items?
print (take 0 from items?) + 100
each item? in items? do
  print item?
end
words? list of text
put "أ" in words?
put "ب" in words?
print words?
"""),
    ("modules", """use helpers for double and label!
print call double with 7
print label!
word? "abc"
each letter? in word? do
  print letter?
end
"""),
]


def compare_with_compiler(name, source, files, tmp):
    """بيشغّل البرنامج بالمفسّر وبالمترجم ويقارن المخرَج وكود الخروج."""
    case_dir = os.path.join(tmp, "parity_" + name)
    os.makedirs(case_dir, exist_ok=True)
    for rel, content in files.items():
        path = os.path.join(case_dir, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
    src_path = os.path.join(case_dir, "main.lang")
    with open(src_path, "w", encoding="utf-8") as f:
        f.write(source)
    interp = subprocess.run([sys.executable, LANG, src_path],
                            capture_output=True, text=True)
    exe = os.path.join(case_dir, "bin")
    build = subprocess.run([sys.executable, LANG, "build", "--no-c",
                            "--out", exe, src_path],
                           capture_output=True, text=True)
    if build.returncode != 0:
        tail = (build.stderr.strip().splitlines() or [""])[-1]
        return (name, False, "البناء فشل: " + tail[:140])
    run = subprocess.run([built_exe(exe)], capture_output=True, text=True,
                         cwd=case_dir)
    if interp.returncode != 0:
        return (name, False, "المفسّر فشل: "
                + (interp.stdout + interp.stderr).strip()[:160])
    if run.stdout != interp.stdout:
        return (name, False, "المخرَج مختلف: مفسّر %r / مترجم %r"
                % (interp.stdout[:120], run.stdout[:120]))
    if run.returncode != interp.returncode:
        return (name, False, "كود الخروج: مفسّر %d / مترجم %d"
                % (interp.returncode, run.returncode))
    if "Traceback" in run.stderr or "Traceback" in interp.stderr:
        return (name, False, "فيه Traceback")
    return (name, True, "")



def compiler_skip():
    """سبب التخطي لو مفيش مترجم C، وإلا None.

    الاختبار اللي محتاج مترجم بيتخطى بسبب مطبوع، مش بيفشل بصمت.
    """
    cc = os.environ.get("RABAA_CC") or "cc"
    if shutil.which(cc) is None:
        return "مفيش مترجم C اسمه «%s» على الجهاز — الاختبار اتخطى" % cc
    return None

def run_parity():
    skip = compiler_skip()
    if skip:
        return [("المترجم (اتخطى)", True, skip)]
    tmp = tempfile.mkdtemp(prefix="rabaa_phase2_c_")
    results = []
    for name, source in PARITY_PROGRAMS:
        files = {"helpers.rab": HELPERS} if name == "modules" else {}
        results.append(compare_with_compiler(name, source, files, tmp))
    return results


def run_repl():
    results = []
    for name, stdin_text, need, forbid in REPL_CASES:
        proc = subprocess.run([sys.executable, LANG], input=stdin_text,
                              capture_output=True, text=True)
        text = proc.stdout + proc.stderr
        missing = [p for p in need if p not in text]
        good = not missing
        detail = ("ناقص: " + " / ".join(missing)) if missing else ""
        for word in forbid:
            if word in text:
                good = False
                detail = "فيه %s خام في الرسالة" % word
        results.append((name, good, detail))
    return results


def run_group(group):
    tmp = tempfile.mkdtemp(prefix="rabaa_phase2_")
    results = []
    for case in CASES:
        if case["group"] != group:
            continue
        case_dir = os.path.join(tmp, "case_%d" % len(results))
        os.makedirs(case_dir, exist_ok=True)
        for rel, content in case["files"].items():
            path = os.path.join(case_dir, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
        path = os.path.join(case_dir, "main.lang")
        with open(path, "w", encoding="utf-8") as f:
            f.write(case["source"])
        proc = subprocess.run([sys.executable, LANG, path],
                              capture_output=True, text=True, cwd=case_dir)
        text = proc.stdout + proc.stderr
        if case["out"] is not None:
            good = proc.returncode == case["code"] and proc.stdout == case["out"]
            detail = ""
            if not good:
                detail = "المتوقع %r والفعل %r (%s)" % (
                    case["out"], proc.stdout, text.strip()[:120])
        else:
            missing = [p for p in case["need"] if p not in text]
            good = proc.returncode == case["code"] and not missing
            detail = ("ناقص: " + " / ".join(missing)) if missing else (
                "كود الخروج %d" % proc.returncode)
        for word in case["forbid"]:
            if word in text:
                good = False
                detail = "فيه %s خام في الرسالة" % word
        results.append((case["name"], good, detail))
    if group == "modules":
        results.extend(run_repl())
    return results


def main(argv):
    groups = ["modules", "strings", "types", "compiled"]
    if argv:
        groups = [argv[0]]
    failed = 0
    total = 0
    for group in groups:
        cases = run_parity() if group == "compiled" else run_group(group)
        for name, good, detail in cases:
            total += 1
            if not good:
                failed += 1
                print("FAIL  %s — %s" % (name, detail))
    print("المجموع: %d حالة، %d ناجح، %d فاشل" % (total, total - failed, failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
