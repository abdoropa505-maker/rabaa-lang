#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات المرحلة ١: else if، المكتبة القياسية، ومعالجة الأخطاء.

كل حالة برنامج صغير وناتج متوقع بالحرف (أو كلمات لازم تكون في رسالة الخطأ).
القاعدة: أي حالة لازم تفشل لو الميزة اتخربت أو اتغيّر معناها.

    python3 tests/phase1.py            (كل المجموعات)
    python3 tests/phase1.py stdlib     (مجموعة واحدة)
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


def ok(group, name, source, out):
    CASES.append({"group": group, "name": name, "source": source,
                  "out": out, "code": 0, "need": (), "forbid": ("Traceback",)})


def bad(group, name, source, need, code=1):
    CASES.append({"group": group, "name": name, "source": source,
                  "out": None, "code": code, "need": need,
                  "forbid": ("Traceback",)})


# ---------------------------------------------------------------- else if
ok("elseif", "سلسلة elif بتوصل للفرع التاني", """score? 75
if score? >= 90 then
  print "امتياز"
elif score? >= 80 then
  print "جيد جدًا"
elif score? >= 70 then
  print "جيد"
else
  print "ضعيف"
end
""", "جيد\n")

ok("elseif", "else if من غير تعشيش", """score? 95
if score? >= 90 then
  print "امتياز"
else if score? >= 80 then
  print "جيد جدًا"
else
  print "ضعيف"
end
""", "امتياز\n")

ok("elseif", "سلسلة من غير else ومفيش تطابق", """score? 10
if score? >= 90 then
  print "امتياز"
elif score? >= 80 then
  print "جيد"
end
print "خلص"
""", "خلص\n")

ok("elseif", "elif جوه دالة", """grade: of mark? number gives text
  if mark? >= 50 then
    if mark? >= 90 then
      return "A"
    elif mark? >= 75 then
      return "B"
    else
      return "C"
    end
  else
    return "F"
  end
end

print call grade with 91
print call grade with 80
print call grade with 60
print call grade with 10
""", "A\nB\nC\nF\n")

ok("elseif", "else if متداخل جوه فرع", """count? 3
if count? > 0 then
  if count? > 2 then
    print "كبير"
  else if count? > 1 then
    print "وسط"
  else
    print "صغير"
  end
else
  print "صفر"
end
""", "كبير\n")

ok("elseif", "أول شرط صح بس", """count? 1
if count? == 1 then
  print "واحد"
elif count? == 1 then
  print "تاني"
end
""", "واحد\n")

bad("elseif", "elif برة if", """print "x"
elif true then
  print 1
end
""", ["elif", "من غير جملة تفتحها", "السطر 2"])

bad("elseif", "elif بعد else", """if true then
  print 1
else
  print 2
elif true then
  print 3
end
""", ["elif", "من غير جملة تفتحها"])

bad("elseif", "else if من غير end", """if true then
  print 1
else if true then
  print 2
""", ["بلا end"])


# ---------------------------------------------------------------- ترتيب وتقريب
ok("stdlib", "sort أرقام", """numbers? [5, 3, 9, 1]
print call sort with numbers?
print numbers?
""", "[1, 3, 5, 9]\n[5, 3, 9, 1]\n")

ok("stdlib", "sort نصوص عربية", """names? ["سارة", "علي", "بدر"]
print call sort with names?
""", "[بدر, سارة, علي]\n")

ok("stdlib", "sort قائمة فاضية", """empty? list
print call sort with empty?
print call count with empty?
""", "[]\n0\n")

ok("stdlib", "sort_desc و reverse", """numbers? [5, 3, 9, 1]
print call sort_desc with numbers?
print call reverse with numbers?
""", "[9, 5, 3, 1]\n[1, 9, 3, 5]\n")

ok("stdlib", "min و max", """numbers? [5, 3, 9, 1]
print call min with numbers?
print call max with numbers?
words? ["ب", "أ", "ج"]
print call min with words?
""", "1\n9\nأ\n")

ok("stdlib", "ترتيب بعد حساب", """values? [3, 1, 2]
biggest? call max with values?
sorted? call sort with values?
print biggest?
print sorted?
print take -1 from sorted?
""", "3\n[1, 2, 3]\n3\n")

bad("stdlib", "sort على قائمة مختلطة", """mixed? [1, "a"]
print call sort with mixed?
""", ["sort بتحتاج قائمة كلها من نفس النوع", "number", "text"])

bad("stdlib", "sort على رقم", """print call sort with 5
""", ["خطأ في الأنواع", "sort"])

bad("stdlib", "min على قائمة فاضية", """print call min with []
""", ["min على قائمة فاضية", "الإصلاح:"])

ok("stdlib", "round نص من الصفر", """print call round with 2.5
print call round with -2.5
print call round with 2.4
print call round with -2.4
print call round with 7
""", "3\n-3\n2\n-2\n7\n")

ok("stdlib", "floor و ceil بالسالب", """print call floor with 2.9
print call floor with -2.1
print call ceil with 2.1
print call ceil with -2.9
""", "2\n-3\n3\n-2\n")

ok("stdlib", "abs", """print call abs with -7
print call abs with 7
print call abs with -2.5
""", "7\n7\n2.5\n")

bad("stdlib", "round على نص", """print call round with "2.5"
""", ["خطأ في الأنواع", "round"])


# ---------------------------------------------------------------- وقت وتاريخ
ok("stdlib", "date_text UTC لنقطة معروفة", """print call date_text with 0
print call date_text with 1700000000
print call date_text with 86400
""", "1970-01-01 00:00:00\n2023-11-14 22:13:20\n1970-01-02 00:00:00\n")

ok("stdlib", "now رقم كبير معقول", """stamp? call now
print stamp? > 1700000000
print stamp? < 4102444800
""", "true\ntrue\n")

ok("stdlib", "today و clock شكلهم صح", """day? call today
time_now? call clock
print call count with day?
print call count with time_now?
print call substring with day? and 4 and 4
print call substring with time_now? and 2 and 2
""", "10\n8\n-\n:\n")

bad("stdlib", "date_text برقم غريب", """print call date_text with -999999999999
""", ["date_text بتحتاج ثواني معقولة", "الإصلاح:"])


# ---------------------------------------------------------------- JSON
ok("stdlib", "json_text لقاموس وقائمة", """print call json_text with {"a": 1, "b": [1, 2], "c": "نص"}
print call json_text with [1, "x", true]
print call json_text with 5
print call json_text with "سلام"
""", '{"a": 1, "b": [1, 2], "c": "نص"}\n[1, "x", true]\n5\n"سلام"\n')

ok("stdlib", "json_text بيرتب المفاتيح بترتيبها", """print call json_text with {"b": 1, "a": 2}
""", '{"b": 1, "a": 2}\n')

ok("stdlib", "json_parse لقاموس", """data? call json_parse with "{\\"name\\": \\"علي\\", \\"age\\": 30}"
print call count with data?
print take "name" from data?
print take "age" from data?
print "age" in data?
""", '2\nعلي\n30\ntrue\n')

ok("stdlib", "json_parse لقائمة وأرقام", """items? call json_parse with "[1, 2.5, 3]"
print items?
print call count with items?
print take 1 from items?
""", "[1, 2.5, 3]\n3\n2.5\n")

ok("stdlib", "json_parse لقيم منطقية و null", """flags? call json_parse with "[true, false, null]"
print take 0 from flags?
print take 1 from flags?
print take 2 from flags?
""", "true\nfalse\nلا شيء\n")

ok("stdlib", "دورة كاملة: نص ← قيمة ← نص", """original? {"name": "سارة", "tags": ["a", "b"], "ok": true}
text_json? call json_text with original?
back? call json_parse with text_json?
print back? == original?
print take "name" from back?
""", 'true\nسارة\n')

bad("stdlib", "json_parse لنص مش JSON", """print call json_parse with "{bad}"
""", ["مش JSON سليم", "الإصلاح:"])

bad("stdlib", "json_parse لرقم", """print call json_parse with 5
""", ["خطأ في الأنواع", "json_parse"])


# ---------------------------------------------------------------- ملفات
ok("stdlib", "write ثم append ثم read_lines", """path? "%(TMP)s/lines.txt"
call write_file with path? and "أول\\nثاني\\n"
call append_file with path? and "ثالث\\n"
lines? call read_lines with path?
print lines?
print call count with lines?
print call join with lines? and " | "
""", "[أول, ثاني, ثالث]\n3\nأول | ثاني | ثالث\n")

ok("stdlib", "read_lines على ملف سطر واحد", """path? "%(TMP)s/one.txt"
call write_file with path? and "سطر"
lines? call read_lines with path?
print call count with lines?
print take 0 from lines?
""", "1\nسطر\n")

bad("stdlib", "append_file على مسار مش موجود", """call append_file with "%(TMP)s/مش/موجود/x.txt" and "س"
""", ["مش قادر أضيف على الملف", "الإصلاح:"])

bad("stdlib", "read_lines على ملف مش موجود", """print call read_lines with "%(TMP)s/مش/موجود.txt"
""", ["مش قادر أقرأ الملف", "file_exists"])


# ---------------------------------------------------------------- أمان
bad("safe", "split بفاصل فاضي", """print call split with "abc" and ""
""", ["split بفاصل فاضي ملهاش معنى", "المتوقع:", "الإصلاح:"])

ok("safe", "قائمة جواها نفسها بتتطبع من غير ما تعلّق", """items? list
put items? in items?
print items?
print "خلص"
""", "[...]\nخلص\n")

ok("safe", "قاموس جواه نفسه", """box? map
set box? at "self" in box?
print box?
print "خلص"
""", '{"self": ...}\nخلص\n')

ok("safe", "try بيمسك خطأ split ويكمّل", """try
  print call split with "abc" and ""
catch problem?
  print take "kind" from problem?
  print take "message" from problem?
end
print "بعد المحاولة"
""", "error\nsplit بفاصل فاضي ملهاش معنى.\nبعد المحاولة\n")

ok("safe", "try بيمسك قسمة على صفر", """try
  print 10 / 0
catch problem?
  print take "kind" from problem?
  print take "message" from problem?
end
print "تمام"
""", "math\nقسمة على صفر.\nتمام\n")

ok("safe", "try بيمسك JSON غلط", """try
  bad? call json_parse with "{oops}"
catch problem?
  print "فشل"
end
print call count with [1, 2]
""", "فشل\n2\n")

bad("safe", "البرنامج بيقف عند السطر الغلط", """print "قبل"
print call split with "abc" and ""
print "بعد"
""", ["السطر 2", "split بفاصل فاضي", "قبل"])


# ---------------------------------------------------------------- المترجم
PARITY_PROGRAMS = [
    ("elseif_chain", """score? 75
if score? >= 90 then
  print "امتياز"
elif score? >= 80 then
  print "جيد جدًا"
elif score? >= 70 then
  print "جيد"
else
  print "ضعيف"
end
if score? > 100 then
  print "مستحيل"
else if score? > 70 then
  print "نجح"
else
  print "رسب"
end
"""),
    ("stdlib_sort", """numbers? [5, 3, 9, 1, 3]
print call sort with numbers?
print call sort_desc with numbers?
print call reverse with numbers?
print call min with numbers?
print call max with numbers?
names? ["سارة", "علي", "بدر"]
print call sort with names?
print numbers?
"""),
    ("stdlib_round", """values? [2.5, -2.5, 2.4, -2.4, 7]
each value? in values? do
  print call round with value?
end
print call floor with -2.1
print call ceil with -2.9
print call abs with -2.5
"""),
    ("stdlib_dates", """print call date_text with 0
print call date_text with 1700000000
print call date_text with 86400
"""),
    ("stdlib_json", """original? {"name": "سارة", "tags": ["a", "b"], "ok": true, "n": 2.5}
text_json? call json_text with original?
print text_json?
back? call json_parse with text_json?
print back? == original?
print take "name" from back?
print call count with (take "tags" from back?)
print call json_text with [1, "x", true]
"""),
    ("stdlib_files", """path? "%(TMP)s/parity.txt"
call write_file with path? and "أول\\nثاني\\n"
call append_file with path? and "ثالث\\n"
lines? call read_lines with path?
print lines?
print call count with lines?
print call join with lines? and " | "
"""),
    ("safe_cycle", """items? list
put items? in items?
print items?
box? map
set box? at "self" in box?
print box?
"""),
    ("safe_try", """try
  print call split with "abc" and ""
catch problem?
  print problem?
end
try
  print call json_parse with "{oops}"
catch problem?
  print "فشل"
end
print "خلص"
"""),
    ("safe_error_exit", """print "قبل"
print call split with "abc" and ""
print "بعد"
"""),
]


def compare_with_compiler(name, source, tmp):
    """بيشغّل البرنامج بالمفسّر وبالمترجم ويقارن المخرَج وكود الخروج.

    البرامج اللي فيها وقت حالي (now/today/clock) مش بتتحط هنا لأن الرقم
    بيتغيّر بين التشغيلين.
    """
    src_path = os.path.join(tmp, name + ".lang")
    with open(src_path, "w", encoding="utf-8") as f:
        f.write(source)
    env = dict(os.environ, RABAA_FILE_ROOT=tmp)
    interp = subprocess.run([sys.executable, LANG, src_path],
                            capture_output=True, text=True, env=env)
    exe = os.path.join(tmp, name + "_bin")
    build = subprocess.run([sys.executable, LANG, "build", "--no-c",
                            "--out", exe, src_path],
                           capture_output=True, text=True)
    if build.returncode != 0:
        tail = (build.stderr.strip().splitlines() or [""])[-1]
        return (name, False, "البناء فشل: " + tail[:140])
    run = subprocess.run([built_exe(exe)], capture_output=True, text=True,
                         env=env)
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
    tmp = tempfile.mkdtemp(prefix="rabaa_phase1_c_")
    results = []
    for name, source in PARITY_PROGRAMS:
        results.append(compare_with_compiler(
            name, source.replace("%(TMP)s", tmp.replace("\\", "/")), tmp))
    return results


def run_group(group):
    tmp = tempfile.mkdtemp(prefix="rabaa_phase1_")
    results = []
    for case in CASES:
        if case["group"] != group:
            continue
        source = case["source"].replace("%(TMP)s", tmp.replace("\\", "/"))
        path = os.path.join(tmp, "case.lang")
        with open(path, "w", encoding="utf-8") as f:
            f.write(source)
        env = dict(os.environ, RABAA_FILE_ROOT=tmp)
        proc = subprocess.run([sys.executable, LANG, path],
                              capture_output=True, text=True, env=env)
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
    return results


def main(argv):
    groups = ["elseif", "stdlib", "safe", "compiled"]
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
