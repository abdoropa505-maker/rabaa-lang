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

FUNC_HEADER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\s*:")
CATCH = re.compile(r"^catch\b")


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


def _opens_block(code):
    """هل السطر ده بيفتح بلوك جديد؟"""
    text = code.strip()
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


def _dedents_before(code):
    """كلمات بترجع لمستوى الأب قبل ما تتطبع (else/elif/catch)."""
    text = code.strip()
    return (text == "else" or text.startswith("else if ")
            or text.startswith("elif ") or bool(CATCH.match(text)))


def format_source(source):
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
        if stripped == "end" or stripped.startswith("end "):
            depth = max(0, depth - 1)
            out.append("  " * depth + stripped)
            continue
        if _dedents_before(code):
            depth = max(0, depth - 1)
        out.append("  " * depth + stripped)
        if _opens_block(code):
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
