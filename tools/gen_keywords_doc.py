# -*- coding: utf-8 -*-
"""يولّد docs/keywords.ar.md: الـ41 كلمة محجوزة + كل الدوال المدمجة."""
import io
import json
import os
import sys

ROOT = "/workspace/rabaa-lang"
sys.path.insert(0, ROOT)
import lang  # noqa: E402

# البدائل العربية المقترحة للدوال المدمجة (اقتراح، مش منفّذ)
PROPOSED = {
    "abs": "مطلق",
    "append_file": "أضف_للملف",
    "args": "وسايط",
    "call_c": "نادي_سي",
    "ceil": "تقريب_لفوق",
    "check": "تحقق",
    "chr": "حرف",
    "clock": "ساعة",
    "close_file": "اقفل_ملف",
    "count": "عدّ",
    "date_text": "تاريخ_نص",
    "ends_with": "ينتهي_ب",
    "exit": "اخرج",
    "file_exists": "ملف_موجود",
    "floor": "تقريب_لتحت",
    "http_get": "جلب_http",
    "https_get": "جلب_https",
    "index_of": "موضع",
    "join": "الصق",
    "json_parse": "اقرا_json",
    "json_text": "اكتب_json",
    "keys": "مفاتيح",
    "lines": "سطور",
    "lower": "صغير",
    "max": "الأكبر",
    "min": "الأصغر",
    "now": "دلوقتي",
    "number": "رقم",
    "open_file": "افتح_ملف",
    "ord": "رمز_حرف",
    "pow": "أس",
    "read_file": "اقرا_ملف",
    "read_from": "اقرا_من",
    "read_line": "اقرا_سطر",
    "read_lines": "اقرا_سطور",
    "repeat": "كرر",
    "replace": "استبدل",
    "reverse": "اعكس",
    "round": "قرّب",
    "sign": "إشارة",
    "slice": "اقتطع",
    "sort": "رتب",
    "sort_desc": "رتب_تنازلي",
    "split": "قسم",
    "sqrt": "جذر",
    "starts_with": "يبدأ_ب",
    "substring": "مقطع",
    "sum": "مجموع",
    "text": "نص",
    "today": "النهارده",
    "trim": "شذّب",
    "upper": "كبير",
    "write_file": "اكتب_ملف",
    "write_stderr": "اكتب_خطأ",
    "write_to": "اكتب_في",
}

WHY = {
    "number": "موجودة أصلًا ككلمة محجوزة (نوع)، وبتشتغل كدالة كمان",
    "text": "موجودة أصلًا ككلمة محجوزة (نوع)، وبتشتغل كدالة كمان",
}


def main():
    ar = json.load(io.open(os.path.join(ROOT, "keywords", "ar.json"), encoding="utf-8"))
    words = ar["keywords"]
    lines = []
    add = lines.append

    add("# الكلمات العربية في رِباع")
    add("")
    add("> الملف ده للعرض والموافقة قبل الإطلاق. الكلمات اللي حالتها **موجود**")
    add("> ليها برنامج كامل بيثبت إنها شغالة في `tests/arabic.py`، والاختبار")
    add("> بيفشل لو كلمة في القاموس ملهاش برنامج.")
    add("")
    add("## ١) الكلمات المحجوزة (٤١ كلمة) — كلها موجودة ومتفحّصة")
    add("")
    add("| المعنى الداخلي | العربي زي ما بيتكتب | الحالة |")
    add("|---|---|---|")
    for canonical in sorted(words):
        surface = words[canonical]
        add("| `%s` | `%s` | موجود |" % (canonical, surface))
    add("")
    add("وتقدر تخلط العربي بالإنجليزي في نفس البرنامج، وتكتب اسم المتغيّر")
    add("بالعربي: `اسم؟ \"سارة\"`.")
    add("")
    add("## ٢) علامات الإعراب")
    add("")
    add("| العلامة | معناها |")
    add("|---|---|")
    add("| `?` أو `؟` | متغيّر (بيتغيّر) |")
    add("| `!` | ثابت (ما بيتغيّرش) |")
    add("| `:` | تعريف (دالة أو سجل) |")
    add("")
    add("التشكيل بيتشال وقت المطابقة، فـ`زوّد` و`زود` نفس الكلمة، و`اسْم`")
    add("و`اسم` نفس الاسم.")
    add("")
    add("## ٣) الدوال المدمجة — **مش موجودة بالعربي** (اقتراح للعرض)")
    add("")
    add("دي كل الدوال اللي اللغة فيها. العربي منها مقترح، ومحتاج موافقة")
    add("صاحب اللغة قبل التنفيذ. لغاية ساعتها بتتنادى بالإنجليزي:")
    add("`نادي keys مع قاموس؟`.")
    add("")
    add("| الدالة | وسايطها | المقترح العربي | الحالة |")
    add("|---|---|---|---|")
    for name in sorted(lang.BUILTIN_SIGS):
        args, ret = lang.BUILTIN_SIGS[name]
        proposal = PROPOSED.get(name, "—")
        status = WHY.get(name, "مش موجود")
        add("| `%s` | %s | `%s` | %s |"
            % (name, "، ".join(args) if args else "—", proposal, status))
    add("")
    add("## ٤) حاجات صغيرة محتاجة قرار")
    add("")
    add("- **قاعدة R4** بترفض الأسماء أقل من ٣ حروف، وفي العربي أسماء طبيعية")
    add("  من حرفين زي `صف` و`سن`. محتاجة تخفيف للعربي أو استثناء.")
    add("- **رسائل الخطأ** لسه بتقترح الأفعال بالإنجليزي (`print, set, add`)")
    add("  حتى في برنامج عربي. المفروض تقترح العربي لو البرنامج عربي.")
    add("- **كلمات جديدة** محتاجة تتفق عليها قبل الإطلاق، لأن تغييرها بعد كده")
    add("  بيكسر برامج الناس.")
    add("")
    io.open(os.path.join(ROOT, "docs", "keywords.ar.md"), "w",
            encoding="utf-8").write("\n".join(lines))
    print("كتبت docs/keywords.ar.md — %d كلمة محجوزة، %d دالة مدمجة"
          % (len(words), len(lang.BUILTIN_SIGS)))


if __name__ == "__main__":
    main()
