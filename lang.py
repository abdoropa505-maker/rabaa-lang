#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
رِباع (Rabaa) — a small programming language.
Words are English; the grammar is Arabic nahw (نحو).

    python3 lang.py program.lang

النحو: جملة فعلية (فعل + فاعل + مفعول)، جملة اسمية (مبتدأ + خبر)،
وإعراب: دور الكلمة يتحدد من العلامة في آخرها لا من موقعها.
"""
import io
import math
import os
import sys
import time

# ملاحظة عن سرعة بدء التشغيل: difflib وjson وshutil وre بيتحملوا جوّه الدوال
# اللي بتستخدمهم، مش هنا. تحميلهم عند البدء كان بياخد ~6 مللي في كل تشغيل
# حتى لو البرنامج مش محتاجهم.

# --------------------------------------------------------------------------
# الإصدار: ملف VERSION هو المصدر الوحيد
# --------------------------------------------------------------------------

VERSION_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "VERSION")


def read_version():
    """رقم الإصدار من ملف VERSION.

    لو الملف مش جنب الموديول (بعد التثبيت) بنقراه من بيانات الحزمة،
    ولو الاتنين مش موجودين: 0.0.0.
    """
    try:
        with open(VERSION_FILE, encoding="utf-8") as f:
            text = f.read().strip()
        if text:
            return text
    except OSError:
        pass
    try:
        from importlib.metadata import version as _dist_version
    except Exception:
        return "0.0.0"
    for dist in ("rabaa", "rabaa-lang"):
        try:
            return _dist_version(dist)
        except Exception:
            continue
    return "0.0.0"


VERSION = read_version()


# --------------------------------------------------------------------------
# أخطاء اللغة
# --------------------------------------------------------------------------

# وسايط البرنامج اللي بتتبعت بعد اسم الملف: rabaa prog.lang a b
PROGRAM_ARGS = []

# أنواع السجلات المعرّفة في البرنامج: الاسم → [(حقل، نوع), ...]
RECORD_TYPES = {}


class Record(dict):
    """قاموس بحقول ثابتة ونوع معروف: student{name: "سارة", age: 20}."""

    def __init__(self, type_name, fields, values):
        dict.__init__(self, zip([f[0] for f in fields], values))
        self.type_name = type_name
        self.fields = list(fields)


class RabaaExit(Exception):
    """خروج بكود اختاره البرنامج (call exit with 3)."""

    def __init__(self, code):
        Exception.__init__(self, code)
        self.code = code


class RabaaError(Exception):
    """خطأ نحوي (وقت التحليل) أو خطأ وقت التنفيذ."""

    def __init__(self, line, message, expected=None, phase="نحوي", col=None,
                 src_lines=None, fix=None, kind="error"):
        self.line = line
        self.message = message
        self.expected = expected
        self.phase = phase
        self.kind = kind
        self.col = col
        self.src_lines = src_lines
        self.fix = fix
        super().__init__(message)

    def render(self):
        out = ["خطأ %s — السطر %d:" % (self.phase, self.line)]
        if self.src_lines and 0 < self.line <= len(self.src_lines):
            text = self.src_lines[self.line - 1]
            out.append("    " + text)
            if self.col and self.col > 0:
                out.append("    " + " " * (self.col - 1) + "^")
        if self.col and self.col > 0:
            out.append("العمود: %d" % self.col)
        out.append("المشكلة: " + self.message)
        if self.expected:
            out.append("المتوقع: " + self.expected)
        if self.fix:
            out.append("الإصلاح: " + self.fix)
        return "\n".join(out)


# --------------------------------------------------------------------------
# المحلِّل الصرفي (lexer)
# --------------------------------------------------------------------------

# علامات الإعراب: تلتصق بآخر الاسم فتحدد دوره
MARKERS = ("!", "?", ":")
# العلامات بالعربي كمان: «اسم؟» زي «اسم?» بالظبط. العربي بيكتب استفهامه
# بالعربي، فلغة بنيتها عربية لازم تقبله.
ARABIC_MARKERS = {"\u061f": "?"}
MARKER_NAMES = {
    "!": "علامة البناء (ثابت)",
    "?": "علامة الإعراب (متغيّر)",
    ":": "علامة التعريف (تعريف)",
}

# حروف عربية: بنستخدمها عشان نعرف الاسم عربي ولا لأ (قاعدة R4 ورسائل الخطأ).
ARABIC_LETTERS = set("أإآاؤئءبتثجحخدذرزسشصضطظعغفقكلمنهويىة")


def is_arabic_name(name):
    """الاسم فيه حرف عربي؟"""
    return any(ch in ARABIC_LETTERS for ch in (name or ""))


def name_min_length(name):
    """أقل طول مقبول للاسم: حرفين للعربي (صف، سن) وتلاتة لغير العربي."""
    return 2 if is_arabic_name(name) else 3


# التشكيل (الشدّة والفتحة والضمة والكسرة والسكون والتنوين...). بيتشال من
# الكلمة قبل مطابقة القاموس، فـ«زوّد» بالشدّة زي «زود» بالظبط، والاسم
# «اسْم» و«اسم» اسم واحد.
TASHKEEL = set("\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0653"
               "\u0654\u0655\u0656\u0657\u0658\u065f\u0670")


def strip_tashkeel(text):
    """الكلمة من غير تشكيل."""
    if not any(ch in TASHKEEL for ch in text):
        return text
    return "".join(ch for ch in text if ch not in TASHKEEL)


def strip_table(mapping):
    """جدول قاموس مفاتيحه من غير تشكيل."""
    return dict((strip_tashkeel(k), v) for k, v in mapping.items())



OPS2 = ("==", "!=", "<=", ">=")
OPS1 = "+-*/%<>"
PUNCT = "()[],{}:"

RESERVED = {
    # أفعال
    "print", "set", "add", "put", "take", "call", "return",
    "delete", "insert", "pop",
    # أدوات الربط والشرط والتكرار
    "if", "then", "else", "elif", "end", "each", "do", "while",
    # الأنواع ومعالجة الأخطاء
    "gives", "try", "catch",
    # الاستيراد
    "use", "export", "for",
    # حروف
    "in", "from", "to", "with", "of", "at", "and", "or", "not",
    # أنواع
    "number", "text", "truth", "list", "map", "any",
    # قيم منطقية
    "true", "false",
}

TYPE_WORDS = {"number", "text", "truth", "list", "map", "any"}


# ---------------------------------------------------------------- لغات الكلمات
# كل لغة قاموس في keywords/<code>.json: الكلمة المحجوزة (المعنى الداخلي) →
# الكلمة في اللغة دي. إضافة لغة = ملف جديد بس، من غير أي كود.
KEYWORDS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "keywords")


def keywords_dir():
    """مجلد القواميس: متغيّر البيئة RABAA_KEYWORDS_DIR، وإلا keywords/ جنب lang.py."""
    return os.environ.get("RABAA_KEYWORDS_DIR") or KEYWORDS_DIR


KEYWORD_CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "keywords_tables.py")


def keyword_cache_is_fresh(directory):
    """الكاش المتولّد أحدث من كل ملفات JSON؟ لو لأ، بنقرا JSON على طول."""
    try:
        cache_time = os.path.getmtime(KEYWORD_CACHE)
        newest = 0.0
        for name in os.listdir(directory):
            if name.endswith(".json"):
                newest = max(newest, os.path.getmtime(os.path.join(directory, name)))
    except OSError:
        return False
    return cache_time >= newest


def tables_from_cache():
    """القواميس من الكاش المتولّد (keywords_tables.py).

    دي نفس بيانات keywords/*.json، فاللي بيتثبّت بـpip (من غير ملفات JSON)
    بيلاقي الكلمات زي ما هي.
    """
    tables = {}
    try:
        import keywords_tables
        for code, info in keywords_tables.TABLES.items():
            tables[code] = {"name": info["name"],
                            "to_canonical": strip_table(info["to_canonical"])}
        return tables, strip_table(keywords_tables.MERGED)
    except Exception:
        return {}, {}


def load_keyword_tables(directory=None):
    """القواميس: من كاش بايثون متولّد لو حديث، وإلا من ملفات JSON.

    الكاش بيتولّد بـ`python3 tools/gen_keywords.py`، و`tests/keywords.py`
    بيتأكد إنه مطابق للملفات. أي ملف JSON جديد بيخلّي الكاش قديم، فبنرجع
    لقراءة JSON (أبطأ بس صح) لحد ما حد يولّد الكاش من تاني.

    لو مجلد JSON مش موجود (زي تثبيت `pip install rabaa`، اللي بيحط الموديولات
    بس)، بناخد القواميس من الكاش المتولّد — نفس المحتوى بالحرف.
    """
    directory = directory or keywords_dir()
    tables = {}
    merged = {}
    if not os.path.isdir(directory):
        return tables_from_cache()
    if keyword_cache_is_fresh(directory):
        return tables_from_cache()
    import json
    for name in sorted(os.listdir(directory)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(directory, name)
        try:
            with io.open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        code = str(data.get("code") or name[:-5])
        words = data.get("keywords") or {}
        mapping = {}
        for canonical, surface in words.items():
            if not canonical or not surface:
                continue
            mapping[str(surface)] = str(canonical)
        mapping = strip_table(mapping)
        tables[code] = {"name": str(data.get("name") or code), "to_canonical": mapping}
        for surface, canonical in mapping.items():
            merged.setdefault(surface, canonical)
    return tables, merged


LANGUAGE_TABLES, KEYWORD_TOKENS = load_keyword_tables()


def language_words(code):
    """قاموس لغة واحدة: معنى داخلي → الكلمة اللي تتكتب في اللغة دي."""
    table = LANGUAGE_TABLES.get(code) or LANGUAGE_TABLES.get("en") or {}
    return {canonical: surface for surface, canonical in table.get("to_canonical", {}).items()}


def raw_language_words(code):
    """زي `language_words` بس بالكلمة زي ما مكتوبة في الملف (بالتشكيل).

    المطابقة وقت التشغيل بتشيل التشكيل، لكن العرض في الوثائق لازم يوري
    الكلمة اللي الناس بتكتبها: «زوّد» مش «زود».
    """
    import json
    path = os.path.join(keywords_dir(), "%s.json" % code)
    try:
        with io.open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return {str(k): str(v) for k, v in (data.get("keywords") or {}).items()}


def parse_lang_pragma(line):
    """كود اللغة من سطر تعليق زي «-- lang: ar»، أو None.

    بديل يدوي عن regex عشان وحدة `re` مش تتحمّل عند بدء التشغيل.
    """
    text = line.strip()
    if text.startswith("--"):
        text = text[2:]
    elif text.startswith("#"):
        text = text[1:]
    else:
        return None
    text = text.strip()
    if not text.startswith("lang"):
        return None
    text = text[4:].lstrip()
    if not text.startswith(":"):
        return None
    code = text[1:].strip()
    if not code:
        return None
    first = code[0]
    if not (first.isascii() and first.isalpha()):
        return None
    for ch in code:
        if not (ch.isascii() and (ch.isalnum() or ch in "_-")):
            return None
    return code


def detect_language(path, source):
    """لغة البرنامج: سطر «-- lang: ar» في الأول، وإلا امتداد الملف، وإلا en."""
    for line in (source or "").splitlines()[:5]:
        code = parse_lang_pragma(line)
        if code:
            return code
    name = os.path.basename(path or "")
    parts = name.split(".")
    if len(parts) >= 3 and parts[-1] == "lang" and parts[-2] in LANGUAGE_TABLES:
        return parts[-2]
    return "en"


class Token(object):
    __slots__ = ("kind", "value", "line", "col", "marker", "raw")

    def __init__(self, kind, value, line, col, marker=None, raw=None):
        self.kind = kind
        self.value = value
        self.line = line
        self.col = col
        self.marker = marker
        # الكلمة زي ما اتكتبت في الملف (قبل تحويل المرادفات)
        self.raw = value if raw is None else raw

    def show(self):
        if self.kind == "NL":
            return "نهاية السطر"
        if self.kind == "EOF":
            return "نهاية الملف"
        if self.kind == "NAME":
            return "الاسم %s%s" % (self.value, self.marker)
        if self.kind == "TEXT":
            return 'النص "%s"' % self.value
        return "«%s»" % (self.value,)

    def __repr__(self):
        return "<%s %r %d:%d>" % (self.kind, self.value, self.line, self.col)


def lex(src, src_lines=None):
    toks = []
    i = 0
    n = len(src)
    line = 1
    col = 1

    def err(msg, expected, at_line=None, at_col=None):
        raise RabaaError(at_line or line, msg, expected, "نحوي",
                        at_col or col, src_lines)

    while i < n:
        c = src[i]

        if c in " \t\r":
            i += 1
            col += 1
            continue

        if c == "\n":
            toks.append(Token("NL", "\n", line, col))
            i += 1
            line += 1
            col = 1
            continue

        # تعليق: # أو --
        if c == "#" or src[i:i + 2] == "--":
            while i < n and src[i] != "\n":
                i += 1
            continue

        if c == '"':
            start_line, start_col = line, col
            i += 1
            col += 1
            buf = []
            while True:
                if i >= n:
                    raise RabaaError(start_line, "نص غير مغلق",
                                    'علامة تنصيص " لإغلاق النص', "نحوي",
                                    start_col, src_lines)
                ch = src[i]
                if ch == "\n":
                    raise RabaaError(start_line, "النص لا يمتد على سطرين",
                                    'إغلاق النص بـ " قبل نهاية السطر', "نحوي",
                                    start_col, src_lines)
                if ch == "\\":
                    i += 1
                    col += 1
                    if i >= n:
                        raise RabaaError(start_line, "نص غير مغلق",
                                        'علامة تنصيص " لإغلاق النص', "نحوي",
                                        start_col, src_lines)
                    esc = src[i]
                    buf.append({"n": "\n", "t": "\t", '"': '"', "\\": "\\"}.get(esc, esc))
                    i += 1
                    col += 1
                    continue
                if ch == '"':
                    i += 1
                    col += 1
                    break
                buf.append(ch)
                i += 1
                col += 1
            toks.append(Token("TEXT", "".join(buf), start_line, start_col))
            continue

        if c.isdigit():
            start_line, start_col = line, col
            j = i
            while j < n and (src[j].isdigit() or
                             (src[j] == "." and j + 1 < n and src[j + 1].isdigit())):
                j += 1
            text = src[i:j]
            value = float(text) if "." in text else int(text)
            toks.append(Token("NUM", value, start_line, start_col))
            col += j - i
            i = j
            continue

        if c.isalpha() or c == "_":
            start_line, start_col = line, col
            j = i
            while j < n and (src[j].isalnum() or src[j] == "_"
                             or src[j] in TASHKEEL):
                j += 1
            raw_word = src[i:j]
            word = strip_tashkeel(raw_word)
            marker = None
            k = j
            if k < n and (src[k] in MARKERS or src[k] in ARABIC_MARKERS):
                mark = ARABIC_MARKERS.get(src[k], src[k])
                if not (mark == "!" and k + 1 < n and src[k + 1] == "="):
                    marker = mark
                    k += 1
            raw_word = word
            # الكلمة من غير علامة إعراب: لو مرادف في أي قاموس، بتتحوّل للمعنى
            # الداخلي. اللي معاها ? أو ! بتفضل اسم زي ما هي.
            if not marker and word in KEYWORD_TOKENS:
                word = KEYWORD_TOKENS[word]
            if marker and word in RESERVED:
                raise RabaaError(start_line,
                                "لا تُوضع علامة إعراب على كلمة محجوزة: %s%s"
                                % (raw_word, marker),
                                "اسم من عندك مثل x? أو pi! أو f:", "نحوي",
                                start_col, src_lines)
            toks.append(Token("NAME" if marker else "WORD", word,
                              start_line, start_col, marker, raw_word))
            col += k - i
            i = k
            continue

        two = src[i:i + 2]
        if two in OPS2:
            toks.append(Token("OP", two, line, col))
            i += 2
            col += 2
            continue

        if c in OPS1:
            toks.append(Token("OP", c, line, col))
            i += 1
            col += 1
            continue

        if c in PUNCT:
            toks.append(Token(c, c, line, col))
            i += 1
            col += 1
            continue

        err("رمز غير معروف: %r" % (c,), "حرف من حروف اللغة")

    toks.append(Token("EOF", "", line, col))
    return toks


# --------------------------------------------------------------------------
# شجرة الجملة (AST)
# --------------------------------------------------------------------------

class Node(object):
    # col: عمود بداية العقدة في سطرها (1 = أول حرف)، و0 يعني مش معروف.
    # الفاحص بيستخدمه عشان رسالة النوع تشاور على المكان الصح زي النحوي.
    __slots__ = ("kind", "line", "col", "a", "b", "c", "d")

    def __init__(self, kind, line, a=None, b=None, c=None, d=None, col=0):
        self.kind = kind
        self.line = line
        self.col = col
        self.a = a
        self.b = b
        self.c = c
        self.d = d

    def __repr__(self):
        return "<%s:%d>" % (self.kind, self.line)


# --------------------------------------------------------------------------
# المحلِّل النحوي (parser)
# --------------------------------------------------------------------------

VERBS = ("print", "set", "add", "put", "take", "call", "return",
         "delete", "insert", "pop")
PP_FOR_VERB = {
    "set": ("at", "in"),
    "add": ("to",),
    "put": ("in",),
    "take": ("from",),
    "pop": ("from",),
    "delete": ("from",),
    "insert": ("at", "in"),
}


VERBS_EN = "print, set, add, put, take, call, return"
VERBS_AR = "اطبع، ضع، زوّد، حط، خد، نادي، رجّع"


def verb_hint(line_text):
    """أسماء الأفعال بلغة البرنامج: عربي لو السطر عربي، وإلا إنجليزي."""
    return VERBS_AR if is_arabic_name(line_text) else VERBS_EN


class Parser(object):
    def __init__(self, toks, src_lines):
        self.toks = toks
        self.i = 0
        self.src_lines = src_lines

    # ------------------------------------------------------------ أدوات
    def peek(self, k=0):
        j = self.i + k
        if j >= len(self.toks):
            j = len(self.toks) - 1
        return self.toks[j]

    def advance(self):
        t = self.toks[self.i]
        if t.kind != "EOF":
            self.i += 1
        return t

    def skip_nl(self):
        while self.peek().kind == "NL":
            self.advance()

    def at_word(self, *words):
        t = self.peek()
        return t.kind == "WORD" and t.value in words

    def at_stmt_end(self, k=0):
        t = self.peek(k)
        if t.kind in ("NL", "EOF"):
            return True
        return t.kind == "WORD" and t.value in ("end", "else", "elif")

    def fail(self, tok, problem, expected, fix):
        raise RabaaError(tok.line, problem, expected, "نحوي", tok.col,
                        self.src_lines, fix)

    def expect_word(self, word, where):
        t = self.peek()
        if not (t.kind == "WORD" and t.value == word):
            self.fail(t, "المتوقع كلمة «%s» %s، لكن وجدت %s."
                      % (word, where, t.show()),
                      "كلمة «%s»" % word,
                      "أضف «%s» في المكان ده." % word)
        return self.advance()

    # ------------------------------------------------------------ البرنامج
    def parse_program(self):
        stmts = []
        self.skip_nl()
        while self.peek().kind != "EOF":
            stmts.append(self.parse_statement())
            self.skip_nl()
        return stmts

    def parse_statement(self):
        self.skip_nl()
        t = self.peek()

        if t.kind == "NAME":
            if t.marker == ":":
                # student: record … end  مقابل  fn: of … end
                after = self.peek(1)
                if after.kind == "WORD" and after.value == "record":
                    self.advance()
                    self.advance()
                    return self.parse_recorddef(t.value, t.line)
                return self.parse_funcdef()
            return self.parse_nominal()

        if t.kind == "WORD":
            w = t.value
            if w == "if":
                return self.parse_if()
            if w == "each":
                return self.parse_each()
            if w == "while":
                return self.parse_while()
            if w == "try":
                return self.parse_try()
            if w == "use":
                return self.parse_use()
            if w == "export":
                return self.parse_export()
            if w in VERBS:
                return self.parse_verbal()
            if w in ("end", "else", "elif", "then", "do"):
                self.fail(t, "«%s» ظهرت من غير جملة تفتحها." % w,
                          "جملة مفتوحة قبلها (if/each/while/دالة) أو شيل الكلمة",
                          "راجع البلوكات: كل end لازم قبلها فاتحة.")
            if w in ("and", "or", "not", "in", "from", "to", "with", "of"):
                self.fail(t, "«%s» حرف، مش بداية جملة." % w,
                          "اسم بعلامة (x?) أو فعل (print/set/...) في بداية الجملة",
                          "ابدأ الجملة باسم يحمل علامة أو بفعل.")
            near = suggest_name(w, set(RESERVED) | set(VERBS) | set(TYPE_WORDS))
            fix = "الأفعال: " + verb_hint(self.line_text(t.line))
            if near:
                fix = "لو كنت تقصد «%s»، صحّح الكلمة." % near
            self.fail(t, "«%s» كلمة مش معروفة كبداية جملة." % w,
                      "اسم بعلامة (x?) أو فعل من أفعال اللغة", fix)

        if t.kind == "NUM" or t.kind == "TEXT":
            self.fail(t, "جملة مش بتقدر تبدأ بقيمة %s." % t.show(),
                      "اسم بعلامة أو فعل في بداية الجملة",
                      "القيمة لوحدها مش جملة؛ مثال: set x? 5")

        self.fail(t, "مش قادر أبدأ جملة بـ %s." % t.show(),
                  "اسم بعلامة (x?) أو فعل",
                  "شوف أول كلمة في السطر.")

    # ---------------------------------------------------- جملة اسمية: مبتدأ + خبر
    def parse_type(self):
        """نوع: كلمة من TYPE_WORDS، أو list of <نوع>."""
        t = self.peek()
        if t.kind != "WORD" or t.value not in TYPE_WORDS:
            return None
        self.advance()
        if t.value == "list" and self.at_word("of"):
            self.advance()
            inner = self.peek()
            if inner.kind != "WORD" or inner.value not in TYPE_WORDS:
                self.fail(inner, "بعد list of لازم يجي نوع، لكن وجدت %s."
                          % inner.show(), "نوع مثل number أو text",
                          "مثال: items? list of number")
            self.advance()
            if inner.value == "list":
                self.fail(inner, "list of list مش مدعومة؛ نوع واحد يكفي.",
                          "نوع واحد مثل number", "استخدم list of any.")
            return "list of " + inner.value
        return t.value

    def parse_recorddef(self, name, line):
        """student: record / name! text / age! number / end"""
        fields = []
        self.skip_nl()
        while not self.at_word("end"):
            t = self.peek()
            if t.kind != "NAME":
                self.fail(t, "تعريف النوع محتاج حقول بعلامة، لكن وجدت %s."
                          % t.show(), "اسم حقل بعلامة مثل name!",
                          "مثال: name! text")
            if t.marker != "!":
                self.fail(t, "الحقل «%s%s» لازم يكون بعلامة ! (ثابت)."
                          % (t.value, t.marker), "علامة !",
                          "مثال: name! text")
            fname = t.value
            self.advance()
            ftype = self.parse_type()
            if ftype is None:
                self.fail(self.peek(), "بعد الحقل «%s» لازم نوع." % fname,
                          "نوع مثل text أو number", "مثال: name! text")
            if any(fname == f[0] for f in fields):
                self.fail(t, "الحقل «%s» مكرّر في النوع." % fname,
                          "اسم حقل مختلف", "غيّر اسم واحد من الحقلين.")
            fields.append((fname, ftype))
            self.skip_nl()
        self.expect_word("end", "لإغلاق النوع «%s:»" % name)
        if not fields:
            self.fail(self.peek(), "النوع «%s» من غير حقول." % name,
                      "حقل واحد على الأقل", "أضف سطر زي: name! text")
        return Node("RecordDef", line, a=name, b=fields)

    def parse_nominal(self):
        t = self.peek()
        name, marker, line = t.value, t.marker, t.line
        self.advance()

        # تعريف نوع سجل: student: record ... end
        if marker == ":" and self.at_word("record"):
            self.advance()
            return self.parse_recorddef(name, line)

        # خبر نوع: x? number   أو نوع وقيمة: x? number 5
        nxt = self.peek()
        if nxt.kind == "WORD" and nxt.value in TYPE_WORDS:
            tname = self.parse_type()
            value = None
            if not self.at_stmt_end():
                value = self.parse_expr()
            return Node("Declare", line, a=name, b=marker, c=tname, d=value)

        if self.at_stmt_end():
            self.fail(self.peek(),
                      "الاسم «%s%s» من غير خبر، والجملة الاسمية لازم مبتدأ وخبر."
                      % (name, marker),
                      "خبر: نوع (number/text/truth/list) أو قيمة (5 أو \"نص\" أو تعبير)",
                      'أكمل الجملة: %s%s number أو %s%s 5' % (name, marker, name, marker))

        value = self.parse_expr()
        return Node("Declare", line, a=name, b=marker, c=None, d=value)

    # ------------------------------------------------ تعريف دالة: اسم: of a? and b?
    def parse_funcdef(self):
        t = self.peek()
        name, line = t.value, t.line
        self.advance()

        params = []
        if self.at_word("of"):
            self.advance()
            while True:
                p = self.peek()
                if p.kind != "NAME":
                    self.fail(p, "تعريف الدالة محتاج أسماء معلمات بعلامة، لكن وجدت %s."
                              % p.show(),
                              "اسم بعلامة مثل count? أو count!",
                              "مثال: sum: of left? and right?")
                if p.marker == ":":
                    self.fail(p, "المعلمة «%s:» معرَّفة كدالة، والمعلمة لازم تكون قيمة."
                              % p.value,
                              "علامة ? للمتغيّر أو ! للثابت",
                              "اكتب %s? بدل %s:" % (p.value, p.value))
                if any(p.value == q[0] for q in params):
                    self.fail(p, "المعلمة «%s» مكرّرة في نفس الدالة." % p.value,
                              "اسم معلمة مختلف",
                              "غيّر اسم واحد من المعلمتين.")
                pname, pmarker = p.value, p.marker
                self.advance()
                ptype = None
                if self.peek().kind == "WORD" and self.peek().value in TYPE_WORDS:
                    ptype = self.parse_type()
                params.append((pname, pmarker, ptype))
                if self.peek().kind == "," or self.at_word("and"):
                    self.advance()
                    continue
                break

        rtype = None
        if self.at_word("gives"):
            self.advance()
            rt = self.peek()
            if not (rt.kind == "WORD" and rt.value in TYPE_WORDS):
                self.fail(rt, "بعد gives لازم يجي نوع، لكن وجدت %s." % rt.show(),
                          "نوع: number أو text أو truth أو list أو any",
                          "مثال: sum_two: of left? number and right? number gives number")
            self.advance()
            rtype = rt.value
            if rt.value == "list" and self.at_word("of"):
                self.advance()
                inner = self.peek()
                if inner.kind != "WORD" or inner.value not in TYPE_WORDS:
                    self.fail(inner, "بعد list of لازم يجي نوع، لكن وجدت %s."
                              % inner.show(), "نوع مثل number",
                              "مثال: gives list of number")
                self.advance()
                if inner.value == "list":
                    self.fail(inner, "list of list مش مدعومة؛ نوع واحد يكفي.",
                              "نوع واحد مثل number", "استخدم list of any.")
                rtype = "list of " + inner.value

        self.skip_nl()
        body = self.parse_block(("end",), "الدالة «%s:»" % name, line, t.col)
        self.expect_word("end", "لإغلاق الدالة «%s:»" % name)
        return Node("FuncDef", line, a=name, b=params, c=body, d=rtype)

    # ------------------------------------------------------------ الشرط
    def parse_if(self):
        """if / else if / elif — سلسلة شروط بـ end واحد، من غير تعشيش."""
        t = self.advance()          # if
        line = t.line
        branches = []
        other = []
        while True:
            cond = self.parse_expr()
            self.expect_word("then", "بعد شرط if")
            self.skip_nl()
            body = self.parse_block(("else", "elif", "end"), "جملة if", line, t.col)
            branches.append((cond, body))
            if self.at_word("elif"):
                self.advance()
                self.skip_nl()
                continue
            if self.at_word("else"):
                self.advance()
                if self.at_word("if"):
                    # «else if» نفس «elif»: شرط جديد في نفس السلسلة
                    self.advance()
                    self.skip_nl()
                    continue
                self.skip_nl()
                other = self.parse_block(("end",), "جملة else", line, t.col)
                self.expect_word("end", "لإغلاق جملة if")
                return self._if_chain(branches, other, line)
            self.expect_word("end", "لإغلاق جملة if")
            return self._if_chain(branches, other, line)

    @staticmethod
    def _if_chain(branches, other, line):
        """بيبني If متداخل من السلسلة: كل شرط جوه else اللي قبله."""
        node = None
        for cond, body in reversed(branches):
            node = Node("If", line, a=cond, b=body,
                        c=[node] if node is not None else other)
        return node

    # ------------------------------------------------------------ لكل
    def parse_each(self):
        t = self.advance()          # each
        line = t.line
        v = self.peek()
        if v.kind != "NAME" or v.marker == ":":
            self.fail(v, "each محتاجة اسم متغيّر بعلامة بعدها، لكن وجدت %s." % v.show(),
                      "اسم بعلامة ? مثل index?",
                      "مثال: each index? in from 1 to 10 do")
        self.advance()
        self.expect_word("in", "بعد اسم المتغيّر في each")
        seq = self.parse_expr()
        self.expect_word("do", "بعد مجموعة each")
        self.skip_nl()
        body = self.parse_block(("end",), "جملة each", line, t.col)
        self.expect_word("end", "لإغلاق جملة each")
        return Node("Each", line, a=(v.value, v.marker), b=seq, c=body)

    # ------------------------------------------------------------ الاستيراد
    def parse_use(self):
        """use <اسم> [for <اسم> (and <اسم>)*] — والاسم ممكن يكون مسار متداخل."""
        t = self.advance()          # use
        n = self.peek()
        if n.kind != "WORD":
            self.fail(n, "use محتاجة اسم وحدة بعدها، لكن وجدت %s." % n.show(),
                      "اسم ملف من غير امتداد، مثال: use helpers",
                      "مثال: use helpers  (يستورد helpers.rab جنب البرنامج)")
        self.advance()
        name = n.value
        while self.peek().kind == "OP" and self.peek().value == "/":
            self.advance()
            part = self.peek()
            if part.kind != "WORD":
                self.fail(part, "بعد / في اسم الوحدة لازم يجي اسم مجلد أو ملف.",
                          "اسم زي use lib/helpers",
                          "مثال: use lib/helpers")
            self.advance()
            name += "/" + part.value
        wanted = None
        if self.at_word("for"):
            self.advance()
            wanted = []
            while True:
                item = self.peek()
                if item.kind not in ("WORD", "NAME"):
                    self.fail(item, "بعد for لازم أسماء من الوحدة، لكن وجدت %s."
                              % item.show(), "اسم مثل square",
                              "مثال: use helpers for square and cube")
                self.advance()
                wanted.append(item.value)
                if self.at_word("and"):
                    self.advance()
                    continue
                break
        return Node("Use", t.line, a=name, b=wanted)

    def parse_export(self):
        """export <اسم> [and <اسم>]* — الوحدة بتعلن اللي بتصدّره."""
        t = self.advance()          # export
        names = []
        while True:
            item = self.peek()
            if item.kind not in ("WORD", "NAME"):
                self.fail(item, "بعد export لازم أسماء، لكن وجدت %s." % item.show(),
                          "اسم زي square",
                          "مثال: export square and cube")
            self.advance()
            names.append(item.value)
            if self.at_word("and"):
                self.advance()
                continue
            break
        return Node("Export", t.line, a=names)

    # ------------------------------------------------------- حاول… لو حصل
    def parse_try(self):
        t = self.advance()          # try
        line = t.line
        self.skip_nl()
        body = self.parse_block(("catch", "end"), "جملة try", line, t.col)
        if not self.at_word("catch"):
            self.fail(self.peek(), "جملة try محتاجة catch بعدها.",
                      "catch + اسم بعلامة يستقبل الخطأ",
                      "مثال: catch failure?")
        catch_tok = self.advance()
        v = self.peek()
        if v.kind != "NAME" or v.marker == ":":
            self.fail(v, "بعد catch لازم يجي اسم بعلامة يستقبل الخطأ، لكن وجدت %s."
                      % v.show(),
                      "اسم بعلامة ? مثل failure?",
                      "مثال: catch failure?")
        self.advance()
        self.skip_nl()
        handler = self.parse_block(("end",), "جملة catch", v.line, catch_tok.col)
        self.expect_word("end", "لإغلاق جملة try")
        return Node("Try", line, a=body, b=(v.value, v.marker), c=handler)

    # ------------------------------------------------------------ while
    def parse_while(self):
        t = self.advance()          # while
        line = t.line
        cond = self.parse_expr()
        self.expect_word("do", "بعد شرط while")
        self.skip_nl()
        body = self.parse_block(("end",), "جملة while", line, t.col)
        self.expect_word("end", "لإغلاق جملة while")
        return Node("While", line, a=cond, b=body)

    # ------------------------------------------------------------ بلوك
    def parse_block(self, stops, where, open_line=0, open_col=0):
        body = []
        self.skip_nl()
        while True:
            t = self.peek()
            if t.kind == "EOF":
                problem = ("%s مفتوحة في السطر %d ومقفلة بلا end."
                           % (where, open_line))
                expected = ("كلمة end لإغلاق البلوك اللي بدأ في السطر %d"
                            % open_line)
                fix = "أضف end في آخر البلوك."
                if open_col > 0:
                    # المكان الصح هو بداية البلوك، مش آخر سطر في الملف.
                    raise RabaaError(open_line, problem, expected, "نحوي",
                                     open_col, self.src_lines, fix)
                self.fail(t, problem, expected, fix)
            if t.kind == "WORD" and t.value in stops:
                return body
            body.append(self.parse_statement())
            self.skip_nl()

    # ------------------------------------------------------ الجملة الفعلية
    def parse_verbal(self):
        t = self.advance()
        verb, line = t.value, t.line

        if verb == "print":
            if self.at_stmt_end():
                self.fail(self.peek(), "الفعل print محتاج مفعولًا به.",
                          "قيمة أو تعبير بعد print",
                          "مثال: print 5 أو print total?")
            return Node("Print", line, a=self.parse_expr())

        if verb == "return":
            if self.at_stmt_end():
                return Node("Return", line, a=None)
            return Node("Return", line, a=self.parse_expr())

        if verb == "call":
            expr = self.parse_call_after_keyword(line)
            return Node("ExprStmt", line, a=expr)

        items, pps = self.parse_tail(PP_FOR_VERB[verb])

        if verb == "set":
            if "at" in pps or "in" in pps:
                if len(items) != 1 or "at" not in pps or "in" not in pps:
                    self.fail(self.peek(),
                              "set على عنصر محتاج قيمة و«at» للموضع و«in» للمجموعة، ووجدت %d قيمة." % len(items),
                              "set <قيمة> at <موضع> in <قائمة?>",
                              "مثال: set 5 at 0 in numbers?")
                target = pps["in"]
                if target.kind != "Name":
                    self.fail(self.peek(),
                              "بعد in في set لازم يجي اسم بعلامة، ووجدت %s."
                              % target.show(),
                              "اسم بعلامة مثل numbers?",
                              "مثال: set 5 at 0 in numbers?")
                return Node("SetAt", line, a=target.a, b=pps["at"], c=items[0])
            if len(items) != 2:
                self.fail(self.peek(),
                          "الفعل set محتاج اسمًا وقيمة، ووجدت %d عنصر." % len(items),
                          "اسم بعلامة + قيمة",
                          "مثال: set count? 5")
            first, second = items
            if first.kind == "Name":
                target, value = first, second
            elif second.kind == "Name":
                target, value = second, first
            else:
                self.fail(self.peek(), "set محتاج اسمًا بعلامة يحدد مين اللي هيتغيّر.",
                          "اسم بعلامة ? أو !",
                          "مثال: set count? count? + 1")
            return Node("Set", line, a=target.a, b=value)

        if verb == "add":
            if len(items) != 1 or "to" not in pps:
                self.fail(self.peek(),
                          "add محتاج قيمة وحرف جر to واسمًا بعده.",
                          "add <قيمة> to <اسم?>",
                          "مثال: add 5 to total?")
            target = pps["to"]
            if target.kind != "Name":
                self.fail(self.peek(), "بعد to لازم يجي اسم بعلامة.",
                          "اسم بعلامة مثل total?",
                          "مثال: add 5 to total?")
            return Node("Add", line, a=target.a, b=items[0])

        if verb == "put":
            if len(items) != 1 or "in" not in pps:
                self.fail(self.peek(), "put محتاج قيمة وحرف جر in واسمًا بعده.",
                          "put <قيمة> in <اسم?>",
                          "مثال: put 5 in numbers?")
            target = pps["in"]
            if target.kind != "Name":
                self.fail(self.peek(), "بعد in لازم يجي اسم بعلامة.",
                          "اسم بعلامة مثل numbers?", "مثال: put 5 in numbers?")
            return Node("Put", line, a=target.a, b=items[0])

        if verb == "pop":
            if len(items) != 1 or "from" not in pps:
                self.fail(self.peek(),
                          "pop محتاجة موضعًا وحرف جر from ومجموعة بعده.",
                          "pop <موضع> from <قائمة>",
                          "مثال: pop 0 from numbers?")
            target = pps["from"]
            if target.kind != "Name":
                self.fail(self.peek(), "بعد from في pop لازم يجي اسم بعلامة.",
                          "اسم بعلامة مثل numbers?",
                          "مثال: set last? pop 0 from numbers?")
            return Node("ExprStmt", line,
                        a=Node("Pop", line, a=items[0], b=target))

        if verb == "delete":
            if len(items) != 1 or "from" not in pps:
                self.fail(self.peek(),
                          "delete محتاج موضعًا وحرف جر from ومجموعة بعده.",
                          "delete <موضع> from <قائمة> أو delete <مفتاح> from <قاموس>",
                          "مثال: delete 0 from numbers?")
            target = pps["from"]
            if target.kind != "Name":
                self.fail(self.peek(), "بعد from في delete لازم يجي اسم بعلامة.",
                          "اسم بعلامة مثل numbers?",
                          "مثال: delete 0 from numbers?")
            return Node("Delete", line, a=target.a, b=items[0])

        if verb == "insert":
            if len(items) != 1 or "at" not in pps or "in" not in pps:
                self.fail(self.peek(),
                          "insert محتاج قيمة و«at» للموضع و«in» للقائمة.",
                          "insert <قيمة> at <موضع> in <قائمة?>",
                          "مثال: insert 7 at 1 in numbers?")
            target = pps["in"]
            if target.kind != "Name":
                self.fail(self.peek(), "بعد in في insert لازم يجي اسم بعلامة.",
                          "اسم بعلامة مثل numbers?",
                          "مثال: insert 7 at 1 in numbers?")
            return Node("Insert", line, a=target.a, b=pps["at"], c=items[0])

        if verb == "take":
            if len(items) != 1 or "from" not in pps:
                self.fail(self.peek(), "take محتاج موضعًا وحرف جر from ومجموعة بعده.",
                          "take <موضع> from <قائمة>",
                          "مثال: take 0 from numbers?")
            return Node("Take", line, a=items[0], b=pps["from"])

        self.fail(t, "الفعل «%s» مش معروف." % verb, "فعل من أفعال اللغة",
                  "الأفعال: " + verb_hint(self.line_text(line)))

    def line_text(self, number):
        """نص السطر رقم كذا من البرنامج (للرسائل)."""
        lines = getattr(self, "src_lines", None) or []
        if 0 < number <= len(lines):
            return lines[number - 1]
        return ""

    def parse_tail(self, pp_allowed):
        """مفعول/مفعولان ثم حروف جر — الجار والمجرور يتقدم ويتأخر."""
        items = []
        pps = {}
        while not self.at_stmt_end():
            t = self.peek()
            if t.kind == "WORD" and t.value in pp_allowed:
                self.advance()
                if self.at_stmt_end():
                    self.fail(self.peek(), "حرف الجر «%s» من غير اسم بعده." % t.value,
                              "اسم بعلامة بعد حرف الجر",
                              "أكمل: %s <اسم?>" % t.value)
                pps[t.value] = self.parse_expr(allow_and=False,
                                               allow_in="in" not in pp_allowed)
                continue
            items.append(self.parse_expr(allow_in="in" not in pp_allowed))
        return items, pps

    def parse_call_after_keyword(self, line):
        n = self.peek()
        if n.kind == "NAME" and n.marker in ("?", "!", ":"):
            self.fail(n, "«%s%s» مش اسم دالة للاستدعاء." % (n.value, n.marker),
                      "اسم دالة من غير علامة، أو بعلامة التعريف :",
                      "اكتب: call %s with ..." % n.value)
        if n.kind not in ("WORD", "NAME"):
            self.fail(n, "بعد call لازم يجي اسم دالة، لكن وجدت %s." % n.show(),
                      "اسم دالة معرّفة بـ :",
                      "مثال: call sum with 1 and 2")
        name = n.value
        name_col = n.col
        self.advance()
        args = []
        if self.at_word("with"):
            self.advance()
            while True:
                args.append(self.parse_expr(allow_and=False))
                if self.peek().kind == "," or self.at_word("and"):
                    self.advance()
                    continue
                break
        return Node("Call", line, a=name, b=args, col=name_col)

    # ------------------------------------------------------------ تعبيرات
    def parse_expr(self, allow_and=True, allow_in=True):
        left = self.parse_and(allow_and, allow_in)
        while self.at_word("or"):
            op = self.advance()
            right = self.parse_and(allow_and, allow_in)
            left = Node("Or", op.line, a=left, b=right)
        return left

    def parse_and(self, allow_and=True, allow_in=True):
        left = self.parse_not(allow_in)
        while allow_and and self.at_word("and"):
            op = self.advance()
            right = self.parse_not(allow_in)
            left = Node("And", op.line, a=left, b=right)
        return left

    def parse_not(self, allow_in=True):
        if self.at_word("not"):
            t = self.advance()
            return Node("Not", t.line, a=self.parse_not(allow_in), col=t.col)
        return self.parse_cmp(allow_in)

    def parse_cmp(self, allow_in=True):
        left = self.parse_sum()
        t = self.peek()
        if t.kind == "OP" and t.value in ("==", "!=", "<", ">", "<=", ">="):
            self.advance()
            right = self.parse_sum()
            return Node("Bin", t.line, a=t.value, b=left, c=right, col=t.col)
        if allow_in and t.kind == "WORD" and t.value == "in":
            self.advance()
            right = self.parse_sum()
            return Node("In", t.line, a=left, b=right, col=t.col)
        return left

    def parse_sum(self):
        left = self.parse_term()
        while True:
            t = self.peek()
            if t.kind == "OP" and t.value in ("+", "-"):
                self.advance()
                right = self.parse_term()
                left = Node("Bin", t.line, a=t.value, b=left, c=right, col=t.col)
            else:
                return left

    def parse_term(self):
        left = self.parse_unary()
        while True:
            t = self.peek()
            if t.kind == "OP" and t.value in ("*", "/", "%"):
                self.advance()
                right = self.parse_unary()
                left = Node("Bin", t.line, a=t.value, b=left, c=right, col=t.col)
            else:
                return left

    def parse_unary(self):
        t = self.peek()
        if t.kind == "OP" and t.value == "-":
            self.advance()
            return Node("Neg", t.line, a=self.parse_unary(), col=t.col)
        return self.parse_atom()

    def parse_atom(self):
        t = self.peek()

        if t.kind == "NUM":
            self.advance()
            return Node("Lit", t.line, a=t.value, b="number", col=t.col)

        if t.kind == "TEXT":
            self.advance()
            return Node("Lit", t.line, a=t.value, b="text", col=t.col)

        if t.kind == "NAME":
            self.advance()
            return Node("Name", t.line, a=t.value, b=t.marker, col=t.col)

        if t.kind == "(":
            self.advance()
            self.skip_nl()
            inner = self.parse_expr()
            self.skip_nl()
            if self.peek().kind != ")":
                self.fail(self.peek(), "قوس مفتوح من غير قفل.",
                          "قوس ) يقفل القوس المفتوح",
                          "أضف ) في المكان الصح.")
            self.advance()
            return inner

        if t.kind == "{":
            self.advance()
            pairs = []
            seen = set()
            self.skip_nl()
            if self.peek().kind == "}":
                self.advance()
                return Node("MapLit", t.line, a=pairs, col=t.col)
            while True:
                key = self.peek()
                if key.kind != "TEXT":
                    self.fail(key, "مفتاح القاموس لازم يكون نصًا بين علامتي تنصيص، لكن وجدت %s."
                              % key.show(),
                              'مفتاح نصي مثل "ali"',
                              'مثال: {"ali": 30, "sara": 25}')
                if key.value in seen:
                    self.fail(key, "المفتاح «%s» مكرر في نفس القاموس." % key.value,
                              "مفتاح واحد لكل قيمة",
                              "غيّر المفتاح المكرر أو شيله.")
                seen.add(key.value)
                self.advance()
                colon = self.peek()
                if colon.kind != ":":
                    self.fail(colon, "بعد مفتاح القاموس لازم «:» قبل القيمة، لكن وجدت %s."
                              % colon.show(),
                              "نقطتين : بعد المفتاح",
                              'مثال: {"ali": 30}')
                self.advance()
                pairs.append((key.value, self.parse_expr()))
                self.skip_nl()
                if self.peek().kind == ",":
                    self.advance()
                    self.skip_nl()
                    continue
                if self.peek().kind == "}":
                    self.advance()
                    return Node("MapLit", t.line, a=pairs, col=t.col)
                self.fail(self.peek(), "مفاتيح القاموس وقيمه بيفصلها فاصلة ,",
                          "فاصلة , أو قوس } لإغلاق القاموس",
                          'مثال: {"ali": 30, "sara": 25}')

        if t.kind == "[":
            self.advance()
            elems = []
            self.skip_nl()
            if self.peek().kind == "]":
                self.advance()
                return Node("ListLit", t.line, a=elems, col=t.col)
            while True:
                elems.append(self.parse_expr())
                self.skip_nl()
                if self.peek().kind == ",":
                    self.advance()
                    self.skip_nl()
                    continue
                if self.peek().kind == "]":
                    self.advance()
                    return Node("ListLit", t.line, a=elems, col=t.col)
                self.fail(self.peek(), "عناصر القائمة بيفصلها فاصلة ,",
                          "فاصلة , أو قوس ] لإغلاق القائمة",
                          "مثال: [1, 2, 3]")

        if t.kind == "WORD":
            w = t.value
            if w in ("true", "false"):
                self.advance()
                return Node("Lit", t.line, a=(w == "true"), b="truth", col=t.col)
            if w == "call":
                self.advance()
                return self.parse_call_after_keyword(t.line)
            if w == "take":
                self.advance()
                index = self.parse_expr(allow_and=False)
                self.expect_word("from", "في تعبير take")
                seq = self.parse_expr(allow_and=False)
                return Node("Take", t.line, a=index, b=seq, col=t.col)
            if w == "pop":
                self.advance()
                index = self.parse_expr(allow_and=False)
                self.expect_word("from", "في تعبير pop")
                seq = self.parse_expr(allow_and=False)
                return Node("Pop", t.line, a=index, b=seq, col=t.col)
            if w == "from":
                self.advance()
                start = self.parse_expr(allow_and=False)
                self.expect_word("to", "في المدى from ... to ...")
                end = self.parse_expr(allow_and=False)
                return Node("Range", t.line, a=start, b=end, col=t.col)
            if w in RESERVED:
                self.fail(t, "«%s» كلمة محجوزة ومش قيمة في المكان ده." % w,
                          "قيمة أو اسم بعلامة",
                          "استخدم اسم من عندك بعلامة مثل total?")
            self.fail(t, "«%s» اسم من غير علامة إعراب." % w,
                      "علامة في آخر الاسم: ? للمتغيّر، ! للثابت، : للتعريف",
                      "اكتب %s? أو %s! حسب نوعه." % (w, w))

        self.fail(t, "المتوقع قيمة، لكن وجدت %s." % t.show(),
                  "رقم أو نص أو اسم بعلامة أو تعبير بين قوسين",
                  "راجع التعبير: يمكن فيه علامة زيادة أو قيمة ناقصة.")


# --------------------------------------------------------------------------
# القيم والأنواع
# --------------------------------------------------------------------------

TYPE_DEFAULT = {"number": 0, "text": "", "truth": False, "list": [], "map": {}}


def type_is_list(tname):
    """هل النوع ده قائمة (بعناصر محددة أو لأ)؟"""
    return isinstance(tname, str) and (tname == "list" or
                                       tname.startswith("list of "))


# --------------------------------------------------------------------------
# الأرقام: صحيح ٦٤ بت أو عشري (double)، وقاعدة طباعة واحدة للمفسّر والمترجم.
# --------------------------------------------------------------------------
NUM_INT_MAX = 2 ** 63 - 1
NUM_INT_MIN = -(2 ** 63)
# الأعداد الصحيحة لحد 10^15 بتتطبع كأعداد صحيحة؛ فوق كده بنستخدم %.15g زي
# المترجم بالحرف، عشان الاتنين يطلعوا نفس النص.
NUM_TEXT_INT_LIMIT = 10 ** 15


def fit_int(value):
    """يرجّع العدد الصحيح لو في مدى ٦٤ بت، وإلا بيحوّله لعشري.

    المترجم بيستخدم long long، فلو الناتج خرج عن المدى بيحوّل لـdouble.
    القاعدة دي في الاتنين عشان الناتج يفضل واحد.
    """
    if NUM_INT_MIN <= value <= NUM_INT_MAX:
        return value
    return float(value)


def number_text(value):
    """نص الرقم للطباعة — نفس القاعدة في المفسّر والمترجم."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if value != value:
        return "nan"
    if value == float("inf"):
        return "inf"
    if value == float("-inf"):
        return "-inf"
    if value == int(value) and abs(value) <= NUM_TEXT_INT_LIMIT:
        return "%.0f" % value
    return "%.15g" % value


def json_dumps(value, depth=0):
    import json
    """بيحوّل قيمة اللغة لنص JSON. الترتيب زي القاموس، والأرقام زي طباعتها."""
    if depth > 100:
        raise ValueError("عمق كبير")
    kind = type_of(value)
    if kind == "nothing":
        return "null"
    if kind == "truth":
        return "true" if value else "false"
    if kind == "number":
        if isinstance(value, float):
            if value != value or value in (float("inf"), float("-inf")):
                raise ValueError("رقم مش JSON")
        return number_text(value)
    if kind == "text":
        return json.dumps(value, ensure_ascii=False)
    if kind == "list":
        return "[" + ", ".join(json_dumps(v, depth + 1) for v in value) + "]"
    if kind == "map":
        parts = []
        for key, item in value.items():
            parts.append(json.dumps(key, ensure_ascii=False) + ": "
                         + json_dumps(item, depth + 1))
        return "{" + ", ".join(parts) + "}"
    raise ValueError("نوع مش معروف")


def type_of(v):
    if isinstance(v, bool):
        return "truth"
    if isinstance(v, (int, float)):
        return "number"
    if isinstance(v, str):
        return "text"
    if isinstance(v, list):
        return "list"
    if isinstance(v, dict):
        return "map"
    return "nothing"


FMT_MAX_DEPTH = 100


def fmt(v, depth=0, seen=None):
    """نص القيمة للطباعة.

    القيمة اللي فيها نفسها (قائمة جواها نفسها) بتتطبع لحد ما ترجع لنفس
    القائمة، وبعدها «...». وعمق أقصى 100 برضه، عشان أي تداخل غريب."""
    if depth > FMT_MAX_DEPTH:
        return "..."
    if v is True:
        return "true"
    if v is False:
        return "false"
    if v is None:
        return "لا شيء"
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return number_text(v)
    if isinstance(v, Record):
        if seen is None:
            seen = set()
        if id(v) in seen:
            return "..."
        seen = set(seen)
        seen.add(id(v))
        inner = ", ".join("%s: %s" % (k, fmt(item, depth + 1, seen))
                          for k, item in v.items())
        return "%s{%s}" % (v.type_name, inner)
    if isinstance(v, (list, dict)):
        if seen is None:
            seen = set()
        if id(v) in seen:
            return "..."
        seen.add(id(v))
        try:
            if isinstance(v, list):
                return "[" + ", ".join(fmt(x, depth + 1, seen) for x in v) + "]"
            return "{" + ", ".join('"%s": %s' % (k.replace('"', '\\"'),
                                                fmt(x, depth + 1, seen))
                                   for k, x in v.items()) + "}"
        finally:
            seen.discard(id(v))
    return str(v)


class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value


class Func(object):
    __slots__ = ("name", "params", "body", "line")

    def __init__(self, name, params, body, line):
        self.name = name
        self.params = params
        self.body = body
        self.line = line


class Builtin(object):
    __slots__ = ("name", "arity", "fn")

    def __init__(self, name, arity, fn):
        self.name = name
        self.arity = arity
        self.fn = fn


# --------------------------------------------------------------------------
# المفسّر (interpreter)
# --------------------------------------------------------------------------

def max_steps_default():
    """حد اللفات الافتراضي، ويتغيّر بمتغيّر البيئة RABAA_MAX_STEPS."""
    raw = os.environ.get("RABAA_MAX_STEPS", "").strip()
    if raw.isdigit() and int(raw) > 0:
        return int(raw)
    return 2000000


def max_depth_default():
    """حد عمق الاستدعاء، ويتغيّر بمتغيّر البيئة RABAA_MAX_DEPTH."""
    raw = os.environ.get("RABAA_MAX_DEPTH", "").strip()
    if raw.isdigit() and int(raw) > 0:
        return int(raw)
    return 5000


# سقف مكدّس بايثون: فوقه المفسّر ممكن يقع بانهيار ذاكرة بدل رسالة.
# عمق ٥٠٠٠ محتاج حوالي ٢٠٠٠٠ إطار بايثون، وده أقل من سقف الانهيار.
MAX_PY_FRAMES = 20000


def ensure_recursion_room(depth):
    """يرفع سقف عمق بايثون عشان عمق الاستدعاء في اللغة يشتغل من غير انهيار."""
    want = min(depth * 4 + 2000, MAX_PY_FRAMES)
    if sys.getrecursionlimit() < want:
        sys.setrecursionlimit(want)


# --------------------------------------------------------------------------
# HTTP: طلب GET بسيط على http:// بس (من غير TLS). المفسّر والمترجم بيبعتوا
# نفس الطلب بالحرف (HTTP/1.0 + Connection: close) عشان الردود تيجي كاملة
# من غير تقسيم (chunked).
# --------------------------------------------------------------------------

HTTP_MAX_BODY = 10 * 1024 * 1024
HTTP_TIMEOUT = 10
HTTPS_TIMEOUT = 10


# --------------------------------------------------------------------------
# حدود: اللغة بتشغّل كود ممكن ميكونش بتاع اللي مشغّله، فالقيمة والملف
# والمسار والمضيف ليهم حدود. كل حد بيتغيّر بمتغيّر بيئة.
# --------------------------------------------------------------------------

DEFAULT_MAX_TEXT = 16 * 1024 * 1024     # أقصى طول لنص واحد (حرف)
DEFAULT_MAX_LIST = 1000000              # أقصى طول لقائمة واحدة (عنصر)
DEFAULT_MAX_FILE = 16 * 1024 * 1024     # أقصى حجم لملف واحد (بايت)


def env_positive_int(name, default):
    """عدد صحيح موجب من متغيّر بيئة، وإلا الافتراضي."""
    raw = os.environ.get(name, "").strip()
    if raw.isdigit() and int(raw) > 0:
        return int(raw)
    return default


def max_text_len_default():
    """أقصى طول لنص واحد، ويتغيّر بـ RABAA_MAX_TEXT_LEN."""
    return env_positive_int("RABAA_MAX_TEXT_LEN", DEFAULT_MAX_TEXT)


def max_list_len_default():
    """أقصى طول لقائمة واحدة، ويتغيّر بـ RABAA_MAX_LIST_LEN."""
    return env_positive_int("RABAA_MAX_LIST_LEN", DEFAULT_MAX_LIST)


def max_file_bytes_default():
    """أقصى حجم لملف يقراه أو يكتبه البرنامج، ويتغيّر بـ RABAA_MAX_FILE_BYTES."""
    return env_positive_int("RABAA_MAX_FILE_BYTES", DEFAULT_MAX_FILE)


def file_root_default():
    """جذر الملفات اللي البرنامج بيتعامل معاها.

    الافتراضي مجلد العمل اللي اتشغّل منه البرنامج، ويتغيّر بـ
    RABAA_FILE_ROOT لو المشروع في مكان تاني.
    """
    raw = os.environ.get("RABAA_FILE_ROOT", "").strip()
    if raw:
        return os.path.realpath(os.path.expanduser(raw))
    return os.path.realpath(os.getcwd())


def http_hosts_default():
    """المضيفين المسموحين من RABAA_HTTP_HOSTS، مفصولين بفاصلة. [] = كل حد."""
    raw = os.environ.get("RABAA_HTTP_HOSTS", "").strip()
    return [item.strip().lower() for item in raw.split(",") if item.strip()]


def http_private_allowed():
    """هل الطلبات على العناوين الداخلية مسموحة؟ RABAA_HTTP_ALLOW_PRIVATE=1."""
    raw = os.environ.get("RABAA_HTTP_ALLOW_PRIVATE", "").strip().lower()
    return raw not in ("", "0", "false", "no")


def resolved_addresses(host, port):
    """عناوين IP اللي الاسم بيتحوّل لها، وفاضية لو التحويل فشل."""
    import socket as socket_module

    try:
        infos = socket_module.getaddrinfo(host, port,
                                          type=socket_module.SOCK_STREAM)
    except OSError:
        return []
    addresses = []
    for info in infos:
        address = info[4][0]
        if address not in addresses:
            addresses.append(address)
    return addresses


def is_internal_address(address):
    """عنوان جوه الشبكة أو على الجهاز نفسه؟ (سيرفرات داخلية و metadata)"""
    import ipaddress

    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return False
    return (ip.is_private or ip.is_loopback or ip.is_link_local
            or ip.is_multicast or ip.is_unspecified or ip.is_reserved)


def parse_https_url(url):
    """(host, port, path) لو الرابط https://، وإلا None. البورت الافتراضي 443."""
    if not url.startswith("https://"):
        return None
    rest = url[len("https://"):]
    if not rest:
        return None
    slash = rest.find("/")
    authority = rest if slash < 0 else rest[:slash]
    path = "/" if slash < 0 else rest[slash:]
    if not authority:
        return None
    host = authority
    port = 443
    if ":" in authority:
        host, _, port_text = authority.rpartition(":")
        if not port_text.isdigit():
            return None
        port = int(port_text)
        if port < 1 or port > 65535:
            return None
    if not host:
        return None
    return host, port, path


# --------------------------------------------------------------------------
# نداء مكتبات C مباشرة (call_c). المفسّر بينادي بـctypes، والمترجم بـdlopen،
# والتوقيع نص واحد للاتنين فالمخرَج بيتطابق بالحرف.
# --------------------------------------------------------------------------

C_CALL_TYPES = ("number", "int", "text", "none")


def parse_c_signature(sig):
    """توقيع نداء C → (نوع الرجوع، [أنواع الوسايط])، أو None لو مش مفهوم.

    الشكل: «رجوع(وسيط, وسيط)». أمثلة: number(number) · text(text, int) · none()
    الأنواع: number (double) · int (64 بت) · text (نص UTF-8) · none (رجوع بس).
    """
    text = (sig or "").strip()
    open_at = text.find("(")
    if open_at < 0 or not text.endswith(")"):
        return None
    ret = text[:open_at].strip()
    if ret not in C_CALL_TYPES:
        return None
    inner = text[open_at + 1:-1].strip()
    if not inner:
        return ret, []
    args = []
    for part in inner.split(","):
        name = part.strip()
        if name not in C_CALL_TYPES or name == "none":
            return None
        args.append(name)
    return ret, args


def parse_http_url(url):
    """(host, port, path) لو الرابط http://، وإلا None."""
    if not url.startswith("http://"):
        return None
    rest = url[len("http://"):]
    slash = rest.find("/")
    if slash < 0:
        host_port, path = rest, "/"
    else:
        host_port, path = rest[:slash], rest[slash:]
    if not host_port:
        return None
    if ":" in host_port:
        host, port_text = host_port.rsplit(":", 1)
        if not port_text.isdigit():
            return None
        port = int(port_text)
    else:
        host, port = host_port, 80
    if not host:
        return None
    return host, port, path


def http_status_of(raw):
    """كود الحالة من أول سطر في الرد، أو 0 لو الرد مش HTTP."""
    line_end = raw.find(b"\r\n")
    if line_end < 0:
        return 0
    line = raw[:line_end].decode("latin-1", "replace").split()
    if len(line) < 2 or not line[1].isdigit():
        return 0
    return int(line[1])



# أسماء عربية للدوال المدمجة: نفس الدالة، اسم تاني. الإنجليزي فاضل
# شغال زي ما هو — العربي زيادة، مش بديل.
BUILTIN_ARABIC = {
    'abs': 'مطلق',
    'append_file': 'أضف_للملف',
    'args': 'وسايط',
    'call_c': 'نادي_سي',
    'ceil': 'تقريب_لفوق',
    'check': 'تحقق',
    'chr': 'حرف',
    'clock': 'ساعة',
    'close_file': 'اقفل_ملف',
    'count': 'عدّ',
    'date_text': 'تاريخ_نص',
    'ends_with': 'ينتهي_ب',
    'exit': 'اخرج',
    'file_exists': 'ملف_موجود',
    'floor': 'تقريب_لتحت',
    'http_get': 'جلب_http',
    'https_get': 'جلب_https',
    'index_of': 'موضع',
    'join': 'الصق',
    'json_parse': 'اقرا_json',
    'json_text': 'اكتب_json',
    'keys': 'مفاتيح',
    'lines': 'سطور',
    'lower': 'صغير',
    'max': 'الأكبر',
    'min': 'الأصغر',
    'now': 'دلوقتي',
    'number': 'رقم',
    'open_file': 'افتح_ملف',
    'ord': 'رمز_حرف',
    'pow': 'أس',
    'read_file': 'اقرا_ملف',
    'read_from': 'اقرا_من',
    'read_line': 'اقرا_سطر',
    'read_lines': 'اقرا_سطور',
    'repeat': 'كرر',
    'replace': 'استبدل',
    'reverse': 'اعكس',
    'round': 'قرّب',
    'sign': 'إشارة',
    'slice': 'اقتطع',
    'sort': 'رتب',
    'sort_desc': 'رتب_تنازلي',
    'split': 'قسم',
    'sqrt': 'جذر',
    'starts_with': 'يبدأ_ب',
    'substring': 'مقطع',
    'sum': 'مجموع',
    'text': 'نص',
    'today': 'النهارده',
    'trim': 'شذّب',
    'upper': 'كبير',
    'write_file': 'اكتب_ملف',
    'write_stderr': 'اكتب_خطأ',
    'write_to': 'اكتب_في',
}

class Interp(object):
    MAX_STEPS = 2000000
    MAX_DEPTH = 5000

    def __init__(self, src_lines, out=None, trace=False, trace_out=None):
        self.src_lines = src_lines
        self.out = out if out is not None else sys.stdout
        self.trace = trace
        self.trace_out = trace_out if trace_out is not None else sys.stderr
        self.scopes = [{}]
        self.fn_scopes = [{}]
        self.steps = 0
        self.checks = 0          # عدّاد التأكيدات اللي نجحت
        self.max_steps = max_steps_default()
        self.max_depth = max_depth_default()
        self.max_text = max_text_len_default()
        self.max_list = max_list_len_default()
        self.max_file = max_file_bytes_default()
        self.file_root = file_root_default()
        self.http_hosts = http_hosts_default()
        self.http_private = http_private_allowed()
        self.files = {}          # مقابض الملفات المفتوحة: رقم ← سجل
        self.loop_lines = []
        self.current_line = 0
        self.depth = 0
        self.indent = 0
        self.debugger = None
        self.builtins = {
            "count": Builtin("count", 1, self._bi_count),
            "text": Builtin("text", 1, self._bi_text),
            "number": Builtin("number", 1, self._bi_number),
            "read_file": Builtin("read_file", 1, self._bi_read_file),
            "write_file": Builtin("write_file", 2, self._bi_write_file),
            "read_line": Builtin("read_line", 0, self._bi_read_line),
            "file_exists": Builtin("file_exists", 1, self._bi_file_exists),
            "split": Builtin("split", 2, self._bi_split),
            "join": Builtin("join", 2, self._bi_join),
            "substring": Builtin("substring", 3, self._bi_substring),
            "ord": Builtin("ord", 1, self._bi_ord),
            "chr": Builtin("chr", 1, self._bi_chr),
            "upper": Builtin("upper", 1, self._bi_upper),
            "lower": Builtin("lower", 1, self._bi_lower),
            "keys": Builtin("keys", 1, self._bi_keys),
            # ترتيب وتقريب
            "sort": Builtin("sort", 1, self._bi_sort),
            "sort_desc": Builtin("sort_desc", 1, self._bi_sort_desc),
            "reverse": Builtin("reverse", 1, self._bi_reverse),
            "round": Builtin("round", 1, self._bi_round),
            "floor": Builtin("floor", 1, self._bi_floor),
            "ceil": Builtin("ceil", 1, self._bi_ceil),
            "abs": Builtin("abs", 1, self._bi_abs),
            "min": Builtin("min", 1, self._bi_min),
            "max": Builtin("max", 1, self._bi_max),
            # وقت وتاريخ (UTC)
            "now": Builtin("now", 0, self._bi_now),
            "today": Builtin("today", 0, self._bi_today),
            "clock": Builtin("clock", 0, self._bi_clock),
            "date_text": Builtin("date_text", 1, self._bi_date_text),
            # JSON
            "json_parse": Builtin("json_parse", 1, self._bi_json_parse),
            "json_text": Builtin("json_text", 1, self._bi_json_text),
            # ملفات
            "append_file": Builtin("append_file", 2, self._bi_append_file),
            "read_lines": Builtin("read_lines", 1, self._bi_read_lines),
            # ملفات بمقبض: فتح، قراءة، كتابة، إغلاق
            "open_file": Builtin("open_file", 2, self._bi_open_file),
            "read_from": Builtin("read_from", 2, self._bi_read_from),
            "write_to": Builtin("write_to", 2, self._bi_write_to),
            "close_file": Builtin("close_file", 1, self._bi_close_file),
            # شبكة
            "http_get": Builtin("http_get", 1, self._bi_http_get),
            # شبكة مؤمّنة: https_get
            "https_get": Builtin("https_get", 1, self._bi_https_get),
            # نداء مكتبات C مباشرة
            "call_c": Builtin("call_c", 4, self._bi_call_c),
            # نصوص
            "trim": Builtin("trim", 1, self._bi_trim),
            "replace": Builtin("replace", 3, self._bi_replace),
            "starts_with": Builtin("starts_with", 2, self._bi_starts_with),
            "ends_with": Builtin("ends_with", 2, self._bi_ends_with),
            "index_of": Builtin("index_of", 2, self._bi_index_of),
            "repeat": Builtin("repeat", 2, self._bi_repeat),
            "lines": Builtin("lines", 1, self._bi_lines),
            # برنامج كأداة: وسايط، كود خروج، وstderr
            "sqrt": Builtin("sqrt", 1, self._bi_sqrt),
            "pow": Builtin("pow", 2, self._bi_pow),
            "sum": Builtin("sum", 1, self._bi_sum),
            "slice": Builtin("slice", 3, self._bi_slice),
            "sign": Builtin("sign", 1, self._bi_sign),
            "args": Builtin("args", 0, self._bi_args),
            "exit": Builtin("exit", 1, self._bi_exit),
            "write_stderr": Builtin("write_stderr", 1, self._bi_write_stderr),
            "check": Builtin("check", 2, self._bi_check),
        }
        for canonical, arabic in BUILTIN_ARABIC.items():
            entry = self.builtins.get(canonical)
            if entry is not None:
                # الاسم زي ما هو، ومن غير تشكيل كمان: المحلّل بيشيل التشكيل
                # من الأسماء، فـ«عدّ» بتوصل «عد».
                self.builtins[arabic] = entry
                self.builtins[strip_tashkeel(arabic)] = entry

    # ------------------------------------------------------------ أخطاء
    def err(self, node, problem, expected, fix, kind="error"):
        raise RabaaError(node.line, problem, expected, "وقت التنفيذ", None,
                        self.src_lines, fix, kind)

    def internal_error(self, node, name, exc):
        """خطأ بايثون مش متوقع جوه دالة مدمجة → خطأ لغة مفهوم."""
        detail = str(exc) or exc.__class__.__name__
        self.err(node, "الدالة «%s» وقعت في خطأ مش من اللغة: %s."
                 % (name, detail),
                 "مدخل مناسب للدالة",
                 "راجع المدخلات، أو بلّغ عن الحالة دي كخطأ في اللغة.")

    # ------------------------------------------------ حدود القيم والملفات
    # الحماية من قنبلة الذاكرة: النص أو القائمة بتكبر بالجمع أو بالإضافة،
    # فبنتأكد من الطول النهائي قبل ما النص نفسه يتكوّن في الذاكرة.
    def check_text_size(self, node, verb, size):
        """يرفض نص أطول من الحد، والفحص قبل التكوين مش بعده."""
        if size > self.max_text:
            self.err(node, "%s بيعمل نص أطول من الحد (%d حرف)."
                     % (verb, self.max_text),
                     "نص طوله %d حرف أو أقل" % self.max_text,
                     "قلّل التكرار، أو ارفع الحد بـ RABAA_MAX_TEXT_LEN.")

    def check_list_size(self, node, verb, size):
        """يرفض قائمة أطول من الحد، والفحص قبل التكوين مش بعده."""
        if size > self.max_list:
            self.err(node, "%s بيعمل قائمة أطول من الحد (%d عنصر)."
                     % (verb, self.max_list),
                     "قائمة %d عنصر أو أقل" % self.max_list,
                     "قلّل التكرار، أو ارفع الحد بـ RABAA_MAX_LIST_LEN.")

    def project_path(self, node, path, verb):
        """مسار ملف جوه مجلد المشروع بس.

        المسار بيتحول لـrealpath الأول (عشان اللينكات و.. و/)، وبعدين
        يتقارن بالجذر. أي خروج برّه الجذر بيوقف البرنامج برسالة.
        """
        root = self.file_root
        target = path if os.path.isabs(path) else os.path.join(root, path)
        real = os.path.realpath(target)
        real_cmp = os.path.normcase(real)
        root_cmp = os.path.normcase(root)
        if real_cmp != root_cmp and not real_cmp.startswith(root_cmp + os.sep):
            self.err(node, "%s على «%s» مرفوض: المسار برّه مجلد المشروع (%s)."
                     % (verb, path, root),
                     "مسار جوه مجلد المشروع",
                     "انقل الملف جوه المشروع، أو شغّل البرنامج من مجلد "
                     "المشروع، أو حدّد الجذر بـ RABAA_FILE_ROOT.",
                     kind="io")
        return real

    def check_file_size(self, node, verb, path, size):
        """يرفض ملف أكبر من الحد بدل ما يتقرا كله في الذاكرة."""
        if size > self.max_file:
            self.err(node, "%s على «%s» مرفوض: حجمه %d بايت أكبر من الحد (%d)."
                     % (verb, path, size, self.max_file),
                     "ملف %d بايت أو أقل" % self.max_file,
                     "قلّل حجم الملف، أو ارفع الحد بـ RABAA_MAX_FILE_BYTES.",
                     kind="io")

    def check_http_target(self, node, verb, host, port):
        """المضيف مسموح؟ والعنوان مش داخلي؟

        RABAA_HTTP_HOSTS (لو موجودة) قائمة سماح. والعناوين الداخلية
        (localhost والشبكة الخاصة و metadata) مقفولة إلا لو المستخدم فتحها
        بـ RABAA_HTTP_ALLOW_PRIVATE=1، لأن الكود اللي بيشتغل من الشبكة
        ممكن يستخدمها للوصول لخدمات مش المفروض توصله.
        """
        name = host.strip().lower()
        if self.http_hosts:
            with_port = "%s:%d" % (name, port)
            if name not in self.http_hosts and with_port not in self.http_hosts:
                self.err(node, "%s على «%s» مرفوض: المضيف مش في قائمة "
                         "RABAA_HTTP_HOSTS." % (verb, host),
                         "مضيف من القائمة: %s" % ", ".join(self.http_hosts),
                         "ضيف المضيف للقائمة، أو شيل المتغيّر لو مش عايز "
                         "قائمة.", kind="io")
        if self.http_private:
            return
        for address in resolved_addresses(host, port):
            if is_internal_address(address):
                self.err(node, "%s على «%s» مرفوض: عنوان داخلي (%s)."
                         % (verb, host, address),
                         "مضيف على الإنترنت",
                         "لو بتجرّب سيرفر على جهازك أو شبكتك: "
                         "RABAA_HTTP_ALLOW_PRIVATE=1.", kind="io")

    # ------------------------------------------------------------ نطاقات
    def lookup(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def lookup_func(self, name):
        for scope in reversed(self.fn_scopes):
            if name in scope:
                return scope[name]
        return self.builtins.get(name)

    # ------------------------------------------------------------ التشغيل
    def run(self, program):
        ensure_recursion_room(self.max_depth)
        for stmt in program:
            self.safe_exec(stmt)

    def safe_exec(self, node):
        """تنفيذ جملة، وأي استثناء بايثون بيتحوّل لخطأ لغة مفهوم.

        ده الحزام الأخير: مفيش traceback بايثون بيطلع للمستخدم."""
        self.current_line = node.line
        try:
            return self.exec(node)
        except (RabaaError, RabaaExit, DebugQuit, ReturnSignal,
                KeyboardInterrupt, SystemExit):
            raise            # إشارات بتاعة اللغة نفسها، مش أخطاء داخلية
        except RecursionError:
            raise RabaaError(node.line, "عمق التنفيذ كبير جدًا.",
                             "برنامج أبسط", "وقت التنفيذ", None,
                             self.src_lines,
                             "قلّل التداخل، أو اتأكد إن الدالة بتوصل للحالة الأساسية.")
        except Exception as e:                 # noqa: BLE001 — شبكة أمان مقصودة
            detail = str(e) or e.__class__.__name__
            raise RabaaError(node.line,
                             "خطأ داخلي مش متوقع: %s." % detail,
                             "قيمة أو مدخل عادي", "وقت التنفيذ", None,
                             self.src_lines,
                             "بلّغ عن الحالة دي كخطأ في اللغة.")

    def trace_line(self, node, label):
        if not self.trace:
            return
        text = ""
        if 0 < node.line <= len(self.src_lines):
            text = self.src_lines[node.line - 1].strip()
        self.trace_out.write("%s[تتبع] السطر %d · %s · %s\n"
                             % ("  " * self.indent, node.line, label, text))
        self.trace_out.flush()

    LABELS = {
        "Declare": "جملة اسمية: مبتدأ + خبر",
        "Set": "جملة فعلية: set",
        "Print": "جملة فعلية: print",
        "Add": "جملة فعلية: add",
        "Put": "جملة فعلية: put",
        "Take": "تعبير: take",
        "Pop": "تعبير: pop",
        "SetAt": "جملة فعلية: set على عنصر",
        "Delete": "جملة فعلية: delete",
        "Insert": "جملة فعلية: insert",
        "ExprStmt": "جملة فعلية: call",
        "If": "جملة شرطية: if",
        "Each": "تكرار: each",
        "While": "تكرار: while",
        "FuncDef": "تعريف دالة",
        "RecordDef": "تعريف نوع سجل",
        "Return": "جملة فعلية: return",
    }

    def tick(self, node):
        """لفة تكرار واحدة. نفس العدّ ونفس المعنى في المترجم لـC (rabaa_tick).

        العدّ بيتحسب لكل لفة في while وeach، مش لكل جملة: كده البرنامج
        بيدي نفس النتيجة في المفسّر وفي الملف التنفيذي بنفس الحد.
        """
        self.steps += 1
        if self.steps > self.max_steps:
            where = ""
            if self.loop_lines:
                where = " التكرار اللي بدأ في السطر %d." % self.loop_lines[-1]
            self.err(node, "البرنامج عدّى الحد الأقصى (%d لفة) ووقف.%s"
                     % (self.max_steps, where),
                     "برنامج بينتهي، أو عدد لفات أقل من %d" % self.max_steps,
                     "راجع شرط التكرار: يمكن ما بيوقفش. تقدر ترفع الحد "
                     "بـ RABAA_MAX_STEPS=5000000.")

    def exec(self, node):
        if self.debugger is not None:
            self.debugger.before(node, self)
        self.trace_line(node, self.LABELS.get(node.kind, node.kind))

        k = node.kind
        if k == "Declare":
            return self.do_declare(node)
        if k == "Set":
            return self.do_set(node)
        if k == "Print":
            value = self.eval(node.a)
            self.out.write(fmt(value) + "\n")
            self.out.flush()
            return None
        if k == "Add":
            return self.do_add(node)
        if k == "Put":
            return self.do_put(node)
        if k == "SetAt":
            return self.do_set_at(node)
        if k == "Delete":
            return self.do_delete(node)
        if k == "Insert":
            return self.do_insert(node)
        if k == "If":
            cond = self.eval(node.a)
            self.require_truth(node.a, cond, "شرط if")
            self.indent += 1
            try:
                if cond:
                    for s in node.b:
                        self.exec(s)
                else:
                    for s in node.c:
                        self.exec(s)
            finally:
                self.indent -= 1
            return None
        if k == "Each":
            return self.do_each(node)
        if k == "While":
            return self.do_while(node)
        if k == "RecordDef":
            # تعريف نوع: بيتجمع في analyze، ومفيش شغل وقت التنفيذ.
            return None
        if k == "FuncDef":
            name = node.a
            if self.lookup_func(name) is not None:
                self.err(node, "الدالة «%s:» معرّفة قبل كده." % name,
                         "اسم دالة جديد",
                         "غيّر اسم الدالة أو شيل التعريف القديم.")
            self.fn_scopes[-1][name] = Func(name, node.b, node.c, node.line)
            return None
        if k == "Return":
            value = None if node.a is None else self.eval(node.a)
            raise ReturnSignal(value)
        if k == "ExprStmt":
            self.eval(node.a)
            return None
        if k == "Try":
            return self.do_try(node)
        if k == "Export":
            return None
        if k == "Use":
            self.err(node, "use محتاجة ملف برنامج: بتستورد وحدة من ملف .rab "
                     "جنبه، وده مش متاح في الـ REPL.",
                     "تشغيل من ملف: python3 lang.py برنامج.lang",
                     "حط use %s في أول ملف .lang وشغّله." % node.a)
        self.err(node, "جملة مش معروفة للمفسّر: %s" % k,
                 "جملة من جمل اللغة", "بلّغ عن الجملة دي كخطأ في المترجم.")

    # ------------------------------------------------------------ جمل
    def do_try(self, node):
        """حاول… لو حصل خطأ: بيمسك خطأ وقت التنفيذ ويحطه في اسم كنص."""
        name, marker = node.b
        try:
            self.indent += 1
            try:
                for s in node.a:
                    self.exec(s)
            finally:
                self.indent -= 1
        except RabaaError as e:
            err = Record("error",
                         [("kind", "text"), ("message", "text"),
                          ("line", "number")],
                         [e.kind, e.message, e.line])
            scope = {name: {"value": err,
                            "kind": "const" if marker == "!" else "var",
                            "type": "map"}}
            self.scopes.append(scope)
            self.indent += 1
            try:
                for s in node.c:
                    self.exec(s)
            finally:
                self.indent -= 1
                self.scopes.pop()
        return None

    def do_declare(self, node):
        name, marker = node.a, node.b
        kind = "const" if marker == "!" else "var"
        if node.c is not None:
            tname = node.c
            if node.d is not None:
                value = self.eval(node.d)
                if tname != "any" and type_is_list(tname):
                    if type_of(value) != "list":
                        self.err(node, "«%s» معرّف كـ %s، والقيمة دي نوعها %s."
                                 % (name, tname, type_of(value)),
                                 "قيمة من نوع list",
                                 "غيّر القيمة، أو عرّفها list.")
                elif tname != "any" and type_of(value) != tname:
                    self.err(node, "«%s» معرّف من نوع %s، والقيمة دي نوعها %s."
                             % (name, tname, type_of(value)),
                             "قيمة من نوع %s" % tname,
                             "غيّر القيمة، أو حوّلها: call text with value?")
            else:
                if tname == "any":
                    self.err(node, "النوع any محتاج قيمة معاه.",
                             "قيمة بعد any",
                             "مثال: thing? any 5")
                if type_is_list(tname):
                    value = []
                elif tname == "map":
                    value = {}
                else:
                    value = TYPE_DEFAULT[tname]
        else:
            value = self.eval(node.d)
            tname = type_of(value)

        # الاسم لو موجود في أي نطاق خارجي، الجملة دي إسناد له مش تعريف جديد.
        # ده اللي المترجم بيعمله، وقبل كده كان المفسّر بيعرّف نسخة جديدة جوه
        # البلوك (each مثلًا) والتغيير بيضيع في آخر اللفة.
        scope = self.scopes[-1]
        old = self.lookup(name)
        if old is not None:
            if old["kind"] == "const":
                self.err(node, "«%s!» ثابت مبني، ومينفعش يتعرّف تاني." % name,
                         "اسم جديد أو علامة ? للمتغيّر",
                         "استخدم اسم مختلف، أو غيّر العلامة من ! إلى ?.")
            if old["type"] not in (tname, "any"):
                self.err(node, "«%s» نوعه %s ومينفعش يبقى %s."
                         % (name, old["type"], tname),
                         "قيمة من نوع %s" % old["type"],
                         "غيّر القيمة أو عرّف اسم جديد.")
            old["value"] = value
            old["kind"] = kind
            if node.c is not None:
                old["type"] = tname
            return None

        scope[name] = {"value": value, "kind": kind, "type": tname}
        return None

    def do_set(self, node):
        name = node.a
        binding = self.lookup(name)
        if binding is None:
            self.err(node, "«%s» مش معرّف قبل set." % name,
                     "اسم معرّف بجملة اسمية قبل الاستخدام",
                     "أضف سطر قبله: %s number أو %s 0" % (name, name))
        if binding["kind"] == "const":
            self.err(node, "«%s!» ثابت (مبني على السكون)، والثابت ما بيتغيّرش."
                     % name,
                     "متغيّر بعلامة ?",
                     "عرّفه بعلامة ? بدل !، أو غيّر اسمه.")
        value = self.eval(node.b)
        self.check_type(node, name, binding["type"], value)
        binding["value"] = value
        return None

    def do_add(self, node):
        name = node.a
        binding = self.lookup(name)
        if binding is None:
            self.err(node, "«%s» مش معرّف قبل add." % name,
                     "اسم معرّف قبل الاستخدام",
                     "أضف سطر قبله: %s number" % name)
        if binding["kind"] == "const":
            self.err(node, "«%s!» ثابت، ومينفعش يتزوّد." % name,
                     "متغيّر بعلامة ?", "غيّر العلامة إلى ?.")
        value = self.eval(node.b)
        current = binding["value"]
        if type_of(current) == "number" and type_of(value) == "number":
            binding["value"] = current + value
        elif type_of(current) == "text" and type_of(value) == "text":
            self.check_text_size(node, "add", len(current) + len(value))
            binding["value"] = current + value
        elif type_of(current) == "list":
            self.check_list_size(node, "add", len(current) + 1)
            binding["value"] = current + [value]
        else:
            self.err(node, "مش بنقدر نزوّد %s على %s."
                     % (type_of(value), type_of(current)),
                     "رقم على رقم، أو نص على نص، أو قيمة في قائمة",
                     "حوّل القيمة قبل add، مثال: call number with value?")
        return None

    def do_put(self, node):
        name = node.a
        binding = self.lookup(name)
        if binding is None:
            self.err(node, "«%s» مش معرّف قبل put." % name,
                     "اسم معرّف قبل الاستخدام",
                     "أضف سطر قبله: %s list" % name)
        if type_of(binding["value"]) == "map":
            self.err(node, "put بتضيف في آخر قائمة، و«%s» قاموس." % name,
                     "قائمة، أو الكتابة في قاموس بـ set ... at ... in",
                     'لو بتكتب في القاموس: set 5 at "key" in %s' % name)
        if type_of(binding["value"]) != "list":
            self.err(node, "put بتحتاج قائمة، و«%s» نوعه %s."
                     % (name, type_of(binding["value"])),
                     "اسم نوعه list",
                     "عرّفه كـ %s list أو استخدم set." % name)
        binding["value"].append(self.eval(node.b))
        return None

    # ------------------------------------ تعديل القوائم والقاموس في مكانه
    def _list_position(self, node, value, length, name, what="الموضع"):
        """موضع صحيح في قائمة: من 0، والسالب بيتحسب من الآخر."""
        if type_of(value) != "number" or value != int(value):
            self.err(node, "%s لازم يكون رقمًا صحيحًا، ووجدت %s."
                     % (what, fmt(value)),
                     "رقم صحيح مثل 0 أو 2 أو -1",
                     "الموضع من 0، و -1 معناه آخر عنصر.")
        index = int(value)
        if index < 0:
            index += length
        if length == 0:
            self.err(node, "قائمة «%s» فاضية، مفيش موضع %d فيها."
                     % (name, int(value)),
                     "قائمة فيها عنصر واحد على الأقل",
                     "اتأكد إن (call count with %s?) > 0 الأول." % name)
        if index < 0 or index >= length:
            self.err(node, "الموضع %d بره القائمة اللي طولها %d."
                     % (int(value), length),
                     "موضع من %d إلى %d" % (-length, length - 1),
                     "راجع الموضع أو طول القائمة.", kind="index")
        return index

    def _text_position(self, node, value, length, name, what="الموضع"):
        """موضع حرف في نص: من 0، والسالب بيتحسب من الآخر."""
        if type_of(value) != "number" or value != int(value):
            self.err(node, "%s لازم يكون رقمًا صحيحًا، ووجدت %s."
                     % (what, fmt(value)),
                     "رقم صحيح مثل 0 أو 2 أو -1",
                     "الموضع من 0، و -1 معناه آخر حرف.")
        index = int(value)
        if index < 0:
            index += length
        if length == 0:
            self.err(node, "النص «%s» فاضي، مفيش حرف في الموضع %d."
                     % (name, int(value)),
                     "نص فيه حرف واحد على الأقل",
                     "اتأكد إن (call count with %s?) > 0 الأول." % name)
        if index < 0 or index >= length:
            self.err(node, "الموضع %d بره النص اللي طوله %d حرف."
                     % (int(value), length),
                     "موضع من %d إلى %d" % (-length, length - 1),
                     "راجع الموضع أو طول النص.")
        return index

    def _map_key(self, node, value):
        if type_of(value) != "text":
            self.err(node, "مفتاح القاموس لازم يكون نصًا، ووجدت %s."
                     % type_of(value),
                     "نص مثل \"ali\"",
                     "حوّل المفتاح الأول: call text with key?")
        return value

    def _map_missing(self, node, mapping, key, name):
        if isinstance(mapping, Record):
            known = ", ".join(f[0] for f in mapping.fields)
            self.err(node, "الحقل «%s» مش موجود في النوع «%s». الحقول: %s."
                     % (key, mapping.type_name, known),
                     "حقل من حقول النوع",
                     'اقرأ حقل موجود: take "name" from %s?' % name)
        self.err(node, "المفتاح «%s» مش موجود في قاموس «%s» اللي فيه %d مفتاح."
                 % (key, name, len(mapping)),
                 "مفتاح موجود جوه القاموس",
                 'اتأكد الأول: "%s" in %s?، أو اكتبه: set <قيمة> at "%s" in %s?'
                 % (key, name, key, name), kind="key")

    def _mutation_binding(self, node, name, verb, hint):
        binding = self.lookup(name)
        if binding is None:
            self.err(node, "«%s» مش معرّف قبل %s." % (name, verb),
                     "اسم معرّف بجملة اسمية قبل الاستخدام",
                     "أضف سطر قبله: %s" % hint)
        if binding["kind"] == "const":
            self.err(node, "«%s!» ثابت (مبني على السكون)، والثابت ما بيتغيّرش."
                     % name,
                     "متغيّر بعلامة ?",
                     "عرّفه بعلامة ? بدل !، أو غيّر اسمه.")
        return binding

    def _not_mutable(self, node, name, kind, verb):
        if kind == "text":
            self.err(node, "«%s» نص، والنص مش بيتعدّل حرف جواه في مكانه." % name,
                     "قائمة أو قاموس",
                     'ابنِ نصًا جديدًا: set %s? (call substring with %s? and 0 and 0) + "X"'
                     % (name, name))
        self.err(node, "%s بتحتاج قائمة أو قاموسًا، و«%s» نوعه %s."
                 % (verb, name, kind),
                 "اسم نوعه list أو map",
                 "عرّفه كـ %s list أو %s map." % (name, name))

    def do_set_at(self, node):
        name = node.a
        binding = self._mutation_binding(
            node, name, "set", "%s list أو %s map" % (name, name))
        value = self.eval(node.c)
        index = self.eval(node.b)
        container = binding["value"]
        kind = type_of(container)
        if kind == "list":
            pos = self._list_position(node.b, index, len(container), name)
            container[pos] = value
            return None
        if kind == "map":
            key = self._map_key(node.b, index)
            if isinstance(container, Record) and key not in container:
                known = ", ".join(f[0] for f in container.fields)
                self.err(node, "حقول النوع «%s» ثابتة: «%s» مش منها. الحقول: %s."
                         % (container.type_name, key, known),
                         "حقل موجود في النوع",
                         "عدّل حقل موجود بدل ما تضيف واحد جديد.")
            container[key] = value
            return None
        self._not_mutable(node, name, kind, "set at")

    def do_delete(self, node):
        name = node.a
        binding = self._mutation_binding(
            node, name, "delete", "%s list أو %s map" % (name, name))
        index = self.eval(node.b)
        container = binding["value"]
        kind = type_of(container)
        if kind == "list":
            pos = self._list_position(node.b, index, len(container), name)
            container.pop(pos)
            return None
        if kind == "map":
            key = self._map_key(node.b, index)
            if key not in container:
                self._map_missing(node.b, container, key, name)
            del container[key]
            return None
        self._not_mutable(node, name, kind, "delete")

    def do_insert(self, node):
        name = node.a
        binding = self._mutation_binding(
            node, name, "insert", "%s list" % name)
        value = self.eval(node.c)
        index = self.eval(node.b)
        container = binding["value"]
        kind = type_of(container)
        if kind == "list":
            if type_of(index) != "number" or index != int(index):
                self.err(node.b, "موضع insert لازم يكون رقمًا صحيحًا، ووجدت %s."
                         % fmt(index),
                         "رقم صحيح مثل 0 أو 2 أو -1",
                         "الموضع من 0، و -1 معناه قبل آخر عنصر.")
            pos = int(index)
            if pos < 0:
                pos += len(container)
            if pos < 0 or pos > len(container):
                self.err(node.b, "الموضع %d بره القائمة اللي طولها %d."
                         % (int(index), len(container)),
                         "موضع من %d إلى %d" % (-len(container), len(container)),
                         "الموضع %d بيضيف في آخر القائمة." % len(container),
                         kind="index")
            container.insert(pos, value)
            return None
        if kind == "map":
            self.err(node, "insert بتحط في قائمة، و«%s» قاموس." % name,
                     "قائمة، أو الكتابة في قاموس بـ set ... at ... in",
                     'لو بتكتب في القاموس: set %s at "key" in %s?'
                     % (fmt(value), name))
        self._not_mutable(node, name, kind, "insert")

    def do_each(self, node):
        var, marker = node.a
        seq = self.eval(node.b)
        if type_of(seq) == "text":
            seq = list(seq)          # حروف، والترتيب زي النص
        if type_of(seq) == "map":
            self.err(node.b, "each بتلف على قائمة أو نص، والتعبير ده قاموس.",
                     "قائمة، أو مفاتيح القاموس",
                     "استخدم: each key? in (call keys with map?) do")
        if type_of(seq) != "list":
            self.err(node.b, "each بتحتاج قائمة بعد in، ووجدت %s." % type_of(seq),
                     "قائمة أو مدى from a to b",
                     "مثال: each index? in from 1 to 10 do")
        kind = "const" if marker == "!" else "var"
        self.indent += 1
        self.loop_lines.append(node.line)
        try:
            for item in seq:
                self.tick(node)
                scope = {var: {"value": item, "kind": kind, "type": type_of(item)}}
                self.scopes.append(scope)
                try:
                    for s in node.c:
                        self.exec(s)
                finally:
                    self.scopes.pop()
        finally:
            self.loop_lines.pop()
            self.indent -= 1
        return None

    def do_while(self, node):
        self.indent += 1
        self.loop_lines.append(node.line)
        try:
            while True:
                cond = self.eval(node.a)
                self.require_truth(node.a, cond, "شرط while")
                if not cond:
                    break
                self.tick(node)
                for s in node.b:
                    self.exec(s)
        finally:
            self.loop_lines.pop()
            self.indent -= 1
        return None

    # ------------------------------------------------------------ أنواع
    def depth_error(self, node):
        """خطأ عمق الاستدعاء: بيقول الحد الحقيقي، وبيوضّح إنه مش شرط حلقة لا نهائية."""
        self.err(node, "عمق الاستدعاء عدّى الحد (%d استدعاء متداخل)."
                 % self.max_depth,
                 "استدعاء أعمق من %d، أو دالة بتنادي نفسها بلا نهاية"
                 % self.max_depth,
                 "لو الدالة بتنادي نفسها: اتأكد إن الحالة الأساسية (base case) "
                 "موجودة. لو العمق حقيقي: ارفع الحد بـ RABAA_MAX_DEPTH=10000.")

    def require_truth(self, node, value, where):
        if type_of(value) != "truth":
            self.err(node, "%s محتاج شرط نوعه truth، ووجدت %s."
                     % (where, type_of(value)),
                     "مقارنة مثل count? > 5 أو flag?",
                     "اكتب الشرط كمقارنة، مثال: count? > 5")

    def check_type(self, node, name, want, value):
        got = type_of(value)
        if want not in ("any", "nothing") and got != want:
            self.err(node, "«%s» نوعه %s ومينفعش تخزّن فيه %s."
                     % (name, want, got),
                     "قيمة من نوع %s" % want,
                     "غيّر القيمة، أو حوّلها: call text with value? أو call number with value?")

    # ------------------------------------------------------------ تقييم
    def eval(self, node):
        k = node.kind

        if k == "Lit":
            return node.a

        if k == "Name":
            binding = self.lookup(node.a)
            if binding is None:
                self.err(node, "«%s%s» مش معرّف." % (node.a, node.b),
                         "اسم معرّف قبل الاستخدام بجملة اسمية",
                         "أضف سطر: %s%s number" % (node.a, node.b))
            return binding["value"]

        if k == "Neg":
            v = self.eval(node.a)
            if type_of(v) != "number":
                self.err(node, "السالب - بيشتغل على أرقام بس.",
                         "رقم", "شيل - أو حط رقم.")
            return -v

        if k == "Not":
            v = self.eval(node.a)
            if type_of(v) != "truth":
                self.err(node, "not بتحتاج شرط نوعه truth.",
                         "شرط مثل flag? أو count? > 0",
                         "استخدم مقارنة بعد not.")
            return not v

        if k == "And":
            left = self.eval(node.a)
            self.require_truth(node.a, left, "الطرف الأول في and")
            if not left:
                return False
            right = self.eval(node.b)
            self.require_truth(node.b, right, "الطرف التاني في and")
            return bool(right)

        if k == "Or":
            left = self.eval(node.a)
            self.require_truth(node.a, left, "الطرف الأول في or")
            if left:
                return True
            right = self.eval(node.b)
            self.require_truth(node.b, right, "الطرف التاني في or")
            return bool(right)

        if k == "In":
            left = self.eval(node.a)
            right = self.eval(node.b)
            if type_of(right) == "map":
                if type_of(left) != "text":
                    self.err(node, "مفتاح القاموس لازم يكون نصًا، ووجدت %s."
                             % type_of(left),
                             "نص", "حوّل المفتاح: call text with value?")
                return left in right
            if type_of(right) == "list":
                return left in right
            if type_of(right) == "text" and type_of(left) == "text":
                return left in right
            self.err(node, "in بتحتاج قائمة أو نص على اليمين، ووجدت %s."
                     % type_of(right),
                     "قائمة أو نص", "مثال: index? in numbers?")
            return False

        if k == "Bin":
            return self.eval_bin(node)

        if k == "ListLit":
            return [self.eval(e) for e in node.a]

        if k == "Range":
            start = self.eval(node.a)
            end = self.eval(node.b)
            if type_of(start) != "number" or type_of(end) != "number":
                self.err(node, "المدى from ... to ... بيشتغل على أرقام.",
                         "رقم في الطرفين", "مثال: from 1 to 10")
            if start != int(start) or end != int(end):
                self.err(node, "المدى محتاج أرقام صحيحة.",
                         "رقم صحيح", "مثال: from 1 to 10")
            start, end = int(start), int(end)
            if end < start:
                return []
            if end - start > 100000:
                self.err(node, "المدى كبير أكتر من 100000 عنصر.",
                         "مدى أصغر", "قلّل النهاية.")
            return list(range(start, end + 1))

        if k == "Take":
            index = self.eval(node.a)
            seq = self.eval(node.b)
            kind = type_of(seq)
            name = node.b.a if node.b.kind == "Name" else "القيمة"
            if kind == "list":
                return seq[self._list_position(node.a, index, len(seq), name)]
            if kind == "text":
                return seq[self._text_position(node.a, index, len(seq), name)]
            if kind == "map":
                key = self._map_key(node.a, index)
                if key not in seq:
                    self._map_missing(node.a, seq, key, name)
                return seq[key]
            self.err(node, "take بتحتاج قائمة أو نصًا أو قاموسًا بعد from، ووجدت %s."
                     % kind,
                     "قائمة أو نص أو قاموس",
                     'مثال: take 0 from numbers? أو take 0 from word? أو take "key" from ages?')

        if k == "Pop":
            index = self.eval(node.a)
            seq = self.eval(node.b)
            kind = type_of(seq)
            name = node.b.a if node.b.kind == "Name" else "القيمة"
            if kind == "list":
                return seq.pop(self._list_position(node.a, index, len(seq), name))
            if kind == "map":
                key = self._map_key(node.a, index)
                if key not in seq:
                    self._map_missing(node.a, seq, key, name)
                return seq.pop(key)
            if kind == "text":
                self._not_mutable(node, node.b.a if node.b.kind == "Name" else "النص",
                                  kind, "pop")
            self.err(node, "pop بتحتاج قائمة أو قاموسًا بعد from، ووجدت %s." % kind,
                     "قائمة أو قاموس",
                     "مثال: pop 0 from numbers?")

        if k == "MapLit":
            out = {}
            for key, value_node in node.a:
                out[key] = self.eval(value_node)
            return out

        if k == "Call":
            return self.do_call(node)

        self.err(node, "تعبير مش معروف: %s" % k, "تعبير من تعبيرات اللغة",
                 "بلّغ عن التعبير ده كخطأ في المترجم.")
        return None

    def eval_bin(self, node):
        op = node.a
        left = self.eval(node.b)
        right = self.eval(node.c)
        lt, rt = type_of(left), type_of(right)

        if op == "+":
            if lt == "number" and rt == "number":
                if (isinstance(left, int) and isinstance(right, int)
                        and not isinstance(left, bool)
                        and not isinstance(right, bool)):
                    return fit_int(left + right)
                return left + right
            if lt == "text" and rt == "text":
                self.check_text_size(node, "الجمع +", len(left) + len(right))
                return left + right
            if lt == "list" and rt == "list":
                self.check_list_size(node, "الجمع +", len(left) + len(right))
                return left + right
            self.err(node, "الجمع + محتاج رقمين أو نصين أو قائمتين، ووجدت %s و%s."
                     % (lt, rt),
                     "قيمتين من نفس النوع",
                     "حوّل القيمة: call text with value?")
        if op in ("-", "*", "/", "%"):
            if lt != "number" or rt != "number":
                self.err(node, "العملية %s بتحتاج رقمين، ووجدت %s و%s."
                         % (op, lt, rt),
                         "رقمين", "تأكد إن الطرفين أرقام.")
            if op == "/" and right == 0:
                self.err(node, "قسمة على صفر.", "مقام مش صفر",
                         "اتأكد إن المقام مش 0 قبل القسمة.", kind="math")
            if op == "%" and right == 0:
                self.err(node, "باقي القسمة على صفر.", "مقام مش صفر",
                         "اتأكد إن المقام مش 0.")
            both_int = (isinstance(left, int) and isinstance(right, int)
                        and not isinstance(left, bool)
                        and not isinstance(right, bool))
            if op == "-":
                return fit_int(left - right) if both_int else left - right
            if op == "*":
                return fit_int(left * right) if both_int else left * right
            if op == "/":
                return left / right
            # باقي القسمة: إشارة الناتج زي إشارة المقام (زي بايثون)، في
            # المفسّر والمترجم. C بيعمل العكس لما المقسوم سالب.
            if both_int:
                return fit_int(int(left % right))
            return left % right
        if op in ("==", "!="):
            if lt != rt:
                return op == "!="
            same = left == right
            return same if op == "==" else not same
        if op in ("<", ">", "<=", ">="):
            if lt != rt or lt not in ("number", "text"):
                self.err(node, "المقارنة %s بتحتاج قيمتين من نفس النوع (رقم أو نص)."
                         % op,
                         "رقمين أو نصين", "تأكد إن الطرفين من نفس النوع.")
            if op == "<":
                return left < right
            if op == ">":
                return left > right
            if op == "<=":
                return left <= right
            return left >= right
        self.err(node, "عملية مش معروفة: %s" % op, "عملية من عمليات اللغة",
                 "بلّغ عن العملية دي كخطأ في المترجم.")
        return None

    def do_call(self, node):
        name = node.a
        fields = RECORD_TYPES.get(name)
        if fields is not None and self.lookup_func(name) is None:
            args = [self.eval(a) for a in node.b]
            if len(args) != len(fields):
                self.err(node, "النوع «%s» بياخد %d حقل، وانت بعتّ %d."
                         % (name, len(fields), len(args)),
                         "%d قيمة بالترتيب: %s"
                         % (len(fields), ", ".join(f[0] for f in fields)),
                         "مثال: call %s with %s"
                         % (name, " and ".join(
                             "0" for _ in fields)))
            for (fname, ftype), value in zip(fields, args):
                if not compatible(ftype, type_of(value)):
                    self.err(node, "الحقل «%s» في النوع «%s» نوعه %s، والقيمة اللي وصلت %s."
                             % (fname, name, ftype, type_of(value)),
                             "%s" % ftype,
                             "حوّل القيمة قبل النداء، أو راجع ترتيب الحقول.")
            return Record(name, fields, args)
        fn = self.lookup_func(name)
        if fn is None:
            self.err(node, "الدالة «%s» مش معرّفة." % name,
                     "دالة معرّفة قبل الاستدعاء بجملة اسمية مثل %s: of ..." % name,
                     "عرّف الدالة فوق مكان الاستدعاء.")
        args = [self.eval(a) for a in node.b]
        if isinstance(fn, Builtin):
            if len(args) != fn.arity:
                self.err(node, "الدالة «%s» بتاخد %d وسيط، وانت بعتّ %d."
                         % (name, fn.arity, len(args)),
                         "%d وسيط" % fn.arity, "عدّل عدد الوسائط.")
            try:
                return fn.fn(node, args)
            except (RabaaError, RabaaExit):
                raise
            except RecursionError:
                self.err(node, "الدالة «%s» وصلت لعمق كبير جدًا." % name,
                         "مدخل أصغر أو أبسط",
                         "قلّل التداخل جوه المدخل.")
            except Exception as e:              # شبكة أمان: مفيش traceback
                self.internal_error(node, name, e)
        if len(args) != len(fn.params):
            self.err(node, "الدالة «%s:» معرّفة بـ %d معلمة، وبعتّلها %d."
                     % (name, len(fn.params), len(args)),
                     "%d وسيط" % len(fn.params),
                     "عدّل عدد الوسائط في call.")
        if self.depth >= self.max_depth:
            self.depth_error(node)
        scope = {}
        for (pname, pmarker, _ptype), value in zip(fn.params, args):
            scope[pname] = {"value": value,
                            "kind": "const" if pmarker == "!" else "var",
                            "type": type_of(value)}
        self.scopes.append(scope)
        self.fn_scopes.append({})
        if self.debugger is not None:
            self.debugger.function_enter(name, self, node)
        self.depth += 1
        self.indent += 1
        try:
            try:
                for s in fn.body:
                    self.exec(s)
            except ReturnSignal as r:
                return r.value
            except RecursionError:
                self.depth_error(node)
            return None
        finally:
            self.indent -= 1
            self.depth -= 1
            self.scopes.pop()
            self.fn_scopes.pop()

    # ------------------------------------------------------------ دوال مدمجة
    def _bi_count(self, node, args):
        v = args[0]
        if type_of(v) in ("list", "text", "map"):
            return len(v)
        self.err(node, "count بتحتاج قائمة أو نص أو قاموسًا، ووجدت %s."
                 % type_of(v),
                 "قائمة أو نص أو قاموس", "مثال: call count with numbers?")
        return 0

    def _bi_text(self, node, args):
        return fmt(args[0])

    def _bi_read_file(self, node, args):
        path = args[0]
        if type_of(path) != "text":
            self.err(node, "read_file بتحتاج مسار نصي.",
                     "نص فيه مسار الملف", 'مثال: call read_file with "in.txt"')
        real = self.project_path(node, path, "read_file")
        try:
            size = os.path.getsize(real)
        except OSError:
            size = 0
        self.check_file_size(node, "read_file", path, size)
        try:
            with open(real, "r", encoding="utf-8") as f:
                return f.read()
        except OSError as e:
            self.err(node, "مش قادر أقرأ الملف «%s» (%s)."
                     % (path, e.strerror or "خطأ"),
                     "مسار ملف موجود",
                     "اتأكد من المسار، أو استخدم file_exists الأول.",
                     kind="io")

    def _bi_write_file(self, node, args):
        path, content = args[0], args[1]
        if type_of(path) != "text" or type_of(content) != "text":
            self.err(node, "write_file بتحتاج مسار ونص.",
                     "نصين: مسار ونص",
                     'مثال: call write_file with "out.txt" and text_value?')
        self.check_text_size(node, "write_file", len(content))
        self.check_file_size(node, "write_file", path,
                             len(content.encode("utf-8")))
        real = self.project_path(node, path, "write_file")
        try:
            with open(real, "w", encoding="utf-8") as f:
                f.write(content)
        except OSError as e:
            self.err(node, "مش قادر أكتب الملف «%s» (%s)."
                     % (path, e.strerror or "خطأ"),
                     "مسار ملف ممكن الكتابة فيه",
                     "اتأكد من المسار والصلاحيات.")
        return True

    def _bi_sqrt(self, node, args):
        value = args[0]
        if type_of(value) != "number":
            self.err(node, "sqrt بتحتاج رقمًا.", "رقم", "مثال: call sqrt with 16")
        if value < 0:
            self.err(node, "sqrt بتحتاج رقمًا غير سالب.",
                     "رقم >= 0", "اتأكد إن القيمة مش سالبة قبل sqrt.")
        root = math.sqrt(value)
        if root == int(root):
            return int(root)
        return root

    def _bi_pow(self, node, args):
        base, power = args
        for value, name in ((base, "الأساس"), (power, "الأس")):
            if type_of(value) != "number":
                self.err(node, "pow بتحتاج رقمين، وال%s نوعه %s."
                         % (name, type_of(value)), "رقم",
                         "مثال: call pow with 2 and 10")
        if (isinstance(base, int) and isinstance(power, int) and power >= 0):
            return fit_int(base ** power)
        return float(base) ** float(power)

    def _bi_sum(self, node, args):
        items = args[0]
        if type_of(items) != "list":
            self.err(node, "sum بتحتاج قائمة أرقام.", "قائمة أرقام",
                     "مثال: call sum with numbers?")
        total = 0
        for item in items:
            if type_of(item) != "number":
                self.err(node, "sum بتحتاج قائمة أرقام، وفيه عنصر نوعه %s."
                         % type_of(item), "قائمة أرقام",
                         "شيل العنصر اللي مش رقم أو حوّله.")
            total += item
        if isinstance(total, int):
            return fit_int(total)
        return total

    def _bi_slice(self, node, args):
        items, start, count = args
        if type_of(items) != "list":
            self.err(node, "slice بتحتاج قائمة.", "قائمة",
                     "مثال: call slice with items? and 0 and 3")
        for value, name in ((start, "البداية"), (count, "العدد")):
            if type_of(value) != "number" or value != int(value):
                self.err(node, "slice محتاجة رقمًا صحيحًا لل%s." % name,
                         "رقم صحيح", "مثال: call slice with items? and 0 and 3")
        start, count = int(start), int(count)
        if start < 0 or count < 0 or start + count > len(items):
            self.err(node, "slice بره حدود القائمة (البداية %d والعدد %d والطول %d)."
                     % (start, count, len(items)),
                     "بداية وعدد جوه القائمة",
                     "اتأكد إن البداية + العدد <= الطول.")
        return items[start:start + count]

    def _bi_sign(self, node, args):
        value = args[0]
        if type_of(value) != "number":
            self.err(node, "sign بتحتاج رقمًا.", "رقم", "مثال: call sign with -5")
        if value > 0:
            return 1
        if value < 0:
            return -1
        return 0

    def _bi_args(self, node, args):
        """وسايط البرنامج بعد اسم الملف، كنصوص."""
        return list(PROGRAM_ARGS)

    def _bi_exit(self, node, args):
        """خروج بكود من البرنامج نفسه."""
        code = args[0]
        if type_of(code) != "number" or code != int(code):
            self.err(node, "exit بتحتاج رقمًا صحيحًا للخروج.",
                     "رقم صحيح زي 0 أو 2", "مثال: call exit with 2")
        raise RabaaExit(int(code))

    def _bi_check(self, node, args):
        """تأكيد: لو الشرط false البرنامج بيقف بخطأ، وكل تأكيد بيتعدّ."""
        cond = args[0]
        if type_of(cond) != "truth":
            self.err(node, "check بتحتاج شرطًا (truth).",
                     "مقارنة مثل x? == 3",
                     'مثال: call check with (x? == 3) and "x لازم 3"')
        message = args[1]
        if type_of(message) != "text":
            self.err(node, "check بتحتاج رسالة نصية.", "نص",
                     'مثال: call check with (x? == 3) and "x لازم 3"')
        if not cond:
            self.err(node, "تأكيد فشل: %s" % message, "شرط صح",
                     "راجع القيمة اللي بتتأكد منها، أو صحّح الرسالة.",
                     kind="check")
        self.checks += 1
        return None

    def _bi_write_stderr(self, node, args):
        """كتابة على stderr بدل stdout."""
        text = args[0]
        if type_of(text) != "text":
            self.err(node, "write_stderr بتحتاج نصًا.",
                     "نص", 'مثال: call write_stderr with "تنبيه"')
        sys.stderr.write(text)
        sys.stderr.flush()
        return True

    def _bi_read_line(self, node, args):
        line = sys.stdin.readline()
        if line.endswith("\n"):
            line = line[:-1]
        return line

    def _bi_file_exists(self, node, args):
        path = args[0]
        if type_of(path) != "text":
            self.err(node, "file_exists بتحتاج مسار نصي.",
                     "نص فيه مسار الملف", 'مثال: call file_exists with "in.txt"')
        return os.path.isfile(self.project_path(node, path, "file_exists"))

    def _bi_split(self, node, args):
        text, sep = args[0], args[1]
        if type_of(text) != "text" or type_of(sep) != "text":
            self.err(node, "split بتحتاج نصين: النص والفاصل.",
                     "نصين", 'مثال: call split with content? and "\\n"')
        if sep == "":
            self.err(node, "split بفاصل فاضي ملهاش معنى.",
                     "فاصل فيه حرف واحد على الأقل مثل \" \" أو \",\"",
                     "لو عايز الحروف واحد واحد: خُد كل حرف بـ take i from word?")
        return text.split(sep)

    def _bi_join(self, node, args):
        values, sep = args[0], args[1]
        if type_of(values) != "list" or type_of(sep) != "text":
            self.err(node, "join بتحتاج قائمة وفاصل نصي.",
                     "قائمة ونص", 'مثال: call join with lines? and "\\n"')
        pieces = [fmt(v) for v in values]
        total = (sum(len(piece) for piece in pieces)
                 + len(sep) * max(0, len(pieces) - 1))
        self.check_text_size(node, "join", total)
        return sep.join(pieces)

    def _bi_substring(self, node, args):
        text, start, end = args
        if type_of(text) != "text":
            self.err(node, "substring بتحتاج نصًا أولًا، ووجدت %s."
                     % type_of(text), "نص",
                     'مثال: call substring with word? and 1 and 3')
        length = len(text)
        begin = self._text_position(node, start, length, "النص", "بداية المقطع")
        finish = self._text_position(node, end, length, "النص", "نهاية المقطع")
        if begin > finish:
            self.err(node, "بداية المقطع (%d) بعد نهايته (%d)."
                     % (begin, finish),
                     "بداية أصغر من النهاية أو تساويها",
                     "مثال: call substring with word? and 0 and 2")
        return text[begin:finish + 1]

    def _bi_ord(self, node, args):
        text = args[0]
        if type_of(text) != "text":
            self.err(node, "ord بتحتاج حرفًا نصيًا، ووجدت %s." % type_of(text),
                     'نص فيه حرف واحد مثل "a"', 'مثال: call ord with "a"')
        if len(text) != 1:
            self.err(node, "ord بتحتاج حرف واحد بالظبط، والنص «%s» طوله %d حرف."
                     % (text, len(text)),
                     "نص طوله حرف واحد",
                     "خُد الحرف الأول الأول: call substring with word? and 0 and 0")
        return ord(text)

    def _bi_chr(self, node, args):
        value = args[0]
        if type_of(value) != "number" or value != int(value):
            self.err(node, "chr بتحتاج رقمًا صحيحًا، ووجدت %s." % fmt(value),
                     "رقم صحيح مثل 65", "مثال: call chr with 65")
        code = int(value)
        if code < 0 or code > 0x10FFFF or 0xD800 <= code <= 0xDFFF:
            self.err(node, "الرقم %d مش حرف في يونيكود." % code,
                     "رقم حرف صحيح، مثال: 65 للحرف A",
                     "الأرقام من 0 إلى 1114111، ما عدا 55296–57343")
        return chr(code)

    def _bi_upper(self, node, args):
        text = args[0]
        if type_of(text) != "text":
            self.err(node, "upper بتحتاج نصًا، ووجدت %s." % type_of(text),
                     "نص", "مثال: call upper with word?")
        return text.upper()

    def _bi_lower(self, node, args):
        text = args[0]
        if type_of(text) != "text":
            self.err(node, "lower بتحتاج نصًا، ووجدت %s." % type_of(text),
                     "نص", "مثال: call lower with word?")
        return text.lower()

    def _bi_keys(self, node, args):
        mapping = args[0]
        if type_of(mapping) != "map":
            self.err(node, "keys بتحتاج قاموسًا، ووجدت %s." % type_of(mapping),
                     "قاموس مثل ages?", "مثال: call keys with ages?")
        return list(mapping.keys())

    # ------------------------------------------------ ترتيب وتقريب
    def _bi_sort(self, node, args):
        return self._sorted_list(node, args[0], False, "sort")

    def _bi_sort_desc(self, node, args):
        return self._sorted_list(node, args[0], True, "sort_desc")

    def _sorted_list(self, node, values, desc, verb):
        if type_of(values) != "list":
            self.err(node, "%s بتحتاج قائمة، ووجدت %s." % (verb, type_of(values)),
                     "قائمة مثل numbers?",
                     "مثال: call %s with numbers?" % verb)
        kinds = set(type_of(v) for v in values)
        if not kinds:
            return []
        if len(kinds) > 1:
            self.err(node, "%s بتحتاج قائمة كلها من نفس النوع، وفيها %s."
                     % (verb, " و".join(sorted(kinds))),
                     "قائمة كلها أرقام أو كلها نصوص",
                     "وحّد النوع الأول: call text with value?")
        kind = kinds.pop()
        if kind not in ("number", "text"):
            self.err(node, "%s بتحتاج أرقام أو نصوص، والقائمة فيها %s."
                     % (verb, kind),
                     "قائمة أرقام أو قائمة نصوص",
                     "مثال: call %s with names?" % verb)
        return sorted(values, reverse=desc)

    def _bi_reverse(self, node, args):
        values = args[0]
        if type_of(values) != "list":
            self.err(node, "reverse بتحتاج قائمة، ووجدت %s." % type_of(values),
                     "قائمة", "مثال: call reverse with items?")
        return list(reversed(values))

    def _number_arg(self, node, args, verb):
        value = args[0]
        if type_of(value) != "number":
            self.err(node, "%s بتحتاج رقمًا، ووجدت %s." % (verb, type_of(value)),
                     "رقم", "مثال: call %s with value?" % verb)
        return value

    def _bi_round(self, node, args):
        value = self._number_arg(node, args, "round")
        if value != value or value in (float("inf"), float("-inf")):
            self.err(node, "round بتحتاج رقمًا عاديًا، مش %s." % fmt(value),
                     "رقم زي 2.6 أو -2.6", "راجع الحساب اللي طلع الرقم ده.")
        return math.floor(value + 0.5) if value >= 0 else math.ceil(value - 0.5)

    def _bi_floor(self, node, args):
        return math.floor(self._number_arg(node, args, "floor"))

    def _bi_ceil(self, node, args):
        return math.ceil(self._number_arg(node, args, "ceil"))

    def _bi_abs(self, node, args):
        return abs(self._number_arg(node, args, "abs"))

    def _bi_min(self, node, args):
        return self._extreme(node, args[0], "min", False)

    def _bi_max(self, node, args):
        return self._extreme(node, args[0], "max", True)

    def _extreme(self, node, values, verb, biggest):
        if type_of(values) != "list":
            self.err(node, "%s بتحتاج قائمة، ووجدت %s." % (verb, type_of(values)),
                     "قائمة", "مثال: call %s with numbers?" % verb)
        if not values:
            self.err(node, "%s على قائمة فاضية ملهاش معنى." % verb,
                     "قائمة فيها عنصر واحد على الأقل",
                     "اتأكد إن call count with القائمة أكبر من 0 الأول.")
        kinds = set(type_of(v) for v in values)
        if len(kinds) > 1 or kinds.pop() not in ("number", "text"):
            self.err(node, "%s بتحتاج قائمة كلها أرقام أو كلها نصوص." % verb,
                     "قائمة كلها أرقام أو كلها نصوص",
                     "وحّد النوع الأول: call text with value?")
        return max(values) if biggest else min(values)

    # ------------------------------------------------ وقت وتاريخ (UTC)
    def _bi_now(self, node, args):
        return int(time.time())

    def _bi_today(self, node, args):
        return time.strftime("%Y-%m-%d", time.gmtime())

    def _bi_clock(self, node, args):
        return time.strftime("%H:%M:%S", time.gmtime())

    def _bi_date_text(self, node, args):
        value = self._number_arg(node, args, "date_text")
        if value != value or value in (float("inf"), float("-inf")) or \
                abs(value) > 253402300799:
            self.err(node, "date_text بتحتاج ثواني معقولة من 1970، ووجدت %s."
                     % fmt(value), "رقم زي 1700000000",
                     "هات الرقم من call now.")
        return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(int(value)))

    # ------------------------------------------------ JSON
    def _bi_json_parse(self, node, args):
        import json
        text = args[0]
        if type_of(text) != "text":
            self.err(node, "json_parse بتحتاج نصًا، ووجدت %s." % type_of(text),
                     "نص فيه JSON", "مثال: call json_parse with \"{\\\"a\\\": 1}\"")
        try:
            return json.loads(text)
        except ValueError as e:
            self.err(node, "النص ده مش JSON سليم: %s." % (str(e) or "خطأ في الصيغة"),
                     'JSON صحيح مثل {"a": 1} أو [1, 2]',
                     "راجع علامات التنصيص والأقواس والفاصلة قبل آخر عنصر.")

    def _bi_json_text(self, node, args):
        try:
            return json_dumps(args[0])
        except ValueError:
            self.err(node, "json_text مش قادر يحوّل القيمة دي لـ JSON.",
                     "قيمة عادية: رقم أو نص أو قائمة أو قاموس",
                     "شيل القيم الغريبة زي لا شيء أو الأرقام اللانهائية.")

    # ------------------------------------------------ ملفات
    def _bi_append_file(self, node, args):
        path, content = args[0], args[1]
        if type_of(path) != "text" or type_of(content) != "text":
            self.err(node, "append_file بتحتاج مسار ونص.",
                     "نصين: مسار ونص",
                     'مثال: call append_file with "log.txt" and line?')
        self.check_text_size(node, "append_file", len(content))
        self.check_file_size(node, "append_file", path,
                             len(content.encode("utf-8")))
        real = self.project_path(node, path, "append_file")
        try:
            with open(real, "a", encoding="utf-8") as f:
                f.write(content)
        except OSError as e:
            self.err(node, "مش قادر أضيف على الملف «%s» (%s)."
                     % (path, e.strerror or "خطأ"),
                     "مسار ملف ممكن الكتابة فيه",
                     "اتأكد من المسار والصلاحيات.")
        return True

    def _bi_read_lines(self, node, args):
        path = args[0]
        if type_of(path) != "text":
            self.err(node, "read_lines بتحتاج مسار نصي، ووجدت %s."
                     % type_of(path), "نص فيه مسار الملف",
                     'مثال: call read_lines with "in.txt"')
        real = self.project_path(node, path, "read_lines")
        try:
            size = os.path.getsize(real)
        except OSError:
            size = 0
        self.check_file_size(node, "read_lines", path, size)
        try:
            with open(real, "r", encoding="utf-8") as f:
                return f.read().splitlines()
        except OSError as e:
            self.err(node, "مش قادر أقرأ الملف «%s» (%s)."
                     % (path, e.strerror or "خطأ"),
                     "مسار ملف موجود",
                     "اتأكد من المسار، أو استخدم file_exists الأول.")

    # ------------------------------------------------ نصوص
    TRIM_CHARS = " \t\n\r\v\f"

    def _text_arg(self, node, value, verb, what):
        if type_of(value) != "text":
            self.err(node, "%s بتحتاج %s، ووجدت %s."
                     % (verb, what, type_of(value)), what,
                     "مثال: call %s with text?" % verb)
        return value

    # ---- ملفات بمقبض: فتح، قراءة، كتابة، إغلاق ----
    MAX_OPEN_FILES = 64

    def _file_entry(self, node, handle, verb):
        """سجل الملف المفتوح لرقم المقبض، أو خطأ عربي واضح."""
        if type_of(handle) != "number":
            self.err(node, "%s بتحتاج رقم مقبض، ووجدت %s."
                     % (verb, type_of(handle)),
                     "رقم مقبض راجع من open_file",
                     "افتح الملف الأول بـ open_file.")
        if handle != int(handle):
            self.err(node, "رقم المقبض لازم يكون عددًا صحيحًا، ووجدت %s."
                     % fmt(handle),
                     "رقم مقبض صحيح",
                     "استخدم المقبض اللي رجع من open_file زي ما هو.")
        entry = self.files.get(int(handle))
        if entry is None:
            self.err(node, "المقبض %d مش ملف مفتوح." % int(handle),
                     "مقبض ملف مفتوح",
                     "افتح الملف بـ open_file، واقفله بـ close_file لما تخلص.")
        return entry

    def _bi_open_file(self, node, args):
        path, mode = args[0], args[1]
        if type_of(path) != "text" or type_of(mode) != "text":
            self.err(node, "open_file بتحتاج مسار نصي ووضع نصي.",
                     "نصين: مسار ووضع",
                     'مثال: call open_file with "in.txt" and "read"')
        if mode not in ("read", "write", "append"):
            self.err(node, "الوضع «%s» مش معروف." % mode,
                     "read أو write أو append",
                     'اكتب الوضع كنص: "read" أو "write" أو "append"')
        if len(self.files) >= self.MAX_OPEN_FILES:
            self.err(node, "عدد الملفات المفتوحة وصل الحد الأقصى (%d)."
                     % self.MAX_OPEN_FILES,
                     "أقل من %d ملف مفتوح" % self.MAX_OPEN_FILES,
                     "اقفل ملف بـ close_file قبل ما تفتح واحد جديد.")
        py_mode = {"read": "r", "write": "w", "append": "a"}[mode]
        real = self.project_path(node, path, "open_file")
        try:
            handle = open(real, py_mode, encoding="utf-8", newline="")
        except OSError as e:
            self.err(node, "مش قادر أفتح الملف «%s» (%s)."
                     % (path, e.strerror or "خطأ"),
                     "مسار ملف موجود ومسموح",
                     "اتأكد من المسار والصلاحيات، أو استخدم file_exists الأول.",
                     kind="io")
        number = 1
        while number in self.files:
            number += 1
        self.files[number] = {"file": handle, "mode": mode, "path": path}
        return number

    def _bi_read_from(self, node, args):
        handle, count = args[0], args[1]
        if type_of(count) != "number":
            self.err(node, "read_from بتحتاج عدد حروف، ووجدت %s."
                     % type_of(count),
                     "رقم",
                     "مثال: call read_from with handle? and 100")
        if count != int(count) or count < 0:
            self.err(node, "عدد الحروف لازم يكون عددًا صحيحًا غير سالب، ووجدت %s."
                     % fmt(count),
                     "رقم صحيح صفر أو أكثر",
                     "مثال: call read_from with handle? and 100")
        entry = self._file_entry(node, handle, "read_from")
        if entry["mode"] != "read":
            self.err(node, "المقبض %d مفتوح للكتابة بس." % int(handle),
                     "ملف مفتوح للقراءة",
                     'افتحه بالوضع "read".')
        try:
            return entry["file"].read(int(count))
        except (OSError, UnicodeDecodeError) as e:
            self.err(node, "مش قادر أقرأ من الملف «%s» (%s)."
                     % (entry["path"], getattr(e, "strerror", None) or "خطأ"),
                     "ملف مفتوح للقراءة",
                     "اتأكد إن الملف موجود ومش مقفول من برنامج تاني.",
                     kind="io")

    def _bi_write_to(self, node, args):
        handle, content = args[0], args[1]
        if type_of(content) != "text":
            self.err(node, "write_to بتحتاج نصًا، ووجدت %s."
                     % type_of(content),
                     "نص",
                     'مثال: call write_to with handle? and "سطر"')
        entry = self._file_entry(node, handle, "write_to")
        if entry["mode"] == "read":
            self.err(node, "المقبض %d مفتوح للقراءة بس." % int(handle),
                     "ملف مفتوح للكتابة أو الإضافة",
                     'افتحه بالوضع "write" أو "append".')
        try:
            entry["file"].write(content)
            entry["file"].flush()
        except OSError as e:
            self.err(node, "مش قادر أكتب في الملف «%s» (%s)."
                     % (entry["path"], e.strerror or "خطأ"),
                     "ملف مفتوح للكتابة",
                     "اتأكد من الصلاحيات والمساحة.",
                     kind="io")
        return True

    def _bi_close_file(self, node, args):
        handle = args[0]
        entry = self._file_entry(node, handle, "close_file")
        try:
            entry["file"].close()
        except OSError:
            pass
        del self.files[int(handle)]
        return True

    def _bi_http_get(self, node, args):
        import socket as socket_module

        url = args[0]
        if type_of(url) != "text":
            self.err(node, "http_get بتحتاج رابط نصي.",
                     "نص فيه الرابط",
                     'مثال: call http_get with "http://example.com/"')
        if url.startswith("https://"):
            self.err(node, "الروابط https محتاجة https_get مش http_get.",
                     "رابط http:// هنا، أو call https_get مع https://",
                     "استخدم call https_get with \"https://...\" بدل http_get.")
        parsed = parse_http_url(url)
        if parsed is None:
            self.err(node, "الرابط «%s» مش رابط http صحيح." % url,
                     "رابط زي http://example.com/path",
                     "ابدأ الرابط بـ http:// واكتب اسم السيرفر.")
        host, port, path = parsed
        self.check_http_target(node, "http_get", host, port)
        try:
            connection = socket_module.create_connection((host, port),
                                                         timeout=HTTP_TIMEOUT)
        except OSError as e:
            self.err(node, "مش قادر أوصل للسيرفر «%s:%d» (%s)."
                     % (host, port, e.strerror or "خطأ"),
                     "سيرفر شغال على العنوان ده",
                     "اتأكد من اسم السيرفر والمنفذ والاتصال بالشبكة.",
                     kind="io")
        try:
            request = ("GET %s HTTP/1.0\r\nHost: %s\r\n"
                       "User-Agent: rabaa\r\nConnection: close\r\n\r\n"
                       % (path, host))
            try:
                connection.sendall(request.encode("utf-8"))
                pieces = []
                total = 0
                while True:
                    piece = connection.recv(65536)
                    if not piece:
                        break
                    total += len(piece)
                    if total > HTTP_MAX_BODY:
                        self.err(node, "الرد أكبر من الحد (%d بايت)."
                                 % HTTP_MAX_BODY,
                                 "رد أصغر من %d بايت" % HTTP_MAX_BODY,
                                 "اطلب مسار أصغر، أو ارفع الحد في الكود.")
                    pieces.append(piece)
            except OSError as e:
                self.err(node, "الاتصال بالسيرفر «%s:%d» اتقطع (%s)."
                         % (host, port, e.strerror or "خطأ"),
                         "اتصال كامل لحد آخر الرد",
                         "حاول تاني، أو اتأكد إن السيرفر بيرد بسرعة.",
                         kind="io")
        finally:
            connection.close()
        raw = b"".join(pieces)
        status = http_status_of(raw)
        if status != 200:
            self.err(node, "السيرفر رد بحالة %d بدل 200." % status,
                     "حالة 200",
                     "اتأكد من المسار؛ 404 معناه المسار مش موجود.")
        header_end = raw.find(b"\r\n\r\n")
        if header_end < 0:
            self.err(node, "رد السيرفر مش مفهوم (مفيش فاصل هيدرز).",
                     "رد HTTP كامل",
                     "اتأكد إن العنوان بيرد بـ HTTP مش حاجة تانية.")
        return raw[header_end + 4:].decode("utf-8", "replace")

    # ---- شبكة: https بـTLS (المفسّر بـssl، والمترجم بـlibcurl) ----
    def _bi_https_get(self, node, args):
        import http.client
        import socket as socket_module
        import ssl

        url = args[0]
        if type_of(url) != "text":
            self.err(node, "https_get بتحتاج رابط نصي.",
                     "نص فيه الرابط",
                     'مثال: call https_get with "https://example.com/"')
        parsed = parse_https_url(url)
        if parsed is None:
            self.err(node, "الرابط «%s» مش رابط https صحيح." % url,
                     "رابط زي https://example.com/path",
                     "ابدأ الرابط بـ https:// واكتب اسم السيرفر.")
        host, port, path = parsed
        self.check_http_target(node, "https_get", host, port)
        context = ssl.create_default_context()
        ca_file = os.environ.get("RABAA_CA_FILE")
        if ca_file:
            try:
                context.load_verify_locations(cafile=ca_file)
            except (OSError, ssl.SSLError):
                self.err(node, "ملف الشهادة «%s» مش مقروء أو مش شهادة PEM."
                         % ca_file,
                         "ملف CA بصيغة PEM",
                         "اتأكد من مسار RABAA_CA_FILE.")
        connection = None
        try:
            try:
                connection = http.client.HTTPSConnection(
                    host, port, timeout=HTTPS_TIMEOUT, context=context)
                connection.request("GET", path,
                                   headers={"User-Agent": "rabaa",
                                            "Accept": "*/*",
                                            "Connection": "close"})
                response = connection.getresponse()
                status = response.status
                body = response.read(HTTP_MAX_BODY + 1)
            except ssl.SSLCertVerificationError:
                self.err(node, "شهادة السيرفر «%s» مش موثوقة." % host,
                         "شهادة موثوقة من جهة معروفة",
                         "لو السيرفر بتاعك: حدّد شهادته في RABAA_CA_FILE.")
            except ssl.SSLError:
                self.err(node, "اتصال TLS بالسيرفر «%s» فشل." % host,
                         "اتصال TLS سليم",
                         "اتأكد إن السيرفر بيدعم TLS 1.2 أو أحدث.")
            except (socket_module.timeout, TimeoutError):
                self.err(node, "السيرفر «%s:%d» ما ردّش في %d ثانية."
                         % (host, port, HTTPS_TIMEOUT),
                         "رد في أقل من %d ثانية" % HTTPS_TIMEOUT,
                         "حاول تاني، أو اتأكد إن السيرفر شغال.")
            except (OSError, http.client.HTTPException):
                self.err(node, "مش قادر أوصل للسيرفر «%s:%d»."
                         % (host, port),
                         "سيرفر شغال على العنوان ده على بورت %d" % port,
                         "اتأكد من اسم السيرفر والمنفذ والاتصال بالشبكة.",
                         kind="io")
        finally:
            if connection is not None:
                connection.close()
        if len(body) > HTTP_MAX_BODY:
            self.err(node, "الرد أكبر من الحد (%d بايت)." % HTTP_MAX_BODY,
                     "رد أصغر من %d بايت" % HTTP_MAX_BODY,
                     "اطلب مسار أصغر، أو ارفع الحد في الكود.")
        if status != 200:
            self.err(node, "السيرفر رد بحالة %d بدل 200." % status,
                     "حالة 200",
                     "اتأكد من المسار؛ 404 معناه المسار مش موجود.")
        return body.decode("utf-8", "replace")

    # ---- نداء مكتبات C مباشرة ----
    def _c_arg_type_error(self, node, index, want, got):
        self.err(node, "الوسيط %d نوعه %s والتوقيع عايز %s."
                 % (index, got, want),
                 "وسيط نوعه %s" % want,
                 "حوّل الوسيط قبل النداء، أو عدّل التوقيع.")

    def _bi_call_c(self, node, args):
        import ctypes

        lib_name, fn_name, sig, values = args
        for value, label in ((lib_name, "المكتبة"), (fn_name, "اسم الدالة"),
                             (sig, "التوقيع")):
            if type_of(value) != "text":
                self.err(node, "call_c بتحتاج نص في %s، ووجدت %s."
                         % (label, type_of(value)),
                         "نص",
                         'مثال: call call_c with "libm.so.6" and "sqrt" '
                         'and "number(number)" and [9.0]')
        if type_of(values) != "list":
            self.err(node, "call_c بتحتاج قائمة الوسايط في الآخر، ووجدت %s."
                     % type_of(values),
                     "قائمة فيها الوسايط",
                     "مثال: ... and [9.0]")
        parsed = parse_c_signature(sig)
        if parsed is None:
            self.err(node, "التوقيع «%s» مش مفهوم." % sig,
                     "توقيع زي number(number) أو text(text, int)",
                     "اكتب نوع الرجوع، وبعده أنواع الوسايط بين قوسين. "
                     "الأنواع: number وint وtext وnone.")
        ret_type, arg_types = parsed
        if len(values) != len(arg_types):
            self.err(node, "التوقيع بيقول %d وسيط، والقائمة فيها %d."
                     % (len(arg_types), len(values)),
                     "%d وسيط" % len(arg_types),
                     "عدّل القائمة أو التوقيع.")
        c_types = {"number": ctypes.c_double, "int": ctypes.c_longlong,
                   "text": ctypes.c_char_p, "none": None}
        c_values = []
        for index, (want, value) in enumerate(zip(arg_types, values), 1):
            got = type_of(value)
            if want == "text":
                if got != "text":
                    self._c_arg_type_error(node, index, want, got)
                c_values.append(ctypes.c_char_p(value.encode("utf-8")))
                continue
            if got != "number":
                self._c_arg_type_error(node, index, want, got)
            if want == "int":
                if isinstance(value, float) and not value.is_integer():
                    self.err(node, "الوسيط %d عشري، والتوقيع عايز int." % index,
                             "رقم صحيح",
                             "غيّر نوع الوسيط في التوقيع لـnumber، "
                             "أو ابعت رقم صحيح.")
                c_values.append(ctypes.c_longlong(int(value)))
            else:
                c_values.append(ctypes.c_double(float(value)))
        try:
            library = ctypes.CDLL(lib_name)
        except (OSError, TypeError):
            self.err(node, "المكتبة «%s» مش موجودة." % lib_name,
                     "مسار أو اسم مكتبة موجودة على الجهاز",
                     "لينكس: libm.so.6 · ماك: libm.dylib · "
                     "ويندوز: msvcrt.dll", kind="io")
        try:
            function = library[fn_name]
        except (AttributeError, KeyError):
            self.err(node, "الدالة «%s» مش موجودة في المكتبة «%s»."
                     % (fn_name, lib_name),
                     "اسم دالة موجودة في المكتبة دي",
                     "اتأكد من الاسم بالحرف — البحث بيفرّق بين "
                     "الحروف الكبيرة والصغيرة.")
        function.argtypes = [c_types[t] for t in arg_types]
        function.restype = c_types[ret_type]
        try:
            result = function(*c_values)
        except Exception as e:              # شبكة أمان: مفيش traceback
            self.internal_error(node, "call_c", e)
        if ret_type == "none":
            return None
        if ret_type == "int":
            return int(result)
        if ret_type == "number":
            return float(result)
        if result is None:
            self.err(node, "الدالة «%s» رجّعت مؤشر فاضي بدل نص." % fn_name,
                     "نص UTF-8",
                     "اتأكد إن الدالة بترجّع نص فعلًا.")
        try:
            return result.decode("utf-8")
        except UnicodeDecodeError:
            self.err(node, "الدالة «%s» رجّعت بايتات مش UTF-8." % fn_name,
                     "نص UTF-8 صحيح",
                     "حوّل النص لـUTF-8 في C قبل ما ترجّعه.")

    def _bi_trim(self, node, args):
        text = self._text_arg(node, args[0], "trim", "نص")
        return text.strip(self.TRIM_CHARS)

    def _bi_replace(self, node, args):
        text, old, new = args
        if type_of(text) != "text" or type_of(old) != "text" or \
                type_of(new) != "text":
            self.err(node, "replace بتحتاج ثلاث نصوص، ووجدت %s."
                     % type_of(text if type_of(text) != "text" else
                                (old if type_of(old) != "text" else new)),
                     "نصين وبديلهم",
                     'مثال: call replace with line? and "a" and "b"')
        if old == "":
            self.err(node, "replace بكلمة فاضية ملهاش معنى.",
                     "نص قديم فيه حرف واحد على الأقل",
                     'مثال: call replace with line? and " " and "-"')
        return text.replace(old, new)

    def _bi_starts_with(self, node, args):
        text, prefix = args
        if type_of(text) != "text" or type_of(prefix) != "text":
            self.err(node, "starts_with بتحتاج نصين: النص والبداية.",
                     "نصين", 'مثال: call starts_with with word? and "un"')
        return text.startswith(prefix)

    def _bi_ends_with(self, node, args):
        text, suffix = args
        if type_of(text) != "text" or type_of(suffix) != "text":
            self.err(node, "ends_with بتحتاج نصين: النص والنهاية.",
                     "نصين", 'مثال: call ends_with with word? and "ing"')
        return text.endswith(suffix)

    def _bi_index_of(self, node, args):
        text, needle = args
        if type_of(text) != "text" or type_of(needle) != "text":
            self.err(node, "index_of بتحتاج نصين: النص واللي بندور عليه.",
                     "نصين", 'مثال: call index_of with word? and "b"')
        return text.find(needle)

    def _bi_repeat(self, node, args):
        text, times = args
        if type_of(text) != "text":
            self.err(node, "repeat بتحتاج نصًا، ووجدت %s." % type_of(text),
                     "نص", 'مثال: call repeat with "-" and 3')
        if type_of(times) != "number" or times != int(times):
            self.err(node, "repeat بتحتاج عددًا صحيحًا، ووجدت %s." % fmt(times),
                     "عدد صحيح مثل 3", 'مثال: call repeat with "-" and 3')
        count = int(times)
        if count < 0:
            self.err(node, "repeat بعدد سالب (%d) ملهاش معنى." % count,
                     "عدد من 0 وطالع", "استخدم 0 لو مش عايز حاجة.")
        if count * max(1, len(text)) > 1000000:
            self.err(node, "repeat كبير أوي: الناتج هيعدّي مليون حرف.",
                     "تكرار أصغر", "قلّل العدد أو النص.")
        return text * count

    def _bi_lines(self, node, args):
        text = self._text_arg(node, args[0], "lines", "نص")
        return text.splitlines()

    def _bi_number(self, node, args):
        v = args[0]
        if type_of(v) == "number":
            return v
        if type_of(v) == "text":
            try:
                return int(v)
            except ValueError:
                try:
                    return float(v)
                except ValueError:
                    self.err(node, "النص «%s» مش رقم." % v, "نص فيه رقم",
                             'مثال: call number with "42"')
        self.err(node, "number بتحتاج رقم أو نص، ووجدت %s." % type_of(v),
                 "رقم أو نص", 'مثال: call number with "42"')
        return 0


# --------------------------------------------------------------------------
# فحص الأنواع وقت التحليل
#
# اللغة بتفحص الأنواع قبل التشغيل، مش وقت التشغيل: كل اسم وكل دالة ليهم نوع
# معروف، وأي تعبير نوعه غلط بيتقال قبل ما أي سطر يتنفّذ.
# --------------------------------------------------------------------------

def suggest_name(name, candidates, cutoff=0.6):
    """أقرب اسم موجود للاسم الغلط (مسافة تحرير)، أو None لو مفيش قريب."""
    import difflib
    matches = difflib.get_close_matches(name, sorted(candidates), n=1,
                                        cutoff=cutoff)
    return matches[0] if matches else None


BUILTIN_SIGS = {
    "count": (["any"], "number"),
    "text": (["any"], "text"),
    "number": (["any"], "number"),
    "read_file": (["text"], "text"),
    "write_file": (["text", "text"], "truth"),
    "read_line": ([], "text"),
    "file_exists": (["text"], "truth"),
    "split": (["text", "text"], "list"),
    "join": (["list", "text"], "text"),
    "substring": (["text", "number", "number"], "text"),
    "ord": (["text"], "number"),
    "chr": (["number"], "text"),
    "upper": (["text"], "text"),
    "lower": (["text"], "text"),
    "keys": (["map"], "list"),
    "sort": (["list"], "list"),
    "sort_desc": (["list"], "list"),
    "reverse": (["list"], "list"),
    "round": (["number"], "number"),
    "floor": (["number"], "number"),
    "ceil": (["number"], "number"),
    "abs": (["number"], "number"),
    "min": (["list"], "any"),
    "max": (["list"], "any"),
    "now": ([], "number"),
    "today": ([], "text"),
    "clock": ([], "text"),
    "date_text": (["number"], "text"),
    "json_parse": (["text"], "any"),
    "json_text": (["any"], "text"),
    "append_file": (["text", "text"], "truth"),
    "read_lines": (["text"], "list"),
    "open_file": (["text", "text"], "number"),
    "read_from": (["number", "number"], "text"),
    "write_to": (["number", "text"], "truth"),
    "close_file": (["number"], "truth"),
    "http_get": (["text"], "text"),
    "https_get": (["text"], "text"),
    "call_c": (["text", "text", "text", "list"], "any"),
    "trim": (["text"], "text"),
    "replace": (["text", "text", "text"], "text"),
    "starts_with": (["text", "text"], "truth"),
    "ends_with": (["text", "text"], "truth"),
    "index_of": (["text", "text"], "number"),
    "repeat": (["text", "number"], "text"),
    "lines": (["text"], "list"),
    "sqrt": (["number"], "number"),
    "pow": (["number", "number"], "number"),
    "sum": (["list"], "number"),
    "slice": (["list", "number", "number"], "list"),
    "sign": (["number"], "number"),
    "args": ([], "list"),
    "exit": (["number"], "nothing"),
    "write_stderr": (["text"], "truth"),
    "check": (["truth", "text"], "nothing"),
}

# نفس الدوال بأسمائها العربية: التوقيع واحد، فالفحص بيقبلها زي الإنجليزي.
for _canonical, _arabic in BUILTIN_ARABIC.items():
    if _canonical in BUILTIN_SIGS:
        BUILTIN_SIGS[_arabic] = BUILTIN_SIGS[_canonical]
        BUILTIN_SIGS[strip_tashkeel(_arabic)] = BUILTIN_SIGS[_canonical]


def element_type(tname):
    """نوع عناصر القائمة لو محدد (list of X → X)، وإلا None."""
    if isinstance(tname, str) and tname.startswith("list of "):
        return tname[len("list of "):]
    return None


def compatible(want, got):
    """any بتوافق أي حاجة، والقائمة المتحددة عناصرها بتوافق قائمة عامة."""
    if want == "any" or got == "any" or want == got:
        return True
    if want == "list" and isinstance(got, str) and got.startswith("list"):
        return True
    if isinstance(want, str) and want.startswith("list of "):
        if got == "list":
            return True
        if isinstance(got, str) and got.startswith("list of "):
            return compatible(element_type(want), element_type(got))
    return False


class TypeChecker(object):
    def __init__(self, src_lines):
        self.src_lines = src_lines
        self.errors = []
        self.globals = {}
        self.funcs = {}
        self.scope = None
        self.ret_type = "any"

    def err(self, node, message, expected, found, fix):
        col = getattr(node, "col", 0) or 0
        text = ["خطأ في الأنواع — السطر %d:" % node.line]
        if self.src_lines and 0 < node.line <= len(self.src_lines):
            text.append("    " + self.src_lines[node.line - 1])
            if col > 0:
                text.append("    " + " " * (col - 1) + "^")
        if col > 0:
            text.append("العمود: %d" % col)
        text.append("المشكلة: " + message)
        if expected:
            text.append("المتوقع: " + expected)
        if found:
            text.append("اللي لقاه: " + found)
        if fix:
            text.append("الإصلاح: " + fix)
        self.errors.append({
            "phase": "الأنواع",
            "line": node.line,
            "col": col,
            "message": message,
            "expected": expected or "",
            "found": found or "",
            "fix": fix or "",
            "text": "\n".join(text),
        })

    def lookup(self, name):
        if self.scope is not None and name in self.scope:
            return self.scope[name]
        return self.globals.get(name)

    def known_names(self):
        names = set(self.globals)
        if self.scope is not None:
            names |= set(self.scope)
        return names

    def name_fix(self, name, marker):
        """نصيحة الاسم الغلط: اقتراح أقرب اسم، أو تعريفه لو جديد."""
        near = suggest_name(name, self.known_names())
        if near:
            return "لو كنت تقصد «%s»، صحّح الاسم." % near
        return "لو ده اسم جديد، عرّفه الأول: %s%s number" % (name, marker)

    def func_fix(self, name):
        candidates = set(self.funcs) | set(BUILTIN_SIGS)
        near = suggest_name(name, candidates)
        if near:
            return "لو كنت تقصد «%s»، صحّح الاسم." % near
        return "لو دي دالة جديدة، عرّفها فوق: %s: of ..." % name

    def bind(self, name, tname, kind):
        table = self.globals if self.scope is None else self.scope
        old = table.get(name)
        if old is None:
            table[name] = {"type": tname, "kind": kind}
        else:
            table[name] = {"type": old["type"] if old["type"] != "any" else tname,
                           "kind": kind}

    def check(self, program):
        for s in program:
            if s.kind == "FuncDef":
                if s.a in self.funcs:
                    self.err(s, "الدالة «%s:» معرّفة أكتر من مرة." % s.a,
                             "اسم دالة واحد", None, "غيّر اسم واحدة منهم.")
                    continue
                params = [(p[0], p[2] or "any") for p in s.b]
                self.funcs[s.a] = {"params": params, "return": s.d or "any"}
        for s in program:
            self.stmt(s)
        return self.errors

    def stmt(self, node):
        k = node.kind
        if k == "Export":
            return None
        if k == "Declare":
            return self.do_declare(node)
        if k == "Set":
            return self.do_set(node)
        if k == "Add":
            return self.do_add(node)
        if k == "Put":
            return self.do_put(node)
        if k == "SetAt":
            return self.do_set_at(node)
        if k == "Delete":
            return self.do_delete(node)
        if k == "Insert":
            return self.do_insert(node)
        if k == "Print":
            self.expr(node.a)
            return None
        if k == "ExprStmt":
            self.expr(node.a)
            return None
        if k == "If":
            self.cond(node.a, "شرط if")
            for s in node.b:
                self.stmt(s)
            for s in node.c:
                self.stmt(s)
            return None
        if k == "While":
            self.cond(node.a, "شرط while")
            for s in node.b:
                self.stmt(s)
            return None
        if k == "Each":
            t = self.expr(node.b)
            if t == "map":
                self.err(node.b, "each بتلف على قائمة أو نص، والتعبير ده قاموس.",
                         "قائمة أو نص، أو مفاتيح القاموس", t,
                         "استخدم: each key? in (call keys with map?) do")
            if t == "text":
                return None
            elif not compatible("list", t):
                self.err(node.b, "each بتحتاج قائمة بعد in، والتعبير ده نوعه %s." % t,
                         "قائمة أو مدى from a to b", t,
                         "مثال: each index? in from 1 to 10 do")
            self.bind(node.a[0], "any", "const" if node.a[1] == "!" else "var")
            for s in node.c:
                self.stmt(s)
            return None
        if k == "Try":
            for s in node.a:
                self.stmt(s)
            self.bind(node.b[0], "map", "const" if node.b[1] == "!" else "var")
            for s in node.c:
                self.stmt(s)
            return None
        if k == "RecordDef":
            return None
        if k == "FuncDef":
            return self.do_funcdef(node)
        if k == "Return":
            if self.scope is None:
                self.err(node, "return بره دالة.", "return جوه دالة", None,
                         "شيل return أو حطه جوه دالة.")
                return None
            if node.a is None:
                self.err(node, "return من غير قيمة، والدالة معلنة إنها بترجّع %s."
                         % self.ret_type, "قيمة من نوع %s" % self.ret_type,
                         "return من غير قيمة", "اكتب القيمة بعد return.")
                return None
            t = self.expr(node.a)
            if not compatible(self.ret_type, t):
                self.err(node, "الدالة معلنة إنها بترجّع %s، و return بيرجّع %s."
                         % (self.ret_type, t),
                         "قيمة من نوع %s" % self.ret_type,
                         t,
                         "غيّر القيمة أو غيّر نوع الرجوع بعد gives.")
            return None
        return None

    def do_declare(self, node):
        declared = node.c
        value_type = None
        if node.d is not None:
            value_type = self.expr(node.d)
        if declared is not None:
            if declared == "any" and node.d is None:
                self.err(node, "النوع any محتاج قيمة معاه.", "قيمة بعد any",
                         "any من غير قيمة", "مثال: thing? any 5")
            if value_type is not None and not compatible(declared, value_type):
                self.err(node, "«%s» معرّف من نوع %s، والقيمة دي نوعها %s."
                         % (node.a, declared, value_type),
                         "قيمة من نوع %s" % declared,
                         value_type,
                         "غيّر القيمة، أو حوّلها: call text with value?")
            elem = element_type(declared)
            if elem and elem != "any" and node.d is not None and \
                    node.d.kind == "ListLit":
                for item in node.d.a:
                    if item.kind == "Lit":
                        item_type = type_of(item.a)
                        if not compatible(elem, item_type):
                            self.err(item, "«%s» قائمة من نوع %s، والعنصر ده نوعه %s."
                                     % (node.a, elem, item_type),
                                     "عنصر من نوع %s" % elem, item_type,
                                     "غيّر العنصر، أو حوّله: call number with value?")
            tname = declared
        else:
            tname = value_type or "any"
        old = self.lookup(node.a)
        if old is not None and not compatible(old["type"], tname):
            self.err(node, "«%s» نوعه %s من قبل، ومينفعش يبقى %s."
                     % (node.a, old["type"], tname),
                     "نفس النوع %s" % old["type"],
                     tname,
                     "غيّر القيمة أو عرّف اسم جديد.")
            return None
        kind = "const" if node.b == "!" else "var"
        if old is not None and old["kind"] == "const":
            self.err(node, "«%s!» ثابت، ومينفعش يتعرّف تاني." % node.a,
                     "اسم جديد أو علامة ? للمتغيّر", None,
                     "غيّر العلامة من ! إلى ?.")
            return None
        self.bind(node.a, old["type"] if old else tname, kind)
        return None

    def do_set(self, node):
        t = self.expr(node.b)
        b = self.lookup(node.a)
        if b is None:
            self.err(node, "«%s» مش معرّف قبل set." % node.a,
                     "اسم معرّف بجملة اسمية قبل الاستخدام", None,
                     self.name_fix(node.a, "?"))
            return None
        if b["kind"] == "const":
            self.err(node, "«%s!» ثابت (مبني)، ومينفعش يتغيّر." % node.a,
                     "متغيّر بعلامة ?", "ثابت", "غيّر العلامة إلى ?.")
            return None
        if not compatible(b["type"], t):
            self.err(node, "«%s» نوعه %s، والقيمة دي نوعها %s."
                     % (node.a, b["type"], t),
                     "قيمة من نوع %s" % b["type"],
                     t,
                     "غيّر القيمة أو حوّلها.")
        return None

    def do_add(self, node):
        t = self.expr(node.b)
        b = self.lookup(node.a)
        if b is None:
            self.err(node, "«%s» مش معرّف قبل add." % node.a,
                     "اسم معرّف قبل الاستخدام", None,
                     self.name_fix(node.a, "?"))
            return None
        if b["kind"] == "const":
            self.err(node, "«%s!» ثابت، ومينفعش يتزوّد." % node.a,
                     "متغيّر بعلامة ?", "ثابت", "غيّر العلامة إلى ?.")
            return None
        if b["type"] not in ("number", "text", "list", "any") and \
                element_type(b["type"]) is None:
            self.err(node, "add بتحتاج رقم أو نص أو قائمة، و«%s» نوعه %s."
                     % (node.a, b["type"]), "number أو text أو list",
                     b["type"], "غيّر نوع المتغير.")
        elif b["type"] in ("number", "text") and not compatible(b["type"], t):
            self.err(node, "«%s» نوعه %s، ومينفعش نزوّد عليه %s."
                     % (node.a, b["type"], t),
                     "قيمة من نوع %s" % b["type"],
                     t, "غيّر القيمة أو حوّلها.")
        elif b["type"] == "list" or b["type"].startswith("list of "):
            self.check_element(node.b, node.a, b["type"], "add")
        return None

    def do_put(self, node):
        self.expr(node.b)
        b = self.lookup(node.a)
        if b is None:
            self.err(node, "«%s» مش معرّف قبل put." % node.a,
                     "اسم معرّف قبل الاستخدام", None,
                     self.name_fix(node.a, "?"))
            return None
        if b["type"] == "map":
            self.err(node, "put بتضيف في آخر قائمة، و«%s» قاموس." % node.a,
                     "قائمة، أو الكتابة في قاموس بـ set ... at ... in", "map",
                     'لو بتكتب في القاموس: set 5 at "key" in %s' % node.a)
            return None
        if not compatible("list", b["type"]):
            self.err(node, "put بتحتاج قائمة، و«%s» نوعه %s." % (node.a, b["type"]),
                     "اسم نوعه list", b["type"],
                     "عرّفه كـ %s list." % node.a)
            return None
        self.check_element(node.b, node.a, b["type"], "put")
        return None

    def check_element(self, value_node, name, list_type, verb):
        """لو القائمة متحدد نوع عناصرها، القيمة لازم تطابقه."""
        elem = element_type(list_type)
        if elem is None or elem == "any":
            return None
        got = self.expr(value_node)
        if not compatible(elem, got):
            if elem in ("number", "text", "truth"):
                fix = "غيّر القيمة، أو حوّلها: call %s with value?" % elem
            else:
                fix = "غيّر القيمة؛ القائمة دي بتاخد عناصر %s بس." % elem
            self.err(value_node, "«%s» قائمة من نوع %s، ومينفعش نحط فيها %s."
                     % (name, elem, got),
                     "قيمة من نوع %s" % elem, got, fix)
        return None

    # ------------------------------------- تعديل القوائم والقاموس (أنواع)
    def mutation_target(self, node, name, verb):
        b = self.lookup(name)
        if b is None:
            self.err(node, "«%s» مش معرّف قبل %s." % (name, verb),
                     "اسم معرّف بجملة اسمية قبل الاستخدام", None,
                     self.name_fix(name, "?"))
            return None
        if b["kind"] == "const":
            self.err(node, "«%s!» ثابت (مبني)، ومينفعش يتغيّر." % name,
                     "متغيّر بعلامة ?", "ثابت", "غيّر العلامة إلى ?.")
            return None
        return b["type"]

    def check_position(self, node, container_type, index_node, verb):
        t = self.expr(index_node)
        if container_type == "list" or element_type(container_type) is not None:
            if not compatible("number", t):
                self.err(index_node, "موضع القائمة لازم يكون رقمًا، والتعبير ده نوعه %s."
                         % t, "number", t,
                         "الموضع من 0، و -1 معناه آخر عنصر.")
        elif container_type == "map":
            if not compatible("text", t):
                self.err(index_node, "مفتاح القاموس لازم يكون نصًا، والتعبير ده نوعه %s."
                         % t, "text", t, "حوّل المفتاح: call text with key?")
        elif container_type == "text":
            self.err(node, "%s بتشتغل على قائمة أو قاموس، والنص مش بيتعدّل في مكانه."
                     % verb, "قائمة أو قاموس", "text",
                     'ابنِ نصًا جديدًا بـ substring والجمع، مثال: set word? (call substring with word? and 0 and 0) + "X"')
        elif container_type != "any":
            self.err(node, "%s بتحتاج قائمة أو قاموسًا، و«%s» نوعه %s."
                     % (verb, node.a, container_type),
                     "اسم نوعه list أو map", container_type,
                     "عرّفه كـ %s list أو %s map." % (node.a, node.a))

    def do_set_at(self, node):
        self.expr(node.c)
        t = self.mutation_target(node, node.a, "set")
        if t is None:
            return None
        self.check_position(node, t, node.b, "set على عنصر")
        if t != "map":
            self.check_element(node.c, node.a, t, "set")
        return None

    def do_delete(self, node):
        t = self.mutation_target(node, node.a, "delete")
        if t is None:
            return None
        self.check_position(node, t, node.b, "delete")
        return None

    def do_insert(self, node):
        self.expr(node.c)
        t = self.mutation_target(node, node.a, "insert")
        if t is None:
            return None
        if t == "map":
            self.err(node, "insert بتحط في قائمة، و«%s» قاموس." % node.a,
                     "قائمة، أو الكتابة في قاموس بـ set ... at ... in", "map",
                     'لو بتكتب في القاموس: set <قيمة> at "key" in %s?' % node.a)
            return None
        self.check_position(node, t, node.b, "insert")
        self.check_element(node.c, node.a, t, "insert")
        return None

    def do_funcdef(self, node):
        saved_scope, saved_ret = self.scope, self.ret_type
        self.scope = {}
        self.ret_type = node.d or "any"
        for p in node.b:
            self.scope[p[0]] = {"type": p[2] or "any",
                                "kind": "const" if p[1] == "!" else "var"}
        for s in node.c:
            self.stmt(s)
        self.scope, self.ret_type = saved_scope, saved_ret
        return None

    def cond(self, node, where):
        t = self.expr(node)
        if not compatible("truth", t):
            self.err(node, "%s محتاج شرط نوعه truth، والتعبير ده نوعه %s."
                     % (where, t), "مقارنة مثل count? > 5",
                     t,
                     "اكتب الشرط كمقارنة، مثال: count? > 5")
        return None

    def expr(self, node):
        k = node.kind
        if k == "Lit":
            return type_of(node.a)
        if k == "Name":
            b = self.lookup(node.a)
            if b is None:
                self.err(node, "«%s%s» مش معرّف." % (node.a, node.b),
                         "اسم معرّف قبل الاستخدام", None,
                         self.name_fix(node.a, node.b))
                return "any"
            return b["type"]
        if k == "Neg":
            t = self.expr(node.a)
            if not compatible("number", t):
                self.err(node, "السالب - بيشتغل على أرقام بس.", "number",
                         t, "شيل - أو حط رقم.")
            return "number"
        if k == "Not":
            t = self.expr(node.a)
            if not compatible("truth", t):
                self.err(node, "not بتحتاج شرط نوعه truth.", "truth",
                         t, "استخدم مقارنة بعد not.")
            return "truth"
        if k in ("And", "Or"):
            for side in (node.a, node.b):
                t = self.expr(side)
                if not compatible("truth", t):
                    self.err(side, "%s بتحتاج شرطين نوعهم truth."
                             % ("and" if k == "And" else "or"), "truth",
                             t,
                             "استخدم مقارنة في الطرفين.")
            return "truth"
        if k == "In":
            ta = self.expr(node.a)
            t = self.expr(node.b)
            if t == "map":
                if not compatible("text", ta):
                    self.err(node.a, "مفتاح القاموس لازم يكون نصًا، والتعبير ده نوعه %s."
                             % ta, "text", ta, "حوّل المفتاح: call text with value?")
                return "truth"
            if t not in ("list", "text", "any"):
                self.err(node.b, "in بتحتاج قائمة أو نص أو قاموسًا على اليمين.",
                         "list أو text أو map", t,
                         "مثال: index? in numbers?")
            return "truth"
        if k == "Bin":
            return self.binop(node)
        if k == "ListLit":
            for e in node.a:
                self.expr(e)
            return "list"
        if k == "MapLit":
            for _key, value_node in node.a:
                self.expr(value_node)
            return "map"
        if k == "Range":
            for side in (node.a, node.b):
                t = self.expr(side)
                if not compatible("number", t):
                    self.err(side, "المدى from ... to ... بيشتغل على أرقام.",
                             "number", t,
                             "مثال: from 1 to 10")
            return "list"
        if k == "Take":
            ti = self.expr(node.a)
            ts = self.expr(node.b)
            if ts == "map":
                if not compatible("text", ti):
                    self.err(node.a, "مفتاح القاموس لازم يكون نصًا، والتعبير ده نوعه %s."
                             % ti, "text", ti, "حوّل المفتاح: call text with key?")
                return "any"
            if ts == "any":
                return "any"
            if not compatible("number", ti):
                self.err(node.a, "موضع take لازم يكون رقم.", "number",
                         ti, "مثال: take 0 from numbers?")
            if ts == "text":
                return "text"
            if not compatible("list", ts):
                self.err(node.b, "take بتحاج قائمة أو نصًا أو قاموسًا بعد from."
                         if False else
                         "take بتحتاج قائمة أو نصًا أو قاموسًا بعد from.",
                         "list أو text أو map", ts,
                         'مثال: take 0 from numbers? أو take 0 from word?')
            return element_type(ts) or "any"
        if k == "Pop":
            ti = self.expr(node.a)
            ts = self.expr(node.b)
            if ts == "map":
                if not compatible("text", ti):
                    self.err(node.a, "مفتاح القاموس لازم يكون نصًا، والتعبير ده نوعه %s."
                             % ti, "text", ti, "حوّل المفتاح: call text with key?")
                return "any"
            if ts == "any":
                return "any"
            if not compatible("number", ti):
                self.err(node.a, "موضع pop لازم يكون رقم.", "number",
                         ti, "مثال: pop 0 from numbers?")
            if ts == "text":
                self.err(node.b, "pop بتشيل من قائمة أو قاموس، والنص مش بيتعدّل في مكانه.",
                         "قائمة أو قاموس", "text",
                         "النص ثابت: ابنِ نصًا جديدًا بـ substring والجمع.")
            if not compatible("list", ts):
                self.err(node.b, "pop بتحتاج قائمة أو قاموسًا بعد from.",
                         "list أو map", ts, "مثال: pop 0 from numbers?")
            return "any"
        if k == "Call":
            return self.call(node)
        return "any"

    def binop(self, node):
        op = node.a
        lt = self.expr(node.b)
        rt = self.expr(node.c)
        if op == "+":
            if lt == "any" or rt == "any":
                return rt if lt == "any" else lt
            if lt == rt and (lt in ("number", "text", "list") or
                             type_is_list(lt)):
                return lt
            if type_is_list(lt) and type_is_list(rt):
                return lt
            self.err(node, "الجمع + محتاج رقمين أو نصين أو قائمتين من نفس النوع.",
                     "قيمتين من نفس النوع",
                     "%s و%s" % (lt, rt),
                     "حوّل القيمة: call text with value?")
            return "any"
        if op in ("-", "*", "/", "%"):
            for side, t in ((node.b, lt), (node.c, rt)):
                if not compatible("number", t):
                    self.err(side, "العملية %s بتحتاج رقمين." % op, "number",
                             t,
                             "تأكد إن الطرفين أرقام.")
            return "number"
        if op in ("==", "!="):
            return "truth"
        if op in ("<", ">", "<=", ">="):
            if lt != "any" and rt != "any" and (lt != rt or lt not in ("number", "text")):
                self.err(node, "المقارنة %s بتحتاج قيمتين من نفس النوع (رقم أو نص)."
                         % op, "رقمين أو نصين",
                         "%s و%s" % (lt, rt),
                         "تأكد إن الطرفين من نفس النوع.")
            return "truth"
        return "any"

    def arg_problem(self, want, got, arg):
        """بيرجّع رسالة لو الوسيط مش متوافق، وإلا None.

        لو النوع المطلوب list of X والوسيط literal، بنفحص عناصره واحد واحد."""
        et = element_type(want)
        if et is not None and got == "list" and arg.kind == "ListLit":
            for item in arg.a:
                it = self.expr(item)
                if not compatible(et, it):
                    return ("«%s» بتاخد عناصر %s، والعنصر ده نوعه %s."
                            % (want, et, it), et, it)
            return None
        if compatible(want, got):
            return None
        return ("%s مش متوافق مع %s." % (got, want), want, got)

    def call(self, node):
        fn = self.funcs.get(node.a)
        arg_types = [self.expr(a) for a in node.b]
        if fn is None and node.a in BUILTIN_SIGS:
            want_types, ret = BUILTIN_SIGS[node.a]
            if len(arg_types) != len(want_types):
                self.err(node, "الدالة «%s» بتاخد %d وسيط، وبعتّلها %d."
                         % (node.a, len(want_types), len(arg_types)),
                         "%d وسيط" % len(want_types),
                         "%d وسيط" % len(arg_types), "عدّل عدد الوسائط.")
                return ret
            for want, got, arg in zip(want_types, arg_types, node.b):
                if not compatible(want, got):
                    self.err(arg, "وسيط «%s» بياخد %s، وبعتّله %s."
                             % (node.a, want, got), "قيمة من نوع %s" % want,
                             got, "غيّر الوسيط أو حوّله.")
            return ret
        if fn is None and node.a in RECORD_TYPES:
            fields = RECORD_TYPES[node.a]
            if len(arg_types) != len(fields):
                self.err(node, "النوع «%s» بياخد %d حقل، وبعتّلت له %d."
                         % (node.a, len(fields), len(arg_types)),
                         "%d قيمة بالترتيب: %s"
                         % (len(fields), ", ".join(f[0] for f in fields)),
                         "قيمة لكل حقل", "عدّل عدد القيم في call.")
                return "map"
            for (fname, ftype), got, arg in zip(fields, arg_types, node.b):
                if not compatible(ftype, got):
                    self.err(arg, "الحقل «%s» في النوع «%s» نوعه %s، والقيمة %s."
                             % (fname, node.a, ftype, got),
                             "قيمة من نوع %s" % ftype, got,
                             "غيّر القيمة أو حوّلها.")
            return "map"
        if fn is None:
            self.err(node, "الدالة «%s» مش معرّفة." % node.a,
                     "دالة معرّفة قبل الاستدعاء", None,
                     self.func_fix(node.a))
            return "any"
        params = fn["params"]
        if len(arg_types) != len(params):
            self.err(node, "الدالة «%s:» بتاخد %d وسيط، وبعتّلها %d."
                     % (node.a, len(params), len(arg_types)),
                     "%d وسيط" % len(params), "%d وسيط" % len(arg_types),
                     "عدّل عدد الوسائط في call.")
            return fn["return"]
        for (pname, ptype), got, arg in zip(params, arg_types, node.b):
            if ptype is None:
                continue
            problem = self.arg_problem(ptype, got, arg)
            if problem is not None:
                self.err(arg, "المعلمة «%s» في «%s:» نوعها %s، و%s"
                         % (pname, node.a, ptype, problem[0]),
                         "قيمة من نوع %s" % ptype,
                         got,
                         "غيّر الوسيط أو حوّله.")
        return fn["return"]


# --------------------------------------------------------------------------
# قواعد الدالة — اللغة بتراجع الدالة بنفسها قبل التشغيل
# --------------------------------------------------------------------------

RULES = [
    ("R1", "دالة واحدة لحاجة واحدة"),
    ("R2", "مفيش تأثير جانبي مخفي"),
    ("R3", "كل دالة بترجع حاجة واضحة"),
    ("R4", "الأسماء بتقول الشغل"),
]
RULE_NAME = dict(RULES)

# أسماء مبهمة: مش بتقول الشغل
VAGUE_NAMES = {
    "x", "y", "z", "i", "j", "k", "n", "m", "a", "b", "c", "d", "e", "f",
    "p", "q", "r", "s", "t", "u", "v", "w", "val", "tmp", "temp", "data",
    "thing", "stuff", "foo", "bar", "baz", "res", "ret", "obj", "num",
    "str", "var", "x1", "x2", "aa", "bb",
}

MAX_FUNC_STATEMENTS = 12
MAX_FUNC_CONDS = 2
MAX_FUNC_LOOPS = 1


class Violation(object):
    def __init__(self, rule, func, line, message, expected, fix):
        self.rule = rule
        self.func = func
        self.line = line
        self.message = message
        self.expected = expected
        self.fix = fix

    def render(self, src_lines=None):
        out = ["  %s — %s (السطر %d)" % (self.rule, RULE_NAME[self.rule], self.line)]
        if src_lines and 0 < self.line <= len(src_lines):
            out.append("      " + src_lines[self.line - 1].strip())
        out.append("      المشكلة: " + self.message)
        out.append("      المتوقع: " + self.expected)
        out.append("      الإصلاح: " + self.fix)
        return "\n".join(out)


def iter_stmts(stmts):
    """كل الجمل جوه بلوك، مع الدخول في البلوكات المتداخلة."""
    for s in stmts:
        yield s
        if s.kind == "If":
            for x in iter_stmts(s.b):
                yield x
            for x in iter_stmts(s.c):
                yield x
        elif s.kind == "Each":
            for x in iter_stmts(s.c):
                yield x
        elif s.kind == "While":
            for x in iter_stmts(s.b):
                yield x
        elif s.kind == "FuncDef":
            for x in iter_stmts(s.c):
                yield x
        elif s.kind == "Try":
            for x in iter_stmts(s.a):
                yield x
            for x in iter_stmts(s.c):
                yield x


def all_paths_return(stmts):
    if not stmts:
        return False
    last = stmts[-1]
    if last.kind == "Return":
        return True
    if last.kind == "If":
        return (bool(last.b) and bool(last.c) and
                all_paths_return(last.b) and all_paths_return(last.c))
    return False


def local_names(fn):
    names = set(p[0] for p in fn.b)
    for s in iter_stmts(fn.c):
        if s.kind == "Declare":
            names.add(s.a)
        elif s.kind == "Each":
            names.add(s.a[0])
    return names


def check_function(fn, src_lines):
    out = []
    body = list(iter_stmts(fn.c))
    locals_ = local_names(fn)

    # R1 — دالة واحدة لحاجة واحدة
    loops = [s for s in body if s.kind in ("Each", "While")]
    conds = [s for s in body if s.kind == "If"]
    if len(loops) > MAX_FUNC_LOOPS:
        out.append(Violation(
            "R1", fn.a, loops[MAX_FUNC_LOOPS].line,
            "الدالة فيها %d تكرارات، والحد تكرار واحد."
            % len(loops),
            "تكرار واحد على الأكثر جوه الدالة",
            "طلّع التكرار الزيادة في دالة لوحده واستدعيها."))
    if len(conds) > MAX_FUNC_CONDS:
        out.append(Violation(
            "R1", fn.a, conds[MAX_FUNC_CONDS].line,
            "الدالة فيها %d شروط، والحد شرطين."
            % len(conds),
            "شرطين على الأكثر جوه الدالة",
            "قسّم الدالة: طلّع القرار الزيادة في دالة لوحده."))
    if len(body) > MAX_FUNC_STATEMENTS:
        out.append(Violation(
            "R1", fn.a, fn.line,
            "الدالة فيها %d جملة، أكتر من الحد %d."
            % (len(body), MAX_FUNC_STATEMENTS),
            "دالة قصيرة بحاجة واحدة، %d جملة أو أقل" % MAX_FUNC_STATEMENTS,
            "قسّمها لدوال أصغر كل واحدة بتعمل حاجة واحدة."))

    # R2 — مفيش تأثير جانبي مخفي
    for s in body:
        if s.kind == "Print":
            out.append(Violation(
                "R2", fn.a, s.line,
                "الدالة بتطبع بـ print جواها، والطباعة تأثير جانبي مخفي.",
                "الدالة ترجّع القيمة بـ return والبرنامج هو اللي يطبع",
                "شيل print من الدالة، وخلي return يرجّع القيمة."))
        elif s.kind in ("Set", "Add", "Put", "SetAt", "Delete", "Insert"):
            target = s.a
            if target not in locals_:
                out.append(Violation(
                    "R2", fn.a, s.line,
                    "الدالة بتعدّل «%s» وهو مش من معلماتها ولا متغير جواها."
                    % target,
                    "الدالة تعدّل على معلماتها ومتغيراتها بس",
                    "خُد القيمة كمعلمة وارجع النتيجة بـ return بدل التعديل الخارجي."))
        elif s.kind == "FuncDef":
            out.append(Violation(
                "R2", fn.a, s.line,
                "الدالة «%s:» معرّفة جوه دالة تانية." % s.a,
                "تعريف الدوال في مستوى البرنامج",
                "طلّع التعريف بره الدالة."))

    # R3 — كل دالة بترجع حاجة واضحة
    returns = [s for s in body if s.kind == "Return"]
    if not returns:
        out.append(Violation(
            "R3", fn.a, fn.line,
            "الدالة مش بترجّع أي حاجة بـ return.",
            "return بقيمة في نهاية كل مسار",
            "أضف return في آخر الدالة، أو في آخر if و else."))
    else:
        for r in returns:
            if r.a is None:
                out.append(Violation(
                    "R3", fn.a, r.line,
                    "الدالة فيها return من غير قيمة.",
                    "return بقيمة واضحة",
                    "اكتب القيمة بعد return، مثال: return total?"))
        if not all_paths_return(fn.c):
            out.append(Violation(
                "R3", fn.a, fn.line,
                "مش كل مسارات الدالة بترجّع قيمة (فيه مسار بيخلص من غير return).",
                "return في آخر كل مسار: آخر جملة return، أو if/else الاتنين بيرجّعوا",
                "أضف return في آخر الدالة أو في الفرع الناقص."))

    # R4 — الأسماء بتقول الشغل
    named = [(fn.a, fn.line, "اسم الدالة")]
    for p in fn.b:
        named.append((p[0], fn.line, "اسم معلمة"))
    for s in body:
        if s.kind == "Declare":
            named.append((s.a, s.line, "اسم متغير"))
        elif s.kind == "Each":
            named.append((s.a[0], s.line, "اسم متغيّر تكرار"))
    for name, line, where in named:
        limit = name_min_length(name)
        if name in VAGUE_NAMES or len(name) < limit:
            out.append(Violation(
                "R4", fn.a, line,
                "%s «%s» مش بيقول الشغل." % (where, name),
                "اسم بيوصف القيمة أو العملية (%s على الأقل)"
                % ("حرفين" if limit == 2 else "3 حروف"),
                "غيّره لاسم واضح، مثال: total? أو item_count? أو sum_two?"))
    return out


def check_names_outside(program):
    """R4 على أسماء مستوى البرنامج (بره الدوال)."""
    out = []
    names = []
    for s in iter_stmts(program):
        if s.kind == "Declare":
            names.append((s.a, s.line))
        elif s.kind == "Each":
            names.append((s.a[0], s.line))
    for name, line in names:
        limit = name_min_length(name)
        if name in VAGUE_NAMES or len(name) < limit:
            out.append(Violation(
                "R4", "<البرنامج>", line,
                "اسم المتغير «%s» مش بيقول الشغل." % name,
                "اسم بيوصف القيمة (%s على الأقل)"
                % ("حرفين" if limit == 2 else "3 حروف"),
                "غيّره لاسم واضح، مثال: total? أو item_count?"))
    return out


def analyze(program, src_lines):
    RECORD_TYPES.clear()
    for s in program:
        if s.kind == "RecordDef":
            RECORD_TYPES[s.a] = list(s.b)
    functions = [s for s in program if s.kind == "FuncDef"]
    violations = []
    for fn in functions:
        violations.extend(check_function(fn, src_lines))
    violations.extend(check_names_outside(program))
    return functions, violations


def report_rules(program, src_lines, path, out):
    functions, violations = analyze(program, src_lines)
    by_func = {}
    for v in violations:
        by_func.setdefault(v.func, []).append(v)

    out.write("عدّاد قواعد الدالة — %d قواعد\n" % len(RULES))
    out.write("الملف: %s\n" % path)
    out.write("الدوال: %d\n\n" % len(functions))

    if not functions:
        out.write("مفيش دوال في البرنامج، فالعدّاد شغال على أسماء المتغيرات بس.\n\n")

    checks = 0
    for fn in functions:
        fails = by_func.get(fn.a, [])
        out.write("%s: (السطر %d، %d معلمة، %d جملة)\n"
                  % (fn.a, fn.line, len(fn.b), len(list(iter_stmts(fn.c)))))
        for rid, rname in RULES:
            checks += 1
            bad = [v for v in fails if v.rule == rid]
            if bad:
                out.write("  %s %-32s مخالفة (%d)\n" % (rid, rname, len(bad)))
            else:
                out.write("  %s %-32s سليم\n" % (rid, rname))
        out.write("\n")

    outside = by_func.get("<البرنامج>", [])
    if outside:
        checks += 1
        out.write("مستوى البرنامج:\n")
        for v in outside:
            out.write(v.render(src_lines) + "\n")
        out.write("\n")

    total = checks + len(outside)
    ok = checks - sum(1 for f in functions
                      for rid, _ in RULES
                      if any(v.rule == rid for v in by_func.get(f.a, [])))
    out.write("المجموع: %d فحص، %d سليم، %d مخالفة\n"
              % (total, ok, len(violations)))
    return violations
# --------------------------------------------------------------------------
# طبقة فهم النية
#
# اللغة بتفهم الشكل (النحو، الأنواع، قواعد الدالة). النية الحقيقية محتاجة
# موديل، فالأمرين explain و why بيجهّزوا للموديل نص منظم: الكود + الخطأ +
# قواعد اللغة + السؤال. مفيش ادعاء إن اللغة نفسها بتفهم النية.
# --------------------------------------------------------------------------

OP_WORDS = {
    "+": "زائد", "-": "ناقص", "*": "مضروب في", "/": "مقسوم على",
    "%": "باقي قسمة", "==": "يساوي", "!=": "مش يساوي",
    "<": "أصغر من", ">": "أكبر من", "<=": "أصغر من أو يساوي",
    ">=": "أكبر من أو يساوي",
}


def describe_expr(node):
    k = node.kind
    if k == "Lit":
        t = type_of(node.a)
        if t == "text":
            return 'النص "%s"' % node.a
        if t == "truth":
            return "true" if node.a else "false"
        return "الرقم %s" % fmt(node.a)
    if k == "Name":
        if node.b == "!":
            return "الثابت %s" % node.a
        if node.b == ":":
            return "الدالة %s" % node.a
        return "المتغيّر %s" % node.a
    if k == "Neg":
        return "سالب (%s)" % describe_expr(node.a)
    if k == "Not":
        return "نفي (%s)" % describe_expr(node.a)
    if k == "And":
        return "الاتنين مع بعض: %s و%s" % (describe_expr(node.a), describe_expr(node.b))
    if k == "Or":
        return "أي واحد من: %s أو %s" % (describe_expr(node.a), describe_expr(node.b))
    if k == "In":
        return "%s موجود جوه %s" % (describe_expr(node.a), describe_expr(node.b))
    if k == "Bin":
        return "%s %s %s" % (describe_expr(node.b),
                             OP_WORDS.get(node.a, node.a),
                             describe_expr(node.c))
    if k == "ListLit":
        return "قائمة فيها %d عنصر" % len(node.a)
    if k == "Range":
        return "الأرقام من %s لـ %s" % (describe_expr(node.a), describe_expr(node.b))
    if k == "Take":
        return "العنصر رقم %s من %s" % (describe_expr(node.a), describe_expr(node.b))
    if k == "Pop":
        return "العنصر رقم %s من %s (وبيشيله من مكانه)" % (
            describe_expr(node.a), describe_expr(node.b))
    if k == "MapLit":
        return "قاموس فيه %d مفتاح" % len(node.a)
    if k == "Call":
        if node.b:
            return "نتيجة استدعاء %s بـ %s" % (
                node.a, " و".join(describe_expr(a) for a in node.b))
        return "نتيجة استدعاء %s" % node.a
    return "تعبير غير معروف (%s)" % k


def describe_stmt(node, depth=0):
    """جملة واحدة بالوصف المصري."""
    k = node.kind
    if k == "Declare":
        name = node.a + node.b
        if node.c is not None:
            return "بيعمل %s من نوع %s (قيمة ابتدائية %s)" % (
                "ثابت " + name if node.b == "!" else "متغيّر " + name,
                node.c, fmt(TYPE_DEFAULT.get(node.c, [])))
        return "بيعمل %s بقيمة %s" % (
            "ثابت " + name if node.b == "!" else "متغيّر " + name,
            describe_expr(node.d))
    if k == "Set":
        return "بيغيّر %s لـ %s" % (node.a, describe_expr(node.b))
    if k == "Print":
        return "بيطبع %s" % describe_expr(node.a)
    if k == "Add":
        return "بيزوّد %s على %s" % (describe_expr(node.b), node.a)
    if k == "Put":
        return "بيحط %s في القائمة %s" % (describe_expr(node.b), node.a)
    if k == "SetAt":
        return "بيغيّر العنصر %s في %s لـ %s" % (
            describe_expr(node.b), node.a, describe_expr(node.c))
    if k == "Delete":
        return "بيشيل العنصر %s من %s" % (describe_expr(node.b), node.a)
    if k == "Insert":
        return "بيحط %s في %s عند الموضع %s" % (
            describe_expr(node.c), node.a, describe_expr(node.b))
    if k == "ExprStmt":
        return "بينفّذ %s من غير ما يحتفظ بالنتيجة" % describe_expr(node.a)
    if k == "Return":
        if node.a is None:
            return "بيرجع من غير قيمة"
        return "بيرجّع %s" % describe_expr(node.a)
    if k == "If":
        text = "بياخد قرار: لو %s" % describe_expr(node.a)
        if node.c:
            text += "، وإلا بيعمل حاجة تانية"
        return text
    if k == "Each":
        return "بيلف على %s، وكل عنصر بيسميه %s" % (
            describe_expr(node.b), node.a[0])
    if k == "While":
        return "بيفضل يلف طول ما %s" % describe_expr(node.a)
    if k == "FuncDef":
        params = " و".join(p[0] for p in node.b) or "مفيش معلمات"
        ret = (" وبترجّع %s" % node.d) if node.d else ""
        return "بيعرّف دالة اسمها %s، بتاخد %s%s" % (node.a, params, ret)
    if k == "Try":
        return "بيحاول ينفّذ حاجة، ولو حصل خطأ بيمسكه في %s" % node.b[0]
    return "جملة غير معروفة (%s)" % k


def nested_lines(node, depth):
    """الجمل اللي جوه البلوكات، بترتيب."""
    out = []
    pad = "    " * depth
    if node.kind == "If":
        for s in node.b:
            out.append("%s- %s: %s" % (pad, s.line, describe_stmt(s)))
            out.extend(nested_lines(s, depth + 1))
        if node.c:
            out.append("%s- وإلا:" % pad)
            for s in node.c:
                out.append("%s  %s: %s" % (pad, s.line, describe_stmt(s)))
                out.extend(nested_lines(s, depth + 1))
    elif node.kind in ("Each", "While", "FuncDef"):
        body = node.c if node.kind in ("Each", "FuncDef") else node.b
        for s in body:
            out.append("%s- %s: %s" % (pad, s.line, describe_stmt(s)))
            out.extend(nested_lines(s, depth + 1))
    elif node.kind == "Try":
        for s in node.a:
            out.append("%s- %s: %s" % (pad, s.line, describe_stmt(s)))
            out.extend(nested_lines(s, depth + 1))
        out.append("%s- لو حصل خطأ (%s):" % (pad, node.b[0]))
        for s in node.c:
            out.append("%s  %s: %s" % (pad, s.line, describe_stmt(s)))
            out.extend(nested_lines(s, depth + 1))
    return out


def collect_calls(node, acc):
    """كل أسماء الدوال اللي اتنادت، حتى جوه التعبيرات."""
    if node is None:
        return acc
    if isinstance(node, (list, tuple)):
        for x in node:
            collect_calls(x, acc)
        return acc
    if not isinstance(node, Node):
        return acc
    if node.kind == "Call":
        acc.add(node.a)
    for child in (node.a, node.b, node.c, node.d):
        if isinstance(child, (Node, list)):
            collect_calls(child, acc)
    return acc


def used_names(node, acc):
    """كل الأسماء اللي اتقرأت جوه تعبير أو جملة."""
    if node is None:
        return acc
    if isinstance(node, (list, tuple)):
        for x in node:
            used_names(x, acc)
        return acc
    if not isinstance(node, Node):
        return acc
    if node.kind == "Name":
        acc.add(node.a)
        return acc
    for child in (node.a, node.b, node.c, node.d):
        if isinstance(child, (Node, list)):
            used_names(child, acc)
    return acc


def unclear_intent(program, src_lines):
    """أجزاء الشكل مش موضّحة النية — من غير موديل."""
    notes = []
    funcs = [s for s in program if s.kind == "FuncDef"]
    called = collect_calls(program, set())
    for fn in funcs:
        prev = ""
        if 1 < fn.line <= len(src_lines):
            prev = src_lines[fn.line - 2].strip()
        if not prev.startswith("--"):
            notes.append("السطر %d: الدالة %s مفيش تعليق فوقها بيقول بتعمل إيه."
                         % (fn.line, fn.a))
        if fn.a not in called:
            notes.append("السطر %d: الدالة %s معرّفة ومش مستعملة في البرنامج."
                         % (fn.line, fn.a))
        names = used_names(fn.c, set())
        for p in fn.b:
            pname = p[0]
            if pname not in names:
                notes.append("السطر %d: المعلمة %s في الدالة %s مش مستخدمة."
                             % (fn.line, pname, fn.a))
    for s in iter_stmts(program):
        if s.kind == "Bin" and s.a in ("<", ">", "<=", ">=", "==", "!="):
            for side in (s.b, s.c):
                if side.kind == "Lit" and type_of(side.a) == "number" \
                        and side.a not in (0, 1, 2):
                    notes.append("السطر %d: الرقم %s في المقارنة مش معرّف كاسم، "
                                 "فمش واضح جاي منين." % (side.line, fmt(side.a)))
    if not any(s.kind == "Print" for s in iter_stmts(program)):
        notes.append("البرنامج كله مش بيطبع حاجة، فمش واضح إيه النتيجة المطلوبة.")
    return notes


def overall_intent(program):
    funcs = [s for s in program if s.kind == "FuncDef"]
    loops = [s for s in iter_stmts(program) if s.kind in ("Each", "While")]
    conds = [s for s in iter_stmts(program) if s.kind == "If"]
    prints = [s for s in iter_stmts(program) if s.kind == "Print"]
    parts = []
    if funcs:
        parts.append("بيعرّف %d دالة" % len(funcs))
    if loops:
        parts.append("بيلف على بيانات %d مرة" % len(loops))
    if conds:
        parts.append("بياخد قرار في %d مكان" % len(conds))
    if prints:
        parts.append("بيطبع %d نتيجة" % len(prints))
    if not parts:
        return "البرنامج بيعرّف بيانات بس، من غير أي مخرجات."
    return "، و".join(parts) + "."


def grammar_cheatsheet():
    return """قواعد اللغة المختصرة:
- الجملة الاسمية: x? 5 أو x? number (متغيّر)، x! 5 (ثابت)، f: of a? and b? (دالة).
- الجملة الفعلية: print / set / add ... to / put ... in / take ... from / call ... with / return.
- الشرط: if <شرط> then ... else ... end   التكرار: each x? in <قائمة> do ... end / while <شرط> do ... end
- العلامات: ? متغيّر، ! ثابت، : تعريف. الأدوار بتتحدد من العلامة مش من الترتيب.
- الاستدعاء بيمتد لآخر التعبير، فحط قوسين في التعبيرات المركّبة: (call f with a) + 1
- الأنواع: number, text, truth, list. الدوال بترجّع قيمة، والطباعة في مستوى البرنامج."""


def build_explain_prompt(path, src, src_lines):
    return "\n".join([
        "أنت بتقرا كود بلغة «رباع»: كلماتها إنجليزي وبنيتها من قواعد النحو العربي.",
        "الملف: %s (%d سطر)" % (path, len(src_lines)),
        "",
        "[الكود]",
        src.rstrip(),
        "",
        grammar_cheatsheet(),
        "",
        "[المطلوب منك]",
        "١. قول بالمصري البرنامج ده بيحاول يعمل إيه، في 2-3 سطور.",
        "٢. اشرحه خطوة بخطوة، كل خطوة مربوطة برقم السطر.",
        "٣. قول أي جزء نيّته مش واضحة، وليه محتاج توضيح من صاحب الكود.",
        "٤. لو فيه حاجة شكلها غلط منطقيًا (مش نحويًا)، نبّه عليها.",
        "متخترعش سلوك مش في الكود. لو حاجة مش واضحة، قول إنها مش واضحة.",
    ])


def build_why_prompt(path, src, src_lines, error_text):
    line_no = None
    marker = "السطر "
    if marker in error_text:
        try:
            tail = error_text.split(marker, 1)[1]
            digits = ""
            for ch in tail:
                if ch.isdigit():
                    digits += ch
                else:
                    break
            if digits:
                line_no = int(digits)
        except (IndexError, ValueError):
            line_no = None

    context = ""
    if line_no and 0 < line_no <= len(src_lines):
        lo = max(1, line_no - 2)
        hi = min(len(src_lines), line_no + 2)
        context = "\n".join("%s%d: %s" % ("-> " if n == line_no else "   ", n,
                                          src_lines[n - 1])
                            for n in range(lo, hi + 1))

    return "\n".join([
        "أنت مساعد بيصلّح كود بلغة «رباع»: كلماتها إنجليزي وبنيتها من قواعد النحو العربي.",
        "الملف: %s (%d سطر)" % (path, len(src_lines)),
        "",
        "[الكود]",
        src.rstrip(),
        "",
        "[الخطأ]",
        error_text.rstrip(),
        "",
        "[حوالين السطر اللي فيه المشكلة]",
        context or "(مش عارف رقم السطر من الرسالة)",
        "",
        grammar_cheatsheet(),
        "",
        "[المطلوب منك]",
        "١. قول المبرمج كان بيحاول يعمل إيه في المكان ده (النية).",
        "٢. قول الخطأ حصل ليه، وربطه بقاعدة من قواعد اللغة فوق.",
        "٣. اكتب الكود الصح كامل، وخليه يعدّي check وقواعد الدالة (R1-R4).",
        "٤. لو النية نفسها مش واضحة، اسأل سؤال واحد بس قبل ما تفترض.",
        "متقولش إن الكود اشتغل لو ما جربتوش.",
    ])


# --------------------------------------------------------------------------
# الواجهة البرمجية (API)
#
# كل دالة هنا بتاخد نص الكود وبترجّع dict جاهز لـ JSON، من غير طباعة ومن غير
# sys.exit. الأدوات على سطر الأوامر والخدمة (serve) الاتنين بيستخدموا الدوال دي،
# فأي حد يقدر يستورد lang.py ويستخدمها من برنامج تاني.
# --------------------------------------------------------------------------

def _error_dict(err):
    return {
        "phase": err.phase,
        "line": err.line,
        "col": getattr(err, "col", 0) or 0,
        "message": err.message,
        "expected": err.expected,
        "fix": err.fix,
        "text": err.render(),
    }


def _violation_dict(v):
    return {
        "rule": v.rule,
        "rule_name": RULE_NAME[v.rule],
        "function": v.func,
        "line": v.line,
        "message": v.message,
        "expected": v.expected,
        "fix": v.fix,
    }


def shift_lines(node, offset):
    """بيزوّد رقم السطر لكل عقدة في الشجرة (بعد دمج الوحدات)."""
    if isinstance(node, (list, tuple)):
        for item in node:
            shift_lines(item, offset)
        return
    if not isinstance(node, Node):
        return
    node.line += offset
    for child in (node.a, node.b, node.c, node.d):
        if isinstance(child, (Node, list)):
            shift_lines(child, offset)


PACKAGES_DIR = "rabaa_modules"
MANIFEST = "rabaa.json"


def _package_roots(base_dir):
    """مجلدات الحزم المثبتة: من البرنامج لفوق لحد ما نلاقي rabaa_modules."""
    roots = []
    current = os.path.abspath(base_dir)
    for _ in range(6):
        candidate = os.path.join(current, PACKAGES_DIR)
        if os.path.isdir(candidate):
            roots.append(candidate)
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    return roots


def resolve_module(base_dir, name):
    """الدور: (١) جنب البرنامج، (٢) الحزم المثبتة في rabaa_modules."""
    for ext in (".rab", ".lang"):
        path = os.path.join(base_dir, name + ext)
        if os.path.isfile(path):
            return os.path.abspath(path)
    for root in _package_roots(base_dir):
        try:
            entries = sorted(os.listdir(root))
        except OSError:
            continue
        for entry in entries:
            for ext in (".rab", ".lang"):
                path = os.path.join(root, entry, name + ext)
                if os.path.isfile(path):
                    return os.path.abspath(path)
    return None


def _defined_names(program):
    """أسماء الدوال والمتغيرات المعرّفة على المستوى الأعلى في برنامج."""
    names = []
    for stmt in program:
        if stmt.kind == "FuncDef":
            names.append(stmt.a)
        elif stmt.kind == "Declare":
            names.append(stmt.a)
    return names


def _module_exports(program, module, src_lines, offset):
    """بيرجّع (مجموعة الأسماء المصدَّرة، هل فيه export صريح)."""
    exported = []
    explicit = False
    export_line = 0
    for stmt in program:
        if stmt.kind == "Export":
            explicit = True
            if not exported:
                export_line = stmt.line
            exported.extend(stmt.a)
    defined = _defined_names(program)
    if not explicit:
        return set(defined), False
    missing = [n for n in exported if n not in defined]
    if missing:
        raise RabaaError(export_line + offset,
                         "الوحدة «%s» بتصدّر «%s» وهو مش معرّف فيها."
                         % (module, "» و«".join(missing)),
                         "اسم دالة أو متغير معرّف في الوحدة", "نحوي", None,
                         src_lines,
                         "عرّفه فوق سطر export، أو شيله من export.")
    return set(exported), True


def _expand_imports(program, base_dir, combined, seen, stack, offset, registry):
    """بيستبدل كل use بجمل الوحدة، وبيصحّح أرقام السطور على الملف المدمج.

    الوحدة اللي فيها export بتصدّر الأسماء دي بس، واللي ملهاش export بتصدّر
    كل حاجة معرّفة فيها (زي 0.13.0)."""
    out = []
    for node in program:
        if node.kind != "Use":
            shift_lines(node, offset)
            out.append(node)
            continue
        mod_path = resolve_module(base_dir, node.a)
        if mod_path is None:
            raise RabaaError(node.line + offset, "مش لاقي الوحدة «%s»." % node.a,
                             "ملف %s.rab أو %s.lang جنب البرنامج"
                             % (node.a, node.a), "نحوي", None, combined,
                             "اتأكد من اسم الملف: %s.rab" % node.a)
        if mod_path in stack:
            raise RabaaError(node.line + offset,
                             "استيراد دائري: «%s» بيرجع لملف فوقه." % node.a,
                             "شجرة استيراد من غير دورات", "نحوي", None,
                             combined, "شيل use اللي بيرجع لملف فوقه.")
        if mod_path in seen:
            state = seen[mod_path]
            if node.b is None and not state["all"]:
                missing = sorted(state["exports"] - state["names"])
            else:
                missing = sorted(set(node.b or []) - state["names"])
            if missing:
                raise RabaaError(
                    node.line + offset,
                    "الوحدة «%s» اتستوردت قبل كده، والأسماء دي ما جتش معاها: %s."
                    % (node.a, " و".join(missing)),
                    "استيراد واحد للوحدة بالأسماء اللي محتاجها", "نحوي",
                    None, combined,
                    "شيل الاستيراد التاني، وحط كل الأسماء في الأول: "
                    "use %s for %s" % (node.a, " and ".join(sorted(
                        state["names"] | set(missing)))))
            continue
        with open(mod_path, "r", encoding="utf-8") as f:
            mod_src = f.read()
        mod_lines = mod_src.splitlines()
        mod_offset = len(combined)
        combined.extend(mod_lines)
        mod_program = Parser(lex(mod_src, mod_lines), mod_lines).parse_program()
        exports, _explicit = _module_exports(mod_program, node.a, combined,
                                             mod_offset)
        wanted = set(node.b) if node.b else None
        if wanted:
            missing = sorted(n for n in wanted if n not in exports)
            if missing:
                raise RabaaError(
                    node.line + offset,
                    "الوحدة «%s» مش بتصدّر «%s»." % (node.a,
                                                   "» و«".join(missing)),
                    "اسم من المصدَّرين: %s" % (", ".join(sorted(exports))
                                             or "مفيش حاجة"),
                    "نحوي", None, combined,
                    "استورد الوحدة كلها: use %s، أو استخدم اسم من القائمة."
                    % node.a)
        chosen = wanted if wanted else exports
        for name in sorted(chosen):
            owner = registry.get(name)
            if owner is not None and owner != node.a:
                raise RabaaError(
                    node.line + offset,
                    "الاسم «%s» موجود في «%s» و«%s» كمان." % (name, owner,
                                                             node.a),
                    "اسم واحد لكل حاجة", "نحوي", None, combined,
                    "استورد واحد بس: use %s for %s، أو غيّر اسم واحد فيهم."
                    % (node.a, name))
        for name in chosen:
            registry.setdefault(name, node.a)
        seen[mod_path] = {"names": set(chosen), "all": wanted is None,
                          "exports": set(exports)}
        expanded = _expand_imports(mod_program, os.path.dirname(mod_path),
                                   combined, seen, stack + [mod_path],
                                   mod_offset, registry)
        for stmt in expanded:
            if stmt.kind == "Export":
                continue
            if stmt.kind in ("FuncDef", "Declare") and stmt.a not in chosen:
                continue
            out.append(stmt)
    return out


def _parse(source, path=None):
    """يرجّع (program, src_lines) أو يرفع RabaaError. بيحل use لو فيه مسار."""
    src_lines = source.splitlines()
    program = Parser(lex(source, src_lines), src_lines).parse_program()
    uses = [n for n in program if n.kind == "Use"]
    if not uses:
        return program, src_lines
    if not path or path.startswith("<"):
        raise RabaaError(uses[0].line,
                         "use محتاج ملف على القرص عشان يعرف يجيب الوحدة منين.",
                         "تشغيل البرنامج من ملف .rab أو .lang", "نحوي", None,
                         src_lines, "شغّل: python3 lang.py program.rab")
    combined = list(src_lines)
    base_dir = os.path.dirname(os.path.abspath(path))
    registry = {}
    for name in _defined_names(program):
        registry[name] = "البرنامج"
    program = _expand_imports(program, base_dir, combined, {},
                              [os.path.abspath(path)], 0, registry)
    return program, combined


def analyze_source(source, path="<code>"):
    """فحص نحوي + قواعد الدالة، من غير تشغيل."""
    try:
        program, src_lines = _parse(source, path)
    except RabaaError as e:
        return {"ok": False, "path": path, "error": _error_dict(e),
                "violations": [], "type_errors": [], "functions": 0,
                "statements": 0, "rules_checked": 0}
    functions, violations = analyze(program, src_lines)
    type_errors = TypeChecker(src_lines).check(program)
    return {
        "ok": not violations and not type_errors,
        "path": path,
        "error": None,
        "violations": [_violation_dict(v) for v in violations],
        "type_errors": type_errors,
        "functions": len(functions),
        "statements": len(list(iter_stmts(program))),
        "rules_checked": len(functions) * len(RULES),
    }


def run_source(source, path="<code>", trace=False):
    """يشتغل البرنامج ويرجّع المخرج والأخطاء والمخالفات."""
    try:
        program, src_lines = _parse(source, path)
    except RabaaError as e:
        return {"ok": False, "path": path, "output": "", "error": _error_dict(e),
                "violations": [], "type_errors": [], "steps": 0, "trace": [],
                "checks": 0}
    functions, violations = analyze(program, src_lines)
    type_errors = TypeChecker(src_lines).check(program)
    if type_errors:
        return {"ok": False, "path": path, "output": "",
                "error": type_errors[0],
                "violations": [_violation_dict(v) for v in violations],
                "type_errors": type_errors, "steps": 0, "trace": [], "checks": 0}
    sink = io.StringIO()
    tsink = io.StringIO()
    interp = Interp(src_lines, out=sink, trace=trace, trace_out=tsink)
    error = None
    exit_code = 0
    try:
        interp.run(program)
    except RabaaExit as e:
        exit_code = e.code
    except RabaaError as e:
        error = _error_dict(e)
    except Exception as e:                     # noqa: BLE001 — شبكة أمان
        detail = str(e) or e.__class__.__name__
        error = _error_dict(RabaaError(
            interp.current_line, "خطأ داخلي مش متوقع: %s." % detail,
            "مدخل عادي", "وقت التنفيذ", None, src_lines,
            "بلّغ عن الحالة دي كخطأ في اللغة."))
    return {
        "ok": error is None,
        "path": path,
        "exit": exit_code,
        "output": sink.getvalue(),
        "error": error,
        "violations": [_violation_dict(v) for v in violations],
        "type_errors": [],
        "steps": interp.steps,
        "checks": interp.checks,
        "trace": tsink.getvalue().splitlines(),
    }


def explain_text(program, src_lines, path):
    """وصف شكلي بالمصري — مبني على الشجرة، مش فهم نية."""
    stmts = list(iter_stmts(program))
    funcs = [s for s in program if s.kind == "FuncDef"]
    lines = []
    lines.append("وصف شكلي (من غير موديل): %s" % path)
    lines.append("=" * 60)
    lines.append("البرنامج فيه %d جملة، منهم %d دالة." % (len(stmts), len(funcs)))
    lines.append("الفكرة من الشكل: %s" % overall_intent(program))
    lines.append("")
    lines.append("خطوة خطوة:")
    step = 0
    for s in program:
        step += 1
        lines.append("%d) السطر %d: %s" % (step, s.line, describe_stmt(s)))
        lines.extend(nested_lines(s, 1))
    lines.append("")
    notes = unclear_intent(program, src_lines)
    lines.append("نية غير واضحة:")
    if not notes:
        lines.append("- مفيش حاجة واضحة إنها غامضة من الشكل.")
    for n in notes:
        lines.append("- %s" % n)
    lines.append("")
    lines.append("ده وصف للشكل اللي الكود مكتوب بيه، مش فهم للنية.")
    lines.append("الفهم الحقيقي محتاج موديل: python3 lang.py explain --prompt %s" % path)
    return "\n".join(lines)


def explain_source(source, path="<code>", prompt=False):
    """وصف شكلي، أو برومبت جاهز لموديل."""
    try:
        program, src_lines = _parse(source, path)
    except RabaaError as e:
        return {"ok": False, "path": path, "error": _error_dict(e),
                "text": "", "prompt": ""}
    if prompt:
        return {"ok": True, "path": path, "error": None, "text": "",
                "prompt": build_explain_prompt(path, source, src_lines)}
    return {"ok": True, "path": path, "error": None,
            "text": explain_text(program, src_lines, path), "prompt": "",
            "notes": unclear_intent(program, src_lines)}


def why_source(source, path="<code>", error_text=None):
    """برومبت جاهز لموديل يفسّر الخطأ. لو مفيش خطأ، ok=True و prompt فاضي."""
    src_lines = source.splitlines()
    program = None
    if error_text is None:
        result = run_source(source, path)
        if result["error"] is not None:
            error_text = result["error"]["text"]
        elif result["ok"] is False:
            error_text = "خطأ غير معروف"
    if error_text is None:
        return {"ok": True, "path": path, "error": None, "prompt": "",
                "message": "البرنامج اشتغل تمام ومفيش خطأ"}
    return {"ok": True, "path": path, "error": None,
            "prompt": build_why_prompt(path, source, src_lines, error_text)}


def api_info():
    """وصف مختصر للواجهة، للخدمة والوثائق."""
    return {
        "module": "lang.py",
        "language": "Rabaa (رباع)",
        "version": VERSION,
        "functions": [
            {"name": "analyze_source(source, path)", "returns": "فحص نحوي + مخالفات قواعد الدالة"},
            {"name": "run_source(source, path, trace=False)", "returns": "مخرج البرنامج + الخطأ + الخطوات"},
            {"name": "explain_source(source, path, prompt=False)", "returns": "وصف شكلي أو برومبت"},
            {"name": "why_source(source, path, error_text=None)", "returns": "برومبت تفسير الخطأ"},
            {"name": "api_info()", "returns": "وصف الواجهة"},
        ],
        "rules": [{"id": r, "name": n} for r, n in RULES],
        "notes": "المكتبة بترجّع dict جاهز لـ JSON، من غير طباعة. "
                 "فهم النية الحقيقي محتاج موديل فوق الطبقة دي.",
    }


# --------------------------------------------------------------------------
# واجهة سطر الأوامر
# --------------------------------------------------------------------------

def cmd_i3rab(args):
    """إعراب جملة: جدول أو JSON، من سطر أو من ملف."""
    try:
        import i3rab as i3rab_mod
    except ImportError:
        sys.stderr.write("ملف i3rab.py مش موجود جنب lang.py.\n")
        return 2
    as_json = False
    path = None
    rest = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--json":
            as_json = True
            i += 1
            continue
        if a == "--file":
            if i + 1 >= len(args):
                sys.stderr.write("--file محتاج مسار ملف.\n\n" + USAGE)
                return 2
            path = args[i + 1]
            i += 2
            continue
        rest.append(a)
        i += 1

    sentences = []
    if path is not None:
        try:
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
        except OSError as e:
            sys.stderr.write("مش قادر أقرأ الملف: %s\n" % e)
            return 2
        sentences = [line.strip() for line in text.splitlines() if line.strip()]
        if not sentences:
            sys.stderr.write("الملف فاضي — كل سطر لازم يكون جملة.\n")
            return 2
    else:
        sentence = " ".join(rest).strip()
        if not sentence:
            sys.stderr.write("محتاج جملة: python3 lang.py i3rab \"الطالبُ مجتهدٌ\"\n\n"
                             + USAGE)
            return 2
        sentences = [sentence]

    results = []
    for sentence in sentences:
        try:
            results.append(i3rab_mod.analyze(sentence))
        except ValueError as e:
            sys.stderr.write(str(e) + "\n")
            return 1
        except Exception as e:                 # noqa: BLE001 — شبكة أمان
            detail = str(e) or e.__class__.__name__
            sys.stderr.write("خطأ داخلي مش متوقع في الإعراب: %s.\n" % detail)
            sys.stderr.write("المتوقع: جملة عربية عادية\n")
            sys.stderr.write("الإصلاح: بلّغ عن الحالة دي كخطأ في اللغة.\n")
            return 1

    if as_json:
        if len(results) == 1:
            sys.stdout.write(i3rab_mod.to_json(results[0]) + "\n")
        else:
            import json as json_mod
            payload = []
            for r in results:
                payload.append(json_mod.loads(i3rab_mod.to_json(r)))
            sys.stdout.write(json_mod.dumps(payload, ensure_ascii=False,
                                            indent=2) + "\n")
    else:
        chunks = [i3rab_mod.render_table(r) for r in results]
        sys.stdout.write("\n\n".join(chunks) + "\n")
    return 0


def cmd_fmt(args):
    """منسّق الكود: طبع منسّق، أو --write، أو --check."""
    check = "--check" in args
    write = "--write" in args
    paths = [a for a in args if not a.startswith("--")]
    if not paths:
        sys.stderr.write("fmt محتاج مسار ملف.\n\n"
                         "  python3 lang.py fmt file.lang          طبع منسّق\n"
                         "  python3 lang.py fmt --write file.lang   عدّل الملف\n"
                         "  python3 lang.py fmt --check file.lang   فحص بس (كود خروج 1 لو محتاج تنسيق)\n")
        return 2
    try:
        import formatter
    except ImportError:
        sys.stderr.write("ملف formatter.py مش موجود جنب lang.py.\n")
        return 2
    changed_files = 0
    for path in paths:
        try:
            with open(path, "r", encoding="utf-8") as f:
                source = f.read()
        except OSError as e:
            sys.stderr.write("مش قادر أقرأ الملف %s: %s\n" % (path, e))
            return 2
        language = detect_language(path, source)
        new_text, changed = formatter.format_source(source, language)
        if check:
            if changed:
                changed_files += 1
                changes = formatter.diff_lines(source, new_text)
                sys.stdout.write("%s: محتاج تنسيق (%d سطر مختلف)\n"
                                 % (path, len(changes)))
                for line_no, old, new in changes[:10]:
                    sys.stdout.write("  السطر %d:\n    - %s\n    + %s\n"
                                     % (line_no, old, new))
                if len(changes) > 10:
                    sys.stdout.write("  ... و%d سطر كمان\n"
                                     % (len(changes) - 10))
            else:
                sys.stdout.write("%s: منسّق تمامًا\n" % path)
            continue
        if write:
            if changed:
                try:
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(new_text)
                except OSError as e:
                    sys.stderr.write("مش قادر أكتب الملف %s: %s\n" % (path, e))
                    return 2
                changed_files += 1
                sys.stdout.write("%s: اتنسّق (%d سطر اتغيّر)\n"
                                 % (path, len(formatter.diff_lines(source, new_text))))
            else:
                sys.stdout.write("%s: منسّق تمامًا، مفيش تغيير\n" % path)
            continue
        sys.stdout.write(new_text)
    if check:
        return 1 if changed_files else 0
    return 0


USAGE = """رِباع (Rabaa) — لغة كلماتها إنجليزي وبنيتها من قواعد النحو العربي.

الاستخدام:
  python3 lang.py --version              رقم الإصدار (من ملف VERSION)
  python3 lang.py <file.lang>            تشغيل البرنامج
  python3 lang.py run <file.lang>        تشغيل البرنامج
  python3 lang.py run --strict <file>    تشغيل، ويرفض لو فيه مخالفة لقواعد الدالة
  python3 lang.py check <file.lang>      فحص نحوي + قواعد الدالة، من غير تشغيل
  python3 lang.py test <file.lang>       بيشغّل تأكيدات الملف (call check)، خروج 1 لو فشل
  python3 lang.py trace <file.lang>      تشغيل مع تتبع كل جملة اتنفذت
  python3 lang.py rules <file.lang>      عدّاد قواعد الدالة على البرنامج كله

  python3 lang.py explain <file.lang>          وصف شكلي للمقصود، بالمصري
  python3 lang.py explain --prompt <file>      برومبت جاهز لموديل يشرح النية
  python3 lang.py why <file.lang>              برومبت جاهز لموديل يفسّر الخطأ
  python3 lang.py why <file> --error-file F    نفس الحاجة، برسالة خطأ محفوظة

  python3 lang.py fmt <file.lang>        يطبع الكود منسّق
  python3 lang.py fmt --write <file>     ينسّق الملف في مكانه
  python3 lang.py fmt --check <file>     فحص التنسيق (خروج 1 لو محتاج)

  python3 lang.py i3rab "جملة عربية"      إعراب كامل: كل كلمة وموقعها وحالتها وعلامتها
  python3 lang.py i3rab --json "جملة"    نفس التحليل بصيغة JSON
  python3 lang.py i3rab --file F         إعراب كل سطر في ملف

  python3 lang.py                        يفتح REPL (سطر سطر)
  python3 lang.py pkg ...                مدير الحزم (init/add/install/list/remove)
  python3 lang.py debug <file>           مصحح: خطوة خطوة ونقاط توقف
  python3 lang.py build <file>           يترجم لـ C ويبني ملف تنفيذي
                                        (اسم المترجم: --cc أو RABAA_CC أو cc)
  python3 lang.py build --out NAME <file>   اسم الملف التنفيذي
  python3 lang.py serve [--port P] [--token K]  خدمة JSON محلية على 127.0.0.1
                                        بمفتاح في هيدر X-Rabaa-Token

خروج: 0 تمام، 1 خطأ أو مخالفة، 2 مشكلة في الاستخدام أو الملف.
"""


def load_source(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        raise RabaaError(0, "مش قادر أقرأ الملف: %s (%s)" % (path, e.strerror),
                        "مسار ملف موجود", "نحوي", None, None,
                        "اتأكد من المسار: python3 lang.py examples/01_hello.lang")


def print_violations(violations):
    for v in violations:
        sys.stderr.write("  %s — %s (السطر %d)\n" % (v["rule"], v["rule_name"], v["line"]))
        sys.stderr.write("      المشكلة: %s\n" % v["message"])
        sys.stderr.write("      المتوقع: %s\n" % v["expected"])
        sys.stderr.write("      الإصلاح: %s\n" % v["fix"])


def cmd_run(path, strict=False):
    source = load_source(path)
    result = run_source(source, path)
    if result["type_errors"]:
        sys.stderr.write("فحص الأنواع: %d خطأ — التشغيل اتوقف.\n\n"
                         % len(result["type_errors"]))
        for e in result["type_errors"]:
            sys.stderr.write(e["text"] + "\n\n")
        return 1
    if result["violations"]:
        sys.stderr.write("قواعد الدالة: %d مخالفة قبل التشغيل\n" % len(result["violations"]))
        print_violations(result["violations"])
        sys.stderr.write("\n")
        if strict:
            sys.stderr.write("التشغيل اتوقف لأن --strict مفعّل.\n")
            return 1
    if result["output"]:
        sys.stdout.write(result["output"])
        sys.stdout.flush()
    if result["error"]:
        sys.stderr.write(result["error"]["text"] + "\n")
        return 1
    return result.get("exit", 0)


def cmd_test(path):
    """بيشغّل تأكيدات الملف ويقول نجحت ولا لأ، وكود الخروج بيفرّق."""
    source = load_source(path)
    result = run_source(source, path)
    checks = result.get("checks", 0)
    if result["type_errors"]:
        sys.stderr.write("فحص الأنواع: %d خطأ — الاختبارات ما اتشغلتش.\n\n"
                         % len(result["type_errors"]))
        for e in result["type_errors"]:
            sys.stderr.write(e["text"] + "\n\n")
        return 1
    if result["output"]:
        sys.stdout.write(result["output"])
        sys.stdout.flush()
    if result["error"]:
        sys.stderr.write(result["error"]["text"] + "\n")
        sys.stderr.write("فشل — %d تأكيد نجح قبل الفشل.\n" % checks)
        return 1
    code = result.get("exit", 0)
    if code != 0:
        sys.stderr.write("البرنامج خرج بكود %d قبل ما يخلص التأكيدات.\n" % code)
        return code
    if checks == 0:
        sys.stderr.write("مفيش تأكيدات في الملف: استخدم "
                         'call check with (الشرط) and "الرسالة".\n')
        return 1
    sys.stdout.write("نجح — %d تأكيد.\n" % checks)
    return 0


def cmd_check(path):
    source = load_source(path)
    result = analyze_source(source, path)
    sys.stdout.write("فحص الملف: %s (من غير تشغيل)\n" % path)
    if result["error"]:
        sys.stdout.flush()
        sys.stderr.write(result["error"]["text"] + "\n")
        return 1
    sys.stdout.write("النحو: سليم — %d جملة، %d دالة\n"
                     % (result["statements"], result["functions"]))
    if result["type_errors"]:
        sys.stdout.write("فحص الأنواع: %d خطأ\n\n" % len(result["type_errors"]))
        for e in result["type_errors"]:
            sys.stdout.write(e["text"] + "\n\n")
    else:
        sys.stdout.write("فحص الأنواع: سليم\n")
    if not result["violations"] and not result["type_errors"]:
        sys.stdout.write("قواعد الدالة: %d فحص، 0 مخالفة\n" % result["rules_checked"])
        sys.stdout.write("النتيجة: البرنامج جاهز للتشغيل.\n")
        return 0
    sys.stdout.write("قواعد الدالة: %d مخالفة\n\n" % len(result["violations"]))
    for v in result["violations"]:
        sys.stdout.write("  %s — %s (السطر %d)\n" % (v["rule"], v["rule_name"], v["line"]))
        sys.stdout.write("      المشكلة: %s\n" % v["message"])
        sys.stdout.write("      المتوقع: %s\n" % v["expected"])
        sys.stdout.write("      الإصلاح: %s\n" % v["fix"])
    if result["violations"]:
        sys.stdout.write("\nالنتيجة: البرنامج فيه مخالفات لقواعد الدالة.\n")
    else:
        sys.stdout.write("\nالنتيجة: البرنامج فيه أخطاء أنواع، مش جاهز للتشغيل.\n")
    return 1


def cmd_trace(path):
    source = load_source(path)
    result = run_source(source, path, trace=True)
    if result["violations"]:
        sys.stderr.write("قواعد الدالة: %d مخالفة (التتبع بيكمل)\n\n"
                         % len(result["violations"]))
    sys.stderr.write("[تتبع] بداية التنفيذ: %s\n" % path)
    for line in result["trace"]:
        sys.stderr.write(line + "\n")
    sys.stderr.write("[تتبع] نهاية التنفيذ: %d خطوة\n" % result["steps"])
    if result["output"]:
        sys.stdout.write(result["output"])
    if result["error"]:
        sys.stderr.write(result["error"]["text"] + "\n")
        return 1
    return 0


def cmd_rules(path):
    source = load_source(path)
    try:
        program, src_lines = _parse(source, path)
    except RabaaError as e:
        sys.stderr.write(e.render() + "\n")
        return 1
    violations = report_rules(program, src_lines, path, sys.stdout)
    return 1 if violations else 0


def cmd_explain(path, prompt_only=False):
    source = load_source(path)
    result = explain_source(source, path, prompt=prompt_only)
    if not result["ok"]:
        sys.stderr.write(result["error"]["text"] + "\n")
        return 1
    if prompt_only:
        sys.stdout.write(result["prompt"] + "\n")
    else:
        sys.stdout.write(result["text"] + "\n")
    return 0


def cmd_why(path, error_file=None):
    source = load_source(path)
    error_text = None
    if error_file:
        try:
            with open(error_file, "r", encoding="utf-8") as f:
                error_text = f.read()
        except OSError as e:
            sys.stderr.write("مش قادر أقرأ ملف الخطأ: %s (%s)\n" % (error_file, e.strerror))
            return 2
    result = why_source(source, path, error_text)
    if not result["prompt"]:
        sys.stdout.write("البرنامج اشتغل تمام ومفيش خطأ في %s.\n" % path)
        sys.stdout.write("لو عايز وصف للنية: python3 lang.py explain %s\n" % path)
        return 0
    sys.stdout.write("برومبت جاهز للموديل (انسخه لأي موديل):\n")
    sys.stdout.write("=" * 60 + "\n")
    sys.stdout.write(result["prompt"] + "\n")
    sys.stdout.write("=" * 60 + "\n")
    return 0


def cmd_build(path, out=None, cc=None, keep_c=True, strict=False):
    """يترجم البرنامج لـ C، يبني ملف تنفيذي، ويطبع المسارات.

    اسم مترجم C: --cc، وبعده RABAA_CC، وبعده cc.
    """
    import cbackend

    cc = cc or os.environ.get("RABAA_CC") or "cc"

    try:
        source = load_source(path)
    except RabaaError as e:
        sys.stderr.write(e.render() + "\n")
        return 1
    try:
        program, src_lines = _parse(source, path)
    except RabaaError as e:
        sys.stderr.write(e.render() + "\n")
        return 1
    analyze(program, src_lines)      # بيجمع أنواع السجلات قبل الفحص
    type_errors = TypeChecker(src_lines).check(program)
    if type_errors:
        sys.stderr.write("فحص الأنواع: %d خطأ — البناء اتوقف.\n\n" % len(type_errors))
        for e in type_errors:
            sys.stderr.write(e["text"] + "\n\n")
        return 1
    functions, violations = analyze(program, src_lines)
    if violations:
        sys.stderr.write("قواعد الدالة: %d مخالفة (البناء بيكمل)\n" % len(violations))
        print_violations([_violation_dict(v) for v in violations])
        sys.stderr.write("\n")
        if strict:
            sys.stderr.write("البناء اتوقف لأن --strict مفعّل.\n")
            return 1

    try:
        exe, cfile, log, ok = cbackend.build(program, src_lines, path, cc=cc,
                                            out=out, keep_c=keep_c)
    except cbackend.BackendError as e:
        sys.stderr.write("البناء اتوقف: %s\n" % e)
        return 1
    if not ok:
        sys.stderr.write("فشل بناء C:\n%s\n" % log)
        return 1
    sys.stdout.write("اتبنى الملف التنفيذي: %s\n" % exe)
    if keep_c:
        sys.stdout.write("كود C: %s\n" % cfile)
    return 0


class DebugQuit(Exception):
    pass


DEBUG_HELP = """أوامر المصحح:
  s  أو step      نفّذ جملة واحدة
  c  أو continue  كمّل لحد نقطة توقف أو آخر البرنامج
  b N  أو break N  حط نقطة توقف على السطر N
  b اسم_الدالة   حط نقطة توقف عند دخول الدالة
  d N أو d اسم   شيل نقطة التوقف (سطر أو دالة)
  bl             اعرض نقاط التوقف
  p تعبير  أو print تعبير   قيّم تعبير في النطاق الحالي واطبع نتيجته
  v  أو vars     اعرض المتغيرات وقيمها
  l  أو list     اعرض سطور الكود حوالين السطر الحالي
  q  أو quit     اخرج من المصحح
"""


class Debugger(object):
    """مصحح بسيط: بيوقف قبل كل جملة في وضع الخطوة، أو عند نقطة توقف."""

    def __init__(self, src_lines, out=None, read=None):
        self.src_lines = src_lines
        self.out = out or sys.stdout
        self.read = read or input
        self.breakpoints = set()
        # نقاط توقف بالدالة: بتوقف عند دخول الدالة، مش على سطر.
        self.func_breaks = set()
        self.stepping = True

    def show(self, node, interp):
        text = ""
        if 0 < node.line <= len(self.src_lines):
            text = self.src_lines[node.line - 1].strip()
        self.out.write("→ السطر %d: %s\n" % (node.line, text))
        self.out.flush()

    def show_vars(self, interp):
        shown = False
        for depth, scope in enumerate(reversed(interp.scopes)):
            for name in sorted(scope):
                if len(interp.scopes) == 1:
                    where = "عام"
                else:
                    where = "محلي" if depth == 0 else "خارجي"
                self.out.write("  %s = %s  (%s)\n"
                               % (name, fmt(scope[name]["value"]), where))
                shown = True
        if not shown:
            self.out.write("  مفيش متغيرات لسه.\n")

    def show_source(self, node):
        start = max(1, node.line - 3)
        end = min(len(self.src_lines), node.line + 3)
        for n in range(start, end + 1):
            mark = "→" if n == node.line else " "
            self.out.write("%s %4d  %s\n" % (mark, n, self.src_lines[n - 1]))

    def before(self, node, interp):
        if not (self.stepping or node.line in self.breakpoints):
            return
        self.show(node, interp)
        self.prompt(node, interp)

    def function_enter(self, name, interp, node):
        """بيتنادى عند دخول دالة: بيوقف لو الدالة في نقاط التوقف."""
        if name not in self.func_breaks:
            return
        self.out.write("→ دخلت الدالة «%s» (السطر %d)\n" % (name, node.line))
        self.out.flush()
        self.prompt(node, interp)

    def eval_expression(self, text, interp):
        """بيقيّم تعبير في النطاق الحالي. بيرجّع نص النتيجة أو رسالة الخطأ.

        التقييم ممكن ينادي دالة، فممكن يكون ليه أثر جانبي — ده متوقع من
        مصحح بيسمح بتقييم تعبير.
        """
        saved = interp.src_lines
        saved_debugger = interp.debugger
        src_lines = text.splitlines() or [text]
        try:
            parser = Parser(lex(text, src_lines), src_lines)
            node = parser.parse_expr()
            if parser.peek().kind not in ("EOF", "NL"):
                return "تعبير مش مفهوم: %s" % text
            interp.src_lines = src_lines
            # التقييم نفسه ما يوقفش المصحح تاني: من غير كده أي تعبير بينادي
            # دالة وهانت في وضع الخطوة كان هيستهلك أوامر المستخدم من الطابور.
            interp.debugger = None
            try:
                return fmt(interp.eval(node))
            except RabaaError as e:
                return e.message
        except RabaaError as e:
            return e.message
        finally:
            interp.debugger = saved_debugger
            interp.src_lines = saved

    def prompt(self, node, interp):
        while True:
            try:
                raw = self.read("(مصحح) ")
            except EOFError:
                raise DebugQuit()
            command = raw.strip()
            if command in ("s", "step", ""):
                self.stepping = True
                return
            if command in ("c", "continue"):
                self.stepping = False
                return
            if command in ("q", "quit"):
                raise DebugQuit()
            if command in ("v", "vars"):
                self.show_vars(interp)
                continue
            if command in ("l", "list"):
                self.show_source(node)
                continue
            if command in ("h", "help", "?"):
                self.out.write(DEBUG_HELP)
                continue
            if command in ("bl", "breaks"):
                if not self.breakpoints and not self.func_breaks:
                    self.out.write("  مفيش نقاط توقف.\n")
                else:
                    lines = ", ".join(str(b) for b in sorted(self.breakpoints))
                    funcs = ", ".join(sorted(self.func_breaks))
                    if lines:
                        self.out.write("  نقاط التوقف: %s\n" % lines)
                    if funcs:
                        self.out.write("  نقاط توقف الدوال: %s\n" % funcs)
                continue
            if command in ("b", "break", "d"):
                self.out.write("  اكتب رقم سطر أو اسم دالة: b 12 أو b double\n")
                continue
            if command.startswith(("b ", "break ")):
                target = command.split(None, 1)[1].strip()
                try:
                    line = int(target)
                except ValueError:
                    # مش رقم: اسم دالة → نقطة توقف عند الدخول
                    self.func_breaks.add(target)
                    self.out.write("  نقطة توقف عند دخول الدالة «%s».\n"
                                   % target)
                    continue
                if not (1 <= line <= len(self.src_lines)):
                    self.out.write("  السطر %d مش موجود (الملف %d سطر).\n"
                                   % (line, len(self.src_lines)))
                    continue
                self.breakpoints.add(line)
                self.out.write("  نقطة توقف على السطر %d.\n" % line)
                continue
            if command.startswith("d "):
                target = command.split(None, 1)[1].strip()
                try:
                    line = int(target)
                except ValueError:
                    self.func_breaks.discard(target)
                    self.out.write("  اتشالت نقطة توقف الدالة «%s».\n"
                                   % target)
                    continue
                self.breakpoints.discard(line)
                self.out.write("  اتشالت نقطة التوقف من السطر %d.\n" % line)
                continue
            if command.startswith(("p ", "print ")):
                text = command.split(None, 1)[1].strip()
                self.out.write("  %s\n" % self.eval_expression(text, interp))
                continue
            self.out.write("  أمر مش معروف. h للأوامر.\n")


PKG_USAGE = """إدارة الحزم:
  rabaa pkg init [اسم]        يعمل rabaa.json للمشروع
  rabaa pkg add اسم --from مسار   يضيف حزمة من مجلد محلي
  rabaa pkg install           يعيد تركيب كل الحزم من rabaa.json
  rabaa pkg list              يعرض الحزم المركّبة
  rabaa pkg remove اسم        يشيل حزمة
"""


def _find_manifest(start="."):
    current = os.path.abspath(start)
    for _ in range(6):
        path = os.path.join(current, MANIFEST)
        if os.path.isfile(path):
            return path
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    return None


def _read_manifest(path):
    import json
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise RabaaError(0, "مش قادر أقرأ %s: %s" % (MANIFEST, e),
                         "ملف JSON صحيح", "حزمة", None, [""],
                         "راجع صيغة الملف أو اعمله من جديد بـ rabaa pkg init")
    if not isinstance(data, dict):
        data = {}
    data.setdefault("name", os.path.basename(os.path.dirname(path)) or "project")
    data.setdefault("version", "0.1.0")
    data.setdefault("packages", {})
    return data


def _write_manifest(path, data):
    import json
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def _install_package(project_dir, name, source, version):
    import shutil
    """بينسخ مجلد الحزمة لـ rabaa_modules/اسم-إصدار."""
    if not os.path.isdir(source):
        return "المسار «%s» مش مجلد." % source
    entry = "%s-%s" % (name, version)
    target = os.path.join(project_dir, PACKAGES_DIR, entry)
    if os.path.isdir(target):
        shutil.rmtree(target)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    shutil.copytree(source, target)
    return None


def cmd_pkg(argv):
    import shutil
    if not argv or argv[0] in ("-h", "--help", "help"):
        sys.stdout.write(PKG_USAGE)
        return 0
    action = argv[0]
    rest = argv[1:]

    if action == "init":
        project_dir = os.getcwd()
        path = os.path.join(project_dir, MANIFEST)
        if os.path.exists(path):
            sys.stdout.write("الملف %s موجود بالفعل.\n" % MANIFEST)
            return 1
        name = rest[0] if rest else os.path.basename(project_dir) or "project"
        _write_manifest(path, {"name": name, "version": "0.1.0",
                               "packages": {}})
        sys.stdout.write("اتعمل %s للمشروع «%s».\n" % (MANIFEST, name))
        return 0

    manifest_path = _find_manifest()
    if manifest_path is None:
        sys.stderr.write("مفيش %s هنا. اعمله الأول: rabaa pkg init\n" % MANIFEST)
        return 1
    project_dir = os.path.dirname(manifest_path)
    data = _read_manifest(manifest_path)

    if action == "add":
        if not rest:
            sys.stderr.write("اكتب اسم الحزمة: rabaa pkg add اسم --from مسار\n")
            return 2
        name = rest[0]
        source = None
        if "--from" in rest:
            idx = rest.index("--from")
            if idx + 1 >= len(rest):
                sys.stderr.write("--from محتاج مسار مجلد.\n")
                return 2
            source = rest[idx + 1]
        if source is None:
            sys.stderr.write("محتاج --from مسار (الحزم بتيجي من مجلد محلي).\n")
            return 2
        source = os.path.abspath(source)
        # الإصدار: من rabaa.json جوه الحزمة لو موجود
        version = "1.0.0"
        inner = os.path.join(source, MANIFEST)
        if os.path.isfile(inner):
            try:
                version = _read_manifest(inner).get("version", version)
            except RabaaError:
                pass
        error = _install_package(project_dir, name, source, version)
        if error:
            sys.stderr.write(error + "\n")
            return 1
        data["packages"][name] = {"version": version, "source": source}
        _write_manifest(manifest_path, data)
        sys.stdout.write("اتضافت الحزمة «%s» إصدار %s.\n" % (name, version))
        sys.stdout.write("الاستخدام في الكود: use %s\n" % name)
        return 0

    if action == "install":
        if not data["packages"]:
            sys.stdout.write("مفيش حزم في %s.\n" % MANIFEST)
            return 0
        failed = 0
        for name in sorted(data["packages"]):
            info = data["packages"][name]
            source = info.get("source")
            version = info.get("version", "1.0.0")
            if not source:
                sys.stdout.write("«%s» مفيش لها مسار مصدر.\n" % name)
                failed += 1
                continue
            error = _install_package(project_dir, name, source, version)
            if error:
                sys.stdout.write("«%s»: %s\n" % (name, error))
                failed += 1
            else:
                sys.stdout.write("اتركّبت «%s» إصدار %s.\n" % (name, version))
        return 1 if failed else 0

    if action == "list":
        if not data["packages"]:
            sys.stdout.write("مفيش حزم. ضيف واحدة: rabaa pkg add اسم --from مسار\n")
            return 0
        sys.stdout.write("حزم المشروع «%s»:\n" % data.get("name", ""))
        for name in sorted(data["packages"]):
            info = data["packages"][name]
            installed = os.path.isdir(os.path.join(
                project_dir, PACKAGES_DIR,
                "%s-%s" % (name, info.get("version", ""))))
            sys.stdout.write("  %-20s %-10s %s\n"
                             % (name, info.get("version", "?"),
                                "مركّبة" if installed else "مش مركّبة"))
        return 0

    if action == "remove":
        if not rest:
            sys.stderr.write("اكتب اسم الحزمة: rabaa pkg remove اسم\n")
            return 2
        name = rest[0]
        if name not in data["packages"]:
            sys.stderr.write("مفيش حزمة اسمها «%s».\n" % name)
            return 1
        version = data["packages"][name].get("version", "")
        target = os.path.join(project_dir, PACKAGES_DIR, "%s-%s" % (name, version))
        if os.path.isdir(target):
            shutil.rmtree(target)
        del data["packages"][name]
        _write_manifest(manifest_path, data)
        sys.stdout.write("اتشالت الحزمة «%s».\n" % name)
        return 0

    sys.stderr.write("أمر مش معروف: %s\n\n%s" % (action, PKG_USAGE))
    return 2


def cmd_debug(path):
    """تشغيل البرنامج تحت المصحح."""
    try:
        source = load_source(path)
    except RabaaError as e:
        sys.stderr.write(e.render() + "\n")
        return 1
    try:
        program, src_lines = _parse(source, path)
    except RabaaError as e:
        sys.stderr.write(e.render() + "\n")
        return 1
    type_errors = TypeChecker(src_lines).check(program)
    if type_errors:
        sys.stderr.write("فحص الأنواع: %d خطأ — التشغيل اتوقف.\n\n" % len(type_errors))
        for e in type_errors:
            sys.stderr.write(e["text"] + "\n\n")
        return 1
    sys.stdout.write("مصحح رِباع — h للأوامر، s خطوة، c كمّل، q خروج.\n")
    interp = Interp(src_lines)
    interp.debugger = Debugger(src_lines)
    try:
        interp.run(program)
    except DebugQuit:
        sys.stdout.write("خرجت من المصحح.\n")
        return 0
    except RabaaError as e:
        sys.stdout.write(e.render() + "\n")
        return 1
    sys.stdout.write("خلص البرنامج (%d خطوة).\n" % interp.steps)
    return 0


REPL_HELP = """الأوامر:
  .help        الأوامر دي
  .load ملف    يحمّل ملف ويشغّله في نفس الجلسة (مثال: .load examples/15_files.lang)
  .vars        يعرض المتغيرات اللي عرّفتها
  .quit        يخرج (أو Ctrl-D)

أمثلة تكتبها هنا:
  count? number 5      -- يعرّف متغير اسمه count بقيمة 5
  set count? 10        -- يغيّر قيمته لـ 10
  print count? + 1     -- يطبع 11
  2 + 3                -- يحسب ويطبع 5
  if count? > 5 then print "كبير" end
"""


def _repl_try_expression(text, interp):
    """لو السطر تعبير (مش جملة): بيرجّع (القيمة، خطأ) — أو (None, None)."""
    src_lines = text.splitlines()
    try:
        parser = Parser(lex(text, src_lines), src_lines)
        node = parser.parse_expr()
        if parser.peek().kind not in ("EOF", "NL"):
            return None, None
    except RabaaError as e:
        return None, e
    interp.src_lines = src_lines
    try:
        return interp.eval(node), None
    except RabaaError as e:
        return _REPL_ERROR, e


_REPL_ERROR = object()


def _repl_run(program, src_lines, interp, checker, echo=True):
    """يفحص وينفّذ جمل في نفس الجلسة. بيرجّع True لو تمام."""
    checker.src_lines = src_lines
    checker.errors = []
    added = []
    for node in program:
        if node.kind == "FuncDef":
            checker.funcs[node.a] = {
                "params": [(p[0], p[2] or "any") for p in node.b],
                "return": node.d or "any"}
            added.append(node.a)
        checker.stmt(node)
    if checker.errors:
        for e in checker.errors:
            sys.stdout.write(e["text"] + "\n")
        for name in added:
            checker.funcs.pop(name, None)
        return False
    interp.src_lines = src_lines
    for node in program:
        try:
            interp.safe_exec(node)
        except RabaaError as e:
            sys.stdout.write(e.render() + "\n")
            return False
        if echo and node.kind in ("Declare", "Set"):
            binding = interp.lookup(node.a)
            if binding is not None:
                sys.stdout.write("%s = %s\n" % (node.a, fmt(binding["value"])))
    return True


def cmd_repl():
    """REPL: سطر سطر، والحالة بتفضل بين السطور."""
    out = sys.stdout
    out.write("رِباع — اكتب سطر وشف النتيجة. .help بيقول الأوامر، .quit بيخرج.\n")
    interp = Interp([""], out=out)
    checker = TypeChecker([""])
    buffer = []
    while True:
        prompt = ">>> " if not buffer else "... "
        try:
            line = input(prompt)
        except EOFError:
            out.write("\n")
            return 0
        except KeyboardInterrupt:
            out.write("\n")
            buffer = []
            continue

        if not buffer and line.strip().startswith("."):
            command = line.strip()
            if command in (".quit", ".exit", ".q"):
                return 0
            if command == ".help":
                out.write(REPL_HELP)
                continue
            if command == ".vars":
                names = sorted(interp.scopes[0].keys())
                if not names:
                    out.write("مفيش متغيرات لسه.\n")
                for name in names:
                    out.write("  %s = %s\n"
                              % (name, fmt(interp.scopes[0][name]["value"])))
                continue
            if command.startswith(".load "):
                path = command[6:].strip()
                try:
                    source = load_source(path)
                    program, src_lines = _parse(source, path)
                except RabaaError as e:
                    out.write(e.render() + "\n")
                    continue
                if _repl_run(program, src_lines, interp, checker, echo=False):
                    out.write("اتحمّل: %s\n" % path)
                continue
            out.write("أمر مش معروف: %s — اكتب .help\n" % command)
            continue

        buffer.append(line)
        source = "\n".join(buffer)
        src_lines = source.splitlines()
        try:
            program = Parser(lex(source, src_lines), src_lines).parse_program()
        except RabaaError as e:
            if "بلا end" in e.message or "مفتوحة" in e.message:
                continue          # البلوك لسه مفتوح: نكمّل سطور
            value, expr_error = _repl_try_expression(source, interp)
            if value is _REPL_ERROR:
                out.write(expr_error.render() + "\n")
            elif value is not None:
                out.write(fmt(value) + "\n")
            elif (expr_error is not None
                  and ("مش بتقدر تبدأ بقيمة" in e.message
                       or "مش قادر أبدأ جملة" in e.message)):
                # السطر باين إنه تعبير ناقص، فخطأ التعبير أدق
                out.write(expr_error.render() + "\n")
            else:
                out.write(e.render() + "\n")
            buffer = []
            continue

        buffer = []
        _repl_run(program, src_lines, interp, checker)


def cmd_serve(port=8000, token=None, editor=False, playground=False):
    import json
    """خدمة JSON محلية بمكتبة بايثون القياسية بس.

    بتستقبل {"code": "..."} وبترجّع تحليل شكلي. مفيش موديل ومفيش مكتبات
    خارجية. الخدمة دي بتشغّل الكود اللي بيوصلها، فعشان كده:
    - بتسمع على 127.0.0.1 بس، مفيش خيار تسمع على الشبكة.
    - كل طلب لازم معاه مفتاح في هيدر X-Rabaa-Token (أو ?token=).
    - طلبات المتصفح مرفوضة: أي طلب فيه Origin، وأي Content-Type مش JSON.
    - اسم المضيف لازم يكون 127.0.0.1 أو localhost، عشان منع إعادة توجيه
      اسم نطاق خارجي للخدمة المحلية.

    مع --editor: الخدمة نفسها بتخدم المحرر من نفس الأصل (same-origin)،
    فالمحرر يقدر يبعت /check. في الحالة دي بس بنقبل Origin مطابق لأصل
    الخدمة نفسه، وأي Origin تاني لسه مرفوض.

    مع --playground: الخدمة بتخدم صفحة الإطلاق والملعب (`playground.html`)
    من نفس الأصل، والملعب بيبعت /run. نفس قواعد --editor بالظبط: المفتاح
    بيتحط في الصفحة، واللي بيتقبل Origin الخدمة نفسه بس.
    """
    import hmac
    import secrets
    from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

    if not token:
        token = secrets.token_urlsafe(18)
    token = str(token)
    def allowed_hosts():
        """أسماء المضيف المسموحة بالبورت الحقيقي (مش البورت اللي اتطلب)."""
        real = state["port"]
        return {"127.0.0.1:%d" % real, "localhost:%d" % real,
                "[::1]:%d" % real, "127.0.0.1", "localhost", "[::1]"}
    routes = {"/run": "run", "/check": "check", "/explain": "explain", "/why": "why"}
    max_bytes = 200000
    max_output = 100000
    # البورت الحقيقي بيتعرف بعد الربط، فالأصل المسموح بيتحدّث بعد كده.
    state = {"origins": set(), "port": port}
    page_on = bool(editor or playground)
    page_name = "playground.html" if playground else "editor.html"
    page_file = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             page_name)

    class Handler(BaseHTTPRequestHandler):
        server_version = "RabaaServe/1.0"

        def _send(self, status, obj):
            body = json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _refuse(self, status, message, fix):
            self._send(status, {"ok": False, "error": message, "fix": fix})

        def _same_origin(self, value):
            """هل القيمة دي (Origin أو Referer) أصل الخدمة نفسه؟"""
            parts = value.split("/")
            if len(parts) < 3 or parts[0] not in ("http:", "https:"):
                return False
            return ("%s//%s" % (parts[0], parts[2])).lower() in state["origins"]

        def _send_page(self):
            try:
                with open(page_file, encoding="utf-8") as f:
                    page = f.read()
            except OSError:
                self._send(500, {"ok": False,
                                 "error": "مش لاقي %s جنب lang.py" % page_name})
                return
            # المفتاح بيتحط في الصفحة نفسها، فما بيبقاش في العنوان ولا في
            # الـhistory بعد ما الصفحة تتحمّل.
            page = page.replace("__RABAA_TOKEN__", token)
            body = page.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _gate(self, need_json):
            """بوابة واحدة لكل الطلبات: المضيف، المتصفح، المفتاح، نوع الجسم."""
            host = (self.headers.get("Host") or "").strip().lower()
            if host and host not in allowed_hosts():
                self._refuse(403, "الطلب جاي باسم مضيف مش مسموح: %s" % host,
                             "استخدم http://127.0.0.1:%d" % state["port"])
                return False
            origin = (self.headers.get("Origin") or "").strip()
            referer = (self.headers.get("Referer") or "").strip()
            if origin or referer:
                source = origin or referer
                if not (page_on and self._same_origin(source)):
                    self._refuse(403, "الطلبات الجاية من صفحة ويب مرفوضة.",
                                 "ابعت الطلب من سطر الأوامر أو من برنامج، "
                                 "أو افتح الصفحة بـ rabaa serve --editor "
                                 "أو rabaa serve --playground.")
                    return False
            given = self.headers.get("X-Rabaa-Token") or ""
            if not given:
                query = self.path.split("?", 1)[1] if "?" in self.path else ""
                for part in query.split("&"):
                    if part.startswith("token="):
                        given = part[len("token="):]
            if not hmac.compare_digest(given.encode("utf-8", "replace"),
                                       token.encode("utf-8")):
                self._refuse(401, "مفيش مفتاح صحيح مع الطلب.",
                             "حط هيدر X-Rabaa-Token بالمفتاح اللي طلع في "
                             "أول ما الخدمة اشتغلت.")
                return False
            if need_json:
                ctype = (self.headers.get("Content-Type") or "").split(";")[0].strip()
                if ctype != "application/json":
                    self._refuse(415, "الجسم لازم يكون JSON (Content-Type: "
                                      "application/json).",
                                 "زوّد الهيدر وشوف README قسم serve.")
                    return False
            return True

        def do_GET(self):
            if not self._gate(need_json=False):
                return
            route = self.path.split("?")[0]
            if route == "/" and page_on:
                self._send_page()
                return
            if route in ("/", "/health"):
                self._send(200, {"ok": True, "service": "rabaa",
                                 "routes": sorted(routes), "api": api_info()})
            else:
                self._send(404, {"ok": False, "error": "مسار مش معروف"})

        def do_POST(self):
            if not self._gate(need_json=True):
                return
            route = self.path.split("?")[0]
            kind = routes.get(route)
            if kind is None:
                self._send(404, {"ok": False, "error": "مسار مش معروف"})
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = 0
            if length > max_bytes:
                self._send(413, {"ok": False,
                                 "error": "الكود أكبر من %d بايت" % max_bytes})
                return
            raw = self.rfile.read(length) if length else b"{}"
            try:
                payload = json.loads(raw.decode("utf-8") or "{}")
            except (UnicodeDecodeError, ValueError):
                self._send(400, {"ok": False,
                                 "error": "الجسم لازم يكون JSON فيه حقل code"})
                return
            if not isinstance(payload, dict) or not isinstance(payload.get("code"), str):
                self._send(400, {"ok": False,
                                 "error": "محتاج حقل code نصي فيه الكود"})
                return
            code = payload["code"]
            path = payload.get("path") or "<api>"
            if kind == "run":
                result = run_source(code, path, trace=bool(payload.get("trace")))
                # سقف على الخرج: برنامج بيكتب في حلقة ما يفقعش الذاكرة ولا الشبكة.
                if len(result.get("output") or "") > max_output:
                    result["output"] = result["output"][:max_output]
                    result["truncated"] = True
            elif kind == "check":
                result = analyze_source(code, path)
            elif kind == "explain":
                result = explain_source(code, path, prompt=bool(payload.get("prompt")))
            else:
                result = why_source(code, path, payload.get("error"))
            self._send(200 if result.get("ok") else 422, result)

        def do_OPTIONS(self):
            self._refuse(403, "الخدمة مش بتقبل طلبات من المتصفح.",
                         "ابعت الطلب من سطر الأوامر.")

        def log_message(self, fmt, *args):
            return

    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    real_port = httpd.server_address[1]
    state["port"] = real_port
    state["origins"] = {"http://127.0.0.1:%d" % real_port,
                        "http://localhost:%d" % real_port}
    sys.stdout.write("خدمة رباع %s شغالة على http://127.0.0.1:%d\n"
                     % (VERSION, real_port))
    sys.stdout.write("المفتاح: %s\n" % token)
    if editor:
        sys.stdout.write("المحرر: http://127.0.0.1:%d/?token=%s\n"
                         % (real_port, token))
    if playground:
        sys.stdout.write("الملعب: http://127.0.0.1:%d/?token=%s\n"
                         % (real_port, token))
    sys.stdout.write("ابعت المفتاح في هيدر X-Rabaa-Token مع كل طلب.\n")
    sys.stdout.write("GET /health · POST /run · POST /check · POST /explain · POST /why\n")
    sys.stdout.write("الجسم: {\"code\": \"...\", \"path\": \"prog.lang\"}\n")
    sys.stdout.flush()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        sys.stdout.write("\nالخدمة وقفت.\n")
    finally:
        httpd.server_close()
    return 0


def main(argv):
    args = argv[1:]
    if not args:
        return cmd_repl()
    if args[0] in ("-h", "--help", "help"):
        sys.stdout.write(USAGE)
        return 0

    if args[0] in ("-V", "--version", "version"):
        sys.stdout.write("رِباع (Rabaa) %s\n" % VERSION)
        return 0

    if args[0] == "fmt":
        return cmd_fmt(args[1:])

    if args[0] == "i3rab":
        return cmd_i3rab(args[1:])

    if args[0] == "pkg":
        return cmd_pkg(args[1:])

    if args[0] == "debug":
        if len(args) < 2:
            sys.stderr.write("debug محتاج مسار ملف.\n\n" + USAGE)
            return 2
        return cmd_debug(args[1])

    if args[0] == "build":
        rest = args[1:]
        out = None
        cc = None
        keep_c = True
        build_strict = "--strict" in rest
        rest = [a for a in rest if a != "--strict"]
        if "--out" in rest:
            k = rest.index("--out")
            if k + 1 >= len(rest):
                sys.stderr.write("--out محتاج اسم ملف.\n\n" + USAGE)
                return 2
            out = rest[k + 1]
            rest = rest[:k] + rest[k + 2:]
        if "--cc" in rest:
            k = rest.index("--cc")
            if k + 1 >= len(rest):
                sys.stderr.write("--cc محتاج اسم المترجم.\n\n" + USAGE)
                return 2
            cc = rest[k + 1]
            rest = rest[:k] + rest[k + 2:]
        if "--no-c" in rest:
            keep_c = False
            rest = [a for a in rest if a != "--no-c"]
        if not rest:
            sys.stderr.write("build محتاج مسار ملف.\n\n" + USAGE)
            return 2
        return cmd_build(rest[0], out=out, cc=cc, keep_c=keep_c, strict=build_strict)

    if args[0] == "serve":
        rest = args[1:]
        token = None
        if "--host" in rest:
            sys.stderr.write("serve بيسمع على 127.0.0.1 بس. الخيار --host "
                             "اتشال، والخدمة بقت بمفتاح.\n\n" + USAGE)
            return 2
        if "--token" in rest:
            k = rest.index("--token")
            if k + 1 >= len(rest):
                sys.stderr.write("--token محتاج قيمة.\n\n" + USAGE)
                return 2
            token = rest[k + 1]
            rest = rest[:k] + rest[k + 2:]
        if "--port" in rest:
            k = rest.index("--port")
            if k + 1 >= len(rest):
                sys.stderr.write("--port محتاج رقم.\n\n" + USAGE)
                return 2
            try:
                port = int(rest[k + 1])
            except ValueError:
                sys.stderr.write("--port لازم يكون رقم.\n\n" + USAGE)
                return 2
            rest = rest[:k] + rest[k + 2:]
        want_editor = "--editor" in rest
        rest = [a for a in rest if a != "--editor"]
        want_playground = "--playground" in rest
        rest = [a for a in rest if a != "--playground"]
        if want_editor and want_playground:
            sys.stderr.write("--editor و--playground مع بعض مش ممكن: كل واحد "
                             "بيخدم صفحة على / .\n\n" + USAGE)
            return 2
        return cmd_serve(port, token, editor=want_editor,
                         playground=want_playground)

    strict = False
    if "--strict" in args:
        strict = True
        args = [a for a in args if a != "--strict"]

    prompt_only = False
    if "--prompt" in args:
        prompt_only = True
        args = [a for a in args if a != "--prompt"]

    error_file = None
    if "--error-file" in args:
        k = args.index("--error-file")
        if k + 1 >= len(args):
            sys.stderr.write("--error-file محتاج مسار ملف.\n\n" + USAGE)
            return 2
        error_file = args[k + 1]
        args = args[:k] + args[k + 2:]

    if not args:
        sys.stderr.write("محتاج مسار ملف.\n\n" + USAGE)
        return 2

    cmd = "run"
    if args[0] in ("run", "check", "test", "trace", "rules", "explain", "why"):
        cmd = args[0]
        args = args[1:]

    if not args:
        sys.stderr.write("محتاج مسار ملف.\n\n" + USAGE)
        return 2

    path = args[0]
    # وسايط البرنامج: كل اللي بعد اسم الملف. (للبناء والفحص مفيش وسايط.)
    PROGRAM_ARGS[:] = list(args[1:])
    try:
        if cmd == "run":
            return cmd_run(path, strict)
        if cmd == "check":
            return cmd_check(path)
        if cmd == "test":
            return cmd_test(path)
        if cmd == "trace":
            return cmd_trace(path)
        if cmd == "explain":
            return cmd_explain(path, prompt_only)
        if cmd == "why":
            return cmd_why(path, error_file)
        return cmd_rules(path)
    except RabaaExit as e:
        return e.code
    except RabaaError as e:
        sys.stderr.write(e.render() + "\n")
        return 1
    except KeyboardInterrupt:
        sys.stderr.write("اتوقفت.\n")
        return 130
    except Exception as e:                     # noqa: BLE001 — شبكة أمان
        detail = str(e) or e.__class__.__name__
        sys.stderr.write("خطأ داخلي مش متوقع: %s.\n" % detail)
        sys.stderr.write("المتوقع: مدخل عادي\n")
        sys.stderr.write("الإصلاح: بلّغ عن الحالة دي كخطأ في اللغة.\n")
        return 1


def run_with_big_stack(fn):
    """بيشغّل fn في خيط بستاك كبير (ويندوز بس).

    ستاك الخيط الافتراضي على ويندوز ١ ميجا، واللغة بتسمح بعمق ٥٠٠٠ لفة،
    فالتنفيذ بيفيض الستاك ويموت قبل ما يوصل لحد اللغة. الخيط الكبير بيخلي
    حد اللغة هو اللي يشتغل، زي ما بيحصل على لينكس.
    """
    import threading
    # ويندوز بيرفض أحجام كبيرة ساعات، فبنجرّب من الأكبر للأصغر.
    for megabytes in (256, 128, 64, 32):
        try:
            threading.stack_size(megabytes * 1024 * 1024)
            break
        except (ValueError, RuntimeError):
            continue
    box = {}

    def target():
        try:
            box["code"] = fn()
        except SystemExit as e:
            code = e.code
            box["code"] = code if isinstance(code, int) else 0

    try:
        worker = threading.Thread(target=target)
        worker.start()
    except RuntimeError:
        return fn()
    worker.join()
    return box.get("code", 0)


def cli_main(argv=None):
    """نقطة الدخول لأمر `rabaa` بعد التثبيت (console_scripts).

    بترجّع كود الخروج، والغلاف اللي بيتولّد من التثبيت هو اللي بيعمل sys.exit.
    """
    args = sys.argv if argv is None else argv
    if os.name == "nt":
        return run_with_big_stack(lambda: main(args))
    return main(args)


if __name__ == "__main__":
    sys.exit(cli_main())
