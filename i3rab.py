#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""الإعراب الكامل — تحليل إعرابي لكل كلمة في الجملة.

المدخل: جملة عربية (مشكَّلة يُفضَّل). المخرج: لكل كلمة نوعها (اسم/فعل/حرف)،
موقعها (مبتدأ، خبر، فاعل، مفعول به، حال، تمييز، مضاف إليه، جار ومجرور…)،
حالتها (مرفوع/منصوب/مجرور/مجزوم/مبني)، علامة إعرابها (ضمة/فتحة/كسرة/سكون،
أو ألف/واو/ياء/ثبوت النون/حذف النون)، والسبب.

القاعدة الأساسية: لما التحليل ما يقدرش يحدد حاجة بثقة، بيقول «مش مدعومة»
ومعاها السبب — ما بيخمّنش.

    from i3rab import analyze, render_table
    result = analyze("كتبَ الطالبُ الدرسَ.")
"""
import json
import re

# ------------------------------------------------------------------ تشكيل
FATHA, DAMMA, KASRA, SUKUN = "َ", "ُ", "ِ", "ْ"
FATHATAN, DAMMATAN, KASRATAN = "ً", "ٌ", "ٍ"
SHADDA, SUKUN2 = "ّ", "ْ"
DIACRITICS = "ًٌٍَُِّْٰٓـ"
TANWIN = (FATHATAN, DAMMATAN, KASRATAN)


def plain_form(bare):
    """الكلمة من غير ألف التنوين في الآخر (مسروراً → مسرور)."""
    if len(bare) > 3 and bare.endswith("ا"):
        return bare[:-1]
    return bare


def strip_diacritics(word):
    """الكلمة من غير تشكيل ولا تطويل."""
    return "".join(ch for ch in word if ch not in DIACRITICS)


def final_mark(word):
    """آخر علامة تشكيل في الكلمة (بعد شيل التطويل)، أو ''."""
    for ch in reversed(word):
        if ch == "ـ":
            continue
        if ch == SHADDA:
            continue
        if ch in DIACRITICS:
            return ch
        return ""
    return ""


def has_tanwin(word):
    return final_mark(word) in TANWIN


def is_definite(word):
    bare = strip_diacritics(word)
    return bare.startswith("ال") or bare in DEMONSTRATIVES or bare in PRONOUNS


# ------------------------------------------------------------ كلمات وظيفية
PREPOSITIONS = {
    "في", "من", "إلى", "على", "عن", "مع", "حتى", "منذ", "عند", "بين",
    "أمام", "خلف", "تحت", "فوق", "حول", "ضد", "نحو", "دون", "سوى", "رغم",
    "خلال", "بعد", "قبل", "لدى", "إلى", "كي", "لكي",
}
# حروف الجر اللي بتتصل بالكلمة
ATTACHED_PREPS = {"ب": "ب", "ل": "ل", "ك": "ك"}

INNA = {"إن", "أن", "كأن", "لكن", "ليت", "لعل"}
KANA = {"كان", "أصبح", "أمسى", "صار", "ليس", "ظل", "بات", "أضحى", "أصبح"}
NASB = {"أن", "لن", "كي", "لكي"}
JAZM = {"لم", "لما", "لا"}
NEGATION = {"ما", "لا", "لم", "لن", "ليس"}
CONJUNCTIONS = {"و", "ف", "ثم", "أو", "بل", "لكن", "أم"}
QUESTION = {"هل", "أ"}
PRONOUNS = {
    "هو", "هي", "هما", "هم", "هن", "أنا", "نحن", "أنت", "أنتِ", "أنتما",
    "أنتم", "أنتن", "إياه", "إياها",
}
DEMONSTRATIVES = {"هذا", "هذه", "هؤلاء", "ذلك", "تلك", "أولئك", "هذان", "هاتان"}
RELATIVES = {"الذي", "التي", "الذين", "اللاتي", "اللذان"}
# حروف جر مشتركة مع غيرها (أن/كي) — بنفصل بالسياق
FIVE_NOUNS = ("أب", "أخ", "حم", "فو", "ذو", "ذي", "ذا")
# أسماء ممنوعة من الصرف (الأشهر) — بتتجر بالفتحة
DIPTOTES = {
    "أحمد", "محمد", "إبراهيم", "يوسف", "عثمان", "عمر", "مكة", "مصر",
    "فاطمة", "خديجة", "زينب", "دمشق", "بغداد", "لندن", "باريس", "ألمانيا",
    "أفضل", "أكبر", "أصغر", "أحسن", "أسوأ", "مساجد", "مفاتيح", "مصابيح",
    "فناجين", "دراهم", "قناديل", "عطشان", "غضبان", "سلمان", "عمران",
}
# أسماء شائعة (عشان ما نغلطش ونحسبها أفعال)
NOUN_LEXICON = {
    "بيت", "يوم", "ولد", "بنت", "طالب", "كتاب", "مدرسة", "قلم", "باب",
    "نور", "أمل", "يد", "وجه", "تمر", "نهر", "أرض", "سماء", "شمس", "قمر",
    "ماء", "هواء", "طعام", "درس", "واجب", "معلم", "معلمة", "طبيب", "مهندس",
    "صديق", "أب", "أم", "أخ", "أخت", "ابن", "ابنة", "رجل", "امرأة", "طفل",
    "مدينة", "قرية", "شارع", "سيارة", "طريق", "عمل", "وقت", "ساعة", "ليل",
    "نهار", "صباح", "مساء", "سنة", "شهر", "أسبوع", "لغة", "كلمة", "جملة",
    "علم", "عالم", "حق", "عدل", "سلام", "حب", "خير", "شر", "جبل", "بحر",
    "شجرة", "زهرة", "مفتاح", "جواب", "سؤال", "امتحان", "نتيجة",
    "فصل", "صف", "فريق", "لاعب", "هدف", "كأس", "مال", "فضة",
}
# أفعال شائعة: الماضي والمضارع (بدون تشكيل)
VERB_PAIRS = {
    "كتب": "يكتب", "ذهب": "يذهب", "قرأ": "يقرأ", "درس": "يدرس",
    "لعب": "يلعب", "أكل": "يأكل", "شرب": "يشرب", "قال": "يقول",
    "نام": "ينام", "جلس": "يجلس", "خرج": "يخرج", "دخل": "يدخل",
    "سمع": "يسمع", "رأى": "يرى", "عمل": "يعمل", "فهم": "يفهم",
    "سأل": "يسأل", "أجاب": "يجيب", "ساعد": "يساعد", "فتح": "يفتح",
    "أغلق": "يغلق", "بنى": "يبني", "اشترى": "يشتري", "باع": "يبيع",
    "وجد": "يجد", "أخذ": "يأخذ", "أعطى": "يعطي", "رجع": "يرجع",
    "وصل": "يصل", "سافر": "يسافر", "تعلم": "يتعلم", "نجح": "ينجح",
    "فشل": "يفشل", "عاد": "يعود", "زار": "يزور", "حضر": "يحضر",
    "غادر": "يغادر", "بدأ": "يبدأ", "انتهى": "ينتهي", "كتب": "يكتب",
    "سلّم": "يسلم", "سلم": "يسلم", "درس": "يدرس", "شاهد": "يشاهد",
    "استمع": "يستمع", "تحدث": "يتحدث", "فكر": "يفكر", "قرر": "يقرر",
    "جاء": "يجيء", "أتى": "يأتي", "حضر": "يحضر", "سلم": "يسلم",
    "صلى": "يصلي", "صام": "يصوم", "حفظ": "يحفظ", "شرح": "يشرح",
    "أنهى": "ينهي", "أكمل": "يكمل", "قدم": "يقدم", "نظر": "ينظر",
    "ابتسم": "يبتسم", "ضحك": "يضحك", "بكى": "يبكي", "وقف": "يقف",
    "قعد": "يقعد", "ركب": "يركب", "نزل": "ينزل", "صعد": "يصعد",
}
PRESENT_STEMS = set(VERB_PAIRS.values())
PAST_VERBS = set(VERB_PAIRS.keys())
# كلمات فيها معنى الفعل من غير وزن الفعل (أسماء فاعل ومفعول) — للحال
HAL_WORDS = {
    "مسرور", "مسرورة", "فرح", "فرحان", "سعيد", "سعيدة", "غاضب", "غاضبة",
    "متعب", "متعب", "متعبة", "نائم", "نائمة", "واقف", "واقفة", "جالس",
    "جالسة", "ضاحك", "ضاحكة", "باكي", "باكية", "سريع", "سريعة", "بطيء",
    "مستعجل", "مستعجلة", "خائف", "خائفة", "هادئ", "هادئة",
}
# ظروف زمان شائعة
ZAMAN = {"اليوم", "أمس", "غدا", "الآن", "صباحا", "مساء", "ليلا", "نهارا",
         "أبدا", "دائما", "قط", "صباح", "مساء", "ظهرا", "عصرا"}

# كلمات التمييز بعد الأعداد والمقاييس
MEASURES = {
    "عشرون", "ثلاثون", "أربعون", "خمسون", "ستون", "سبعون", "ثمانون",
    "تسعون", "مئة", "مائة", "ألف", "مليون", "كيلو", "كيلومتر", "متر",
    "لتر", "طن", "جرام", "نفس", "عشر", "عشرة",
}
ADJECTIVES = {
    "جميل", "جميلة", "كبير", "كبيرة", "صغير", "صغيرة", "جديد", "جديدة",
    "قديم", "قديمة", "مجتهد", "مجتهدة", "ذكي", "ذكية", "طويل", "طويلة",
    "قصير", "قصيرة", "سريع", "سريعة", "بطيء", "بطيئة", "قوي", "قوية",
    "ضعيف", "ضعيفة", "سهل", "سهلة", "صعب", "صعبة", "نظيف", "نظيفة",
    "مفيد", "مفيدة", "مهم", "مهمة", "واضح", "واضحة", "غني", "غنية",
    "فقير", "فقيرة", "سعيد", "سعيدة", "مشهور", "مشهورة",
}

POSITIONS = (
    "مبتدأ", "خبر", "فاعل", "نائب فاعل", "مفعول به", "حال", "تمييز",
    "مضاف إليه", "اسم إنّ", "خبر إنّ", "اسم كان", "خبر كان", "جار ومجرور",
    "حرف جر", "فعل", "حرف نصب", "حرف جزم", "حرف نفي", "حرف عطف", "حرف استفهام",
    "ضمير", "مضاف",
)


class Word(object):
    """كلمة واحدة بعد التحليل الصرفي (قبل ما نحدد موقعها)."""

    def __init__(self, raw, index):
        self.raw = raw
        self.index = index
        self.bare = strip_diacritics(raw)
        self.mark = final_mark(raw)
        self.kind = "?"            # اسم / فعل / حرف
        self.verb_tense = ""       # ماض / مضارع / أمر
        self.number = ""           # مفرد / مثنى / جمع
        self.prefix = ""           # حرف الجر المتصل لو فيه
        self.position = ""
        self.case = ""
        self.case_marker = ""
        self.reason = ""
        self.supported = True
        self.note = ""
        self.definite = is_definite(raw)

    def as_dict(self):
        data = {
            "word": self.raw,
            "bare": self.bare,
            "kind": self.kind,
            "position": self.position,
            "case": self.case,
            "marker": self.case_marker,
            "reason": self.reason,
        }
        if self.note:
            data["note"] = self.note
        if not self.supported:
            data["supported"] = False
        return data


# ------------------------------------------------------- تصنيف الكلمة صرفيًا
def split_attached(word):
    """بيفصل حرف الجر أو العطف المتصل: «بالبيت» → («ب», «البيت»)."""
    bare = strip_diacritics(word)
    for prefix in ("بال", "كال", "لل", "وال", "فال"):
        if bare.startswith(prefix) and len(bare) > len(prefix):
            if prefix in ("بال", "كال", "لل"):
                prep = prefix[0]
                rest = word[len(prefix) - 2:] if prefix != "لل" else word[2:]
                if prefix == "لل":
                    rest = "ال" + word[2:]
                return prep, rest
            conj = prefix[0]
            return conj, "ال" + word[2:]
    if bare.startswith("ب") and len(bare) > 3 and bare[1] == "ا" and bare[2] == "ل":
        return "ب", word[1:]
    return "", word


THARF_STEMS = ("عند", "لدى", "مع", "فوق", "تحت", "أمام", "خلف", "بين",
               "حول", "قبل", "بعد", "خلال", "دون", "وراء")


def _is_tharf(bare):
    """ظرف متصل بضمير: عندي، أمامنا، معه."""
    for stem in THARF_STEMS:
        if bare.startswith(stem) and len(bare) > len(stem):
            rest = bare[len(stem):]
            if rest in ("ي", "ه", "ها", "هم", "هما", "ك", "كم", "نا", "هن"):
                return True
    return False


def five_noun_form(bare):
    """لو الكلمة من الأسماء الخمسة بيرجّع (الاسم، الحرف)، وإلا None."""
    for stem in ("أب", "أخ", "حم", "فو", "ذو"):
        if bare.startswith(stem) and len(bare) > len(stem):
            rest = bare[len(stem):]
            if rest[:1] in ("و", "ا", "ي", "ى"):
                return stem, rest
    return None


def classify(word):
    """يحدد نوع الكلمة: حرف / فعل (وماضيه أو مضارعه) / اسم."""
    w = Word(word, 0)
    bare = w.bare

    if bare in PREPOSITIONS and bare not in ("كي", "لكي"):
        w.kind = "حرف"
        w.position = "حرف جر"
        w.case = "مبني"
        w.case_marker = "لا محل له من الإعراب"
        w.reason = "حرف جر مبني"
        return w
    if bare in INNA:
        w.kind = "حرف"
        w.position = "حرف"
        w.case = "مبني"
        w.case_marker = "لا محل له من الإعراب"
        w.reason = "حرف مشبه بالفعل (إنّ وأخواتها)"
        w.note = "inn"
        return w
    if bare in KANA:
        w.kind = "فعل"
        w.verb_tense = "ماض"
        w.position = "فعل"
        w.case = "مبني"
        w.case_marker = "الفتح"
        w.reason = "فعل ماض ناقص (كان وأخواتها) مبني على الفتح"
        w.note = "kana"
        return w
    if bare in NASB:
        w.kind = "حرف"
        w.position = "حرف نصب"
        w.case = "مبني"
        w.case_marker = "لا محل له من الإعراب"
        w.reason = "حرف نصب للمضارع"
        w.note = "nasb"
        return w
    if bare in JAZM:
        w.kind = "حرف"
        w.position = "حرف جزم" if bare != "لا" else "حرف نفي"
        w.case = "مبني"
        w.case_marker = "لا محل له من الإعراب"
        w.reason = "حرف جزم للمضارع" if bare != "لا" else "لا الناهية الجازمة"
        w.note = "jazm"
        return w
    if bare in CONJUNCTIONS:
        w.kind = "حرف"
        w.position = "حرف عطف"
        w.case = "مبني"
        w.case_marker = "لا محل له من الإعراب"
        w.reason = "حرف عطف"
        w.note = "conj"
        return w
    if bare in QUESTION:
        w.kind = "حرف"
        w.position = "حرف استفهام"
        w.case = "مبني"
        w.case_marker = "لا محل له من الإعراب"
        w.reason = "حرف استفهام"
        return w
    if bare in PRONOUNS:
        w.kind = "اسم"
        w.number = "مفرد"
        w.case = "مبني"
        w.case_marker = "في محل رفع"
        w.reason = "ضمير منفصل مبني"
        w.note = "pronoun"
        return w
    if bare in DEMONSTRATIVES:
        w.kind = "اسم"
        w.number = "مفرد"
        w.case = "مبني"
        w.case_marker = "في محل رفع"
        w.reason = "اسم إشارة مبني"
        w.note = "demonstrative"
        return w
    if bare in RELATIVES:
        w.kind = "اسم"
        w.case = "مبني"
        w.case_marker = "في محل رفع"
        w.reason = "اسم موصول مبني"
        w.note = "relative"
        return w

    # الأفعال: المضارع بالبادئة، والماضي بالوزن أو اللاحقة
    if bare.startswith("ال") or five_noun_form(bare) or bare in DIPTOTES:
        w.kind = "اسم"
        w.number = _noun_number(bare)
        return w
    if _is_tharf(bare):
        w.kind = "اسم"
        w.note = "tharf"
        w.case = "منصوب"
        w.case_marker = "الظرفية"
        w.reason = "ظرف (شبه جملة)"
        return w
    if bare.startswith("ال") or five_noun_form(bare):
        w.kind = "اسم"
        w.number = _noun_number(bare)
        return w
    if _past_suffix_form(bare):
        w.kind = "فعل"
        w.verb_tense = "ماض"
        w.position = "فعل"
        return w
    if len(bare) >= 3 and bare[0] in "يتأن" and bare not in NOUN_LEXICON:
        if bare in PRESENT_STEMS or _looks_present(bare):
            w.kind = "فعل"
            w.verb_tense = "مضارع"
            w.position = "فعل"
            return w
    if _looks_past(bare, w):
        w.kind = "فعل"
        w.verb_tense = "ماض"
        w.position = "فعل"
        return w
    if bare in NOUN_LEXICON or _looks_dual_or_plural(bare):
        w.kind = "اسم"
        w.number = _noun_number(bare)
        return w

    # الأسماء: ال، تنوين، نهايات التثنية والجمع، أو معجم
    if (bare.startswith("ال") or has_tanwin(w.raw) or bare in NOUN_LEXICON
            or bare in DIPTOTES or bare in HAL_WORDS or bare in ADJECTIVES
            or _looks_dual_or_plural(bare) or w.mark in (FATHA, DAMMA, KASRA)):
        w.kind = "اسم"
        w.number = _noun_number(bare)
        return w

    w.kind = "?"
    w.supported = False
    w.reason = "مش قادر أحدد نوع الكلمة: مش في المعجم وملهاش علامة واضحة"
    w.case = "مش مدعومة"
    w.case_marker = "مش مدعومة"
    return w


def _past_suffix_form(bare):
    """ماضٍ واضح من لاحقته: صليتُ، كتبنا، ذهبوا، درسْتَ."""
    if len(bare) < 4 or bare.startswith("ال"):
        return False
    if bare in NOUN_LEXICON or bare in DIPTOTES:
        return False
    if bare.endswith("تم") or bare.endswith("تن") or bare.endswith("تما"):
        return True
    if bare.endswith("نا") or bare.endswith("وا"):
        return bare[:-2] in PAST_VERBS or bare[:-1] in PAST_VERBS
    if bare.endswith("ت") and not bare.endswith(("ات", "وت")):
        return True
    return False


def _looks_present(bare):
    """مضارع: حرف مضارعة + جذر فعل معروف، أو نهاية مضارع مع جذر معروف."""
    if len(bare) < 4 or bare[0] not in "يتأن" or bare.startswith("ال"):
        return False
    middle = bare[1:]
    for end in ("ون", "ين", "ان", "وا", "ن", "ي", "ت", "ا", ""):
        if end and not middle.endswith(end):
            continue
        stem = middle[:len(middle) - len(end)] if end else middle
        for candidate in (stem, stem + "ى", stem + "و", stem + "ي"):
            if candidate in PAST_VERBS:
                return True
    return False


def _looks_past(bare, word):
    """ماضي: في المعجم، أو لاحقة ضمير (ت/نا/وا)، أو فتحة على الآخر."""
    if bare in PAST_VERBS:
        return True
    if len(bare) >= 3 and bare[-1] in "ت" and bare[:-1] in PAST_VERBS:
        return True
    if bare.endswith("نا") and bare[:-2] in PAST_VERBS:
        return True
    if bare.endswith("وا") and bare[:-2] in PAST_VERBS:
        return True
    if bare.endswith("تم") and bare[:-2] in PAST_VERBS:
        return True
    return False


def _past_attached_subject(bare):
    """ماضٍ اتصل بيه ضمير فاعل: كتبتُ، كتبنا، ذهبوا، كتبتَ."""
    if len(bare) < 4:
        return False
    if bare.endswith("تم") or bare.endswith("تن") or bare.endswith("تما"):
        return True
    if bare.endswith("نا") or bare.endswith("وا"):
        return True
    if bare.endswith("ت") and not bare.endswith(("ات", "وت")):
        return True
    return False


def _looks_dual_or_plural(bare):
    return (bare.endswith("ون") or bare.endswith("ين")
            or bare.endswith("ان") or bare.endswith("ات"))


def _noun_number(bare):
    if bare.endswith("ون") or bare.endswith("ين"):
        return "جمع"
    if bare.endswith("ات"):
        return "جمع"
    if bare.endswith("ان") or bare.endswith("ين"):
        return "مثنى"
    return "مفرد"


# --------------------------------------------- علامة الإعراب حسب الحالة
def marker_for(word, case):
    """بيرجّع (العلامة، السبب) للحالة المطلوبة، أو None لو مش مدعومة."""
    bare = word.bare
    # الأسماء الخمسة: أبوك، أخوك، حمو، فوك، ذو
    for stem in FIVE_NOUNS:
        if bare.startswith(stem) and len(bare) > len(stem):
            rest = bare[len(stem):]
            rest = rest[:1]
            if rest in ("و", "وا"):
                if case == "مرفوع":
                    return "الواو", "من الأسماء الخمسة، مرفوع وعلامة رفعه الواو"
                if case == "منصوب":
                    return "الألف", "من الأسماء الخمسة، منصوب وعلامة نصبه الألف"
                return "الياء", "من الأسماء الخمسة، مجرور وعلامة جره الياء"
            if rest in ("ا", "ى"):
                if case == "منصوب":
                    return "الألف", "من الأسماء الخمسة، منصوب وعلامة نصبه الألف"
                if case == "مجرور":
                    return "الياء", "من الأسماء الخمسة، مجرور وعلامة جره الياء"
                return "الواو", "من الأسماء الخمسة، مرفوع وعلامة رفعه الواو"
            if rest == "ي":
                if case == "مجرور":
                    return "الياء", "من الأسماء الخمسة، مجرور وعلامة جره الياء"
                if case == "منصوب":
                    return "الألف", "من الأسماء الخمسة، منصوب وعلامة نصبه الألف"
                return "الواو", "من الأسماء الخمسة، مرفوع وعلامة رفعه الواو"

    # المثنى
    if bare.endswith("ان"):
        if case == "مرفوع":
            return "الألف", "مثنى، مرفوع وعلامة رفعه الألف"
        return "الياء", "مثنى، %s وعلامة %s الياء" % (
            case, "نصبه" if case == "منصوب" else "جره")
    if bare.endswith("ين") and not bare.endswith("ينّ"):
        if bare.startswith("ال") and case != "مرفوع":
            return "الياء", "جمع مذكر سالم، %s وعلامة %s الياء" % (
                case, "نصبه" if case == "منصوب" else "جره")
        if case == "مرفوع":
            # ممكن يكون جمع مذكر سالم مرفوع بالواو — لو الكلمة في الرفع بتتكتب ون
            return None
        return "الياء", "مثنى أو جمع مذكر سالم، %s وعلامة %s الياء" % (
            case, "نصبه" if case == "منصوب" else "جره")
    # جمع مذكر سالم
    if bare.endswith("ون"):
        if case == "مرفوع":
            return "الواو", "جمع مذكر سالم، مرفوع وعلامة رفعه الواو"
        return None
    # جمع مؤنث سالم
    if bare.endswith("ات"):
        if case == "مرفوع":
            return "الضمة", "جمع مؤنث سالم، مرفوع وعلامة رفعه الضمة"
        return "الكسرة", "جمع مؤنث سالم، %s وعلامة %s الكسرة" % (
            case, "نصبه" if case == "منصوب" else "جره")
    # الممنوع من الصرف
    if bare in DIPTOTES or _diptote_pattern(bare):
        if case == "مجرور":
            return "الفتحة", "ممنوع من الصرف، مجرور وعلامة جره الفتحة"
        if case == "منصوب":
            return "الفتحة", "ممنوع من الصرف، منصوب وعلامة نصبه الفتحة"
    # الحركات الظاهرة
    mark = word.mark
    if case == "مرفوع":
        if mark == DAMMA or mark == DAMMATAN:
            return "الضمة", "مرفوع وعلامة رفعه الضمة الظاهرة"
        if mark == "":
            return "الضمة المقدرة", "مرفوع وعلامة رفعه الضمة المقدرة (من غير تشكيل)"
    if case == "منصوب":
        if mark == FATHA or mark == FATHATAN:
            return "الفتحة", "منصوب وعلامة نصبه الفتحة الظاهرة"
        if mark == "":
            return "الفتحة المقدرة", "منصوب وعلامة نصبه الفتحة المقدرة (من غير تشكيل)"
    if case == "مجرور":
        if mark == KASRA or mark == KASRATAN:
            return "الكسرة", "مجرور وعلامة جره الكسرة الظاهرة"
        if mark == "":
            return "الكسرة المقدرة", "مجرور وعلامة جره الكسرة المقدرة (من غير تشكيل)"
    return None


def _diptote_pattern(bare):
    """أوزان الممنوع من الصرف المشهورة (تقريب)."""
    if bare.startswith("أ") and len(bare) == 4 and bare not in NOUN_LEXICON:
        return True
    if bare.startswith("مفاع") or bare.startswith("مفاعيل"):
        return True
    return False


def present_case(word, operator):
    """إعراب الفعل المضارع: مرفوع/منصوب/مجزوم + العلامة."""
    bare = word.bare
    five = (bare.endswith("ون") or bare.endswith("ين")
            or (bare.endswith("ان") and bare[0] in "يتأن")
            or (bare.endswith("وا") and bare[0] in "يتأن")
            or (bare.endswith("ي") and bare[0] in "يتأن" and len(bare) > 4))
    if operator == "jazm":
        if five:
            return "مجزوم", "حذف النون", "من الأفعال الخمسة، مجزوم وعلامة جزمه حذف النون"
        if bare[-1:] in ("و", "ي", "ى"):
            return "مجزوم", "حذف حرف العلة", "معتل الآخر، مجزوم وعلامة جزمه حذف حرف العلة"
        return "مجزوم", "السكون", "مجزوم وعلامة جزمه السكون"
    if operator == "nasb":
        if five:
            return "منصوب", "حذف النون", "من الأفعال الخمسة، منصوب وعلامة نصبه حذف النون"
        return "منصوب", "الفتحة", "منصوب وعلامة نصبه الفتحة"
    if five:
        return "مرفوع", "ثبوت النون", "من الأفعال الخمسة، مرفوع وعلامة رفعه ثبوت النون"
    return "مرفوع", "الضمة", "مرفوع وعلامة رفعه الضمة"


# ------------------------------------------------------------- تحليل الجملة
def _tokens(sentence):
    """تقسيم الجملة لكلمات، مع تنظيف علامات الترقيم."""
    text = sentence.replace("،", " ").replace("؛", " ").replace("؟", " ")
    text = text.replace("!", " ").replace(":", " ").replace("؛", " ")
    text = text.replace(".", " ")
    parts = [p for p in re.split(r"\s+", text.strip()) if p]
    return parts


def analyze(sentence):
    """تحليل إعرابي كامل. بيرجّع قاموس: type، words، unsupported."""
    sentence = (sentence or "").strip()
    if not sentence:
        raise ValueError("الجملة فاضية — اكتب جملة عربية.")
    raw_words = _tokens(sentence)
    if not raw_words:
        raise ValueError("الجملة فاضية — اكتب جملة عربية.")

    words = [classify(w) for w in raw_words]
    unsupported = []

    # حروف الجر المتصلة: بالبيت → ب + البيت
    expanded = []
    for w in words:
        prep, rest = split_attached(w.raw)
        if prep and rest != w.raw:
            p = Word(prep, w.index)
            p.kind = "حرف"
            p.position = "حرف جر"
            p.case = "مبني"
            p.case_marker = "لا محل له من الإعراب"
            p.reason = "حرف جر متصل"
            expanded.append(p)
            expanded.append(classify(rest))
        else:
            expanded.append(w)
    words = expanded

    kind = _sentence_kind(words)
    result = {
        "sentence": sentence,
        "type": kind,
        "words": words,
        "unsupported": unsupported,
    }
    if kind == "جملة اسمية":
        _analyze_nominal(words, unsupported)
    elif kind == "جملة فعلية":
        _analyze_verbal(words, unsupported)
    else:
        unsupported.append("نوع الجملة مش مدعوم: مش قادر أحدد اسمية ولا فعلية")
        for w in words:
            if not w.position:
                w.position = "مش مدعومة"
                w.case = "مش مدعومة"
                w.case_marker = "مش مدعومة"
                w.supported = False
                w.reason = w.reason or "جملة مش مدعومة"

    for w in words:
        if not w.position:
            w.position = "مش مدعومة"
            w.case = "مش مدعومة"
            w.case_marker = "مش مدعومة"
            w.supported = False
            w.reason = w.reason or "موقع الكلمة مش مدعوم في التحليل الحالي"
            unsupported.append("«%s»: %s" % (w.raw, w.reason))
        elif w.kind == "?":
            unsupported.append("«%s»: %s" % (w.raw, w.reason))
    return result


def _sentence_kind(words):
    for w in words:
        if w.kind == "حرف" and w.note in ("conj",):
            continue
        if w.kind == "حرف" and w.position == "حرف استفهام":
            continue
        if w.kind == "فعل" and w.note == "kana":
            return "جملة اسمية"
        if w.kind == "فعل":
            return "جملة فعلية"
        if w.kind == "اسم" and w.note == "tharf":
            return "جملة اسمية"
        if w.kind == "اسم":
            return "جملة اسمية"
        if w.kind == "?":
            return "مش مدعومة"
    return "مش مدعومة"


def _set_case(w, case, position, reason_prefix=""):
    """بيدّي الكلمة موقعها وحالتها وعلامتها."""
    w.position = position
    if w.case == "مبني" and w.note in ("pronoun", "demonstrative", "relative"):
        w.case_marker = "في محل %s" % ("رفع" if case == "مرفوع" else
                                       "نصب" if case == "منصوب" else "جر")
        w.reason = ("%s، %s" % (reason_prefix, w.case_marker) if reason_prefix
                    else "%s %s" % (position, w.case_marker))
        return
    w.case = case
    found = marker_for(w, case)
    if found is None:
        w.case_marker = "مش مدعومة"
        w.supported = False
        w.reason = ("علامة إعراب الكلمة دي مش مدعومة في الحالة %s" % case)
        return
    marker, why = found
    w.case_marker = marker
    w.reason = (reason_prefix + "، " if reason_prefix else "") + why


def _analyze_nominal(words, unsupported):
    i = 0
    n = len(words)
    # تخطي حرف العطف أو الاستفهام في الأول
    start = 0
    while start < n and words[start].kind == "حرف" and (
            words[start].note == "conj" or words[start].position == "حرف استفهام"):
        start += 1
    if start >= n:
        return

    operator = None
    if words[start].kind == "حرف" and words[start].note == "inn":
        operator = "inna"
        words[start].position = "حرف"
        words[start].case = "مبني"
        words[start].case_marker = "لا محل له من الإعراب"
        start += 1
    elif words[start].kind == "فعل" and words[start].note == "kana":
        operator = "kana"
        words[start].position = "فعل"
        start += 1

    # الاسم الأول
    if start >= n:
        unsupported.append("الجملة ناقصة: مفيش اسم بعد الحرف/الفعل الناسخ")
        return
    subject = words[start]
    if subject.kind == "اسم" and subject.note == "tharf":
        subject.position = "خبر مقدم"
        subject.case = "منصوب"
        subject.case_marker = "الظرفية"
        subject.reason = "ظرف في محل رفع خبر مقدم"
        rest = words[start + 1:]
        if rest:
            _set_case(rest[0], "مرفوع", "مبتدأ مؤخر",
                      "مبتدأ مؤخر بعد شبه الجملة")
            _rest_nominal(rest[1:], unsupported, rest[0], rest[0])
        return

    if subject.kind == "حرف" and subject.position == "حرف جر":
        # جملة تبدأ بجار ومجرور: خبر مقدم
        jarr, majrur, end = _take_jarr(words, start)
        for w in (jarr, majrur):
            if w is not None:
                w.position = "جار ومجرور"
                w.case = "مبني" if w.kind == "حرف" else "مجرور"
                if w.kind == "حرف":
                    w.case_marker = "لا محل له من الإعراب"
                    w.reason = "حرف جر"
                else:
                    found = marker_for(w, "مجرور")
                    if found:
                        w.case_marker, w.reason = found
                        w.reason = "اسم مجرور بعد حرف الجر"
                    else:
                        _set_case(w, "مجرور", "جار ومجرور")
        # الاسم اللي بعدها مبتدأ مؤخر
        rest = words[end:]
        if rest:
            first = rest[0]
            _set_case(first, "مرفوع", "مبتدأ مؤخر",
                      "مبتدأ مؤخر بعد شبه الجملة")
            _rest_nominal(rest[1:], unsupported, first)
        return

    if subject.kind != "اسم":
        unsupported.append("أول كلمة في الجملة الاسمية مش اسم واضح")
        return

    if operator == "inna":
        _set_case(subject, "منصوب", "اسم إنّ", "اسم إنّ منصوب")
    elif operator == "kana":
        _set_case(subject, "مرفوع", "اسم كان", "اسم كان مرفوع")
    else:
        # مضاف؟ لو مفيش ال ولا تنوين واللي بعدها اسم
        if (not subject.definite and not has_tanwin(subject.raw)
                and start + 1 < n and words[start + 1].kind == "اسم"):
            subject.position = "مبتدأ"
            subject.case = "مرفوع"
            found = marker_for(subject, "مرفوع")
            if found:
                subject.case_marker, subject.reason = found
            subject.note = (subject.note + " مضاف").strip()
        else:
            _set_case(subject, "مرفوع", "مبتدأ")

    i = start + 1
    if i < n:
        i = _nominal_predicate(words, i, unsupported, operator, subject)
    prev = words[i - 1] if i > 0 else None
    _rest_nominal(words[i:], unsupported, subject, prev)


def _nominal_predicate(words, i, unsupported, operator, subject):
    """خبر المبتدأ أو خبر الناسخ، ويرجّع المؤشر بعد الخبر."""
    n = len(words)
    w = words[i]
    if w.kind == "حرف" and w.position == "حرف جر":
        jarr, majrur, end = _take_jarr(words, i)
        if jarr:
            jarr.position = "جار ومجرور"
            jarr.case = "مبني"
            jarr.case_marker = "لا محل له من الإعراب"
            jarr.reason = "حرف جر، والجار والمجرور خبر"
        if majrur:
            majrur.position = "جار ومجرور"
            majrur.case = "مجرور"
            found = marker_for(majrur, "مجرور")
            if found:
                majrur.case_marker, majrur.reason = found
                majrur.reason = "اسم مجرور، والجار والمجرور خبر"
            else:
                _set_case(majrur, "مجرور", "جار ومجرور")
        return end

    if w.kind == "فعل":
        # جملة فعلية في محل رفع خبر
        w.position = "فعل"
        _verb_case(w, operator=None)
        inner = words[i + 1:]
        five = (w.verb_tense == "مضارع" and
                (w.bare.endswith("ون") or w.bare.endswith("ين")
                 or w.bare.endswith("ان") or w.bare.endswith("وا")
                 or (w.bare.endswith("ي") and len(w.bare) > 4)))
        if five:
            w.reason = w.reason + "، والفاعل ضمير متصل في محل رفع"
            if inner and inner[0].kind == "اسم":
                _set_case(inner[0], "منصوب", "مفعول به",
                          "مفعول به للفعل في جملة الخبر")
                return i + 2
            return i + 1
        if inner and inner[0].kind == "اسم":
            _set_case(inner[0], "مرفوع", "فاعل", "فاعل للفعل في جملة الخبر")
            if len(inner) > 1 and inner[1].kind == "اسم":
                _set_case(inner[1], "منصوب", "مفعول به",
                          "مفعول به للفعل في جملة الخبر")
                return i + 3
            return i + 2
        return i + 1

    if w.kind == "اسم":
        if operator == "inna":
            _set_case(w, "مرفوع", "خبر إنّ", "خبر إنّ مرفوع")
        elif operator == "kana":
            _set_case(w, "منصوب", "خبر كان", "خبر كان منصوب")
        else:
            _set_case(w, "مرفوع", "خبر")
        return i + 1

    unsupported.append("خبر الجملة الاسمية مش مدعوم")
    return i + 1


def _take_jarr(words, i):
    """بياخد حرف جر + الاسم المجرور بعده."""
    jarr = words[i]
    majrur = words[i + 1] if i + 1 < len(words) else None
    end = i + 2 if majrur is not None else i + 1
    return jarr, majrur, end


def _rest_nominal(rest, unsupported, subject, prev=None):
    """باقي الجملة الاسمية: مضاف إليه، حال، تمييز، أو جار ومجرور."""
    i = 0
    while i < len(rest):
        w = rest[i]
        if w.kind == "حرف" and w.position == "حرف جر":
            jarr, majrur, end = _take_jarr(rest, i)
            jarr.position = "جار ومجرور"
            jarr.case = "مبني"
            jarr.case_marker = "لا محل له من الإعراب"
            jarr.reason = "حرف جر"
            if majrur:
                _set_case(majrur, "مجرور", "جار ومجرور",
                          "اسم مجرور بعد حرف الجر")
            i = end
            continue
        before_word = rest[i - 1] if i > 0 else prev
        if (w.kind == "اسم" and before_word is not None
                and plain_form(w.bare) in ADJECTIVES
                and before_word.kind == "اسم" and not before_word.definite):
            _set_case(w, before_word.case or "مرفوع", "نعت", "نعت تابع")
            i += 1
            continue
        if w.kind == "اسم" and plain_form(w.bare) in ZAMAN:
            w.position = "ظرف زمان"
            w.case = "منصوب"
            w.case_marker = "الظرفية"
            w.reason = "ظرف زمان منصوب"
            i += 1
            continue
        if w.kind == "اسم" and plain_form(w.bare) in HAL_WORDS:
            _set_case(w, "منصوب", "حال", "حال منصوب")
            i += 1
            continue
        before = rest[i - 1] if i > 0 else prev
        if (w.kind == "اسم" and before is not None
                and plain_form(before.bare) in MEASURES):
            _set_case(w, "منصوب", "تمييز", "تمييز منصوب")
            i += 1
            continue
        if w.kind == "اسم" and i > 0 and rest[i - 1].kind == "اسم":
            _set_case(w, "مجرور", "مضاف إليه", "مضاف إليه مجرور")
            i += 1
            continue
        w.position = "مش مدعومة"
        w.case = "مش مدعومة"
        w.case_marker = "مش مدعومة"
        w.supported = False
        w.reason = "موقع الكلمة مش مدعوم في الجملة الاسمية"
        unsupported.append("«%s»: %s" % (w.raw, w.reason))
        i += 1


def _verb_case(w, operator=None):
    """إعراب الفعل: ماض مبني، ومضارع مرفوع/منصوب/مجزوم."""
    if w.verb_tense == "ماض":
        w.case = "مبني"
        w.case_marker = "الفتح"
        w.reason = "فعل ماض مبني على الفتح"
        return
    if w.verb_tense == "مضارع":
        case, marker, why = present_case(w, operator)
        w.case = case
        w.case_marker = marker
        w.reason = why
        return
    w.case = "مبني"
    w.case_marker = "مش مدعومة"
    w.supported = False
    w.reason = "نوع الفعل مش مدعوم"


def _analyze_verbal(words, unsupported):
    n = len(words)
    i = 0
    # حروف قبل الفعل: عطف، استفهام، نصب، جزم، نفي
    operator = None
    while i < n and words[i].kind == "حرف":
        w = words[i]
        if w.note == "nasb":
            operator = "nasb"
        elif w.note == "jazm":
            operator = "jazm"
        i += 1
    if i >= n:
        unsupported.append("مفيش فعل بعد الحروف")
        return
    verb = words[i]
    if verb.kind != "فعل":
        unsupported.append("أول كلمة في الجملة الفعلية مش فعل واضح")
        return
    verb.position = "فعل"
    _verb_case(verb, operator)
    i += 1

    # الفاعل: في الأفعال الخمسة الفاعل ضمير متصل في الفعل نفسه
    five_verb = (verb.verb_tense == "مضارع" and
                 (verb.bare.endswith("ون") or verb.bare.endswith("ين")
                  or verb.bare.endswith("ان") or verb.bare.endswith("وا")
                  or (verb.bare.endswith("ي") and len(verb.bare) > 4)))
    if five_verb or _past_attached_subject(verb.bare):
        verb.reason = verb.reason + "، والفاعل ضمير متصل في محل رفع"
        subject = None
    elif i >= n:
        unsupported.append("الجملة ناقصة: مفيش فاعل")
        return
    else:
        subject = words[i]
        if subject.kind == "حرف":
            verb.reason = verb.reason + "، والفاعل ضمير مستتر أو متصل"
            subject = None
        elif subject.note == "pronoun":
            subject.position = "فاعل"
            subject.case = "مبني"
            subject.case_marker = "في محل رفع"
            subject.reason = "ضمير منفصل في محل رفع فاعل"
        elif subject.kind == "اسم":
            _set_case(subject, "مرفوع", "فاعل")
        else:
            unsupported.append("الفاعل مش اسم واضح")
            subject.position = "مش مدعومة"
            subject.supported = False
            subject.case = "مش مدعومة"
            subject.case_marker = "مش مدعومة"
            subject.reason = "مش قادر أحدد الفاعل"
        if subject is not None:
            i += 1

    # المفعول به والجار والمجرور والحال والتمييز
    has_object = False
    while i < n:
        w = words[i]
        if w.kind == "حرف" and w.position == "حرف جر":
            jarr, majrur, end = _take_jarr(words, i)
            jarr.position = "جار ومجرور"
            jarr.case = "مبني"
            jarr.case_marker = "لا محل له من الإعراب"
            jarr.reason = "حرف جر، والجار والمجرور متعلق بالفعل"
            if majrur:
                _set_case(majrur, "مجرور", "جار ومجرور",
                          "اسم مجرور، والجار والمجرور متعلق بالفعل")
            i = end
            continue
        if w.kind == "حرف" and w.note == "conj":
            w.position = "حرف عطف"
            w.case = "مبني"
            w.case_marker = "لا محل له من الإعراب"
            w.reason = "حرف عطف"
            i += 1
            continue
        if w.kind == "اسم":
            if plain_form(w.bare) in ZAMAN:
                w.position = "ظرف زمان"
                w.case = "منصوب"
                w.case_marker = "الظرفية"
                w.reason = "ظرف زمان منصوب"
                i += 1
                continue
            if plain_form(w.bare) in HAL_WORDS:
                _set_case(w, "منصوب", "حال", "حال منصوب")
                i += 1
                continue
            if not has_object:
                _set_case(w, "منصوب", "مفعول به")
                has_object = True
                i += 1
                continue
            if plain_form(w.bare) in HAL_WORDS:
                _set_case(w, "منصوب", "حال", "حال منصوب")
                i += 1
                continue
            if i > 0 and plain_form(words[i - 1].bare) in MEASURES:
                _set_case(w, "منصوب", "تمييز", "تمييز منصوب")
                i += 1
                continue
            if i > 0 and words[i - 1].kind == "اسم" and not words[i - 1].definite:
                _set_case(w, "مجرور", "مضاف إليه", "مضاف إليه مجرور")
                i += 1
                continue
            w.position = "مش مدعومة"
            w.case = "مش مدعومة"
            w.case_marker = "مش مدعومة"
            w.supported = False
            w.reason = "موقع الكلمة مش مدعوم في الجملة الفعلية"
            unsupported.append("«%s»: %s" % (w.raw, w.reason))
            i += 1
            continue
        w.position = "مش مدعومة"
        w.case = "مش مدعومة"
        w.case_marker = "مش مدعومة"
        w.supported = False
        w.reason = "موقع الكلمة مش مدعوم في الجملة الفعلية"
        unsupported.append("«%s»: %s" % (w.raw, w.reason))
        i += 1


# ------------------------------------------------------------------ الإخراج
def to_json(result):
    data = {
        "sentence": result["sentence"],
        "type": result["type"],
        "words": [w.as_dict() for w in result["words"]],
        "unsupported": result["unsupported"],
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def render_table(result):
    """جدول نصي: الكلمة | النوع | الموقع | الحالة | العلامة | السبب."""
    rows = [("الكلمة", "النوع", "الموقع", "الحالة", "العلامة", "السبب")]
    for w in result["words"]:
        rows.append((w.raw, w.kind, w.position, w.case, w.case_marker,
                     w.reason))
    widths = []
    for col in range(6):
        width = 4
        for row in rows:
            width = max(width, len(row[col]))
        widths.append(min(width, 70))
    lines = ["الإعراب: %s" % result["type"], ""]
    for index, row in enumerate(rows):
        cells = []
        for col, cell in enumerate(row):
            if len(cell) > widths[col]:
                cell = cell[:widths[col] - 1] + "…"
            cells.append(cell + " " * (widths[col] - len(cell)))
        lines.append("  ".join(cells).rstrip())
        if index == 0:
            lines.append("  ".join("-" * widths[col] for col in range(6)))
    if result["unsupported"]:
        lines.append("")
        lines.append("مش مدعومة:")
        for item in result["unsupported"]:
            lines.append("  - " + item)
    return "\n".join(lines)


def analyze_text(sentence):
    return render_table(analyze(sentence))
