#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بيولّد RESULTS.md من results_v1.json + results.json + scores.py.

جولتين على نفس الـ٦٠ ملف ونفس المعيار:
  v1 — قبل الإصلاح (الرسالة الأصلية)
  v2 — بعد إضافة اقتراح أقرب اسم وإصلاح النصيحة المضلّلة
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from scores import SCORES_V1, SCORES_V2  # noqa: E402

KIND_AR = {"name": "اسم غلط", "type": "نوع غلط", "paren": "قوس/قائمة ناقصة"}
KINDS = ("name", "type", "paren")


def load(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return json.load(f)


def main():
    v1 = load("results_v1.json")
    v2 = load("results.json")

    cases = []
    seen = set()
    for r in v2:
        if r["case"] not in seen:
            seen.add(r["case"])
            cases.append(r["case"])

    def get(data, case, lang):
        for r in data:
            if r["case"] == case and r["language"] == lang:
                return r
        return None

    def avg(scores):
        return sum(scores) / len(scores)

    lines = []
    w = lines.append
    w("# نتائج المقارنة — رِباع مقابل بايثون")
    w("")
    w("## الطريقة")
    w("")
    w("١٠ برامج حقيقية مكتوبة بالاتنين بنفس المنطق ونفس المخرجات. في كل برنامج")
    w("٣ أخطاء متعمّدة **من نفس النوع**، والأنواع بتتوزع على البرامج:")
    w("")
    w("| النوع | البرامج | عدد الحالات |")
    w("|---|---|---|")
    w("| اسم غلط (اسم مش معرّف / غلطة كتابة / دالة مش معروفة) | 01, 04, 07, 10 | ١٢ |")
    w("| نوع غلط (نص مكان رقم، مقارنة بين نوعين، إرجاع نوع غلط) | 02, 05, 08 | ٩ |")
    w("| قوس/قائمة ناقصة (قوس مفتوح، قائمة مش مقفولة، قوس زيادة) | 03, 06, 09 | ٩ |")
    w("")
    w("كل ملف اتشغّل لوحده، والرسالة الخام مسجّلة بالحرف. بايثون 3.10.12.")
    w("")
    w("**جولتين على نفس الـ٦٠ ملف بنفس المعيار:**")
    w("")
    w("- **v1** — قبل الإصلاح (الجولة الأولى).")
    w("- **v2** — بعد إضافة اقتراح أقرب اسم في «مش معرّف»، وتبديل النصيحة")
    w("  المضلّلة «أضف سطر: X? number» بـ«لو كنت تقصد Y، صحّح الاسم».")
    w("")
    w("## المعيار (ما اتغيّرش بين الجولتين)")
    w("")
    w("| الدرجة | المعنى |")
    w("|---|---|")
    w("| ٠ | مفيش رسالة، أو رسالة مش مفهومة |")
    w("| ١ | بتقول فيه غلط، من غير مكان |")
    w("| ٢ | بتحدد المكان + الغلط إيه، من غير ما تقول الصح |")
    w("| ٣ | بتحدد المكان + الغلط + الصح (شكل متوقع، إصلاح صريح، أو اقتراح اسم) |")
    w("")
    w("**تحذير تحيز:** اللي بيقيّم هو نفس اللي كتب اللغة. المعيار مكتوب قبل")
    w("التقييم واتطبق على اللغتين بنفس الطريقة، وكل الرسائل الخام موجودة تحت.")
    w("")
    w("## النتيجة")
    w("")

    scores_v1 = {"rabaa": [], "python": []}
    scores_v2 = {"rabaa": [], "python": []}
    kind_v1 = {}
    kind_v2 = {}
    for case in cases:
        kind = get(v2, case, "rabaa")["kind"]
        for lang in ("rabaa", "python"):
            s1 = SCORES_V1[case][lang][0]
            s2 = SCORES_V2[case][lang][0]
            scores_v1[lang].append(s1)
            scores_v2[lang].append(s2)
            kind_v1.setdefault((kind, lang), []).append(s1)
            kind_v2.setdefault((kind, lang), []).append(s2)

    w("| اللغة | v1 (قبل) | v2 (بعد) |")
    w("|---|---|---|")
    w("| رِباع | %.2f | **%.2f** |" % (avg(scores_v1["rabaa"]), avg(scores_v2["rabaa"])))
    w("| بايثون | %.2f | %.2f |" % (avg(scores_v1["python"]), avg(scores_v2["python"])))
    w("")
    w("| نوع الخطأ | رِباع v1 | رِباع v2 | بايثون |")
    w("|---|---|---|---|")
    for kind in KINDS:
        w("| %s | %.2f | %.2f | %.2f |"
          % (KIND_AR[kind], avg(kind_v1[(kind, "rabaa")]),
             avg(kind_v2[(kind, "rabaa")]), avg(kind_v1[(kind, "python")])))
    w("")

    a1 = avg(scores_v1["rabaa"])
    a2 = avg(scores_v2["rabaa"])
    b = avg(scores_v1["python"])
    w("## الحكم")
    w("")
    w("**الجولة الأولى (v1):** الفرق الكلي **%+.2f** من ٣ — صغير. رِباع أوضح" % (a1 - b))
    w("في الأنواع والأقواس (3.00 مقابل 2.00)، وأضعف في أخطاء الأسماء")
    w("(2.00 مقابل 2.83) لأن بايثون بتقترح الاسم الصح ورسالتنا كانت بتنصح نصيحة")
    w("مضلّلة.")
    w("")
    w("**بعد الإصلاح (v2):** المتوسط **%.2f**، والفرق **%+.2f**." % (a2, a2 - b))
    w("")
    w("- أخطاء الأسماء: 2.00 ← 3.00 (بايثون 2.83). الاقتراح اتضاف لكل الحالات")
    w("  الاثنتي عشر، وكل اقتراح كان صح.")
    w("- أخطاء الأنواع والأقواس: زي ما هي (3.00 مقابل 2.00).")
    w("")
    w("**اللي لازم يتقال عن الجولة التانية:** الإصلاح اتعمل عشان يعالج بالظبط")
    w("اللي الجولة الأولى قاسته، فالجولة التانية مش تقييم مستقل — هي قياس")
    w("«هل الإصلاح اشتغل؟». والدرجة 3.00 معناها إن كل رسالة فيها المكوّنات")
    w("التلاتة (مكان + تشخيص + صح)، مش إن تجربة المستخدم مثالية.")
    w("")
    w("**حاجات المعيار مش بيقيسها، وفي صالحنا:**")
    w("")
    w("- فحص الأنواع عندنا **قبل** التشغيل: البرنامج الغلط ما بيشتغلش ولا سطر.")
    w("  بايثون بتفشل وقت التنفيذ، يعني ممكن الكود الغلط يعيش شهور لحد ما المسار")
    w("  ده يتنفّذ.")
    w("- الرسائل عربي، والمستخدم عربي — المعيار بيقيس المحتوى مش اللغة.")
    w("")
    w("**حاجات في صالح بايثون، وبرضه مش في المعيار:**")
    w("")
    w("- دقة المؤشر: بايثون بيشاور على السطر اللي فيه القوس المفتوح؛ رسالتنا")
    w("  ساعات بتشاور على السطر اللي لاحظت فيه المشكلة.")
    w("- نسخة بايثون هنا 3.10.12؛ النسخ الأحدث عندها رسائل syntax أحسن، فالتقييم")
    w("  ده متحفظ في صالح بايثون في خانة الأقواس.")
    w("")
    w("## جدول الحالات")
    w("")
    w("| # | الحالة | النوع | رِباع v1 | رِباع v2 | بايثون |")
    w("|---|---|---|---|---|---|")
    for i, case in enumerate(cases, 1):
        kind = get(v2, case, "rabaa")["kind"]
        w("| %d | `%s` | %s | %d | %d | %d |"
          % (i, case, KIND_AR[kind], SCORES_V1[case]["rabaa"][0],
             SCORES_V2[case]["rabaa"][0], SCORES_V1[case]["python"][0]))
    w("")
    w("## ملاحظات التقييم")
    w("")
    for case in cases:
        for lang in ("rabaa", "python"):
            for tag, sc in (("v1", SCORES_V1), ("v2", SCORES_V2)):
                score, note = sc[case][lang]
                if lang == "python" and tag == "v2":
                    continue
                if score < 3 or "فرق بسيط" in note:
                    name = "رِباع" if lang == "rabaa" else "بايثون"
                    w("- `%s` (%s %s، %d): %s" % (case, name, tag, score, note))
    w("")
    w("## الرسائل الخام — v2 (بعد الإصلاح)")
    w("")
    for case in cases:
        kind = get(v2, case, "rabaa")["kind"]
        w("### `%s` — %s" % (case, KIND_AR[kind]))
        w("")
        for lang in ("rabaa", "python"):
            r = get(v2, case, lang)
            name = "رِباع" if lang == "rabaa" else "بايثون"
            w("**%s** (كود خروج %d):" % (name, r["exit_code"]))
            w("")
            w("```")
            w(r["message"])
            w("```")
            w("")
    w("## ملحق: رسائل v1 لأخطاء الأسماء (قبل/بعد)")
    w("")
    for case in cases:
        if get(v2, case, "rabaa")["kind"] != "name":
            continue
        w("### `%s`" % case)
        w("")
        w("**رِباع v1:**")
        w("")
        w("```")
        w(get(v1, case, "rabaa")["message"])
        w("```")
        w("")
        w("**رِباع v2:**")
        w("")
        w("```")
        w(get(v2, case, "rabaa")["message"])
        w("```")
        w("")
    out = os.path.join(HERE, "RESULTS.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("كتبت %s (%d سطر)" % (out, len(lines)))


if __name__ == "__main__":
    main()
