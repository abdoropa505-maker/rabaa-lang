#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مترجم رِباع إلى C.

بياخد شجرة البرنامج (نفس الشجرة اللي المفسّر بيستخدمها) ويطلّع كود C،
وبعدها `cc` بيبني ملف تنفيذي. الملف ده مش بيفسّر: بيترجم.

قرارات الترجمة:
- كل قيمة بقت struct اسمه Value فيه نوع + الحمولة (رقم/نص/منطقي/قائمة).
  ده لأن اللغة فيها `any` (معلمة بلا نوع، وtake بترجّع any)، فمحتاجين قيمة
  واحدة ديناميكية في C.
- الأرقام double في C، والطباعة بتطلع نفس شكل المفسّر: لو الرقم صحيح
  بيتطبع كعدد صحيح، وغير كده %.15g.
- try/catch اتعمل بـ setjmp/longjmp: كل try بيسجّل handler على مكدس،
  وrabaa_raise بتعمل longjmp لأقرب handler.
"""
import os
import subprocess
import sys


RUNTIME = r'''
/* ===== rabaa runtime ===== */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <setjmp.h>
#include <math.h>

typedef struct Value Value;
typedef struct List List;

enum { V_NUM = 1, V_TEXT = 2, V_TRUTH = 3, V_LIST = 4, V_NOTHING = 5 };

struct List { Value* items; int len; int cap; };
struct Value { int type; double num; char* text; int truth; List* list; };

typedef struct Handler { jmp_buf buf; struct Handler* prev; } Handler;

static Handler* rabaa_top = 0;
static char rabaa_error[1024];

static void rabaa_raise(const char* msg) {
  size_t n = strlen(msg);
  if (n >= sizeof rabaa_error) n = sizeof rabaa_error - 1;
  memcpy(rabaa_error, msg, n);
  rabaa_error[n] = 0;
  if (rabaa_top) longjmp(rabaa_top->buf, 1);
  fprintf(stderr, "خطأ وقت التنفيذ: %s\n", rabaa_error);
  exit(1);
}

static char* rabaa_strdup(const char* s) {
  size_t n = strlen(s) + 1;
  char* p = (char*)malloc(n);
  if (!p) rabaa_raise("نفدت الذاكرة");
  memcpy(p, s, n);
  return p;
}

static Value v_num(double x) { Value v; memset(&v, 0, sizeof v); v.type = V_NUM; v.num = x; return v; }
static Value v_truth(int b) { Value v; memset(&v, 0, sizeof v); v.type = V_TRUTH; v.truth = b ? 1 : 0; return v; }
static Value v_nothing(void) { Value v; memset(&v, 0, sizeof v); v.type = V_NOTHING; return v; }
static Value v_text(const char* s) { Value v; memset(&v, 0, sizeof v); v.type = V_TEXT; v.text = rabaa_strdup(s); return v; }

static List* list_new(void) {
  List* l = (List*)malloc(sizeof(List));
  if (!l) rabaa_raise("نفدت الذاكرة");
  l->items = 0; l->len = 0; l->cap = 0;
  return l;
}
static Value v_list(void) { Value v; memset(&v, 0, sizeof v); v.type = V_LIST; v.list = list_new(); return v; }

static void list_push(List* l, Value item) {
  if (l->len == l->cap) {
    int nc = l->cap ? l->cap * 2 : 8;
    Value* ni = (Value*)realloc(l->items, sizeof(Value) * (size_t)nc);
    if (!ni) rabaa_raise("نفدت الذاكرة");
    l->items = ni; l->cap = nc;
  }
  l->items[l->len++] = item;
}

static Value list_get(List* l, int i) {
  if (i < 0 || i >= l->len) {
    char m[160];
    snprintf(m, sizeof m, "الموضع %d بره القائمة اللي طولها %d.", i, l->len);
    rabaa_raise(m);
  }
  return l->items[i];
}

static int is_integral(double x) { return x == floor(x) && fabs(x) < 1e15; }

static void fmt_into(Value v, char** p, char* end);

static void fmt_put(char** p, char* end, const char* s) {
  while (*s && *p < end) *(*p)++ = *s++;
}

static void fmt_into(Value v, char** p, char* end) {
  char tmp[64];
  switch (v.type) {
    case V_NUM:
      if (is_integral(v.num)) snprintf(tmp, sizeof tmp, "%lld", (long long)v.num);
      else snprintf(tmp, sizeof tmp, "%.15g", v.num);
      fmt_put(p, end, tmp);
      break;
    case V_TEXT:
      fmt_put(p, end, v.text);
      break;
    case V_TRUTH:
      fmt_put(p, end, v.truth ? "true" : "false");
      break;
    case V_LIST:
      fmt_put(p, end, "[");
      for (int i = 0; i < v.list->len; i++) {
        if (i) fmt_put(p, end, ", ");
        fmt_into(v.list->items[i], p, end);
      }
      fmt_put(p, end, "]");
      break;
    default:
      fmt_put(p, end, "لا شيء");
  }
}

static char* rabaa_to_text(Value v) {
  static char buf[65536];
  char* p = buf;
  char* end = buf + sizeof buf - 1;
  fmt_into(v, &p, end);
  *p = 0;
  return rabaa_strdup(buf);
}

static void rabaa_print(Value v) {
  char* s = rabaa_to_text(v);
  fputs(s, stdout);
  putchar('\n');
  free(s);
}

static double num_of(Value v, const char* what) {
  if (v.type != V_NUM) rabaa_raise(what);
  return v.num;
}

static Value rabaa_add(Value a, Value b) {
  if (a.type == V_NUM && b.type == V_NUM) return v_num(a.num + b.num);
  if (a.type == V_TEXT && b.type == V_TEXT) {
    size_t n = strlen(a.text) + strlen(b.text) + 1;
    char* s = (char*)malloc(n);
    if (!s) rabaa_raise("نفدت الذاكرة");
    strcpy(s, a.text); strcat(s, b.text);
    Value v; memset(&v, 0, sizeof v); v.type = V_TEXT; v.text = s;
    return v;
  }
  if (a.type == V_LIST && b.type == V_LIST) {
    Value v = v_list();
    for (int i = 0; i < a.list->len; i++) list_push(v.list, a.list->items[i]);
    for (int i = 0; i < b.list->len; i++) list_push(v.list, b.list->items[i]);
    return v;
  }
  rabaa_raise("الجمع + محتاج رقمين أو نصين أو قائمتين من نفس النوع");
  return v_nothing();
}

static void rabaa_add_to(Value* target, Value v) {
  if (target->type == V_LIST) list_push(target->list, v);
  else *target = rabaa_add(*target, v);
}

static Value rabaa_arith(int op, Value a, Value b) {
  double x = num_of(a, "العملية بتحتاج رقمين");
  double y = num_of(b, "العملية بتحتاج رقمين");
  switch (op) {
    case 0: return v_num(x + y);
    case 1: return v_num(x - y);
    case 2: return v_num(x * y);
    case 3:
      if (y == 0) rabaa_raise("قسمة على صفر.");
      return v_num(x / y);
    default:
      if (y == 0) rabaa_raise("باقي القسمة على صفر.");
      return v_num(fmod(x, y));
  }
}

static Value rabaa_neg(Value v) { return v_num(-num_of(v, "السالب - بيشتغل على أرقام بس")); }

static int rabaa_truth(Value v) {
  if (v.type != V_TRUTH) rabaa_raise("الشرط محتاج قيمة truth");
  return v.truth;
}

static int values_equal(Value a, Value b) {
  if (a.type != b.type) return 0;
  switch (a.type) {
    case V_NUM: return a.num == b.num;
    case V_TEXT: return strcmp(a.text, b.text) == 0;
    case V_TRUTH: return a.truth == b.truth;
    case V_NOTHING: return 1;
    default: return a.list == b.list;
  }
}

static Value rabaa_cmp(int op, Value a, Value b) {
  if (op == 0) return v_truth(values_equal(a, b));
  if (op == 1) return v_truth(!values_equal(a, b));
  if (a.type == V_NUM && b.type == V_NUM) {
    switch (op) {
      case 2: return v_truth(a.num < b.num);
      case 3: return v_truth(a.num > b.num);
      case 4: return v_truth(a.num <= b.num);
      default: return v_truth(a.num >= b.num);
    }
  }
  if (a.type == V_TEXT && b.type == V_TEXT) {
    int c = strcmp(a.text, b.text);
    switch (op) {
      case 2: return v_truth(c < 0);
      case 3: return v_truth(c > 0);
      case 4: return v_truth(c <= 0);
      default: return v_truth(c >= 0);
    }
  }
  rabaa_raise("المقارنة بتحتاج قيمتين من نفس النوع (رقم أو نص)");
  return v_truth(0);
}

static int utf8_len(const char* s) {
  int n = 0;
  for (const unsigned char* p = (const unsigned char*)s; *p; p++)
    if ((*p & 0xC0) != 0x80) n++;
  return n;
}

static Value rabaa_in(Value a, Value b) {
  if (b.type == V_LIST) {
    for (int i = 0; i < b.list->len; i++)
      if (values_equal(a, b.list->items[i])) return v_truth(1);
    return v_truth(0);
  }
  if (b.type == V_TEXT && a.type == V_TEXT)
    return v_truth(strstr(b.text, a.text) != 0);
  rabaa_raise("in بتحتاج قائمة أو نص على اليمين");
  return v_truth(0);
}

static Value rabaa_count(Value v) {
  if (v.type == V_LIST) return v_num((double)v.list->len);
  if (v.type == V_TEXT) return v_num((double)utf8_len(v.text));
  rabaa_raise("count بتحتاج قائمة أو نص");
  return v_num(0);
}

static Value rabaa_to_number(Value v) {
  if (v.type == V_NUM) return v;
  if (v.type == V_TEXT) {
    char* endp = 0;
    double d = strtod(v.text, &endp);
    if (endp == v.text) rabaa_raise("النص ده مش رقم");
    return v_num(d);
  }
  rabaa_raise("number بتحتاج رقم أو نص");
  return v_num(0);
}

static Value rabaa_list_of(int n, Value* items) {
  Value v = v_list();
  for (int i = 0; i < n; i++) list_push(v.list, items[i]);
  return v;
}

static Value rabaa_range(Value a, Value b) {
  double x = num_of(a, "المدى بيشتغل على أرقام");
  double y = num_of(b, "المدى بيشتغل على أرقام");
  Value v = v_list();
  for (double i = x; i <= y; i += 1.0) list_push(v.list, v_num(i));
  return v;
}

static Value rabaa_take(Value index, Value seq) {
  if (seq.type != V_LIST) rabaa_raise("take بتحتاج قائمة بعد from");
  double d = num_of(index, "موضع take لازم يكون رقم");
  return list_get(seq.list, (int)d);
}

static void rabaa_put(Value target, Value item) {
  if (target.type != V_LIST) rabaa_raise("put بتحتاج قائمة");
  list_push(target.list, item);
}

/* ---- الملفات والإدخال ---- */

static char* read_whole_file(const char* path) {
  FILE* f = fopen(path, "rb");
  if (!f) return 0;
  if (fseek(f, 0, SEEK_END) != 0) { fclose(f); return 0; }
  long size = ftell(f);
  if (size < 0) { fclose(f); return 0; }
  if (fseek(f, 0, SEEK_SET) != 0) { fclose(f); return 0; }
  char* buf = (char*)malloc((size_t)size + 1);
  if (!buf) { fclose(f); return 0; }
  size_t got = fread(buf, 1, (size_t)size, f);
  buf[got] = 0;
  fclose(f);
  return buf;
}

static Value rabaa_read_file(Value path) {
  if (path.type != V_TEXT) rabaa_raise("read_file بتحتاج مسار نصي");
  char* s = read_whole_file(path.text);
  if (!s) rabaa_raise("مش قادر أقرأ الملف");
  Value v; memset(&v, 0, sizeof v); v.type = V_TEXT; v.text = s;
  return v;
}

static Value rabaa_write_file(Value path, Value content) {
  if (path.type != V_TEXT || content.type != V_TEXT)
    rabaa_raise("write_file بتحتاج مسار ونص");
  FILE* f = fopen(path.text, "wb");
  if (!f) rabaa_raise("مش قادر أكتب الملف");
  fwrite(content.text, 1, strlen(content.text), f);
  fclose(f);
  return v_truth(1);
}

static Value rabaa_read_line(void) {
  static char buf[65536];
  if (!fgets(buf, sizeof buf, stdin)) return v_text("");
  size_t n = strlen(buf);
  if (n && buf[n - 1] == '\n') buf[n - 1] = 0;
  return v_text(buf);
}

static Value rabaa_file_exists(Value path) {
  if (path.type != V_TEXT) rabaa_raise("file_exists بتحتاج مسار نصي");
  FILE* f = fopen(path.text, "rb");
  if (f) { fclose(f); return v_truth(1); }
  return v_truth(0);
}

static Value rabaa_split(Value text, Value sep) {
  if (text.type != V_TEXT || sep.type != V_TEXT)
    rabaa_raise("split بتحتاج نصين");
  Value v = v_list();
  size_t sl = strlen(sep.text);
  if (sl == 0) { list_push(v.list, v_text(text.text)); return v; }
  const char* p = text.text;
  for (;;) {
    const char* q = strstr(p, sep.text);
    if (!q) { list_push(v.list, v_text(p)); break; }
    size_t n = (size_t)(q - p);
    char* piece = (char*)malloc(n + 1);
    if (!piece) rabaa_raise("نفدت الذاكرة");
    memcpy(piece, p, n);
    piece[n] = 0;
    Value pv; memset(&pv, 0, sizeof pv); pv.type = V_TEXT; pv.text = piece;
    list_push(v.list, pv);
    p = q + sl;
  }
  return v;
}

static Value rabaa_join(Value list, Value sep) {
  if (list.type != V_LIST || sep.type != V_TEXT)
    rabaa_raise("join بتحتاج قائمة وفاصل نصي");
  size_t cap = 256, len = 0;
  char* out = (char*)malloc(cap);
  if (!out) rabaa_raise("نفدت الذاكرة");
  out[0] = 0;
  for (int i = 0; i < list.list->len; i++) {
    char* s = rabaa_to_text(list.list->items[i]);
    size_t need = len + strlen(s) + strlen(sep.text) + 1;
    while (need > cap) {
      cap *= 2;
      char* bigger = (char*)realloc(out, cap);
      if (!bigger) rabaa_raise("نفدت الذاكرة");
      out = bigger;
    }
    if (i) strcat(out, sep.text);
    strcat(out, s);
    len = strlen(out);
    free(s);
  }
  Value v; memset(&v, 0, sizeof v); v.type = V_TEXT; v.text = out;
  return v;
}
/* ===== end runtime ===== */
'''


def c_string(text):
    """نص C آمن (UTF-8، مع الهروب من علامات التنصيص)."""
    out = ['"']
    for ch in text:
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ord(ch) < 32:
            out.append("\\%03o" % ord(ch))
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


BINOPS = {"+": None, "-": 1, "*": 2, "/": 3, "%": 4}
CMPOPS = {"==": 0, "!=": 1, "<": 2, ">": 3, "<=": 4, ">=": 5}


class CGen(object):
    def __init__(self, program, src_lines):
        self.program = program
        self.src_lines = src_lines
        self.body = []
        self.protos = []
        self.globals = []
        self.indent = 1
        self.funcs = {}
        self.local_scopes = []
        self.in_func = False
        self.handlers = []
        self.tmp_n = 0

    # ------------------------------------------------------------ أدوات
    def emit(self, text):
        self.body.append("  " * self.indent + text)

    def tmp(self, prefix="t"):
        self.tmp_n += 1
        return "%s%d" % (prefix, self.tmp_n)

    def is_local(self, name):
        for scope in reversed(self.local_scopes):
            if name in scope:
                return True
        return False

    def ref(self, name):
        return ("l_" if self.is_local(name) else "g_") + name

    def declare_local(self, name):
        self.local_scopes[-1].add(name)

    # ------------------------------------------------------------ البرنامج
    def generate(self):
        self.collect_globals(self.program)
        out = [RUNTIME]
        for node in self.program:
            if node.kind == "FuncDef":
                self.funcs[node.a] = node
                params = ", ".join("Value l_%s" % p[0] for p in node.b) or "void"
                self.protos.append("static Value f_%s(%s);" % (node.a, params))
        if self.protos:
            out.append("\n".join(self.protos))
        for node in self.program:
            if node.kind == "FuncDef":
                out.append(self.gen_function(node))
        out.append("static Value g_%s;" % ";\nstatic Value g_".join(self.globals)
                   if self.globals else "")
        main_body = []
        self.body = main_body
        self.indent = 1
        for node in self.program:
            if node.kind == "FuncDef":
                continue
            self.stmt(node)
        out.append("int main(void) {")
        out.append("\n".join(main_body) if main_body else "  return 0;")
        out.append("  return 0;")
        out.append("}")
        return "\n".join(x for x in out if x is not None and x != "") + "\n"

    def collect_globals(self, stmts):
        for node in stmts:
            if node.kind == "Declare":
                if node.a not in self.globals:
                    self.globals.append(node.a)
            elif node.kind == "If":
                self.collect_globals(node.b)
                self.collect_globals(node.c)
            elif node.kind in ("Each", "While", "Try"):
                body = node.c if node.kind in ("Each", "Try") else node.b
                self.collect_globals(body)

    # ------------------------------------------------------------ دوال
    def gen_function(self, node):
        params = ", ".join("Value l_%s" % p[0] for p in node.b) or "void"
        saved_body, saved_indent = self.body, self.indent
        self.body = []
        self.indent = 1
        self.in_func = True
        self.local_scopes = [set(p[0] for p in node.b)]
        self.handlers = []
        for s in node.c:
            self.stmt(s)
        self.emit("return v_nothing();")
        text = "\n".join(self.body)
        self.body, self.indent = saved_body, saved_indent
        self.in_func = False
        self.local_scopes = []
        return "static Value f_%s(%s) {\n%s\n}" % (node.a, params, text)

    # ------------------------------------------------------------ جمل
    def stmt(self, node):
        k = node.kind
        if k == "Declare":
            return self.do_declare(node)
        if k == "Set":
            self.emit("%s = %s;" % (self.ref(node.a), self.expr(node.b)))
            return None
        if k == "Print":
            self.emit("rabaa_print(%s);" % self.expr(node.a))
            return None
        if k == "Add":
            self.emit("rabaa_add_to(&%s, %s);" % (self.ref(node.a), self.expr(node.b)))
            return None
        if k == "Put":
            self.emit("rabaa_put(%s, %s);" % (self.ref(node.a), self.expr(node.b)))
            return None
        if k == "ExprStmt":
            self.emit("(void)(%s);" % self.expr(node.a))
            return None
        if k == "Return":
            if node.a is None:
                value = "v_nothing()"
            else:
                value = self.expr(node.a)
            for handler in reversed(self.handlers):
                self.emit("rabaa_top = %s;" % handler)
            self.emit("return %s;" % value)
            return None
        if k == "If":
            self.emit("if (rabaa_truth(%s)) {" % self.expr(node.a))
            self.block(node.b)
            if node.c:
                self.emit("} else {")
                self.block(node.c)
            self.emit("}")
            return None
        if k == "While":
            self.emit("while (rabaa_truth(%s)) {" % self.expr(node.a))
            self.block(node.b)
            self.emit("}")
            return None
        if k == "Each":
            return self.do_each(node)
        if k == "Try":
            return self.do_try(node)
        if k == "FuncDef":
            return None
        raise SystemExit("جملة مش مدعومة في مترجم C: %s" % k)

    def block(self, stmts):
        self.indent += 1
        for s in stmts:
            self.stmt(s)
        self.indent -= 1

    def do_declare(self, node):
        name = node.a
        if node.d is not None:
            value = self.expr(node.d)
        else:
            tname = node.c
            if tname == "number":
                value = "v_num(0)"
            elif tname == "text":
                value = 'v_text("")'
            elif tname == "truth":
                value = "v_truth(0)"
            elif tname == "list":
                value = "v_list()"
            else:
                value = "v_nothing()"
        if self.in_func:
            if self.is_local(name):
                self.emit("%s = %s;" % (self.ref(name), value))
            else:
                self.declare_local(name)
                self.emit("Value l_%s = %s;" % (name, value))
        else:
            self.emit("g_%s = %s;" % (name, value))
        return None

    def do_each(self, node):
        var = node.a[0]
        seq = self.tmp("seq")
        idx = self.tmp("i")
        self.emit("{")
        self.indent += 1
        self.emit("Value %s = %s;" % (seq, self.expr(node.b)))
        self.emit("if (%s.type != V_LIST) rabaa_raise(\"each بتحتاج قائمة بعد in\");" % seq)
        self.emit("for (int %s = 0; %s < %s.list->len; %s++) {" % (idx, idx, seq, idx))
        self.indent += 1
        self.emit("Value l_%s = %s.list->items[%s];" % (var, seq, idx))
        self.indent -= 1
        self.indent += 1
        self.local_scopes.append({var})
        for s in node.c:
            self.stmt(s)
        self.local_scopes.pop()
        self.indent -= 1
        self.emit("}")
        self.indent -= 1
        self.emit("}")
        return None

    def do_try(self, node):
        handler = self.tmp("h")
        self.emit("{")
        self.indent += 1
        self.emit("Handler %s;" % handler)
        self.emit("%s.prev = rabaa_top;" % handler)
        self.emit("rabaa_top = &%s;" % handler)
        self.emit("if (setjmp(%s.buf) == 0) {" % handler)
        self.handlers.append("%s.prev" % handler)
        self.indent += 1
        for s in node.a:
            self.stmt(s)
        self.indent -= 1
        self.handlers.pop()
        self.emit("    rabaa_top = %s.prev;" % handler)
        self.emit("} else {")
        self.indent += 1
        self.emit("rabaa_top = %s.prev;" % handler)
        self.emit("Value l_%s = v_text(rabaa_error);" % node.b[0])
        self.local_scopes.append({node.b[0]})
        for s in node.c:
            self.stmt(s)
        self.local_scopes.pop()
        self.indent -= 1
        self.emit("}")
        self.indent -= 1
        self.emit("}")
        return None

    # ------------------------------------------------------------ تعبيرات
    def expr(self, node):
        k = node.kind
        if k == "Lit":
            t = type_of_lit(node.a)
            if t == "number":
                return "v_num(%s)" % fmt_number(node.a)
            if t == "text":
                return "v_text(%s)" % c_string(node.a)
            return "v_truth(%d)" % (1 if node.a else 0)
        if k == "Name":
            return self.ref(node.a)
        if k == "Neg":
            return "rabaa_neg(%s)" % self.expr(node.a)
        if k == "Not":
            return "v_truth(!rabaa_truth(%s))" % self.expr(node.a)
        if k == "And":
            return "(rabaa_truth(%s) ? v_truth(rabaa_truth(%s)) : v_truth(0))" % (
                self.expr(node.a), self.expr(node.b))
        if k == "Or":
            return "(rabaa_truth(%s) ? v_truth(1) : v_truth(rabaa_truth(%s)))" % (
                self.expr(node.a), self.expr(node.b))
        if k == "In":
            return "rabaa_in(%s, %s)" % (self.expr(node.a), self.expr(node.b))
        if k == "Bin":
            op = node.a
            if op == "+":
                return "rabaa_add(%s, %s)" % (self.expr(node.b), self.expr(node.c))
            if op in CMPOPS:
                return "rabaa_cmp(%d, %s, %s)" % (CMPOPS[op], self.expr(node.b),
                                                  self.expr(node.c))
            return "rabaa_arith(%d, %s, %s)" % (BINOPS[op], self.expr(node.b),
                                                self.expr(node.c))
        if k == "ListLit":
            if not node.a:
                return "v_list()"
            items = ", ".join(self.expr(e) for e in node.a)
            return "rabaa_list_of(%d, (Value[]){%s})" % (len(node.a), items)
        if k == "Range":
            return "rabaa_range(%s, %s)" % (self.expr(node.a), self.expr(node.b))
        if k == "Take":
            return "rabaa_take(%s, %s)" % (self.expr(node.a), self.expr(node.b))
        if k == "Call":
            name = node.a
            args = ", ".join(self.expr(a) for a in node.b)
            if name == "count":
                return "rabaa_count(%s)" % args
            if name == "text":
                return "v_text(rabaa_to_text(%s))" % args
            if name == "number":
                return "rabaa_to_number(%s)" % args
            if name == "read_file":
                return "rabaa_read_file(%s)" % args
            if name == "write_file":
                return "rabaa_write_file(%s)" % args
            if name == "read_line":
                return "rabaa_read_line()"
            if name == "file_exists":
                return "rabaa_file_exists(%s)" % args
            if name == "split":
                return "rabaa_split(%s)" % args
            if name == "join":
                return "rabaa_join(%s)" % args
            return "f_%s(%s)" % (name, args if args else "")
        raise SystemExit("تعبير مش مدعوم في مترجم C: %s" % k)


def type_of_lit(value):
    if isinstance(value, bool):
        return "truth"
    if isinstance(value, (int, float)):
        return "number"
    return "text"


def fmt_number(value):
    if isinstance(value, float):
        if value.is_integer():
            return str(int(value))
        return repr(value)
    return str(value)


def generate_c(program, src_lines):
    return CGen(program, src_lines).generate()


def build(program, src_lines, source_path, cc="cc", out=None, keep_c=True,
          log=None):
    """يولّد C ويبني ملف تنفيذي. بيرجّع (exe_path, c_path, output, ok)."""
    c_source = generate_c(program, src_lines)
    base = os.path.splitext(source_path)[0]
    c_path = base + ".c"
    exe_path = out or base
    with open(c_path, "w", encoding="utf-8") as f:
        f.write(c_source)
    proc = subprocess.run([cc, "-O2", "-o", exe_path, c_path, "-lm"],
                          capture_output=True, text=True)
    if not keep_c and proc.returncode == 0:
        try:
            os.remove(c_path)
        except OSError:
            pass
    return exe_path, c_path, (proc.stderr or proc.stdout or ""), proc.returncode == 0
