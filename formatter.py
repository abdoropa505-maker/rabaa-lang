#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""منسّق كود رِباع — تنسيق موحد من غير ما يغيّر معنى البرنامج.

القواعد:
- مسافتين لكل مستوى تعشيش.
- اللي بيفتح بلوك: if/elif/else (بـ then)، while/each (بـ do)، try، catch،
  وتعريف الدالة (name:).
- end بيقفل مستوى.
- المسافات في آخر السطر بتتشال، والسطور الفاضية المتكررة بتتقلّص لواحد،
  والملف بينتهي بسطر جديد واحد.
- النصوص والتعليقات زي ما هي — المنسّق مش بيعيد كتابة التعبيرات.

    from formatter import format_source
    new_text, changed = format_source(text)
"""
import re

FUNC_HEADER = re.compile(r"^[^\s:()\[\]{}\",]+\s*:")
CATCH = re.compile(r"^catch\b")


def _surface_map(language):
    """كلمة اللغة ← المعنى الداخلي، عشان المنسّق يفهم أي لغة."""
    try:
        import lang
    except Exception:                     # noqa: BLE001
        return {}
    # كل لغات القواميس، عشان البرنامج المخلوط يتنسّق صح كمان
    surface = dict(lang.KEYWORD_TOKENS)
    table = lang.LANGUAGE_TABLES.get(language or "")
    if table:
        surface.update(table.get("to_canonical", {}))
    return surface


def _canonical(text, surface):
    """السطر بكلمات اللغة بمعانيها الداخلية (الأسماء بعلاماتها مش بتتغيّر)."""
    if not surface:
        return text
    return " ".join(surface.get(word, word) for word in text.split(" "))


def _strip_code(line):
    """الكود من غير التعليق (بيرجّع الكود والمسافة اللي قبله)."""
    in_text = False
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == '"':
            in_text = not in_text
        elif not in_text:
            if line[i:i + 2] == "--" or ch == "#":
                return line[:i]
        i += 1
    return line


def _opens_block(code, surface=None):
    """هل السطر ده بيفتح بلوك جديد؟"""
    text = _canonical(code.strip(), surface)
    if not text:
        return False
    if text == "else" or text.startswith("else if "):
        return True
    if text.startswith("elif ") and text.endswith("then"):
        return True
    if text.startswith("if ") and text.endswith("then"):
        return True
    if text.startswith("while ") and text.endswith("do"):
        return True
    if text.startswith("each ") and text.endswith("do"):
        return True
    if text == "try":
        return True
    if CATCH.match(text):
        return True
    if FUNC_HEADER.match(text):
        return True
    return False


def _dedents_before(code, surface=None):
    """كلمات بترجع لمستوى الأب قبل ما تتطبع (else/elif/catch)."""
    text = _canonical(code.strip(), surface)
    return (text == "else" or text.startswith("else if ")
            or text.startswith("elif ") or bool(CATCH.match(text)))


def format_source(source, language="en"):
    surface = _surface_map(language)
    end_words = {"end"} | {w for w, c in surface.items() if c == "end"}
    """بيرجّع (النص المنسّق، هل اتغيّر)."""
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out = []
    depth = 0
    blank = 0
    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            blank += 1
            continue
        if blank and out:
            out.append("")
        blank = 0
        code = _strip_code(line)
        stripped = line.strip()
        if stripped.split(" ")[0] in end_words:
            depth = max(0, depth - 1)
            out.append("  " * depth + stripped)
            continue
        if _dedents_before(code, surface):
            depth = max(0, depth - 1)
        out.append("  " * depth + stripped)
        if _opens_block(code, surface):
            depth += 1
    while out and out[-1] == "":
        out.pop()
    new_text = "\n".join(out) + "\n" if out else ""
    return new_text, new_text != source


def diff_lines(old, new):
    """سطور مختلفة: [(رقم السطر, القديم, الجديد)] — للمقارنة في --check."""
    a = old.split("\n")
    b = new.split("\n")
    changes = []
    for i in range(max(len(a), len(b))):
        left = a[i] if i < len(a) else ""
        right = b[i] if i < len(b) else ""
        if left != right:
            changes.append((i + 1, left, right))
    return changes
