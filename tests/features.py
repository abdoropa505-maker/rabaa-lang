#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات ميزات 0.11.0: تعديل القوائم، القاموس، ودوال النصوص.

كل حالة: برنامج صغير، والناتج المتوقع بالحرف، وكود الخروج.
حالات الأخطاء بتتأكد إن الرسالة فيها السطر والسبب والإصلاح،
وإن مفيش traceback بايثون خام.

    python3 tests/features.py            (كل المجموعات)
    python3 tests/features.py lists      (مجموعة واحدة)
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")

CASES = []


def ok(group, name, source, out):
    """حالة نجاح: الناتج لازم يطابق بالحرف، وكود الخروج 0."""
    CASES.append({"group": group, "name": name, "source": source,
                  "out": out, "code": 0, "need": (), "forbid": ("Traceback",)})


def bad(group, name, source, need, code=1):
    """حالة خطأ: كود الخروج المتوقع، وكلمات لازم تكون في الرسالة."""
    CASES.append({"group": group, "name": name, "source": source,
                  "out": None, "code": code, "need": need,
                  "forbid": ("Traceback",)})


# ---------------------------------------------------------------- القوائم
ok("lists", "إسناد لأول عنصر", """items? [1, 2, 3]
set 9 at 0 in items?
print items?
""", "[9, 2, 3]\n")

ok("lists", "إسناد لآخر عنصر بالسالب", """items? [1, 2, 3]
set 9 at -1 in items?
print items?
""", "[1, 2, 9]\n")

ok("lists", "إسناد بموضع محسوب", """items? [1, 2, 3]
spot? (call count with items?) - 2
set 7 at spot? in items?
print items?
""", "[1, 7, 3]\n")

ok("lists", "حذف من النص", """items? ["a", "b", "c", "d"]
delete 1 from items?
print items?
""", "[a, c, d]\n")

ok("lists", "حذف آخر عنصر", """items? ["a", "b", "c"]
delete -1 from items?
print items?
""", "[a, b]\n")

ok("lists", "حذف أول عنصر", """items? ["a", "b", "c"]
delete 0 from items?
print items?
""", "[b, c]\n")

ok("lists", "إدراج في النص", """items? [1, 3]
insert 2 at 1 in items?
print items?
""", "[1, 2, 3]\n")

ok("lists", "إدراج في الأول", """items? [2, 3]
insert 1 at 0 in items?
print items?
""", "[1, 2, 3]\n")

ok("lists", "إدراج في الآخر بموضع الطول", """items? [1, 2]
insert 3 at 2 in items?
print items?
""", "[1, 2, 3]\n")

ok("lists", "إدراج قبل الآخر بالسالب", """items? [1, 2, 3]
insert 9 at -1 in items?
print items?
""", "[1, 2, 9, 3]\n")

ok("lists", "pop بيرجّع ويشيل", """items? [1, 2, 3]
last? pop 2 from items?
print last?
print items?
""", "3\n[1, 2]\n")

ok("lists", "pop من الآخر بالسالب", """items? [1, 2, 3]
last? pop -1 from items?
print last?
print items?
""", "3\n[1, 2]\n")

ok("lists", "pop كجملة من غير تخزين", """items? [1, 2]
pop 0 from items?
print items?
""", "[2]\n")

ok("lists", "قائمة واحدة: إسناد وحذف", """one? [5]
set 7 at 0 in one?
print one?
delete 0 from one?
print one?
print call count with one?
""", "[7]\n[]\n0\n")

ok("lists", "إدراج في قائمة فاضية", """items? list
insert 5 at 0 in items?
print items?
""", "[5]\n")

ok("lists", "ستاك: إضافة وسحب من الآخر", """stack? list
put 1 in stack?
put 2 in stack?
top? pop -1 from stack?
print top?
print stack?
""", "2\n[1]\n")

ok("lists", "طابور: إضافة وسحب من الأول", """queue? list
put "أحمد" in queue?
put "سارة" in queue?
first? pop 0 from queue?
print first?
print queue?
""", "أحمد\n[سارة]\n")

ok("lists", "تعديل صف جوه مصفوفة", """matrix? [[1, 2], [3, 4]]
row? take 0 from matrix?
set 9 at 1 in row?
print matrix?
""", "[[1, 9], [3, 4]]\n")

ok("lists", "ترتيب في مكانه", """numbers? [5, 3, 9, 1]
size? call count with numbers?
outer? 0
while outer? < size? do
  inner? 0
  while inner? < (size? - outer?) - 1 do
    left? take inner? from numbers?
    right? take (inner? + 1) from numbers?
    if left? > right? then
      set right? at inner? in numbers?
      set left? at (inner? + 1) in numbers?
    end
    add 1 to inner?
  end
  add 1 to outer?
end
print numbers?
""", "[1, 3, 5, 9]\n")

ok("lists", "take بالسالب على قائمة", """items? [10, 20, 30]
print take -1 from items?
print take -3 from items?
""", "30\n10\n")

bad("lists", "إسناد بره القائمة", """items? [1, 2, 3]
set 5 at 9 in items?
""", ["خطأ وقت التنفيذ", "السطر 2", "الموضع 9 بره القائمة اللي طولها 3",
      "المتوقع: موضع من -3 إلى 2", "الإصلاح:"])

bad("lists", "إسناد في قائمة فاضية", """empty? list
set 5 at 0 in empty?
""", ["فاضية", "قائمة فيها عنصر واحد على الأقل", "الإصلاح:"])

bad("lists", "حذف بره القائمة", """items? [1, 2]
delete 5 from items?
""", ["الموضع 5 بره القائمة اللي طولها 2", "الإصلاح:"])

bad("lists", "pop من قائمة فاضية", """empty? list
print pop 0 from empty?
""", ["فاضية", "الإصلاح:"])

bad("lists", "إدراج بره القائمة", """items? [1]
insert 9 at 9 in items?
""", ["الموضع 9 بره القائمة اللي طولها 1", "بيضيف في آخر القائمة"])

bad("lists", "إسناد بموضع نصي", """items? [1, 2]
set 5 at "صفر" in items?
""", ["خطأ في الأنواع", "موضع القائمة لازم يكون رقمًا", "اللي لقاه: text"])

bad("lists", "إسناد لثابت", """items! [1, 2]
set 5 at 0 in items!
""", ["ثابت", "غيّر العلامة إلى ?"])

bad("lists", "إسناد لاسم نوعه رقم", """total? 5
set 9 at 0 in total?
""", ["set على عنصر بتحتاج قائمة", "نوعه number"])

bad("lists", "إسناد جوه نص", """word? "abc"
set "X" at 0 in word?
""", ["النص مش بيتعدّل", "substring"])

bad("lists", "إسناد لاسم مش معرّف", """set 5 at 0 in missing?
""", ["مش معرّف قبل set", "الإصلاح:"])

bad("lists", "take من قائمة فاضية", """empty? list
print take 0 from empty?
""", ["فاضية", "قائمة فيها عنصر واحد على الأقل"])

bad("lists", "take بموضع نصي", """items? [1]
print take "صفر" from items?
""", ["خطأ في الأنواع", "موضع take لازم يكون رقم"])

# ---------------------------------------------------------------- القاموس
ok("maps", "قاموس حرفي وطباعته", """ages? {"ali": 30, "sara": 25}
print ages?
""", '{"ali": 30, "sara": 25}\n')

ok("maps", "قاموس فاضي", """ages? map
print ages?
print call count with ages?
""", "{}\n0\n")

ok("maps", "كتابة مفتاح جديد", """ages? {"ali": 30}
set 40 at "omar" in ages?
print ages?
""", '{"ali": 30, "omar": 40}\n')

ok("maps", "تغيير مفتاح موجود", """ages? {"ali": 30}
set 31 at "ali" in ages?
print ages?
""", '{"ali": 31}\n')

ok("maps", "قراءة مفتاح", """ages? {"ali": 30}
print take "ali" from ages?
""", "30\n")

ok("maps", "التأكد من وجود مفتاح", """ages? {"ali": 30}
print "ali" in ages?
print "nour" in ages?
""", "true\nfalse\n")

ok("maps", "حذف مفتاح", """ages? {"ali": 30, "sara": 25}
delete "ali" from ages?
print ages?
""", '{"sara": 25}\n')

ok("maps", "pop مفتاح بيرجّع قيمته", """ages? {"ali": 30, "sara": 25}
value? pop "sara" from ages?
print value?
print ages?
""", '25\n{"ali": 30}\n')

ok("maps", "ترتيب المفاتيح", """ages? {"ali": 30, "sara": 25}
set 40 at "omar" in ages?
print call keys with ages?
""", "[ali, sara, omar]\n")

ok("maps", "قيم من أنواع مختلفة", """mixed? {"n": 1, "s": "x", "b": true}
print mixed?
""", '{"n": 1, "s": x, "b": true}\n')

ok("maps", "مفاتيح عربية", """names? {"اسم": "عبدالرحمن"}
print take "اسم" from names?
print "اسم" in names?
""", "عبدالرحمن\ntrue\n")

ok("maps", "قيمة القاموس قائمة", """groups? {"a": [1, 2]}
print groups?
print call count with (take "a" from groups?)
""", '{"a": [1, 2]}\n2\n')

ok("maps", "عدّ الكلمات", """tally? map
words? ["the", "cat", "the"]
each word? in words? do
  if word? in tally? then
    set (take word? from tally?) + 1 at word? in tally?
  else
    set 1 at word? in tally?
  end
end
print tally?
print take "the" from tally?
print take "cat" from tally?
""", '{"the": 2, "cat": 1}\n2\n1\n')

ok("maps", "قاموس فاضي: keys و count", """empty? map
print call keys with empty?
print call count with empty?
""", "[]\n0\n")

bad("maps", "قراءة مفتاح مش موجود", """ages? {"ali": 30}
print take "nour" from ages?
""", ["المفتاح «nour» مش موجود", "قاموس «ages»", 'اتأكد الأول: "nour" in ages?'])

bad("maps", "حذف مفتاح مش موجود", """ages? {"ali": 30}
delete "nour" from ages?
""", ["المفتاح «nour» مش موجود", "الإصلاح:"])

bad("maps", "pop مفتاح مش موجود", """ages? {"ali": 30}
print pop "nour" from ages?
""", ["المفتاح «nour» مش موجود", "الإصلاح:"])

bad("maps", "كتابة بمفتاح رقم", """ages? {"ali": 30}
set 5 at 1 in ages?
""", ["خطأ في الأنواع", "مفتاح القاموس لازم يكون نصًا", "اللي لقاه: number"])

bad("maps", "insert على قاموس", """ages? {"ali": 30}
insert 5 at "x" in ages?
""", ["insert بتحط في قائمة", "قاموس", 'set <قيمة> at "key" in ages?'])

bad("maps", "put على قاموس", """ages? {"ali": 30}
put 5 in ages?
""", ["put بتضيف في آخر قائمة", "قاموس"])

bad("maps", "keys على قائمة", """items? [1]
print call keys with items?
""", ["وسيط «keys» بياخد map", "اللي لقاه: list"])

bad("maps", "مفتاح مكرر في القاموس الحرفي", """ages? {"ali": 30, "ali": 40}
""", ["المفتاح «ali» مكرر", "مفتاح واحد لكل قيمة"])

bad("maps", "مفتاح مش نص في القاموس الحرفي", """ages? {ali: 30}
""", ["مفتاح القاموس لازم يكون نصًا بين علامتي تنصيص"])

bad("maps", "in بمفتاح رقم", """ages? {"ali": 30}
print 1 in ages?
""", ["خطأ في الأنواع", "مفتاح القاموس لازم يكون نصًا"])

bad("maps", "قراءة مفتاح من قائمة", """items? [1]
print take "a" from items?
""", ["خطأ في الأنواع", "موضع take لازم يكون رقم"])

bad("maps", "each على قاموس", """ages? {"ali": 30}
each key? in ages? do
  print key?
end
""", ["each بتلف على قائمة", "call keys with"])

# ---------------------------------------------------------------- النصوص
ok("texts", "حرف بالأول", """word? "Rabaa"
print take 0 from word?
""", "R\n")

ok("texts", "حرف بالآخر بالسالب", """word? "Rabaa"
print take -1 from word?
""", "a\n")

ok("texts", "حرف في نص عربي", """word? "مرحبا"
print take 1 from word?
print take -1 from word?
print call count with word?
""", "ر\nا\n5\n")

ok("texts", "substring من النص للنص", """word? "Rabaa"
print call substring with word? and 1 and 3
""", "aba\n")

ok("texts", "substring للنص كله", """word? "Rabaa"
print call substring with word? and 0 and 4
""", "Rabaa\n")

ok("texts", "substring بالسالب", """word? "Rabaa"
print call substring with word? and -3 and -1
""", "baa\n")

ok("texts", "substring حرف واحد", """word? "Rabaa"
print call substring with word? and 2 and 2
""", "b\n")

ok("texts", "substring على نص عربي", """word? "مرحبا"
print call substring with word? and 1 and 3
""", "رحب\n")

ok("texts", "upper و lower", """word? "Rabaa"
print call upper with word?
print call lower with word?
""", "RABAA\nrabaa\n")

ok("texts", "upper و lower على العربي", """word? "مرحبا"
print call upper with word?
print call lower with word?
""", "مرحبا\nمرحبا\n")

ok("texts", "ord و chr", """print call ord with "R"
print call chr with 82
print call chr with 1605
""", "82\nR\nم\n")

ok("texts", "ord و chr على العربي", """letter? "م"
print call ord with letter?
print call chr with (call ord with letter?)
""", "1605\nم\n")

ok("texts", "first حرف = substring", """word? "Rabaa"
print (take 0 from word?) == (call substring with word? and 0 and 0)
""", "true\n")

ok("texts", "نص فاضي: count صفر", """empty? ""
print call count with empty?
""", "0\n")

ok("texts", "تجميع نص من حروف", """word? "abc"
first? take 0 from word?
last? take -1 from word?
print last? + (call substring with word? and 1 and 1) + first?
""", "cba\n")

bad("texts", "حرف من نص فاضي", """empty? ""
print take 0 from empty?
""", ["النص «empty» فاضي", "نص فيه حرف واحد على الأقل"])

bad("texts", "حرف بره النص", """word? "abc"
print take 5 from word?
""", ["الموضع 5 بره النص اللي طوله 3 حرف", "موضع من -3 إلى 2"])

bad("texts", "substring بره النص", """word? "abc"
print call substring with word? and 1 and 5
""", ["الموضع 5 بره النص اللي طوله 3 حرف", "الإصلاح:"])

bad("texts", "substring مقلوب", """word? "abc"
print call substring with word? and 2 and 1
""", ["بداية المقطع (2) بعد نهايته (1)", "بداية أصغر من النهاية"])

bad("texts", "ord على أكتر من حرف", """print call ord with "ab"
""", ["ord بتحتاج حرف واحد بالظبط", "نص طوله حرف واحد"])

bad("texts", "ord على نص فاضي", """print call ord with ""
""", ["ord بتحتاج حرف واحد بالظبط", "طوله 0 حرف"])

bad("texts", "chr بره النطاق", """print call chr with 1114112
""", ["مش حرف في يونيكود", "الإصلاح:"])

bad("texts", "chr برقم عشري", """print call chr with 65.5
""", ["chr بتحتاج رقمًا صحيحًا", "رقم صحيح مثل 65"])

bad("texts", "upper على رقم", """print call upper with 5
""", ["خطأ في الأنواع", "وسيط «upper» بياخد text"])

bad("texts", "substring ببداية نصية", """word? "abc"
print call substring with word? and "صفر" and 1
""", ["خطأ في الأنواع", "وسيط «substring» بياخد number"])

bad("texts", "take من رقم", """print take 0 from 5
""", ["خطأ في الأنواع", "take بتحتاج قائمة أو نصًا أو قاموسًا"])


# ---------------------------------------------------------------- المترجم
def run_source(source, path):
    with open(path, "w", encoding="utf-8") as f:
        f.write(source)
    return subprocess.run([sys.executable, LANG, path], capture_output=True,
                          text=True)


def compiled_cases():
    """المترجم لـC: نفس الناتج في القوائم والنصوص، ورسالة واضحة للقاموس."""
    results = []
    tmp = tempfile.mkdtemp(prefix="rabaa_features_")

    list_src = """items? [5, 3, 9, 1]
set 7 at 1 in items?
insert 2 at 0 in items?
delete -1 from items?
print items?
print pop 1 from items?
print items?
"""
    text_src = """word? "Rabaa"
print take 0 from word?
print take -1 from word?
print call substring with word? and 1 and 3
print call upper with word?
print call lower with word?
print call ord with "R"
print call chr with 82
"""

    for name, src in (("lists", list_src), ("texts", text_src)):
        src_path = os.path.join(tmp, name + ".lang")
        with open(src_path, "w", encoding="utf-8") as f:
            f.write(src)
        interp = subprocess.run([sys.executable, LANG, src_path],
                                capture_output=True, text=True)
        exe = os.path.join(tmp, name + "_bin")
        build = subprocess.run([sys.executable, LANG, "build", "--no-c",
                                "--out", exe, src_path],
                               capture_output=True, text=True)
        if build.returncode != 0:
            results.append((name + ": بناء", False, build.stderr.strip()[:120]))
            continue
        run = subprocess.run([exe], capture_output=True, text=True)
        results.append((name + ": مفسّر = مترجم",
                        run.stdout == interp.stdout and run.returncode == 0,
                        "الناتج مختلف" if run.stdout != interp.stdout else ""))

    map_src = """ages? {"ali": 30}
print take "ali" from ages?
"""
    path = os.path.join(tmp, "map.lang")
    with open(path, "w", encoding="utf-8") as f:
        f.write(map_src)
    build = subprocess.run([sys.executable, LANG, "build", "--no-c",
                            "--out", os.path.join(tmp, "map_bin"), path],
                           capture_output=True, text=True)
    ok_map = (build.returncode == 1 and "مش بيدعم القاموس" in build.stderr
              and "المفسّر" in build.stderr)
    results.append(("القاموس: رسالة بناء واضحة", ok_map, build.stderr.strip()[:120]))
    return results


def run_group(group):
    tmp = tempfile.mkdtemp(prefix="rabaa_feat_")
    results = []
    for case in CASES:
        if case["group"] != group:
            continue
        path = os.path.join(tmp, "case.lang")
        proc = run_source(case["source"], path)
        text = proc.stdout + proc.stderr
        if case["out"] is not None:
            good = proc.returncode == case["code"] and proc.stdout == case["out"]
            detail = ""
            if not good:
                detail = "المتوقع %r والفعل %r" % (case["out"], proc.stdout)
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
    if group == "compiled":
        results.extend(compiled_cases())
    return results


def main(argv):
    groups = ["lists", "maps", "texts", "compiled"]
    if argv:
        groups = [argv[0]]
    failed = 0
    total = 0
    for group in groups:
        results = run_group(group)
        for name, good, detail in results:
            total += 1
            if not good:
                failed += 1
                print("FAIL  %s — %s" % (name, detail))
    print("المجموع: %d حالة، %d ناجح، %d فاشل" % (total, total - failed, failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
