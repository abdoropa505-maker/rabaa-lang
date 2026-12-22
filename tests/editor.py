#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات المحرر (editor.html): التلوين، الإكمال، الفحص، والتنسيق.

المحرر ملف HTML واحد بيفتح في المتصفح من غير سيرفر. الاختبارات دي بتتأكد إن:
- قوائم الكلمات فيه مطابقة للغة نفسها (RESERVED / TYPE_WORDS / BUILTIN_SIGS)،
  فأي كلمة جديدة في اللغة لازم تتضاف للمحرر.
- التلوين بيميز الأفعال والأنواع والنصوص والتعليقات.
- الفحص السريع بيمسك الأقواس والنصوص و«end» الزيادة.
- التنسيق جوه المحرر بيدي نفس ناتج formatter.py بالحرف.
- مفيش أي مورد خارجي (سكربت أو صورة من الإنترنت) — الملف بيفتح أوفلاين.

    python3 tests/editor.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EDITOR = os.path.join(ROOT, "editor.html")

sys.path.insert(0, ROOT)


def load_editor():
    with open(EDITOR, encoding="utf-8") as f:
        return f.read()


def lexer_script(html):
    match = re.search(r'<script id="rabaa-lexer">(.*?)</script>', html, re.S)
    return match.group(1) if match else ""


def fullcheck_script(html):
    match = re.search(r'<script id="rabaa-fullcheck">(.*?)</script>', html,
                      re.S)
    return match.group(1) if match else ""


def run_fullcheck(script, payloads):
    """بيشغّل checkSummary/serverDownSummary في node على ردود جاهزة."""
    harness = script + """
var payloads = %s;
var out = [];
for (var i = 0; i < payloads.length; i++) {
  out.push(checkSummary(payloads[i]));
}
out.push(serverDownSummary());
console.log(JSON.stringify(out));
""" % json.dumps(payloads, ensure_ascii=False)
    tmp = tempfile.mkdtemp(prefix="rabaa_fullcheck_")
    path = os.path.join(tmp, "harness.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write(harness)
    proc = subprocess.run(["node", path], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip()[:400])
    return json.loads(proc.stdout)


def js_list(script, name):
    match = re.search(r"var %s = \[(.*?)\];" % name, script, re.S)
    if not match:
        return None
    body = match.group(1)
    return re.findall(r'"([^"]+)"', body)


def run_node(script, cases):
    """بيشغّل دوال المحرر في node ويرجّع النتائج كـ JSON."""
    harness = script + """
var cases = %s;
var out = {tokens: {}, check: {}, format: {}};
for (var i = 0; i < cases.lines.length; i++) {
  out.tokens[cases.lines[i]] = tokenizeLine(cases.lines[i]);
}
for (var j = 0; j < cases.checks.length; j++) {
  out.check[cases.checks[j]] = quickCheck(cases.checks[j]);
}
for (var k = 0; k < cases.formats.length; k++) {
  out.format[cases.formats[k]] = formatSource(cases.formats[k]);
}
console.log(JSON.stringify(out));
""" % json.dumps(cases, ensure_ascii=False)
    tmp = tempfile.mkdtemp(prefix="rabaa_editor_")
    path = os.path.join(tmp, "harness.js")
    with open(path, "w", encoding="utf-8") as f:
        f.write(harness)
    proc = subprocess.run(["node", path], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip()[:400])
    return json.loads(proc.stdout)


def main():
    results = []
    html = load_editor()
    script = lexer_script(html)

    results.append(("المحرر ملف HTML فيه سكربت المحرر", bool(script),
                    "مفيش بلوك rabaa-lexer"))

    # 1) القوائم مطابقة للغة
    import lang as lang_mod
    reserved = set(lang_mod.RESERVED)
    keywords = set(js_list(script, "KEYWORDS") or [])
    types = set(js_list(script, "TYPES") or [])
    builtins = set(js_list(script, "BUILTINS") or [])
    missing_kw = sorted(reserved - keywords - types)
    results.append(("كل كلمات اللغة المفتاحية موجودة في المحرر",
                    not missing_kw, "ناقص: " + " / ".join(missing_kw)))
    missing_types = sorted(set(lang_mod.TYPE_WORDS) - types)
    results.append(("كل الأنواع موجودة في المحرر", not missing_types,
                    "ناقص: " + " / ".join(missing_types)))
    # الأسماء الكانونية + الأسماء العربية: الاتنين بيتكتبوا في المحرر
    wanted = set(lang_mod.BUILTIN_ARABIC) | set(lang_mod.BUILTIN_ARABIC.values())
    missing_builtins = sorted(wanted - builtins)
    results.append(("كل الدوال المدمجة موجودة في المحرر", not missing_builtins,
                    "ناقص: " + " / ".join(missing_builtins)))

    # 2) مفيش مورد خارجي
    external = re.findall(r'(?:src|href)="(https?://[^"]+)"', html)
    results.append(("مفيش مورد خارجي (يفتح أوفلاين)", not external,
                    " / ".join(external)))

    # 3) التلوين والفحص والتنسيق في node (لو node مش موجود، الاختبارات دي بتتخطى)
    import shutil
    if shutil.which("node") is None:
        results.append(("node مش موجود — اتخطى فحص الدوال", True, ""))
        total = len(results)
        for name, good, detail in results:
            if not good:
                print("FAIL  %s — %s" % (name, detail))
        failed = [r for r in results if not r[1]]
        print("المجموع: %d حالة، %d ناجح، %d فاشل"
              % (total, total - len(failed), len(failed)))
        return 0 if not failed else 1

    # 3) التلوين والفحص والتنسيق في node
    sample_line = 'if counter? < 3 then -- تعليق'
    bad_quote = 'print "من غير قفل\n'
    bad_paren = 'print (1 + 2\n'
    extra_end = 'end\n'
    missing_end = 'if x? > 0 then\n  print x?\n'
    messy = 'x? 1\nif x? > 0 then\nprint "أ"\nelse\nprint "ب"\nend\n'

    import formatter
    expected_format = formatter.format_source(messy)[0]
    try:
        data = run_node(script, {
            "lines": [sample_line, 'names? list of text', 'print 42'],
            "checks": [bad_quote, bad_paren, extra_end, missing_end],
            "formats": [messy],
        })
        node_ok = True
    except Exception as e:                      # noqa: BLE001
        node_ok = False
        data = {}
        results.append(("node بيشغّل دوال المحرر", False, str(e)[:200]))

    if node_ok:
        results.append(("node بيشغّل دوال المحرر", True, ""))
        tokens = data["tokens"][sample_line]
        kinds = [(t["t"], t["v"]) for t in tokens]
        good = (("kw", "if") in kinds and ("name", "counter?") in kinds
                and ("kw", "then") in kinds
                and any(t == "comment" for t, _ in kinds))
        results.append(("التلوين: كلمة مفتاحية واسم وتعليق", good, str(kinds)))

        type_tokens = data["tokens"]['names? list of text']
        good = any(t["t"] == "type" and t["v"] == "list" for t in type_tokens) \
            and any(t["t"] == "type" and t["v"] == "text" for t in type_tokens)
        results.append(("التلوين: الأنواع", good, str(type_tokens)))

        num_tokens = data["tokens"]["print 42"]
        good = any(t["t"] == "num" and t["v"] == "42" for t in num_tokens)
        results.append(("التلوين: الأرقام", good, str(num_tokens)))

        checks = data["check"]
        good = bool(checks[bad_quote]) and any("تنصيص" in p["text"] for p in checks[bad_quote])
        results.append(("الفحص: نص من غير قفل", good, str(checks[bad_quote])))
        good = bool(checks[bad_paren]) and any("قوس" in p["text"] for p in checks[bad_paren])
        results.append(("الفحص: قوس مفتوح", good, str(checks[bad_paren])))
        good = bool(checks[extra_end]) and any("end" in p["text"] for p in checks[extra_end])
        results.append(("الفحص: end زيادة", good, str(checks[extra_end])))
        good = bool(checks[missing_end]) and any("end" in p["text"] for p in checks[missing_end])
        results.append(("الفحص: بلوك من غير end", good, str(checks[missing_end])))

        got_format = data["format"][messy]
        results.append(("التنسيق جوه المحرر زي formatter.py",
                        got_format == expected_format,
                        "محرر %r / بايثون %r" % (got_format[:80], expected_format[:80])))

    # ٤) دوال الفحص الكامل: رد /check → نص واحد وسطور فيها أخطاء
    full_script = fullcheck_script(html)
    results.append(("سكربت الفحص الكامل موجود في المحرر", bool(full_script), ""))
    if full_script and shutil.which("node") is not None:
        payloads = [
            {"ok": True, "error": None, "type_errors": [], "violations": []},
            {"ok": False, "error": {"line": 2, "col": 3, "message": "ناقص end"},
             "type_errors": [], "violations": []},
            {"ok": False, "error": None, "violations": [],
             "type_errors": [
                 {"line": 4, "col": 7, "message": "«totl?» مش معرّف"},
                 {"line": 4, "col": 9, "message": "خطأ تاني"}]},
            {"ok": False, "error": None, "violations": [
                {"line": 6, "col": 1, "rule": "R4", "problem": "اسم غامض"}],
             "type_errors": []},
        ]
        try:
            summaries = run_fullcheck(full_script, payloads)
        except Exception as e:                  # noqa: BLE001
            summaries = []
            results.append(("node بيشغّل دوال الفحص الكامل", False,
                            str(e)[:200]))
        if summaries:
            results.append(("node بيشغّل دوال الفحص الكامل", True, ""))
            results.append(("فحص ناجح: مفيش أخطاء وسطور فاضية",
                            summaries[0]["ok"] is True
                            and summaries[0]["lines"] == [],
                            str(summaries[0])))
            results.append(("خطأ نحو: السطر والعمود في النص",
                            "السطر 2، العمود 3" in summaries[1]["text"]
                            and summaries[1]["lines"] == [2],
                            summaries[1]["text"][:120]))
            results.append(("أخطاء نوع: السطر مرة واحدة في العلامات",
                            summaries[2]["lines"] == [4]
                            and "«totl?» مش معرّف" in summaries[2]["text"],
                            str(summaries[2])))
            results.append(("مخالفة قاعدة: بتظهر بالسطر",
                            "R4" in summaries[3]["text"]
                            and summaries[3]["lines"] == [6],
                            summaries[3]["text"][:120]))
            results.append(("الخادم قفل: رسالة واضحة والشريط مش أخضر",
                            summaries[4]["ok"] is False
                            and "متوقف" in summaries[4]["text"]
                            and summaries[4]["state"] != "on",
                            summaries[4]["text"][:120]))

    total = len(results)
    failed = [r for r in results if not r[1]]
    for name, good, detail in failed:
        print("FAIL  %s — %s" % (name, detail))
    print("المجموع: %d حالة، %d ناجح، %d فاشل"
          % (total, total - len(failed), len(failed)))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
