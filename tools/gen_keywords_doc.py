# -*- coding: utf-8 -*-
"""يولّد docs/keywords.ar.md: الـ41 كلمة محجوزة + كل الدوال المدمجة."""
import io
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import lang  # noqa: E402

WHY = {
    "number": "موجود (كلمة محجوزة أصلًا، وبتشتغل كدالة كمان)",
    "text": "موجود (كلمة محجوزة أصلًا، وبتشتغل كدالة كمان)",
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
    add("## ٣) الدوال المدمجة (٥٥) — **كلها ليها اسم عربي**")
    add("")
    add("كل دالة ليها اسمين: إنجليزي وعربي، والاتنين شغالين. الإنجليزي فاضل")
    add("زي ما هو (مش بديل)، فالكود القديم ما بيتكسرش:")
    add("`نادي keys مع قاموس؟` زي `نادي مفاتيح مع قاموس؟` بالظبط.")
    add("")
    add("| الدالة | وسايطها | الاسم العربي | الحالة |")
    add("|---|---|---|---|")
    for name in sorted(lang.BUILTIN_ARABIC):
        args, ret = lang.BUILTIN_SIGS[name]
        proposal = lang.BUILTIN_ARABIC[name]
        status = WHY.get(name, "موجود")
        add("| `%s` | %s | `%s` | %s |"
            % (name, "، ".join(args) if args else "—", proposal, status))
    add("")
    add("## ٤) حاجات صغيرة محتاجة قرار")
    add("")
    add("- **قاعدة R4** بقت حرفين للعربي و٣ لغير العربي: `صف` و`سن` مقبولين.")
    add("- **رسائل الخطأ** بقت تقترح الأفعال بلغة البرنامج: برنامج عربي يقترح")
    add("  `اطبع، ضع، زوّد`، والإنجليزي زي ما هو.")
    add("- **الكلمات والدوال قفلت**: أي تغيير بعد الإطلاق بيكسر برامج الناس،")
    add("  فمفيش تغيير إلا لو حاجة بتكسر.")
    add("")
    io.open(os.path.join(ROOT, "docs", "keywords.ar.md"), "w",
            encoding="utf-8").write("\n".join(lines))
    print("كتبت docs/keywords.ar.md — %d كلمة محجوزة، %d دالة مدمجة"
          % (len(words), len(lang.BUILTIN_SIGS)))


if __name__ == "__main__":
    main()
