#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بيولّد مرجع اللغة من الكود نفسه.

القوائم (الدوال المدمجة وأنواع وسايطها، الكلمات المحجوزة) بتتقرا من lang.py،
فلو حد زوّد دالة ونسي التوثيق، اختبار tests/docs.py بيفشل. الشرح المكتوب
للدوال (عربي/إنجليزي) موجود هنا في الجدول، والاختبار بيتأكد إن كل دالة
مدمجة ليها شرح.

    python3 tools/gen_docs.py          # يكتب docs/reference.*.md
    python3 tools/gen_docs.py --check  # يتأكد إن الملفات مطابقة للكود
"""
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import lang  # noqa: E402

DOCS = os.path.join(ROOT, "docs")

# شرح كل دالة مدمجة: (عربي، إنجليزي)
BUILTIN_DOCS = {
    "count": ("الطول: عناصر قائمة أو حروف نص أو مفاتيح قاموس",
              "Length: list items, text characters, or map keys"),
    "text": ("تحويل أي قيمة لنص", "Convert any value to text"),
    "number": ("تحويل نص أو رقم إلى رقم", "Convert text or a number to a number"),
    "read_file": ("قراءة ملف كله كنص", "Read a whole file as text"),
    "write_file": ("كتابة نص في ملف (بيستبدل اللي فيه)",
                   "Write text to a file (replaces it)"),
    "read_line": ("سطر واحد من الإدخال", "One line from standard input"),
    "file_exists": ("هل الملف موجود؟", "Does the file exist?"),
    "open_file": ("فتح ملف وإرجاع رقم مقبض (read أو write أو append)",
                  "Open a file and return a handle number (read, write, append)"),
    "read_from": ("قراءة عدد حروف من ملف مفتوح (نص فاضي في آخر الملف)",
                  "Read a number of characters from an open file (empty text at end)"),
    "write_to": ("كتابة نص في ملف مفتوح", "Write text to an open file"),
    "close_file": ("إغلاق ملف مفتوح", "Close an open file"),
    "http_get": ("طلب GET على http:// وإرجاع نص الرد (من غير TLS)",
                 "HTTP GET over http:// returning the response body (no TLS)"),
    "https_get": ("طلب GET على https:// مع TLS وإرجاع نص الرد",
                  "HTTPS GET over https:// with TLS, returning the response body"),
    "call_c": ("نداء دالة من مكتبة C: المكتبة، اسم الدالة، التوقيع، وقائمة الوسايط",
               "Call a C library function: library, symbol, signature, args"),
    "split": ("تقسيم نص بفاصل إلى قائمة", "Split text by a separator into a list"),
    "join": ("تجميع قائمة نصوص بفاصل", "Join a list of texts with a separator"),
    "substring": ("مقطع من نص بين موضعين (شامل الطرفين)",
                  "Substring between two positions (inclusive)"),
    "ord": ("رقم الحرف في يونيكود", "Unicode code point of a character"),
    "chr": ("الحرف اللي رقمه كذا", "The character for a code point"),
    "upper": ("حروف كبيرة", "Uppercase"),
    "lower": ("حروف صغيرة", "Lowercase"),
    "keys": ("مفاتيح القاموس بترتيبها", "Map keys in order"),
    "sort": ("نسخة مرتبة تصاعديًا", "Sorted copy, ascending"),
    "sort_desc": ("نسخة مرتبة تنازليًا", "Sorted copy, descending"),
    "reverse": ("نسخة بالعكس", "Reversed copy"),
    "round": ("أقرب عدد صحيح (النص من الصفر)", "Nearest integer (half away from zero)"),
    "floor": ("تحت: أكبر عدد صحيح أصغر من القيمة",
              "Floor: largest integer not greater than the value"),
    "ceil": ("فوق: أصغر عدد صحيح أكبر من القيمة",
             "Ceiling: smallest integer not less than the value"),
    "abs": ("القيمة المطلقة", "Absolute value"),
    "min": ("أصغر عنصر في قائمة", "Smallest item in a list"),
    "max": ("أكبر عنصر في قائمة", "Largest item in a list"),
    "now": ("ثواني من 1970 (UTC)", "Seconds since 1970 (UTC)"),
    "today": ("تاريخ UTC بصيغة YYYY-MM-DD", "UTC date as YYYY-MM-DD"),
    "clock": ("ساعة UTC بصيغة HH:MM:SS", "UTC time as HH:MM:SS"),
    "date_text": ("تاريخ ووقت مقروءين من الثواني", "Readable date and time from seconds"),
    "json_parse": ("قيمة اللغة من نص JSON", "Language value from JSON text"),
    "json_text": ("نص JSON من قيمة (بترتيب الإدخال)", "JSON text from a value"),
    "append_file": ("زيادة نص في آخر ملف", "Append text to a file"),
    "read_lines": ("سطور ملف كقائمة", "File lines as a list"),
    "trim": ("شيل المسافات من الطرفين", "Trim whitespace from both ends"),
    "replace": ("استبدال كل تكرار لنص بنص تاني", "Replace every occurrence of a text"),
    "starts_with": ("هل النص بيبدأ بكذا؟", "Does the text start with this?"),
    "ends_with": ("هل النص بينتهي بكذا؟", "Does the text end with this?"),
    "index_of": ("أول موضع لنص جوه نص", "First position of a text inside another"),
    "repeat": ("تكرار نص عدد مرات", "Repeat a text a number of times"),
    "lines": ("تقسيم نص لسطور", "Split text into lines"),
    "sqrt": ("الجذر التربيعي (رقم غير سالب)", "Square root (non-negative)"),
    "pow": ("أساس مرفوع لأس", "Base raised to a power"),
    "sum": ("مجموع قائمة أرقام", "Sum of a list of numbers"),
    "slice": ("مقطع من قائمة (بداية وعدد)", "Part of a list (start and count)"),
    "sign": ("إشارة الرقم: -1 أو 0 أو 1", "Sign of a number: -1, 0 or 1"),
    "args": ("وسايط البرنامج بعد اسم الملف", "Program arguments after the file name"),
    "exit": ("يوقف البرنامج بكود خروج", "Stop the program with an exit code"),
    "check": ("تأكيد: بيوقف البرنامج لو الشرط مش صح",
              "Assertion: stop the program when the condition is false"),
    "write_stderr": ("كتابة على stderr بدل stdout", "Write to stderr instead of stdout"),
}

# الأوامر: (الأمر، عربي، إنجليزي)
COMMANDS = [
    ("./rabaa", "يفتح REPL: سطر سطر", "Open the REPL, one line at a time"),
    ("rabaa FILE", "يشغّل برنامج", "Run a program"),
    ("rabaa run --strict FILE", "يشغّل ويرفض مخالفات قواعد الدالة",
     "Run and reject function-rule violations"),
    ("rabaa check FILE", "فحص نحو وأنواع من غير تشغيل", "Check syntax and types without running"),
    ("rabaa trace FILE", "يشغّل ويطبع كل جملة اتنفذت", "Run and print every statement executed"),
    ("rabaa rules FILE", "عدّاد قواعد الدالة", "Function-rule counts"),
    ("rabaa explain FILE", "وصف شكلي للمقصود", "Structural description of the program"),
    ("rabaa why FILE", "برومبت جاهز لتفسير خطأ", "Ready prompt to explain an error"),
    ("rabaa debug FILE", "مصحح: خطوة خطوة ونقاط توقف", "Debugger: step by step and breakpoints"),
    ("rabaa fmt FILE", "منسّق الكود", "Format the code"),
    ("rabaa pkg ...", "مدير الحزم المحلي", "Local package manager"),
    ("rabaa build FILE", "يترجم لـ C ويبني ملف تنفيذي", "Compile to C and build an executable"),
    ("rabaa serve", "خدمة JSON محلية", "Local JSON service"),
]


def type_word(tname, english):
    if tname == "any":
        return "أي قيمة" if not english else "any value"
    if not english:
        return {"number": "رقم", "text": "نص", "truth": "منطقي",
                "list": "قائمة", "map": "قاموس", "nothing": "لا شيء"}.get(tname, tname)
    return tname


def builtin_rows(english):
    rows = []
    # الأسماء الكانونية بس: الأسماء العربية بقت أسماء بديلة لنفس الدالة
    for name in sorted(lang.BUILTIN_ARABIC):
        args, ret = lang.BUILTIN_SIGS[name]
        ar, en = BUILTIN_DOCS.get(name, ("—", "—"))
        arabic_name = lang.BUILTIN_ARABIC[name]
        if english:
            args_text = ", ".join(type_word(a, True) for a in args) or "—"
            rows.append("| `%s` | %s | %s | %s |"
                        % (name, args_text, type_word(ret, True), en))
        else:
            args_text = "، ".join(type_word(a, False) for a in args) or "—"
            rows.append("| `%s` / `%s` | %s | %s | %s |"
                        % (name, arabic_name, args_text,
                           type_word(ret, False), ar))
    return rows


def render(english):
    lines = []
    if english:
        lines.append("# Rabaa reference")
        lines.append("")
        lines.append("> Generated from the code by `tools/gen_docs.py`.")
        lines.append("> Do not edit by hand: `tests/docs.py` fails if this file "
                     "does not match the code.")
        lines.append("")
        lines.append("## Commands")
        lines.append("")
        lines.append("| Command | What it does |")
        lines.append("|---|---|")
        for cmd, _ar, en in COMMANDS:
            lines.append("| `%s` | %s |" % (cmd, en))
        lines.append("")
        lines.append("## Reserved words")
        lines.append("")
        lines.append(" ".join("`%s`" % w for w in sorted(lang.RESERVED)))
        lines.append("")
        lines.extend(keyword_language_rows(True))
        lines.append("## Built-in functions")
        lines.append("")
        lines.append("Called as `call NAME with ...`.")
        lines.append("")
        lines.append("| Function | Arguments | Returns | What it does |")
        lines.append("|---|---|---|---|")
        lines.extend(builtin_rows(True))
        lines.append("")
        lines.append("## Markers")
        lines.append("")
        lines.append("`?` (or the Arabic `؟`) marks a variable, `!` a constant, "
                     "`:` a definition.")
        lines.append("")
    else:
        lines.append("# مرجع رِباع")
        lines.append("")
        lines.append("> متولّد من الكود بـ`tools/gen_docs.py`.")
        lines.append("> متعدّلهوش بإيدك: `tests/docs.py` بيفشل لو الملف مش مطابق للكود.")
        lines.append("")
        lines.append("## الأوامر")
        lines.append("")
        lines.append("| الأمر | إيه اللي بيعمله |")
        lines.append("|---|---|")
        for cmd, ar, _en in COMMANDS:
            lines.append("| `%s` | %s |" % (cmd, ar))
        lines.append("")
        lines.append("## الكلمات المحجوزة")
        lines.append("")
        lines.append(" ".join("`%s`" % w for w in sorted(lang.RESERVED)))
        lines.append("")
        lines.extend(keyword_language_rows(False))
        lines.append("## الدوال المدمجة")
        lines.append("")
        lines.append("بتتنادى كده: `call اسم الدالة with ...`")
        lines.append("")
        lines.append("| الدالة (عربي / إنجليزي) | الوسايط | بترجّع | إيه فيها |")
        lines.append("|---|---|---|---|")
        lines.extend(builtin_rows(False))
        lines.append("")
        lines.append("## علامات الإعراب")
        lines.append("")
        lines.append("`?` (أو `؟`) للمتغيّر، `!` للثابت، `:` للتعريف.")
        lines.append("")
    return "\n".join(lines) + "\n"


def keyword_language_rows(english):
    """جدول الكلمات في كل لغة، متولّد من ملفات keywords/*.json."""
    rows = []
    codes = [c for c in sorted(lang.LANGUAGE_TABLES)]
    if not codes:
        return rows
    if english:
        rows.append("### Keywords by language")
        rows.append("")
        rows.append("Every keyword in each language dictionary (`keywords/<code>.json`). "
                    "Adding a language is a new file, no code change.")
    else:
        rows.append("### الكلمات في كل لغة")
        rows.append("")
        rows.append("كل كلمة محجوزة في كل قاموس لغة (`keywords/<code>.json`). "
                    "إضافة لغة = ملف جديد، من غير أي كود.")
    rows.append("")
    head = ["| المعنى الداخلي |"] if not english else ["| Internal meaning |"]
    line = "|" + "-" * 16 + "|"
    for code in codes:
        head.append(" %s |" % (lang.LANGUAGE_TABLES[code]["name"]))
        line += "-" * 12 + "|"
    rows.append("".join(head))
    rows.append(line)
    surfaces = {code: lang.raw_language_words(code) for code in codes}
    for word in sorted(lang.RESERVED):
        cells = ["| `%s` |" % word]
        for code in codes:
            surface = surfaces[code].get(word, "")
            cells.append(" %s |" % ("`%s`" % surface if surface else ""))
        rows.append("".join(cells))
    rows.append("")
    return rows


def targets():
    return {
        os.path.join(DOCS, "reference.ar.md"): render(False),
        os.path.join(DOCS, "reference.en.md"): render(True),
    }


def main(argv):
    check = "--check" in argv
    problems = []
    missing = sorted(set(lang.BUILTIN_ARABIC) - set(BUILTIN_DOCS))
    if missing:
        problems.append("دوال مدمجة من غير شرح: " + ", ".join(missing))
    for path, text in targets().items():
        if check:
            old = ""
            if os.path.exists(path):
                with io.open(path, encoding="utf-8") as f:
                    old = f.read()
            if old != text:
                problems.append("الملف مش مطابق للكود: " + os.path.relpath(path, ROOT))
        else:
            with io.open(path, "w", encoding="utf-8") as f:
                f.write(text)
            print("كتبت " + os.path.relpath(path, ROOT))
    if problems:
        for p in problems:
            print("مشكلة: " + p)
        return 1
    if check:
        print("المرجع مطابق للكود")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
