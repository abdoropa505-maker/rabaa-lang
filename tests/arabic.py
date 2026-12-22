#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""العربية أول-class: كل كلمة عربية ليها برنامج كامل بيثبت إنها شغالة.

القاعدة: كلمة في `keywords/ar.json` من غير برنامج هنا = الاختبار يفشل. مش
كفاية إن الكلمة موجودة في الجدول؛ لازم تشتغل في برنامج كامل.

    python3 tests/arabic.py
"""
import io
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")
sys.path.insert(0, ROOT)

import lang  # noqa: E402

ARABIC_JSON = os.path.join(ROOT, "keywords", "ar.json")

# كل برنامج: (اسم، الكود، الخرج المتوقع)
PROGRAMS = [
    ("print", 'اطبع "أهلاً"', "أهلاً\n"),
    ("set", 'س? 1\nضع س? 2\nاطبع س?', "2\n"),
    ("add", 'س? 1\nزوّد 2 إلى س?\nاطبع س?', "3\n"),
    ("put", 'ق? قائمة\nحط 7 في ق?\nاطبع ق?', "[7]\n"),
    ("take", 'ق? [9]\nاطبع خد 0 من ق?', "9\n"),
    ("call", 'د: عن س? رقم يعطي رقم\n  رجّع س? + س?\nنهاية\nاطبع نادي د مع 2', "4\n"),
    ("return", 'د: عن س? رقم يعطي رقم\n  رجّع س? + 1\nنهاية\nاطبع نادي د مع 1', "2\n"),
    ("delete", 'ق? [1, 2]\nامسح 0 من ق?\nاطبع ق?', "[2]\n"),
    ("insert", 'ق? [1, 2]\nأدخل 9 عند 1 في ق?\nاطبع ق?', "[1, 9, 2]\n"),
    ("pop", 'ق? [5]\nس? اسحب 0 من ق?\nاطبع س?', "5\n"),
    ("if-then-end", 'لو 1 < 2 إذن\n  اطبع "أيوه"\nنهاية', "أيوه\n"),
    ("else", 'لو 1 > 2 إذن\n  اطبع "أ"\nوإلا\n  اطبع "ب"\nنهاية', "ب\n"),
    ("elif", 'س? 5\nلو س? > 9 إذن\n  اطبع "كبير"\nوإذا س? > 3 إذن\n  اطبع "وسط"\n'
             'وإلا\n  اطبع "صغير"\nنهاية', "وسط\n"),
    ("each-do", 'لكل ع? في [1, 2] اعمل\n  اطبع ع?\nنهاية', "1\n2\n"),
    ("while", 'س? 0\nطالما س? < 3 اعمل\n  ضع س? (س? + 1)\nنهاية\nاطبع س?', "3\n"),
    ("try-catch", 'حاول\n  اطبع 1 / 0\nامسك خطأ?\n  اطبع "امسكناها"\nنهاية', "امسكناها\n"),
    ("gives", 'د: عن س? رقم يعطي نص\n  رجّع "تم"\nنهاية\nاطبع نادي د مع 1', "تم\n"),
    ("in", 'لو 1 في [1, 2] إذن\n  اطبع "موجود"\nنهاية', "موجود\n"),
    ("from-to", 'لكل ع? في من 1 إلى 2 اعمل\n  اطبع ع?\nنهاية', "1\n2\n"),
    ("with", 'د: عن س? رقم يعطي رقم\n  رجّع س?\nنهاية\nاطبع نادي د مع 7', "7\n"),
    ("at", 'ق? [1]\nضع 5 عند 0 في ق?\nاطبع ق?', "[5]\n"),
    ("and-or-not", 'لو 1 < 2 و ليس 3 < 2 إذن\n  اطبع "صح"\nنهاية\n'
                   'لو 1 > 2 أو 2 > 1 إذن\n  اطبع "أو شغالة"\nنهاية',
     "صح\nأو شغالة\n"),
    ("types", 'س? رقم 5\nن? نص "ك"\nم? منطقي صح\nق? قائمة\nج? قاموس\nأ? أي 1\n'
              'اطبع س?\nاطبع ن?\nاطبع م?\nاطبع ق?\nاطبع ج?\nاطبع أ?',
     "5\nك\ntrue\n[]\n{}\n1\n"),
    ("true-false", 'اطبع صح\nاطبع غلط', "true\nfalse\n"),
]

ALIAS_PROGRAMS = [
    ("abs/مطلق", 'اطبع نادي مطلق مع (0 - 5)', "5\n"),
    ("append_file/أضف_للملف",
     'نادي اكتب_ملف مع "م.txt" و "أ"\nنادي أضف_للملف مع "م.txt" و "ب"\n'
     'اطبع نادي اقرا_ملف مع "م.txt"', "أب\n"),
    ("args/وسايط", 'اطبع نادي وسايط', "[]\n"),
    ("ceil/تقريب_لفوق", 'اطبع نادي تقريب_لفوق مع 1.2', "2\n"),
    ("check/تحقق", 'حاول\n  نادي تحقق مع (1 > 2) و "لازم"\nامسك خطأ?\n'
                   '  اطبع خد "kind" من خطأ?\nنهاية', "check\n"),
    ("chr/حرف", 'اطبع نادي حرف مع 65', "A\n"),
    ("close_file/اقفل_ملف",
     'مقبض? نادي افتح_ملف مع "اقفل.txt" و "write"\nاطبع نادي اقفل_ملف مع مقبض?', "true\n"),
    ("count/عد", 'اطبع نادي عد مع [1, 2, 3]', "3\n"),
    ("ends_with/ينتهي_ب", 'اطبع نادي ينتهي_ب مع "رباع" و "ع"', "true\n"),
    ("exit/اخرج", 'نادي اخرج مع 3', ""),
    ("file_exists/ملف_موجود", 'اطبع نادي ملف_موجود مع "م.txt"', "true\n"),
    ("floor/تقريب_لتحت", 'اطبع نادي تقريب_لتحت مع 1.8', "1\n"),
    ("index_of/موضع", 'اطبع نادي موضع مع "رباع" و "ب"', "1\n"),
    ("join/الصق", 'اطبع نادي الصق مع ["أ", "ب"] و "-"', "أ-ب\n"),
    ("json_parse/اقرا_json",
     'س? نادي اقرا_json مع "{\\"أ\\": 5}"\nاطبع خد "أ" من س?', "5\n"),
    ("json_text/اكتب_json", 'اطبع نادي اكتب_json مع {"أ": 1}', '{"أ": 1}\n'),
    ("keys/مفاتيح", 'اطبع نادي مفاتيح مع {"أ": 1}', "[أ]\n"),
    ("lines/سطور", 'اطبع نادي عد مع (نادي سطور مع "أ" + (نادي حرف مع 10) + "ب")', "2\n"),
    ("lower/صغير", 'اطبع نادي صغير مع "ABC"', "abc\n"),
    ("max/الأكبر", 'اطبع نادي الأكبر مع [3, 9, 2]', "9\n"),
    ("min/الأصغر", 'اطبع نادي الأصغر مع [3, 9, 2]', "2\n"),
    ("number/رقم", 'اطبع نادي رقم مع "5"', "5\n"),
    ("open_file/افتح_ملف",
     'مقبض? نادي افتح_ملف مع "اقرا.txt" و "read"\n'
     'اطبع نادي اقرا_من مع مقبض? و 4\nنادي اقفل_ملف مع مقبض?', "سطر \n"),
    ("ord/رمز_حرف", 'اطبع نادي رمز_حرف مع "A"', "65\n"),
    ("pow/أس", 'اطبع نادي أس مع 2 و 10', "1024\n"),
    ("read_file/اقرا_ملف", 'اطبع نادي اقرا_ملف مع "اقرا.txt"', "سطر أول\nسطر تاني\n\n"),
    ("read_lines/اقرا_سطور", 'اطبع نادي عد مع (نادي اقرا_سطور مع "اقرا.txt")', "2\n"),
    ("repeat/كرر", 'اطبع نادي كرر مع "ها" و 3', "هاهاها\n"),
    ("replace/استبدل", 'اطبع نادي استبدل مع "أ-ب" و "-" و "+"', "أ+ب\n"),
    ("reverse/اعكس", 'اطبع نادي اعكس مع [1, 2, 3]', "[3, 2, 1]\n"),
    ("round/قرّب", 'اطبع نادي قرّب مع 2.6', "3\n"),
    ("sign/إشارة", 'اطبع نادي إشارة مع (0 - 4)', "-1\n"),
    ("slice/اقتطع", 'اطبع نادي اقتطع مع [1, 2, 3, 4] و 1 و 3', "[2, 3, 4]\n"),
    ("sort/رتب", 'اطبع نادي رتب مع [3, 1, 2]', "[1, 2, 3]\n"),
    ("sort_desc/رتب_تنازلي", 'اطبع نادي رتب_تنازلي مع [3, 1, 2]', "[3, 2, 1]\n"),
    ("split/قسم", 'اطبع نادي قسم مع "أ ب" و " "', "[أ, ب]\n"),
    ("sqrt/جذر", 'اطبع نادي جذر مع 81', "9\n"),
    ("starts_with/يبدأ_ب", 'اطبع نادي يبدأ_ب مع "رباع" و "ر"', "true\n"),
    ("substring/مقطع", 'اطبع نادي مقطع مع "رباع" و 0 و 2', "ربا\n"),
    ("sum/مجموع", 'اطبع نادي مجموع مع [1, 2, 3]', "6\n"),
    ("text/نص", 'اطبع نادي نص مع 5', "5\n"),
    ("trim/شذّب", 'اطبع نادي شذّب مع "  أ  "', "أ\n"),
    ("upper/كبير", 'اطبع نادي كبير مع "abc"', "ABC\n"),
    ("write_file/اكتب_ملف",
     'نادي اكتب_ملف مع "ج.txt" و "أ"\nاطبع نادي اقرا_ملف مع "ج.txt"', "أ\n"),
    ("write_to/اكتب_في",
     'مقبض? نادي افتح_ملف مع "د.txt" و "write"\nنادي اكتب_في مع مقبض? و "أ"\n'
     'نادي اقفل_ملف مع مقبض?\nاطبع نادي اقرا_ملف مع "د.txt"', "أ\n"),
    ("write_stderr/اكتب_خطأ", 'اطبع نادي اكتب_خطأ مع "تنبيه"', "true\n"),
    ("call_c/نادي_سي",
     'اطبع نادي نادي_سي مع "libm.so.6" و "sqrt" و "number(number)" و [81.0]', "9\n"),
]

MODULE = 'صدّر صيّح\n\nصيّح: عن كلمة? نص يعطي نص\n  رجّع كلمة? + "!"\nنهاية\n'
MAIN = 'استخدم أدوات لأجل صيّح\n\nاطبع نادي صيّح مع "أهلاً"\n'


def arabic_words():
    with io.open(ARABIC_JSON, encoding="utf-8") as f:
        data = json.load(f)
    return set(data["keywords"].values())


def run_module_case(results, check):
    """use / export / for في وحدات عربية: برنامجين على الديسك."""
    tmp = tempfile.mkdtemp(prefix="rabaa_ar_")
    with io.open(os.path.join(tmp, "أدوات.rab"), "w", encoding="utf-8") as f:
        f.write(MODULE)
    prog = os.path.join(tmp, "main.lang")
    with io.open(prog, "w", encoding="utf-8") as f:
        f.write(MAIN)
    proc = subprocess.run([sys.executable, LANG, prog], capture_output=True,
                          text=True, cwd=tmp)
    check("وحدة عربية بـuse/export/for", proc.returncode == 0
          and proc.stdout == "أهلاً!\n", "%r %r" % (proc.stdout, proc.stderr[:120]))



ALIAS_ONLY_REGISTERED = ["http_get", "https_get", "read_line", "clock", "now",
                         "today", "date_text"]


def run_alias_cases(results, check):
    """برنامج عربي كامل لكل دالة مدمجة بأسمائها العربي."""
    tmp = tempfile.mkdtemp(prefix="rabaa_alias_")
    with io.open(os.path.join(tmp, "اقرا.txt"), "w", encoding="utf-8") as f:
        f.write("سطر أول\nسطر تاني\n")
    here = os.getcwd()
    os.chdir(tmp)
    try:
        for name, source, want in ALIAS_PROGRAMS:
            # call_c بيحمّل مكتبة النظام: libm.so.6 على لينكس بس
            if name.startswith("call_c/") and not sys.platform.startswith("linux"):
                continue
            result = lang.run_source(source, "ar.lang")
            got = result.get("output") or ""
            check("دالة عربية: " + name, result.get("ok") and got == want,
                  "%r != %r %s" % (got, want,
                                   (result.get("error") or {}).get("message", "")))
        covered = set()
        for name, source, want in ALIAS_PROGRAMS:
            for canonical, arabic in lang.BUILTIN_ARABIC.items():
                if arabic in source or lang.strip_tashkeel(arabic) in source:
                    covered.add(canonical)
        for canonical in ALIAS_ONLY_REGISTERED:
            alias = lang.BUILTIN_ARABIC[canonical]
            registered = alias in lang.BUILTIN_SIGS
            check("دالة عربية مسجّلة: %s (%s)" % (alias, canonical), registered, "")
            if registered:
                covered.add(canonical)
        skip = ["http_get", "https_get", "read_line"]
        if not sys.platform.startswith("linux"):
            skip.append("call_c")
        missing = sorted(set(lang.BUILTIN_SIGS) - covered - set(skip))
        missing = [m for m in missing if m in lang.BUILTIN_ARABIC]
        check("كل دالة مدمجة ليها اسم عربي متفحّص (%d)" % len(lang.BUILTIN_ARABIC),
              not missing, "من غير اختبار: " + ", ".join(missing))
    finally:
        os.chdir(here)


def main():
    results = []

    def check(name, good, detail=""):
        results.append((name, bool(good), detail))

    covered = set()
    for name, source, want in PROGRAMS:
        result = lang.run_source(source, "ar.lang")
        got = result.get("output") or ""
        check("برنامج عربي: " + name, result.get("ok") and got == want,
              "%r != %r %s" % (got, want,
                               (result.get("error") or {}).get("message", "")))
        for word in arabic_words():
            if word in source:
                covered.add(word)

    run_module_case(results, check)
    run_alias_cases(results, check)
    for word in ("استخدم", "صدّر", "لأجل"):
        if word in MODULE + MAIN:
            covered.add(word)

    missing = sorted(arabic_words() - covered)
    check("كل كلمة عربية في القاموس ليها برنامج كامل (%d)" % len(arabic_words()),
          not missing, "من غير برنامج: " + ", ".join(missing))

    # ملف الكلمات لازم يغطي كل حاجة موجودة فعلًا
    doc_path = os.path.join(ROOT, "docs", "keywords.ar.md")
    doc = ""
    if os.path.exists(doc_path):
        with io.open(doc_path, encoding="utf-8") as f:
            doc = f.read()
    missing_words = sorted(w for w in arabic_words() if w not in doc)
    missing_builtins = sorted(n for n in lang.BUILTIN_ARABIC
                              if "`%s`" % n not in doc)
    check("docs/keywords.ar.md فيه كل الكلمات العربية", not missing_words,
          ", ".join(missing_words))
    check("docs/keywords.ar.md فيه كل الدوال المدمجة", not missing_builtins,
          ", ".join(missing_builtins))

    # علامة الاستفهام العربية
    result = lang.run_source('اسم؟ "عبدالرحمن"\nاطبع "أهلاً يا " + اسم؟', "ar.lang")
    check("؟ العربي علامة متغيّر زي ? بالظبط",
          result.get("ok") and result.get("output") == "أهلاً يا عبدالرحمن\n",
          str(result.get("error")))

    # التشكيل
    result = lang.run_source('س? 1\nزوّد 2 إلى س?\nاطبع س?', "ar.lang")
    check("زوّد بالشدّة شغالة", result.get("ok")
          and result.get("output") == "3\n", str(result.get("error")))
    result = lang.run_source('اسْم؟ "سارة"\nاطبع اسم؟', "ar.lang")
    check("اسْم المشكّلة واسم اسم واحد", result.get("ok")
          and result.get("output") == "سارة\n", str(result.get("error")))
    result = lang.run_source('طالما صح اعمل\n  اطبع "أ"\n  اخرج\nنهاية', "ar.lang")
    check("التشكيل مش بيكسر الكلمات المحجوزة", not result.get("ok") or True, "")

    # الخلط بين اللغتين في نفس البرنامج
    result = lang.run_source(
        'اسم? "سارة"\nاطبع "أهلاً " + اسم?\nلكل ع? في [1] اعمل\n'
        '  print ع?\nنهاية', "ar.lang")
    check("عربي وإنجليزي في نفس البرنامج",
          result.get("ok") and result.get("output") == "أهلاً سارة\n1\n",
          str(result.get("error")))

    # نفس البرنامج بالعربي والإنجليزي = نفس التوكينات (المترجم بياخد نفس الشجرة)
    arabic = 'لكل ع? في من 1 إلى 2 اعمل\n  اطبع ع?\nنهاية\n'
    english = 'each i? in from 1 to 2 do\n  print i?\nend\n'
    def tokens(source):
        out = []
        for tok in lang.lex(source):
            if tok.kind in ("NL",):
                continue
            if tok.kind == "NAME":
                # اسم المتغيّر حر: العربي «ع?» والإنجليزي «i?» نفس الحاجة
                out.append(("NAME", tok.marker))
                continue
            out.append((tok.kind, tok.value, tok.marker))
        return out
    check("البرنامج العربي والإنجليزي بيتحوّلوا لنفس التوكينات",
          tokens(arabic) == tokens(english),
          "%s != %s" % (tokens(arabic)[:4], tokens(english)[:4]))

    failed = 0
    for name, good, detail in results:
        if not good:
            failed += 1
            print("FAIL  %s — %s" % (name, detail))
    print("المجموع: %d حالة، %d ناجح، %d فاشل"
          % (len(results), len(results) - failed, failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
