#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات المرحلة ٣: الإعراب الكامل.

كل حالة جملة عربية، والمتوقع لكل كلمة: موقعها وحالتها وعلامتها — من مخرَج
`python3 lang.py i3rab --json`. والقاعدة زي المراحل اللي قبلها: أي حالة لازم
تفشل لو التحليل اتغيّر أو بقى يخمّن.

    python3 tests/phase3.py            (كل المجموعات)
    python3 tests/phase3.py hard       (مجموعة واحدة)
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")

CASES = []


def case(group, name, sentence, expect, kind=None, unsupported=()):
    """expect: [(الكلمة, الموقع, الحالة, العلامة), ...] — None يعني متحققش."""
    CASES.append({"group": group, "name": name, "sentence": sentence,
                  "expect": expect, "kind": kind, "unsupported": unsupported})


def run(sentence):
    proc = subprocess.run([sys.executable, LANG, "i3rab", "--json", sentence],
                          capture_output=True, text=True)
    return proc


# ------------------------------------------------------------- جمل اسمية
case("nominal", "مبتدأ وخبر", "الطالبُ مجتهدٌ.", [
    ("الطالبُ", "مبتدأ", "مرفوع", "الضمة"),
    ("مجتهدٌ", "خبر", "مرفوع", "الضمة"),
], kind="جملة اسمية")

case("nominal", "اسم إشارة ونعت", "هذا كتابٌ مفيدٌ.", [
    ("هذا", "مبتدأ", "مبني", "في محل رفع"),
    ("كتابٌ", "خبر", "مرفوع", "الضمة"),
    ("مفيدٌ", "نعت", "مرفوع", "الضمة"),
])

case("nominal", "خبر شبه جملة ومبتدأ مؤخر", "في البيتِ رجلٌ.", [
    ("في", "جار ومجرور", "مبني", None),
    ("البيتِ", "جار ومجرور", "مجرور", "الكسرة"),
    ("رجلٌ", "مبتدأ مؤخر", "مرفوع", "الضمة"),
])

case("nominal", "ظرف وتمييز", "عندي عشرونَ كتاباً.", [
    ("عندي", "خبر مقدم", None, "الظرفية"),
    ("عشرونَ", "مبتدأ مؤخر", "مرفوع", "الواو"),
    ("كتاباً", "تمييز", "منصوب", "الفتحة"),
])

case("nominal", "كان وأخواتها", "كانَ الجوُّ جميلاً.", [
    ("كانَ", "فعل", "مبني", "الفتح"),
    ("الجوُّ", "اسم كان", "مرفوع", "الضمة"),
    ("جميلاً", "خبر كان", "منصوب", "الفتحة"),
], kind="جملة اسمية")

case("nominal", "إنّ وأخواتها", "إنّ العلمَ نورٌ.", [
    ("إنّ", "حرف", "مبني", None),
    ("العلمَ", "اسم إنّ", "منصوب", "الفتحة"),
    ("نورٌ", "خبر إنّ", "مرفوع", "الضمة"),
])

case("nominal", "جمع مؤنث سالم", "الطالباتُ مجتهداتٌ.", [
    ("الطالباتُ", "مبتدأ", "مرفوع", "الضمة"),
    ("مجتهداتٌ", "خبر", "مرفوع", "الضمة"),
])

# ------------------------------------------------------------- جمل فعلية
case("verbal", "فعل وفاعل ومفعول", "كتبَ الطالبُ الدرسَ.", [
    ("كتبَ", "فعل", "مبني", "الفتح"),
    ("الطالبُ", "فاعل", "مرفوع", "الضمة"),
    ("الدرسَ", "مفعول به", "منصوب", "الفتحة"),
], kind="جملة فعلية")

case("verbal", "جار ومجرور متعلق بالفعل", "ذهبَ الطلابُ إلى المدرسةِ.", [
    ("ذهبَ", "فعل", "مبني", None),
    ("الطلابُ", "فاعل", "مرفوع", "الضمة"),
    ("إلى", "جار ومجرور", "مبني", None),
    ("المدرسةِ", "جار ومجرور", "مجرور", "الكسرة"),
])

case("verbal", "مضارع مجزوم", "لم يكتبْ عليٌّ الدرسَ.", [
    ("لم", "حرف جزم", "مبني", None),
    ("يكتبْ", "فعل", "مجزوم", "السكون"),
    ("عليٌّ", "فاعل", "مرفوع", "الضمة"),
    ("الدرسَ", "مفعول به", "منصوب", "الفتحة"),
])

case("verbal", "مضارع منصوب", "لن يكتبَ الطالبانِ الواجبَ.", [
    ("لن", "حرف نصب", "مبني", None),
    ("يكتبَ", "فعل", "منصوب", "الفتحة"),
    ("الطالبانِ", "فاعل", "مرفوع", "الألف"),
    ("الواجبَ", "مفعول به", "منصوب", "الفتحة"),
])

case("verbal", "مضارع مرفوع بثبوت النون", "المعلمانِ يكتبانِ الدرسَ.", [
    ("المعلمانِ", "مبتدأ", "مرفوع", "الألف"),
    ("يكتبانِ", "فعل", "مرفوع", "ثبوت النون"),
    ("الدرسَ", "مفعول به", "منصوب", "الفتحة"),
])

case("verbal", "مجزوم بحذف النون", "لم يكتبوا الواجبَ.", [
    ("لم", "حرف جزم", "مبني", None),
    ("يكتبوا", "فعل", "مجزوم", "حذف النون"),
    ("الواجبَ", "مفعول به", "منصوب", "الفتحة"),
])

case("verbal", "حال منصوب", "عادَ الطالبُ مسروراً.", [
    ("عادَ", "فعل", "مبني", None),
    ("الطالبُ", "فاعل", "مرفوع", "الضمة"),
    ("مسروراً", "حال", "منصوب", "الفتحة"),
])

case("verbal", "فاعل ضمير متصل ومضاف إليه", "قرأتُ كتابَ أحمدَ.", [
    ("قرأتُ", "فعل", "مبني", None),
    ("كتابَ", "مفعول به", "منصوب", "الفتحة"),
    ("أحمدَ", "مضاف إليه", "مجرور", "الفتحة"),
])

case("verbal", "ظرف زمان", "كتبَ الطالبُ الدرسَ اليومَ.", [
    ("الدرسَ", "مفعول به", "منصوب", "الفتحة"),
    ("اليومَ", "ظرف زمان", "منصوب", "الظرفية"),
])

# ---------------------------------------------------------- حالات صعبة
case("hard", "الأسماء الخمسة: مرفوع بالواو", "جاءَ أبوكَ.", [
    ("جاءَ", "فعل", "مبني", None),
    ("أبوكَ", "فاعل", "مرفوع", "الواو"),
])

case("hard", "الأسماء الخمسة: مجرور بالياء", "سلّمتُ على أبيكَ.", [
    ("على", "جار ومجرور", "مبني", None),
    ("أبيكَ", "جار ومجرور", "مجرور", "الياء"),
])

case("hard", "الأفعال الخمسة: مرفوع بثبوت النون", "المعلمونَ يكتبونَ الدروسَ.", [
    ("المعلمونَ", "مبتدأ", "مرفوع", "الواو"),
    ("يكتبونَ", "فعل", "مرفوع", "ثبوت النون"),
    ("الدروسَ", "مفعول به", "منصوب", "الفتحة"),
])

case("hard", "الممنوع من الصرف: مجرور بالفتحة", "صلّيتُ في مساجدَ.", [
    ("مساجدَ", "جار ومجرور", "مجرور", "الفتحة"),
])

case("hard", "اسم ممنوع من الصرف في الجر", "سلّمتُ على أحمدَ.", [
    ("أحمدَ", "جار ومجرور", "مجرور", "الفتحة"),
])

case("hard", "المثنى: مرفوع بالألف", "حضرَ الطالبانِ.", [
    ("حضرَ", "فعل", "مبني", None),
    ("الطالبانِ", "فاعل", "مرفوع", "الألف"),
])

case("hard", "المثنى: منصوب بالياء", "رأيتُ الطالبينِ.", [
    ("الطالبينِ", "مفعول به", "منصوب", "الياء"),
])

case("hard", "جمع مذكر سالم مجرور بالياء", "سلّمتُ على المعلمينَ.", [
    ("المعلمينَ", "جار ومجرور", "مجرور", "الياء"),
])

case("hard", "جمع مؤنث سالم منصوب بالكسرة", "رأيتُ الطالباتِ.", [
    ("الطالباتِ", "مفعول به", "منصوب", "الكسرة"),
])

case("hard", "حرف جر متصل بال", "ذهبتُ بالكتابِ إلى البيتِ.", [
    ("ب", "جار ومجرور", "مبني", None),
    ("الكتابِ", "جار ومجرور", "مجرور", "الكسرة"),
])

# --------------------------------------------------- حالات مش مدعومة
case("unsupported", "كلمة مجهولة تتقال مش مدعومة صراحةً",
     "الطالبُ مجتهدٌ وكتكوتٌ.", [], unsupported=("كتكوت",))

case("unsupported", "تركيب مش مدعوم يتقال عليه مش مدعومة",
     "الطالبُ مجتهدٌ جداااا.", [], unsupported=("جداااا",))


def run_case(item):
    proc = run(item["sentence"])
    text = proc.stdout + proc.stderr
    if "Traceback" in text:
        return (item["name"], False, "فيه Traceback")
    if proc.returncode != 0:
        return (item["name"], False, "كود الخروج %d: %s"
                % (proc.returncode, text.strip()[:120]))
    try:
        data = json.loads(proc.stdout)
    except ValueError:
        return (item["name"], False, "المخرَج مش JSON")
    if item["kind"] and data.get("type") != item["kind"]:
        return (item["name"], False, "نوع الجملة %r بدل %r"
                % (data.get("type"), item["kind"]))
    words = {w["word"]: w for w in data.get("words", [])}
    for want_word, position, case_name, marker in item["expect"]:
        w = words.get(want_word)
        if w is None:
            return (item["name"], False, "الكلمة %r مش في المخرَج" % want_word)
        if position is not None and w.get("position") != position:
            return (item["name"], False, "%s: الموقع %r بدل %r"
                    % (want_word, w.get("position"), position))
        if case_name is not None and w.get("case") != case_name:
            return (item["name"], False, "%s: الحالة %r بدل %r"
                    % (want_word, w.get("case"), case_name))
        if marker is not None and w.get("marker") != marker:
            return (item["name"], False, "%s: العلامة %r بدل %r"
                    % (want_word, w.get("marker"), marker))
    for fragment in item["unsupported"]:
        if fragment not in json.dumps(data, ensure_ascii=False):
            return (item["name"], False, "مفيش «مش مدعومة» عن %r" % fragment)
    if item["group"] == "unsupported" and not data.get("unsupported"):
        return (item["name"], False, "مفيش أي بند مش مدعوم في المخرَج")
    return (item["name"], True, "")


def run_interface():
    """اختبارات الواجهة: --file، وJSON متعدد، والأخطاء."""
    results = []
    tmp = tempfile.mkdtemp(prefix="rabaa_i3rab_")

    # ملف فيه جملتين → مصفوفة JSON فيها اتنين
    path = os.path.join(tmp, "sentences.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write("الطالبُ مجتهدٌ.\n\nكتبَ الطالبُ الدرسَ.\n")
    proc = subprocess.run([sys.executable, LANG, "i3rab", "--json", "--file", path],
                          capture_output=True, text=True)
    try:
        data = json.loads(proc.stdout)
        good = (proc.returncode == 0 and isinstance(data, list)
                and len(data) == 2 and data[1]["type"] == "جملة فعلية")
        detail = "" if good else "الملف مطلعش مصفوفة فيها جملتين"
    except ValueError:
        good, detail = False, "مخرَج --file مش JSON"
    results.append(("ملف فيه جملتين", good, detail))

    # جدول نصي: فيه العناوين وكل كلمة
    proc = subprocess.run([sys.executable, LANG, "i3rab",
                           "كتبَ الطالبُ الدرسَ."],
                          capture_output=True, text=True)
    text = proc.stdout
    good = (proc.returncode == 0 and "الموقع" in text and "الحالة" in text
            and "العلامة" in text and "الدرسَ" in text
            and "Traceback" not in (text + proc.stderr))
    results.append(("جدول نصي فيه الأعمدة", good, "الجدول ناقص"))

    # جملة فاضية → كود خروج 2 ورسالة استخدام
    proc = subprocess.run([sys.executable, LANG, "i3rab"],
                          capture_output=True, text=True)
    good = proc.returncode == 2 and "محتاج جملة" in proc.stderr
    results.append(("جملة فاضية", good, "كود %d" % proc.returncode))

    # ملف مش موجود → كود خروج 2
    proc = subprocess.run([sys.executable, LANG, "i3rab", "--file",
                           os.path.join(tmp, "مش-موجود.txt")],
                          capture_output=True, text=True)
    good = proc.returncode == 2 and "مش قادر أقرأ الملف" in proc.stderr
    results.append(("ملف مش موجود", good, "كود %d" % proc.returncode))
    return results


def main(argv):
    groups = ["nominal", "verbal", "hard", "unsupported"]
    if argv:
        groups = [argv[0]]
    failed = 0
    total = 0
    for group in groups:
        for item in CASES:
            if item["group"] != group:
                continue
            name, good, detail = run_case(item)
            total += 1
            if not good:
                failed += 1
                print("FAIL  %s — %s" % (name, detail))
        if group == "unsupported":
            for name, good, detail in run_interface():
                total += 1
                if not good:
                    failed += 1
                    print("FAIL  %s — %s" % (name, detail))
    print("المجموع: %d حالة، %d ناجح، %d فاشل" % (total, total - failed, failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
