#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مترجم رِباع إلى C.

بياخد شجرة البرنامج (نفس الشجرة اللي المفسّر بيستخدمها) ويطلّع كود C،
وبعدها `cc` بيبني ملف تنفيذي.

قرارات الترجمة:
- كل قيمة struct اسمه Value فيه نوع + الحمولة (رقم/نص/منطقي/قائمة)،
  لأن اللغة فيها `any`.
- إدارة الذاكرة: عدّ مراجع. كل تعبير بيرجّع قيمة مملوكة، وكل دالة بتستهلك
  وسائطها، والمتغير المحلي بيتحرر في آخر البلوك، والمعلمة في آخر الدالة.
  النصوص فيها عدّاد مراجع قبل البايتات، والقوائم فيها عدّاد وعناصرها مملوكة.
- مقارنة القوائم بالمحتوى (عمق أقصى 100).
- try/catch اتعمل بـ setjmp/longjmp.
- لو اتبنى بـ -DRABAA_NO_FREE، التحرير بيقف (لقياس الذاكرة فقط).
"""
import os
import shutil
import subprocess
import sys


class BackendError(Exception):
    """خطأ في المترجم نفسه: بناء C اتوقف برسالة لغة مفهومة.

    مش SystemExit، لأن على ويندوز التشغيل جوه خيط بستاك كبير بيمسك
    SystemExit وبيحوّله لكود خروج 0، فالرسالة كانت بتضيع.
    """


RUNTIME = r'''
/* ===== rabaa runtime (reference counting) =====
   الملكية: كل نتيجة تعبير مملوكة، وكل دالة بتستهلك وسائطها وبترجّع قيمة
   مملوكة، والمتغيرات المحلية بتتحرر في آخر البلوك، والمعلمات في آخر الدالة.
   النصوص: فيه عدّاد مراجع قبل البايتات. القوائم: فيها عدّاد، وعناصرها مملوكة
   ليها. الحروف النصية الثابتة (literals) عدّادها كبير فما بتتحررش. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <setjmp.h>
#include <math.h>
#include <errno.h>
#include <time.h>
#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
typedef SOCKET rabaa_sock_t;
#define RABAA_SOCK_BAD INVALID_SOCKET
#define rabaa_close_sock closesocket
#else
#include <sys/types.h>
#include <sys/socket.h>
#include <netdb.h>
#include <unistd.h>
#include <dlfcn.h>
typedef int rabaa_sock_t;
#define RABAA_SOCK_BAD (-1)
#define rabaa_close_sock close
#endif

typedef struct Value Value;
typedef struct List List;
typedef struct Map Map;

enum { V_NUM = 1, V_TEXT = 2, V_TRUTH = 3, V_LIST = 4, V_NOTHING = 5,
       V_MAP = 6 };

typedef struct Header { long refs; } Header;

struct List { Value* items; int len; int cap; long refs; };
/* القاموس: مصفوفة عناصر (مفتاح نصي وقيمة) بترتيب الإدخال، وفهرس تجزئة
   (buckets + سلاسل التصادم) للبحث السريع. الحذف بيعلّم الخانة «ميتة»
   وبيفصلها من السلسلة، والضغط بيحصل عند الإضافة لما الميت يبقى نصّ
   الحي. الترتيب هو ترتيب الإدخال، زي قاموس بايثون بالظبط. */
struct Map { char** keys; Value* vals; unsigned char* dead; int* next;
             int* buckets; int bucket_count;
             int len; int used; int cap; int dead_count; long refs;
             const char* type_name; };
struct Value { int type; double num; long long inum; int is_int; char* text;
               int truth; List* list; Map* map; };

/* try/catch: مخزن ثابت لـjmp_buf بدل بنية على الستاك.
   على ويندوز كان البرنامج بيقف بكود 0xC0000005 لما longjmp يرجع لـjmp_buf
   جوه بلوك على الستاك، فالمخزن بقى ثابت ومتحاذي، وده بيشتغل على لينكس
   وويندوز بنفس الشكل. */
#define RABAA_MAX_TRY 64
static jmp_buf rabaa_jmp[RABAA_MAX_TRY];
static int rabaa_jmp_depth = 0;
static char rabaa_error[1024];
static char rabaa_error_kind[32] = "error";
/* النوع بيتحط قبل الرفع، وبيتفضّى بعد كل رفعة عشان ما يسرّبش للي بعدها. */
static char rabaa_pending_kind[32] = "error";
static void rabaa_kind_reset(void);

/* خريطة السطر: الكود المولّد بيحدّث rabaa_line قبل كل جملة، والرسالة
   بتطبع نفس شكل المفسّر: السطر، سطر الكود، المشكلة، المتوقع، الإصلاح. */
static int rabaa_line = 1;

static void rabaa_raise_full(const char* msg, const char* expected,
                             const char* fix) {
  size_t n = strlen(msg);
  if (n >= sizeof rabaa_error) n = sizeof rabaa_error - 1;
  memcpy(rabaa_error, msg, n);
  rabaa_error[n] = 0;
  memcpy(rabaa_error_kind, rabaa_pending_kind, sizeof rabaa_error_kind);
  rabaa_error_kind[sizeof rabaa_error_kind - 1] = 0;
  rabaa_kind_reset();
  if (rabaa_jmp_depth > 0) longjmp(rabaa_jmp[rabaa_jmp_depth - 1], 1);
  fprintf(stderr, "خطأ وقت التنفيذ — السطر %d:\n", rabaa_line);
  if (rabaa_line >= 1 && rabaa_line <= rabaa_source_count)
    fprintf(stderr, "    %s\n", rabaa_source[rabaa_line - 1]);
  fprintf(stderr, "المشكلة: %s\n", rabaa_error);
  if (expected && expected[0]) fprintf(stderr, "المتوقع: %s\n", expected);
  if (fix && fix[0]) fprintf(stderr, "الإصلاح: %s\n", fix);
  exit(1);
}

/* نوع الخطأ: عشان catch يفرّق بين نوع ونوع. */
static void rabaa_kind(const char* k) {
  size_t n = strlen(k);
  if (n >= sizeof rabaa_pending_kind) n = sizeof rabaa_pending_kind - 1;
  memcpy(rabaa_pending_kind, k, n);
  rabaa_pending_kind[n] = 0;
}

static void rabaa_kind_reset(void) {
  memcpy(rabaa_pending_kind, "error", 6);
}

static void rabaa_raise(const char* msg) {
  rabaa_raise_full(msg, 0, 0);
}

/* عمق الاستدعاء: نفس حد المفسّر (RABAA_MAX_DEPTH، الافتراضي 5000). */
static int rabaa_call_depth = 0;
static int rabaa_max_depth = 5000;

static void rabaa_enter(void) {
  if (rabaa_call_depth >= rabaa_max_depth) {
    char m[200], want[220], fix[260];
    snprintf(m, sizeof m,
             "عمق الاستدعاء عدّى الحد (%d استدعاء متداخل).", rabaa_max_depth);
    snprintf(want, sizeof want,
             "استدعاء أعمق من %d، أو دالة بتنادي نفسها بلا نهاية",
             rabaa_max_depth);
    snprintf(fix, sizeof fix,
             "لو الدالة بتنادي نفسها: اتأكد إن الحالة الأساسية (base case) "
             "موجودة. لو العمق حقيقي: ارفع الحد بـ RABAA_MAX_DEPTH=10000.");
    rabaa_raise_full(m, want, fix);
  }
  rabaa_call_depth++;
}

static void rabaa_leave(void) {
  if (rabaa_call_depth > 0) rabaa_call_depth--;
}

static void rabaa_depth_init(void) {
  const char* want = getenv("RABAA_MAX_DEPTH");
  if (want && want[0]) {
    int v = atoi(want);
    if (v > 0) rabaa_max_depth = v;
  }
}

/* عدّاد الخطوات: حماية من الحلقة اللانهائية، بنفس رسالة المفسّر. */
static long rabaa_steps = 0;
static long rabaa_max_steps = 2000000;
static int rabaa_loop_line = 0;

static void rabaa_tick(void) {
  if (++rabaa_steps <= rabaa_max_steps) return;
  fprintf(stderr, "خطأ وقت التنفيذ — السطر %d:\n", rabaa_line);
  if (rabaa_line >= 1 && rabaa_line <= rabaa_source_count)
    fprintf(stderr, "    %s\n", rabaa_source[rabaa_line - 1]);
  fprintf(stderr,
          "المشكلة: البرنامج عدّى الحد الأقصى (%ld لفة) ووقف.", rabaa_max_steps);
  if (rabaa_loop_line > 0)
    fprintf(stderr, " التكرار اللي بدأ في السطر %d.", rabaa_loop_line);
  fprintf(stderr, "\n");
  fprintf(stderr, "المتوقع: برنامج بينتهي، أو عدد لفات أقل من %ld\n",
          rabaa_max_steps);
  fprintf(stderr,
          "الإصلاح: راجع شرط التكرار: يمكن ما بيوقفش. تقدر ترفع الحد "
          "بـ RABAA_MAX_STEPS=5000000.\n");
  exit(1);
}

#define RABAA_STATIC_REFS 1000000000L

/* تصريحات مسبقة: الدوال دي مستخدمة قبل تعريفها */
static int list_pos(List* l, Value index, const char* what);
static int text_pos(const char* s, Value index, const char* what);
static int utf8_len(const char* s);
static int utf8_offset(const char* s, int char_index);
static unsigned int utf8_decode(const char* s, int* size);
static char* utf8_encode(unsigned int cp, int* len);
static void map_free(Map* m);

static char* text_alloc(size_t n) {
  Header* h = (Header*)malloc(sizeof(Header) + n + 1);
  if (!h) rabaa_raise("نفدت الذاكرة");
  h->refs = 1;
  char* s = (char*)(h + 1);
  s[n] = 0;
  return s;
}

static void text_retain(char* s) {
  Header* h = ((Header*)s) - 1;
  if (h->refs < RABAA_STATIC_REFS) h->refs++;
}

static void text_release(char* s) {
#ifdef RABAA_NO_FREE
  (void)s;
  return;
#else
  Header* h = ((Header*)s) - 1;
  if (h->refs < RABAA_STATIC_REFS && --h->refs == 0) free(h);
#endif
}

static Value v_num(double x) { Value v; memset(&v, 0, sizeof v); v.type = V_NUM; v.num = x; return v; }
static Value v_int(long long i) { Value v; memset(&v, 0, sizeof v); v.type = V_NUM;
                                 v.is_int = 1; v.inum = i; v.num = (double)i; return v; }
static Value v_truth(int b) { Value v; memset(&v, 0, sizeof v); v.type = V_TRUTH; v.truth = b ? 1 : 0; return v; }
static Value v_nothing(void) { Value v; memset(&v, 0, sizeof v); v.type = V_NOTHING; return v; }

static Value v_text_owned(char* s) {
  Value v; memset(&v, 0, sizeof v); v.type = V_TEXT; v.text = s; return v;
}

static Value v_text(const char* s) {
  size_t n = strlen(s);
  char* p = text_alloc(n);
  memcpy(p, s, n);
  return v_text_owned(p);
}

static List* list_new(void) {
  List* l = (List*)malloc(sizeof(List));
  if (!l) rabaa_raise("نفدت الذاكرة");
  l->items = 0; l->len = 0; l->cap = 0; l->refs = 1;
  return l;
}

static Value v_list(void) {
  Value v; memset(&v, 0, sizeof v); v.type = V_LIST; v.list = list_new(); return v;
}

static void rabaa_release(Value v);
static Value rabaa_retain(Value v);

static void list_free(List* l) {
  for (int i = 0; i < l->len; i++) rabaa_release(l->items[i]);
  free(l->items);
  free(l);
}

static Value rabaa_retain(Value v) {
  if (v.type == V_TEXT) text_retain(v.text);
  else if (v.type == V_LIST) v.list->refs++;
  else if (v.type == V_MAP) v.map->refs++;
  return v;
}

static void rabaa_release(Value v) {
#ifdef RABAA_NO_FREE
  (void)v;
  return;
#else
  if (v.type == V_TEXT) text_release(v.text);
  else if (v.type == V_LIST) {
    if (--v.list->refs == 0) list_free(v.list);
  } else if (v.type == V_MAP) {
    if (--v.map->refs == 0) map_free(v.map);
  }
#endif
}

static void list_push(List* l, Value item) {
  if (l->len == l->cap) {
    int nc = l->cap ? l->cap * 2 : 8;
    Value* ni = (Value*)realloc(l->items, sizeof(Value) * (size_t)nc);
    if (!ni) rabaa_raise("نفدت الذاكرة");
    l->items = ni; l->cap = nc;
  }
  l->items[l->len++] = item;   /* القائمة بتملك العنصر */
}

static Value list_get(List* l, int i) {
  if (i < 0 || i >= l->len) {
    char m[160];
    char expected[64];
    snprintf(m, sizeof m, "الموضع %d بره القائمة اللي طولها %d.", i, l->len);
    snprintf(expected, sizeof expected, "موضع من %d إلى %d", -l->len,
             l->len - 1);
    rabaa_kind("index");
    rabaa_raise_full(m, expected, "راجع الموضع أو طول القائمة.");
  }
  return l->items[i];          /* مستعار: اللي بياخده لازم يعمل retain */
}

/* ---- القاموس (map) ----
   مصفوفة عناصر: المفاتيح وقيمها بترتيب الإدخال (زي قاموس بايثون في المفسّر)،
   ومعاها فهرس تجزئة: buckets فيها فهارس الخانات، و next سلسلة التصادم.
   الحذف بيعلّم الخانة ميتة ويفصلها من السلسلة (O(1) غير السلسلة)، والضغط
   بيحصل وقت الإضافة. المفتاح مملوك للقاموس (نص بعدّاد مراجع)، والقيمة كمان. */

static Map* map_new(void) {
  Map* m = (Map*)malloc(sizeof(Map));
  if (!m) rabaa_raise("نفدت الذاكرة");
  m->keys = 0; m->vals = 0; m->dead = 0; m->next = 0; m->buckets = 0;
  m->len = 0; m->used = 0; m->cap = 0; m->dead_count = 0;
  m->bucket_count = 0; m->refs = 1;
  /* قاموس عادي مش سجل: من غير اسم نوع. من غير السطر ده الذاكرة بتفضل
     فيها قمامة، والطباعة بتفتكرها اسم نوع وتقرا مؤشر عشوائي — على لينكس
     الصفحة الجديدة بتبقى أصفار فالغلط بيستخبى، وعلى ويندوز البرنامج بيقع
     (0xC0000005). */
  m->type_name = 0;
  return m;
}

static Value v_map(void) {
  Value v; memset(&v, 0, sizeof v); v.type = V_MAP; v.map = map_new(); return v;
}

static void map_free(Map* m) {
  for (int i = 0; i < m->used; i++) {
    if (m->dead[i]) continue;
    text_release(m->keys[i]);
    rabaa_release(m->vals[i]);
  }
  free(m->keys);
  free(m->vals);
  free(m->dead);
  free(m->next);
  free(m->buckets);
  free(m);
}

/* تجزئة FNV-1a على بايتات المفتاح */
static unsigned int map_hash(const char* s) {
  unsigned int h = 2166136261u;
  for (const unsigned char* p = (const unsigned char*)s; *p; p++) {
    h ^= (unsigned int)*p;
    h *= 16777619u;
  }
  return h;
}

/* بتبني فهرس التجزئة من الأول للخانات الحية؛ عدد الدلاء أس ٢ */
static void map_rehash(Map* m, int buckets) {
  if (buckets < 8) buckets = 8;
  int* table = (int*)malloc(sizeof(int) * (size_t)buckets);
  if (!table) rabaa_raise("نفدت الذاكرة");
  for (int i = 0; i < buckets; i++) table[i] = -1;
  free(m->buckets);
  m->buckets = table;
  m->bucket_count = buckets;
  for (int i = 0; i < m->used; i++) {
    if (m->dead[i]) continue;
    unsigned int h = map_hash(m->keys[i]) & (unsigned int)(buckets - 1);
    m->next[i] = m->buckets[h];
    m->buckets[h] = i;
  }
}

static int map_find(Map* m, const char* key) {
  if (m->bucket_count == 0) return -1;
  unsigned int h = map_hash(key) & (unsigned int)(m->bucket_count - 1);
  for (int i = m->buckets[h]; i >= 0; i = m->next[i])
    if (strcmp(m->keys[i], key) == 0) return i;
  return -1;
}

/* ضغط: بنشيل الخانات الميتة وبنسيب ترتيب الحي زي ما هو */
static void map_compact(Map* m) {
  int w = 0;
  for (int i = 0; i < m->used; i++) {
    if (m->dead[i]) continue;
    if (w != i) {
      m->keys[w] = m->keys[i];
      m->vals[w] = m->vals[i];
    }
    m->dead[w] = 0;
    w++;
  }
  m->used = w;
  m->len = w;
  m->dead_count = 0;
  if (m->bucket_count) map_rehash(m, m->bucket_count);
}

static void map_set(Map* m, char* key, Value val) {   /* بتتملّك المفتاح والقيمة */
  int i = map_find(m, key);
  if (i >= 0) {
    rabaa_release(m->vals[i]);
    m->vals[i] = val;
    text_release(key);
    return;
  }
  if (m->dead_count > 8 && m->dead_count * 2 > m->used) map_compact(m);
  if (m->used == m->cap) {
    int nc = m->cap ? m->cap * 2 : 8;
    char** nk = (char**)realloc(m->keys, sizeof(char*) * (size_t)nc);
    if (!nk) rabaa_raise("نفدت الذاكرة");
    m->keys = nk;
    Value* nv = (Value*)realloc(m->vals, sizeof(Value) * (size_t)nc);
    if (!nv) rabaa_raise("نفدت الذاكرة");
    m->vals = nv;
    unsigned char* nd = (unsigned char*)realloc(m->dead, (size_t)nc);
    if (!nd) rabaa_raise("نفدت الذاكرة");
    m->dead = nd;
    int* nn = (int*)realloc(m->next, sizeof(int) * (size_t)nc);
    if (!nn) rabaa_raise("نفدت الذاكرة");
    m->next = nn;
    m->cap = nc;
  }
  if (m->len + 1 > m->bucket_count)
    map_rehash(m, m->bucket_count ? m->bucket_count * 2 : 8);
  unsigned int h = map_hash(key) & (unsigned int)(m->bucket_count - 1);
  int slot = m->used;
  m->keys[slot] = key;
  m->vals[slot] = val;
  m->dead[slot] = 0;
  m->next[slot] = m->buckets[h];
  m->buckets[h] = slot;
  m->used++;
  m->len++;
}

/* بتشيل الخانة الحية i وبترجّع قيمتها (الملكية لللي بياخدها).
   التكلفة: طول سلسلة التصادم بس، من غير زحزحة. */
static Value map_take_at(Map* m, int i) {
  Value out = m->vals[i];
  unsigned int h = map_hash(m->keys[i]) & (unsigned int)(m->bucket_count - 1);
  int* link = &m->buckets[h];
  while (*link != i) link = &m->next[*link];
  *link = m->next[i];
  text_release(m->keys[i]);
  m->dead[i] = 1;
  m->len--;
  m->dead_count++;
  return out;
}

static const char* rabaa_type_name(Value v) {
  switch (v.type) {
    case V_NUM: return "number";
    case V_TEXT: return "text";
    case V_TRUTH: return "truth";
    case V_LIST: return "list";
    case V_MAP: return "map";
    default: return "nothing";
  }
}

/* مفتاح القاموس لازم نص؛ وبترفع خطأ اللغة لو مش نص. */
static void map_key_ok(Value key) {
  if (key.type == V_TEXT) return;
  char m[300];
  snprintf(m, sizeof m, "مفتاح القاموس لازم يكون نصًا، ووجدت %s.",
           rabaa_type_name(key));
  rabaa_raise_full(m, "نص مثل \"ali\"", "حوّل المفتاح الأول: call text with key?");
}

static void record_missing(Map* m, const char* key, const char* name);

static void map_missing(const char* key, const char* name, int len) {
  char m[1024], fix[1024];
  snprintf(m, sizeof m,
           "المفتاح «%s» مش موجود في قاموس «%s» اللي فيه %d مفتاح.", key, name,
           len);
  snprintf(fix, sizeof fix,
           "اتأكد الأول: \"%s\" in %s?، أو اكتبه: set <قيمة> at \"%s\" in %s?",
           key, name, key, name);
  rabaa_kind("key");
  rabaa_raise_full(m, "مفتاح موجود جوه القاموس", fix);
}

/* نفس الرسالة، لكن لسجل: بتقول اسم النوع والحقول المسموحة. */
static void record_missing(Map* m, const char* key, const char* name) {
  char fields[512];
  size_t at = 0;
  fields[0] = 0;
  for (int i = 0; i < m->used && at < sizeof fields - 1; i++) {
    if (m->dead[i]) continue;
    int wrote = snprintf(fields + at, sizeof fields - at, "%s%s",
                         at ? ", " : "", m->keys[i]);
    if (wrote > 0) at += (size_t)wrote;
  }
  char msg[1024];
  snprintf(msg, sizeof msg,
           "الحقل «%s» مش موجود في النوع «%s». الحقول: %s.", key, m->type_name,
           fields);
  char fix[512];
  snprintf(fix, sizeof fix, "اقرأ حقل موجود: take \"name\" from %s?", name);
  rabaa_raise_full(msg, "حقل من حقول النوع", fix);
}

static Value rabaa_map_of(int n, const char** keys, Value* vals);

/* سجل: قاموس بحقول ثابتة واسم نوع (student{name: …}) */
static Value rabaa_record_of(int n, const char* type_name,
                             const char** keys, Value* vals) {
  Value v = rabaa_map_of(n, keys, vals);
  v.map->type_name = type_name;
  return v;
}

/* قيمة الخطأ اللي catch بيستقبلها: {kind, message, line}. */
static Value rabaa_error_value(void) {
  const char* keys[3] = {"kind", "message", "line"};
  Value vals[3];
  vals[0] = v_text(rabaa_error_kind);
  vals[1] = v_text(rabaa_error);
  vals[2] = v_int(rabaa_line);
  return rabaa_record_of(3, "error", keys, vals);
}

static Value rabaa_map_of(int n, const char** keys, Value* vals) {
  Value v = v_map();
  for (int i = 0; i < n; i++) {
    size_t k = strlen(keys[i]);
    char* kk = text_alloc(k);
    memcpy(kk, keys[i], k);
    map_set(v.map, kk, vals[i]);
  }
  return v;
}

static Value rabaa_keys(Value m) {
  if (m.type != V_MAP) {
    char msg[300];
    snprintf(msg, sizeof msg, "keys بتحتاج قاموسًا، ووجدت %s.",
             rabaa_type_name(m));
    rabaa_release(m);
    rabaa_raise_full(msg, "قاموس مثل ages?", "مثال: call keys with ages?");
  }
  Value v = v_list();
  for (int i = 0; i < m.map->used; i++) {
    if (m.map->dead[i]) continue;
    size_t n = strlen(m.map->keys[i]);
    char* k = text_alloc(n);
    memcpy(k, m.map->keys[i], n);
    list_push(v.list, v_text_owned(k));
  }
  rabaa_release(m);
  return v;
}

static int is_integral(double x) { return x == floor(x) && fabs(x) < 1e15; }

/* نص الرقم — نفس قاعدة المفسّر بالحرف (number_text في lang.py). */
static void num_text(Value v, char* buf, size_t n) {
  if (v.is_int) { snprintf(buf, n, "%lld", v.inum); return; }
  double x = v.num;
  if (isnan(x)) { snprintf(buf, n, "nan"); return; }
  if (isinf(x)) { if (x > 0) snprintf(buf, n, "inf"); else snprintf(buf, n, "-inf"); return; }
  if (x == trunc(x) && fabs(x) <= 1e15) { snprintf(buf, n, "%.0f", x); return; }
  snprintf(buf, n, "%.15g", x);
}

static void fmt_into(Value v, char** p, char* end);

static void fmt_put(char** p, char* end, const char* s) {
  while (*s && *p < end) *(*p)++ = *s++;
}

/* مكدّس الآباء وقت الطباعة: لو القيمة فيها نفسها بنطبع «...» بدل ما نلف
   بلا نهاية، زي المفسّر بالظبط. */
static Value fmt_ancestors[128];
static int fmt_depth = 0;

static void fmt_into(Value v, char** p, char* end) {
  char tmp[64];
  if (fmt_depth >= 100) {
    fmt_put(p, end, "...");
    return;
  }
  switch (v.type) {
    case V_NUM:
      num_text(v, tmp, sizeof tmp);
      fmt_put(p, end, tmp);
      break;
    case V_TEXT:
      fmt_put(p, end, v.text);
      break;
    case V_TRUTH:
      fmt_put(p, end, v.truth ? "true" : "false");
      break;
    case V_LIST: {
      for (int i = 0; i < fmt_depth; i++)
        if (fmt_ancestors[i].type == V_LIST &&
            fmt_ancestors[i].list == v.list) {
          fmt_put(p, end, "...");
          return;
        }
      fmt_ancestors[fmt_depth++] = v;
      fmt_put(p, end, "[");
      for (int i = 0; i < v.list->len; i++) {
        if (i) fmt_put(p, end, ", ");
        fmt_into(v.list->items[i], p, end);
      }
      fmt_put(p, end, "]");
      fmt_depth--;
      break;
    }
    case V_MAP: {
      for (int i = 0; i < fmt_depth; i++)
        if (fmt_ancestors[i].type == V_MAP && fmt_ancestors[i].map == v.map) {
          fmt_put(p, end, "...");
          return;
        }
      fmt_ancestors[fmt_depth++] = v;
      int shown = 0;
      int record = v.map->type_name != 0;
      if (record) fmt_put(p, end, v.map->type_name);
      fmt_put(p, end, "{");
      for (int i = 0; i < v.map->used; i++) {
        if (v.map->dead[i]) continue;
        if (shown) fmt_put(p, end, ", ");
        shown++;
        if (record) {
          fmt_put(p, end, v.map->keys[i]);
          fmt_put(p, end, ": ");
          fmt_into(v.map->vals[i], p, end);
          continue;
        }
        fmt_put(p, end, "\"");
        for (const char* k = v.map->keys[i]; *k; k++) {
          if (*k == '"') {
            fmt_put(p, end, "\\\"");
          } else {
            char one[2];
            one[0] = *k;
            one[1] = 0;
            fmt_put(p, end, one);
          }
        }
        fmt_put(p, end, "\": ");
        fmt_into(v.map->vals[i], p, end);
      }
      fmt_put(p, end, "}");
      fmt_depth--;
      break;
    }
    default:
      fmt_put(p, end, "لا شيء");
  }
}

static char* rabaa_to_text(Value v) {
  /* نص أطول من المخزن المؤقت كان بيتقطع بصمت عند 64KB. بنكبر ونعيد
     المحاولة لحد ما القيمة كلها تدخل. */
  size_t cap = 1024;
  for (;;) {
    char* buf = (char*)malloc(cap);
    if (!buf) rabaa_raise("نفدت الذاكرة");
    char* p = buf;
    char* end = buf + cap - 1;
    fmt_depth = 0;
    fmt_into(v, &p, end);
    if (p < end) {
      *p = 0;
      size_t n = strlen(buf);
      char* out = text_alloc(n);
      memcpy(out, buf, n);
      free(buf);
      return out;
    }
    free(buf);
    if (cap > ((size_t)64 << 20)) rabaa_raise("النص أكبر من إنه يتحوّل.");
    cap *= 4;
  }
}

static void rabaa_print(Value v) {   /* بتستهلك القيمة */
  char* s = rabaa_to_text(v);
  fputs(s, stdout);
  putchar('\n');
  text_release(s);
  rabaa_release(v);
}

static double num_of(Value v, const char* what) {
  if (v.type != V_NUM) rabaa_raise(what);
  return v.num;
}

/* كل الدوال دي بتستهلك وسائطها وبترجّع قيمة مملوكة */

static Value rabaa_add(Value a, Value b) {
  if (a.type == V_NUM && b.type == V_NUM) {
    Value r;
    long long sum = 0;
    if (a.is_int && b.is_int && !__builtin_add_overflow(a.inum, b.inum, &sum))
      r = v_int(sum);
    else
      r = v_num(a.num + b.num);
    rabaa_release(a); rabaa_release(b);
    return r;
  }
  if (a.type == V_TEXT && b.type == V_TEXT) {
    size_t na = strlen(a.text), nb = strlen(b.text);
    char* s = text_alloc(na + nb);
    memcpy(s, a.text, na);
    memcpy(s + na, b.text, nb);
    rabaa_release(a); rabaa_release(b);
    return v_text_owned(s);
  }
  if (a.type == V_LIST && b.type == V_LIST) {
    Value v = v_list();
    for (int i = 0; i < a.list->len; i++) list_push(v.list, rabaa_retain(a.list->items[i]));
    for (int i = 0; i < b.list->len; i++) list_push(v.list, rabaa_retain(b.list->items[i]));
    rabaa_release(a); rabaa_release(b);
    return v;
  }
  rabaa_raise_full("الجمع + محتاج رقمين أو نصين أو قائمتين من نفس النوع",
                   "قيمتين من نفس النوع", "حوّل القيمة: call text with value?");
  return v_nothing();
}

static void rabaa_add_to(Value* target, Value v) {   /* بتستهلك v */
  if (target->type == V_LIST) { list_push(target->list, v); return; }
  Value r = rabaa_add(rabaa_retain(*target), v);
  rabaa_release(*target);
  *target = r;
}

static Value rabaa_arith(int op, Value a, Value b) {
  double x = num_of(a, "العملية بتحتاج رقمين");
  double y = num_of(b, "العملية بتحتاج رقمين");
  int both_int = a.is_int && b.is_int;
  long long ia = a.inum, ib = b.inum, r = 0;
  rabaa_release(a); rabaa_release(b);
  if (both_int && (op == 1 || op == 2)) {
    int over = (op == 1) ? __builtin_sub_overflow(ia, ib, &r)
                         : __builtin_mul_overflow(ia, ib, &r);
    if (!over) return v_int(r);
    return v_num(op == 1 ? x - y : x * y);
  }
  switch (op) {
    case 0: return v_num(x + y);
    case 1: return v_num(x - y);
    case 2: return v_num(x * y);
    case 3:
      if (y == 0) {
        rabaa_kind("math");
        rabaa_raise_full("قسمة على صفر.", "مقام مش صفر",
                         "اتأكد إن المقام مش 0 قبل القسمة.");
      }
      return v_num(x / y);
    default:
      if (y == 0) {
        rabaa_kind("math");
        rabaa_raise_full("باقي القسمة على صفر.", "مقام مش صفر",
                         "اتأكد إن المقام مش 0.");
      }
      /* باقي بايثون: إشارة الناتج زي إشارة المقام، مش زي C. */
      if (both_int) {
        long long r = ia % ib;
        if (r != 0 && ((r < 0) != (ib < 0))) r += ib;
        return v_int(r);
      }
      double r = fmod(x, y);
      if (r != 0 && ((r < 0) != (y < 0))) r += y;
      return v_num(r);
  }
}

static Value rabaa_neg(Value v) {
  double x = num_of(v, "السالب - بيشتغل على أرقام بس");
  int was_int = v.is_int;
  long long i = v.inum;
  rabaa_release(v);
  if (was_int && i != (-9223372036854775807LL - 1)) return v_int(-i);
  return v_num(-x);
}

static int rabaa_truth(Value v) {   /* بتستهلك القيمة */
  if (v.type != V_TRUTH) {
    rabaa_release(v);
    rabaa_raise_full("الشرط محتاج قيمة truth",
                     "مقارنة مثل count? > 5 أو flag?",
                     "اكتب الشرط كمقارنة، مثال: count? > 5");
  }
  int b = v.truth;
  rabaa_release(v);
  return b;
}

/* مقارنة تكرارية بمكدّس على الكومة: العمق مهما كبر مش بيستهلك مكدّس
   البرنامج (ويندوز عنده 1MB بس)، والقوائم اللي بتشاور على نفسها بتتقارن
   من غير لف بلا نهاية: الزوج اللي بنقارنه وموجود فوق في المكدّس بيتعدّى،
   وده نفس اللي المفسّر بيعمله. */
typedef struct EqPair { Value a; Value b; } EqPair;

static void eq_push(EqPair** st, int* len, int* cap, Value a, Value b) {
  if (*len == *cap) {
    int ncap = *cap ? *cap * 2 : 16;
    EqPair* grown = (EqPair*)realloc(*st, (size_t)ncap * sizeof(EqPair));
    if (!grown) rabaa_raise("نفدت الذاكرة");
    *st = grown;
    *cap = ncap;
  }
  (*st)[*len].a = a;
  (*st)[*len].b = b;
  (*len)++;
}

static int eq_seen(EqPair* st, int len, Value a, Value b) {
  for (int i = 0; i < len; i++)
    if (st[i].a.list == a.list && st[i].b.list == b.list) return 1;
  return 0;
}

static int values_equal(Value a, Value b) {
  EqPair* st = 0;
  int len = 0, cap = 0;
  int same = 1;
  eq_push(&st, &len, &cap, a, b);
  while (len > 0) {
    EqPair pr = st[--len];
    if (pr.a.type != pr.b.type) { same = 0; break; }
    switch (pr.a.type) {
      case V_NUM:
        same = (pr.a.is_int && pr.b.is_int) ? (pr.a.inum == pr.b.inum)
                                            : (pr.a.num == pr.b.num);
        break;
      case V_TEXT: same = strcmp(pr.a.text, pr.b.text) == 0; break;
      case V_TRUTH: same = pr.a.truth == pr.b.truth; break;
      case V_NOTHING: same = 1; break;
      case V_MAP: {
        Map* x = pr.a.map;
        Map* y = pr.b.map;
        if (x == y) { same = 1; break; }
        if (x->len != y->len) { same = 0; break; }
        if (eq_seen(st, len, pr.a, pr.b)) { same = 1; break; }
        for (int i = 0; i < x->used && same; i++) {
          if (x->dead[i]) continue;
          int j = map_find(y, x->keys[i]);
          if (j < 0) { same = 0; break; }
          eq_push(&st, &len, &cap, x->vals[i], y->vals[j]);
        }
        break;
      }
      default: {
        List* x = pr.a.list;
        List* y = pr.b.list;
        if (x == y) { same = 1; break; }
        if (x->len != y->len) { same = 0; break; }
        if (eq_seen(st, len, pr.a, pr.b)) { same = 1; break; }
        for (int i = 0; i < x->len; i++)
          eq_push(&st, &len, &cap, x->items[i], y->items[i]);
        break;
      }
    }
    if (!same) break;
  }
  free(st);
  return same;
}

static Value rabaa_cmp(int op, Value a, Value b) {
  int eq = values_equal(a, b);
  int result = 0;
  if (op == 0) result = eq;
  else if (op == 1) result = !eq;
  else if (a.type == V_NUM && b.type == V_NUM) {
    int c;
    if (a.is_int && b.is_int)
      c = (a.inum < b.inum) ? -1 : (a.inum > b.inum ? 1 : 0);
    else
      c = (a.num < b.num) ? -1 : (a.num > b.num ? 1 : 0);
    switch (op) {
      case 2: result = c < 0; break;
      case 3: result = c > 0; break;
      case 4: result = c <= 0; break;
      default: result = c >= 0; break;
    }
  } else if (a.type == V_TEXT && b.type == V_TEXT) {
    int c = strcmp(a.text, b.text);
    switch (op) {
      case 2: result = c < 0; break;
      case 3: result = c > 0; break;
      case 4: result = c <= 0; break;
      default: result = c >= 0; break;
    }
  } else {
    rabaa_release(a); rabaa_release(b);
    rabaa_raise_full("المقارنة بتحتاج قيمتين من نفس النوع (رقم أو نص).",
                     "رقمين أو نصين", "تأكد إن الطرفين من نفس النوع.");
  }
  rabaa_release(a); rabaa_release(b);
  return v_truth(result);
}

static int utf8_len(const char* s) {
  int n = 0;
  for (const unsigned char* p = (const unsigned char*)s; *p; p++)
    if ((*p & 0xC0) != 0x80) n++;
  return n;
}

static Value rabaa_in(Value a, Value b) {
  int found = 0;
  if (b.type == V_LIST) {
    for (int i = 0; i < b.list->len && !found; i++)
      if (values_equal(a, b.list->items[i])) found = 1;
  } else if (b.type == V_MAP) {
    if (a.type != V_TEXT) {
      rabaa_release(a); rabaa_release(b);
      map_key_ok(a);
    }
    found = map_find(b.map, a.text) >= 0;
  } else if (b.type == V_TEXT && a.type == V_TEXT) {
    found = strstr(b.text, a.text) != 0;
  } else {
    rabaa_release(a); rabaa_release(b);
    rabaa_raise_full("in بتحتاج قائمة أو نص على اليمين", "قائمة أو نص",
                     "مثال: index? in numbers?");
  }
  rabaa_release(a); rabaa_release(b);
  return v_truth(found);
}

/* وسايط البرنامج: rabaa prog a b → ["a", "b"] */
static int rabaa_argc = 0;
static char** rabaa_argv = 0;

static Value rabaa_args(void) {
  Value v = v_list();
  for (int i = 0; i < rabaa_argc; i++) list_push(v.list, v_text(rabaa_argv[i]));
  return v;
}

/* call exit with N — بيوقف البرنامج بكود اختاره */
static Value rabaa_exit_prog(Value v) {
  if (v.type != V_NUM) {
    rabaa_release(v);
    rabaa_raise_full("exit بتحتاج رقمًا صحيحًا للخروج.",
                     "رقم صحيح زي 0 أو 2", "مثال: call exit with 2");
  }
  long long code = v.is_int ? v.inum : (long long)v.num;
  rabaa_release(v);
  fflush(stdout);
  exit((int)code);
  return v_nothing();
}

/* call check with cond and "message" — تأكيد: بيقف بخطأ لو الشرط false،
   وبيعدّ التأكيدات اللي نجحت. */
static int rabaa_checks = 0;

static Value rabaa_check(Value cond, Value msg) {
  if (cond.type != V_TRUTH) {
    rabaa_release(cond);
    rabaa_release(msg);
    rabaa_raise_full("check بتحتاج شرطًا (truth).", "مقارنة مثل x? == 3",
                     "مثال: call check with (x? == 3) and \"x لازم 3\"");
  }
  if (msg.type != V_TEXT) {
    rabaa_release(cond);
    rabaa_release(msg);
    rabaa_raise_full("check بتحتاج رسالة نصية.", "نص",
                     "مثال: call check with (x? == 3) and \"x لازم 3\"");
  }
  if (!cond.truth) {
    char m[1024];
    snprintf(m, sizeof m, "تأكيد فشل: %s", msg.text);
    rabaa_release(cond);
    rabaa_release(msg);
    rabaa_kind("check");
    rabaa_raise_full(m, "شرط صح", "راجع القيمة اللي بتتأكد منها.");
  }
  rabaa_checks++;
  rabaa_release(cond);
  rabaa_release(msg);
  return v_nothing();
}

/* call write_stderr with "..." — كتابة على stderr */
static Value rabaa_write_stderr(Value v) {
  if (v.type != V_TEXT) {
    rabaa_release(v);
    rabaa_raise_full("write_stderr بتحتاج نصًا.", "نص",
                     "مثال: call write_stderr with \"تنبيه\"");
  }
  fputs(v.text, stderr);
  fflush(stderr);
  rabaa_release(v);
  return v_truth(1);
}

static void num_arg_check(Value v, const char* what, const char* fix);

static Value rabaa_sqrt(Value v) {
  num_arg_check(v, "sqrt", "مثال: call sqrt with 16");
  double x = v.num;
  rabaa_release(v);
  if (x < 0)
    rabaa_raise_full("sqrt بتحتاج رقمًا غير سالب.", "رقم >= 0",
                     "اتأكد إن القيمة مش سالبة قبل sqrt.");
  double r = sqrt(x);
  if (r == trunc(r) && fabs(r) <= 1e15) return v_int((long long)r);
  return v_num(r);
}

static Value rabaa_pow(Value a, Value b) {
  double x = num_of(a, "pow بتحتاج رقمين");
  double y = num_of(b, "pow بتحتاج رقمين");
  int both_int = a.is_int && b.is_int;
  long long ia = a.inum, ib = b.inum;
  rabaa_release(a); rabaa_release(b);
  if (both_int && ib >= 0) {
    long long acc = 1;
    int over = 0;
    for (long long i = 0; i < ib && !over; i++)
      over = __builtin_mul_overflow(acc, ia, &acc);
    if (!over) return v_int(acc);
  }
  return v_num(pow(x, y));
}

static Value rabaa_sum(Value v) {
  if (v.type != V_LIST) {
    rabaa_release(v);
    rabaa_raise_full("sum بتحتاج قائمة أرقام.", "قائمة أرقام",
                     "مثال: call sum with numbers?");
  }
  int all_int = 1, over = 0;
  long long isum = 0;
  double dsum = 0;
  for (int i = 0; i < v.list->len; i++) {
    Value item = v.list->items[i];
    if (item.type != V_NUM) {
      rabaa_release(v);
      rabaa_raise_full("sum بتحتاج قائمة أرقام، وفيه عنصر مش رقم.",
                       "قائمة أرقام", "شيل العنصر اللي مش رقم أو حوّله.");
    }
    dsum += item.num;
    if (item.is_int && !over)
      over = __builtin_add_overflow(isum, item.inum, &isum);
    else
      all_int = 0;
  }
  rabaa_release(v);
  if (all_int && !over) return v_int(isum);
  return v_num(dsum);
}

static Value rabaa_slice(Value v, Value start, Value count) {
  if (v.type != V_LIST) {
    rabaa_release(v); rabaa_release(start); rabaa_release(count);
    rabaa_raise_full("slice بتحتاج قائمة.", "قائمة",
                     "مثال: call slice with items? and 0 and 3");
  }
  if (!start.is_int || !count.is_int) {
    rabaa_release(v); rabaa_release(start); rabaa_release(count);
    rabaa_raise_full("slice محتاجة أرقامًا صحيحة للبداية والعدد.",
                     "رقم صحيح", "مثال: call slice with items? and 0 and 3");
  }
  long long from = start.inum, take = count.inum;
  long long len = v.list->len;
  rabaa_release(start); rabaa_release(count);
  if (from < 0 || take < 0 || from + take > len) {
    char m[300];
    snprintf(m, sizeof m,
             "slice بره حدود القائمة (البداية %lld والعدد %lld والطول %lld).",
             from, take, len);
    rabaa_release(v);
    rabaa_raise_full(m, "بداية وعدد جوه القائمة",
                     "اتأكد إن البداية + العدد <= الطول.");
  }
  Value out = v_list();
  for (long long i = from; i < from + take; i++)
    list_push(out.list, rabaa_retain(v.list->items[i]));
  rabaa_release(v);
  return out;
}

static Value rabaa_sign(Value v) {
  double x = num_of(v, "sign بتحتاج رقمًا");
  rabaa_release(v);
  if (x > 0) return v_int(1);
  if (x < 0) return v_int(-1);
  return v_int(0);
}

static Value rabaa_count(Value v) {
  double n;
  if (v.type == V_LIST) n = (double)v.list->len;
  else if (v.type == V_TEXT) n = (double)utf8_len(v.text);
  else if (v.type == V_MAP) n = (double)v.map->len;
  else {
    rabaa_release(v);
    rabaa_raise_full("count بتحتاج قائمة أو نص", "قائمة أو نص",
                     "مثال: call count with numbers?");
  }
  rabaa_release(v);
  return v_int((long long)n);
}

static Value rabaa_to_number(Value v) {
  if (v.type == V_NUM) return v;
  if (v.type == V_TEXT) {
    char* endp = 0;
    double d = strtod(v.text, &endp);
    int bad = (endp == v.text);
    /* نص بيوصف عددًا صحيحًا (من غير . أو e) بيرجع صحيح ٦٤ بت، زي المفسّر. */
    int integral = !bad;
    for (const char* q = v.text; integral && q < endp; q++) {
      if (*q == '.' || *q == 'e' || *q == 'E') integral = 0;
    }
    long long li = 0;
    if (integral) {
      errno = 0;
      char* lend = 0;
      li = strtoll(v.text, &lend, 10);
      if (errno == ERANGE || lend != endp) integral = 0;
    }
    rabaa_release(v);
    if (bad) rabaa_raise_full("النص ده مش رقم", "نص فيه رقم",
                              "مثال: call number with \"42\"");
    if (integral) return v_int(li);
    return v_num(d);
  }
  rabaa_release(v);
  rabaa_raise_full("number بتحتاج رقم أو نص", "رقم أو نص",
                   "مثال: call number with \"42\"");
  return v_num(0);
}

static Value rabaa_text_of(Value v) {   /* text(value) */
  char* s = rabaa_to_text(v);
  rabaa_release(v);
  return v_text_owned(s);
}

static Value rabaa_list_of(int n, Value* items) {
  Value v = v_list();
  for (int i = 0; i < n; i++) list_push(v.list, items[i]);
  return v;
}

static Value rabaa_range(Value a, Value b) {
  double x = num_of(a, "المدى بيشتغل على أرقام");
  double y = num_of(b, "المدى بيشتغل على أرقام");
  rabaa_release(a); rabaa_release(b);
  Value v = v_list();
  for (long long i = (long long)x; i <= (long long)y; i++)
    list_push(v.list, v_int(i));
  return v;
}

static Value rabaa_take(Value index, Value seq, const char* name) {
  if (seq.type == V_LIST) {
    int i = list_pos(seq.list, index, "الموضع");
    Value out = rabaa_retain(seq.list->items[i]);
    rabaa_release(index);
    rabaa_release(seq);
    return out;
  }
  if (seq.type == V_TEXT) {
    int i = text_pos(seq.text, index, "الموضع");
    int off = utf8_offset(seq.text, i);
    int n = 0;
    utf8_decode(seq.text + off, &n);
    char* piece = text_alloc((size_t)n);
    memcpy(piece, seq.text + off, (size_t)n);
    piece[n] = 0;
    rabaa_release(index);
    rabaa_release(seq);
    return v_text_owned(piece);
  }
  if (seq.type == V_MAP) {
    map_key_ok(index);
    int i = map_find(seq.map, index.text);
    if (i < 0) {
      if (seq.map->type_name) record_missing(seq.map, index.text, name);
      map_missing(index.text, name, seq.map->len);
    }
    Value out = rabaa_retain(seq.map->vals[i]);
    rabaa_release(index);
    rabaa_release(seq);
    return out;
  }
  rabaa_release(index); rabaa_release(seq);
  rabaa_raise_full("take بتحتاج قائمة أو نصًا أو قاموسًا بعد from",
                   "قائمة أو نص",
                   "مثال: take 0 from numbers? أو take 0 from word?");
  return v_nothing();
}

/* ---- تعديل القوائم في مكانها ---- */

static void rabaa_set_at(Value* target, Value index, Value value,
                         const char* name) {
  (void)name;                  /* الاسم للقاموس: رسالة المفتاح الناقص */
  if (target->type == V_LIST) {
    int i = list_pos(target->list, index, "الموضع");
    rabaa_release(index);
    rabaa_release(target->list->items[i]);
    target->list->items[i] = value;
    return;
  }
  if (target->type == V_MAP) {
    map_key_ok(index);
    map_set(target->map, index.text, value);
    return;
  }
  rabaa_release(index); rabaa_release(value);
  if (target->type == V_TEXT)
    rabaa_raise_full("النص مش بيتعدّل حرف جواه في مكانه.", "قائمة",
                     "ابنِ نصًا جديدًا بـ substring والجمع.");
  rabaa_raise_full("set على عنصر بتحتاج قائمة", "اسم نوعه list",
                   "عرّف المتغير كـ list.");
}

static void rabaa_delete_at(Value* target, Value index, const char* name) {
  (void)name;                  /* الاسم للقاموس: رسالة المفتاح الناقص */
  if (target->type == V_MAP) {
    map_key_ok(index);
    int i = map_find(target->map, index.text);
    if (i < 0) map_missing(index.text, name, target->map->len);
    rabaa_release(map_take_at(target->map, i));
    rabaa_release(index);
    return;
  }
  if (target->type != V_LIST) {
    rabaa_release(index);
    if (target->type == V_TEXT)
      rabaa_raise_full("النص مش بيتعدّل حرف جواه في مكانه.", "قائمة",
                       "ابنِ نصًا جديدًا بـ substring والجمع.");
    rabaa_raise_full("delete بتحتاج قائمة", "اسم نوعه list",
                     "عرّف المتغير كـ list.");
  }
  int i = list_pos(target->list, index, "الموضع");
  rabaa_release(index);
  rabaa_release(target->list->items[i]);
  for (int k = i; k + 1 < target->list->len; k++)
    target->list->items[k] = target->list->items[k + 1];
  target->list->len--;
}

static void rabaa_insert_at(Value* target, Value index, Value value) {
  if (target->type != V_LIST) {
    rabaa_release(index); rabaa_release(value);
    rabaa_raise_full("insert بتحط في قائمة", "اسم نوعه list",
                     "عرّف المتغير كـ list.");
  }
  if (index.type != V_NUM || !is_integral(index.num)) {
    rabaa_release(index); rabaa_release(value);
    rabaa_raise_full("موضع insert لازم يكون رقمًا صحيحًا.",
                     "رقم صحيح مثل 0 أو 2 أو -1",
                     "الموضع من 0، و -1 معناه قبل آخر عنصر.");
  }
  int i = (int)index.num;
  if (i < 0) i += target->list->len;
  if (i < 0 || i > target->list->len) {
    char m[200], expected[64];
    snprintf(m, sizeof m, "الموضع %d بره القائمة اللي طولها %d.",
             (int)index.num, target->list->len);
    snprintf(expected, sizeof expected, "موضع من %d إلى %d",
             -target->list->len, target->list->len);
    rabaa_release(index); rabaa_release(value);
    rabaa_raise_full(m, expected, "آخر موضع بيضيف في آخر القائمة.");
  }
  rabaa_release(index);
  list_push(target->list, value);
  for (int k = target->list->len - 1; k > i; k--)
    target->list->items[k] = target->list->items[k - 1];
  target->list->items[i] = value;
}

static Value rabaa_pop_at(Value* target, Value index, const char* name) {
  if (target->type == V_MAP) {
    map_key_ok(index);
    int i = map_find(target->map, index.text);
    if (i < 0) map_missing(index.text, name, target->map->len);
    Value out = map_take_at(target->map, i);
    rabaa_release(index);
    return out;
  }
  if (target->type != V_LIST) {
    rabaa_release(index);
    if (target->type == V_TEXT)
      rabaa_raise_full("النص مش بيتعدّل حرف جواه في مكانه.", "قائمة",
                       "ابنِ نصًا جديدًا بـ substring والجمع.");
    rabaa_raise_full("pop بتحتاج قائمة أو قاموسًا بعد from", "قائمة",
                     "مثال: pop 0 from numbers?");
  }
  int i = list_pos(target->list, index, "الموضع");
  rabaa_release(index);
  Value out = target->list->items[i];
  for (int k = i; k + 1 < target->list->len; k++)
    target->list->items[k] = target->list->items[k + 1];
  target->list->len--;
  return out;
}

/* ---- دوال النصوص ---- */

static Value rabaa_substring(Value text, Value start, Value end) {
  if (text.type != V_TEXT) {
    rabaa_release(text); rabaa_release(start); rabaa_release(end);
    rabaa_raise_full("substring بتحتاج نصًا أولًا.", "نص",
                     "مثال: call substring with word? and 1 and 3");
  }
  int a = text_pos(text.text, start, "بداية المقطع");
  int b = text_pos(text.text, end, "نهاية المقطع");
  rabaa_release(start); rabaa_release(end);
  if (a > b) {
    char m[200];
    snprintf(m, sizeof m, "بداية المقطع (%d) بعد نهايته (%d).", a, b);
    rabaa_release(text);
    rabaa_raise_full(m, "بداية أصغر من النهاية أو تساويها",
                     "مثال: call substring with word? and 0 and 2");
  }
  int off = utf8_offset(text.text, a);
  int off2 = utf8_offset(text.text, b + 1);
  size_t n = (size_t)(off2 - off);
  char* s = text_alloc(n);
  memcpy(s, text.text + off, n);
  s[n] = 0;
  rabaa_release(text);
  return v_text_owned(s);
}

static Value rabaa_ord(Value text) {
  if (text.type != V_TEXT) {
    rabaa_release(text);
    rabaa_raise_full("ord بتحتاج حرفًا نصيًا.", "نص فيه حرف واحد مثل \"a\"",
                     "مثال: call ord with \"a\"");
  }
  int len = utf8_len(text.text);
  if (len != 1) {
    char m[600];
    snprintf(m, sizeof m, "ord بتحتاج حرف واحد بالظبط، والنص «%s» طوله %d حرف.",
             text.text, len);
    rabaa_release(text);
    rabaa_raise_full(m, "نص طوله حرف واحد",
                     "خُد الحرف الأول الأول: call substring with word? and 0 and 0");
  }
  int n = 0;
  unsigned int cp = utf8_decode(text.text, &n);
  rabaa_release(text);
  return v_int(cp);
}

static Value rabaa_chr(Value num) {
  if (num.type != V_NUM || !is_integral(num.num)) {
    rabaa_release(num);
    rabaa_raise_full("chr بتحتاج رقمًا صحيحًا.", "رقم صحيح مثل 65",
                     "مثال: call chr with 65");
  }
  double d = num.num;
  rabaa_release(num);
  if (d < 0 || d > 0x10FFFF || (d >= 0xD800 && d <= 0xDFFF)) {
    char m[200];
    snprintf(m, sizeof m, "الرقم %d مش حرف في يونيكود.", (int)d);
    rabaa_raise_full(m, "رقم حرف صحيح، مثال: 65 للحرف A",
                     "الأرقام من 0 إلى 1114111، ما عدا 55296–57343");
  }
  int n = 0;
  char* s = utf8_encode((unsigned int)d, &n);
  return v_text_owned(s);
}

/* ---- تحويل الحالة مع UTF-8 ----
   الحروف العربية مفيهاش حالة، فـupper وlower بيسيبوها زي ما هي. المدعوم
   غير اللاتيني الأساسي: Latin-1 واليوناني والسيريلي. الحروف اللي بتتحول
   لحرفين (زي ß → SS) مش مدعومة، لأن طول النص بيتغير. */
static int rabaa_utf8_width(unsigned cp) {
  if (cp < 0x80) return 1;
  if (cp < 0x800) return 2;
  if (cp < 0x10000) return 3;
  return 4;
}

static unsigned rabaa_utf8_at(const char* s, int left) {
  const unsigned char* u = (const unsigned char*)s;
  if (u[0] < 0x80) return u[0];
  int need = 0;
  unsigned cp = 0;
  if ((u[0] & 0xE0) == 0xC0) { need = 1; cp = u[0] & 0x1F; }
  else if ((u[0] & 0xF0) == 0xE0) { need = 2; cp = u[0] & 0x0F; }
  else if ((u[0] & 0xF8) == 0xF0) { need = 3; cp = u[0] & 0x07; }
  else return u[0];                 /* بايت مش UTF-8: سيبها زي ما هي */
  if (need >= left) return u[0];
  for (int k = 1; k <= need; k++) {
    if ((u[k] & 0xC0) != 0x80) return u[0];
    cp = (cp << 6) | (u[k] & 0x3F);
  }
  return cp;
}

static int rabaa_utf8_put(char* out, unsigned cp) {
  if (cp < 0x80) { out[0] = (char)cp; return 1; }
  if (cp < 0x800) {
    out[0] = (char)(0xC0 | (cp >> 6));
    out[1] = (char)(0x80 | (cp & 0x3F));
    return 2;
  }
  if (cp < 0x10000) {
    out[0] = (char)(0xE0 | (cp >> 12));
    out[1] = (char)(0x80 | ((cp >> 6) & 0x3F));
    out[2] = (char)(0x80 | (cp & 0x3F));
    return 3;
  }
  out[0] = (char)(0xF0 | (cp >> 18));
  out[1] = (char)(0x80 | ((cp >> 12) & 0x3F));
  out[2] = (char)(0x80 | ((cp >> 6) & 0x3F));
  out[3] = (char)(0x80 | (cp & 0x3F));
  return 4;
}

static unsigned rabaa_case_cp(unsigned cp, int upper) {
  if (cp < 128) {
    if (upper && cp >= 'a' && cp <= 'z') return cp - 32;
    if (!upper && cp >= 'A' && cp <= 'Z') return cp + 32;
    return cp;
  }
  if (upper) {
    if (cp >= 0x00E0 && cp <= 0x00F6) return cp - 0x20;
    if (cp >= 0x00F8 && cp <= 0x00FE) return cp - 0x20;
    if (cp == 0x00FF) return 0x0178;
    if (cp >= 0x03B1 && cp <= 0x03C1) return cp - 0x20;
    if (cp == 0x03C2) return 0x03A3;
    if (cp >= 0x03C3 && cp <= 0x03C9) return cp - 0x20;
    if (cp >= 0x0430 && cp <= 0x044F) return cp - 0x20;
    if (cp >= 0x0450 && cp <= 0x045F) return cp - 0x50;
    return cp;
  }
  if (cp >= 0x00C0 && cp <= 0x00D6) return cp + 0x20;
  if (cp >= 0x00D8 && cp <= 0x00DE) return cp + 0x20;
  if (cp == 0x0178) return 0x00FF;
  if (cp >= 0x0391 && cp <= 0x03A1) return cp + 0x20;
  if (cp >= 0x03A3 && cp <= 0x03AB) return cp + 0x20;
  if (cp >= 0x0410 && cp <= 0x042F) return cp + 0x20;
  if (cp >= 0x0400 && cp <= 0x040F) return cp + 0x50;
  return cp;
}

static Value rabaa_case(Value text, int upper) {
  if (text.type != V_TEXT) {
    rabaa_release(text);
    if (upper)
      rabaa_raise_full("upper بتحتاج نصًا.", "نص", "مثال: call upper with word?");
    rabaa_raise_full("lower بتحتاج نصًا.", "نص", "مثال: call lower with word?");
  }
  size_t n = strlen(text.text);
  char* s = text_alloc(n);
  size_t at = 0;
  for (size_t i = 0; i < n;) {
    unsigned cp = rabaa_utf8_at(text.text + i, (int)(n - i));
    int width = rabaa_utf8_width(cp);
    at += (size_t)rabaa_utf8_put(s + at, rabaa_case_cp(cp, upper));
    i += (size_t)width;
  }
  s[at] = 0;
  rabaa_release(text);
  return v_text_owned(s);
}

/* ---- مواضع القوائم والنصوص: من 0، والسالب من الآخر ---- */

static int list_pos(List* l, Value index, const char* what) {
  if (index.type != V_NUM || !is_integral(index.num)) {
    char m[200];
    snprintf(m, sizeof m, "%s لازم يكون رقمًا صحيحًا.", what);
    rabaa_raise_full(m, "رقم صحيح مثل 0 أو 2 أو -1",
                     "الموضع من 0، و -1 معناه آخر عنصر.");
  }
  int i = (int)index.num;
  if (i < 0) i += l->len;
  if (l->len == 0) {
    rabaa_raise_full("القائمة فاضية، مفيش موضع فيها.",
                     "قائمة فيها عنصر واحد على الأقل",
                     "اتأكد إن call count with القائمة أكبر من 0 الأول.");
  }
  if (i < 0 || i >= l->len) {
    char m[200], expected[64];
    snprintf(m, sizeof m, "الموضع %d بره القائمة اللي طولها %d.",
             (int)index.num, l->len);
    snprintf(expected, sizeof expected, "موضع من %d إلى %d", -l->len,
             l->len - 1);
    rabaa_kind("index");
    rabaa_raise_full(m, expected, "راجع الموضع أو طول القائمة.");
  }
  return i;
}

static int text_pos(const char* s, Value index, const char* what) {
  int len = utf8_len(s);
  if (index.type != V_NUM || !is_integral(index.num)) {
    char m[200];
    snprintf(m, sizeof m, "%s لازم يكون رقمًا صحيحًا.", what);
    rabaa_raise_full(m, "رقم صحيح مثل 0 أو 2 أو -1",
                     "الموضع من 0، و -1 معناه آخر حرف.");
  }
  int i = (int)index.num;
  if (i < 0) i += len;
  if (len == 0) {
    rabaa_raise_full("النص فاضي، مفيش حرف في الموضع ده.",
                     "نص فيه حرف واحد على الأقل",
                     "اتأكد إن call count with النص أكبر من 0 الأول.");
  }
  if (i < 0 || i >= len) {
    char m[200], expected[64];
    snprintf(m, sizeof m, "الموضع %d بره النص اللي طوله %d حرف.",
             (int)index.num, len);
    snprintf(expected, sizeof expected, "موضع من %d إلى %d", -len, len - 1);
    rabaa_raise_full(m, expected, "راجع الموضع أو طول النص.");
  }
  return i;
}

static int utf8_char_len(unsigned char c) {
  if (c < 0x80) return 1;
  if ((c & 0xE0) == 0xC0) return 2;
  if ((c & 0xF0) == 0xE0) return 3;
  if ((c & 0xF8) == 0xF0) return 4;
  return 1;
}

static int utf8_offset(const char* s, int char_index) {
  int i = 0;
  const char* p = s;
  while (*p && i < char_index) { p += utf8_char_len((unsigned char)*p); i++; }
  return (int)(p - s);
}

static unsigned int utf8_decode(const char* s, int* size) {
  const unsigned char* p = (const unsigned char*)s;
  int n = utf8_char_len(*p);
  unsigned int cp;
  if (n == 1) cp = p[0];
  else if (n == 2) cp = (unsigned int)((p[0] & 0x1F) << 6) | (p[1] & 0x3F);
  else if (n == 3) cp = (unsigned int)((p[0] & 0x0F) << 12) |
                           (unsigned int)((p[1] & 0x3F) << 6) | (p[2] & 0x3F);
  else cp = (unsigned int)((p[0] & 0x07) << 18) |
            (unsigned int)((p[1] & 0x3F) << 12) |
            (unsigned int)((p[2] & 0x3F) << 6) | (p[3] & 0x3F);
  if (size) *size = n;
  return cp;
}

static char* utf8_encode(unsigned int cp, int* len) {
  char* s = text_alloc(4);
  if (cp < 0x80) { s[0] = (char)cp; *len = 1; }
  else if (cp < 0x800) {
    s[0] = (char)(0xC0 | (cp >> 6));
    s[1] = (char)(0x80 | (cp & 0x3F));
    *len = 2;
  } else if (cp < 0x10000) {
    s[0] = (char)(0xE0 | (cp >> 12));
    s[1] = (char)(0x80 | ((cp >> 6) & 0x3F));
    s[2] = (char)(0x80 | (cp & 0x3F));
    *len = 3;
  } else {
    s[0] = (char)(0xF0 | (cp >> 18));
    s[1] = (char)(0x80 | ((cp >> 12) & 0x3F));
    s[2] = (char)(0x80 | ((cp >> 6) & 0x3F));
    s[3] = (char)(0x80 | (cp & 0x3F));
    *len = 4;
  }
  s[*len] = 0;
  return s;
}

static void rabaa_put(Value* target, Value item, const char* name) {
  /* بتستهلك العنصر بس */
  if (target->type == V_MAP) {
    char m[400], fix[400];
    snprintf(m, sizeof m, "put بتضيف في آخر قائمة، و«%s» قاموس.", name);
    snprintf(fix, sizeof fix, "لو بتكتب في القاموس: set 5 at \"key\" in %s",
             name);
    rabaa_release(item);
    rabaa_raise_full(m, "قائمة، أو الكتابة في قاموس بـ set ... at ... in", fix);
  }
  if (target->type != V_LIST) {
    rabaa_release(item);
    rabaa_raise_full("put بتحتاج قائمة", "اسم نوعه list",
                     "عرّف المتغير كقائمة: numbers? list");
  }
  list_push(target->list, item);
}


/* ---- المكتبة القياسية: ترتيب وتقريب ---- */

static int rabaa_sort_kind = 0;   /* 1 أرقام، 2 نصوص */

static int sort_cmp(const void* pa, const void* pb) {
  const Value* a = (const Value*)pa;
  const Value* b = (const Value*)pb;
  if (rabaa_sort_kind == 1) {
    if (a->num < b->num) return -1;
    if (a->num > b->num) return 1;
    return 0;
  }
  return strcmp(a->text, b->text);
}

static int sort_cmp_desc(const void* pa, const void* pb) {
  return -sort_cmp(pa, pb);
}

/* كل عناصر القائمة لازم أرقام أو كلها نصوص */
static void sort_check_items(Value list, const char* verb, const char* expected,
                             const char* fix) {
  int has_num = 0, has_text = 0;
  for (int i = 0; i < list.list->len; i++) {
    int t = list.list->items[i].type;
    if (t == V_NUM) has_num = 1;
    else if (t == V_TEXT) has_text = 1;
    else {
      char m[400];
      snprintf(m, sizeof m, "%s بتحتاج أرقام أو نصوص، والقائمة فيها %s.",
               verb, rabaa_type_name(list.list->items[i]));
      rabaa_release(list);
      rabaa_raise_full(m, expected, fix);
    }
  }
  if (has_num && has_text) {
    char m[400];
    snprintf(m, sizeof m,
             "%s بتحتاج قائمة كلها من نفس النوع، وفيها number وtext.", verb);
    rabaa_release(list);
    rabaa_raise_full(m, expected, fix);
  }
}

static Value rabaa_sort(Value list, int desc, const char* verb) {
  if (list.type != V_LIST) {
    char m[300];
    snprintf(m, sizeof m, "%s بتحتاج قائمة، ووجدت %s.", verb,
             rabaa_type_name(list));
    rabaa_release(list);
    rabaa_raise_full(m, "قائمة مثل numbers?",
                     "مثال: call sort with numbers?");
  }
  sort_check_items(list, verb, "قائمة كلها أرقام أو كلها نصوص",
                   "وحّد النوع الأول: call text with value?");
  rabaa_sort_kind = (list.list->len && list.list->items[0].type == V_NUM) ? 1 : 2;
  Value v = v_list();
  for (int i = 0; i < list.list->len; i++)
    list_push(v.list, rabaa_retain(list.list->items[i]));
  rabaa_release(list);
  if (v.list->len > 1)
    qsort(v.list->items, (size_t)v.list->len, sizeof(Value),
          desc ? sort_cmp_desc : sort_cmp);
  return v;
}

static Value rabaa_reverse(Value list) {
  if (list.type != V_LIST) {
    char m[300];
    snprintf(m, sizeof m, "reverse بتحتاج قائمة، ووجدت %s.",
             rabaa_type_name(list));
    rabaa_release(list);
    rabaa_raise_full(m, "قائمة", "مثال: call reverse with items?");
  }
  Value v = v_list();
  for (int i = list.list->len - 1; i >= 0; i--)
    list_push(v.list, rabaa_retain(list.list->items[i]));
  rabaa_release(list);
  return v;
}

static void num_arg_check(Value v, const char* verb, const char* fix) {
  if (v.type != V_NUM) {
    char m[300];
    snprintf(m, sizeof m, "%s بتحتاج رقمًا، ووجدت %s.", verb,
             rabaa_type_name(v));
    rabaa_release(v);
    rabaa_raise_full(m, "رقم", fix);
  }
}

static Value rabaa_round(Value v) {
  num_arg_check(v, "round", "مثال: call round with value?");
  double x = v.num;
  if (isnan(x) || isinf(x)) {
    char* shown = rabaa_to_text(v);
    char m[300];
    snprintf(m, sizeof m, "round بتحتاج رقمًا عاديًا، مش %s.", shown);
    text_release(shown);
    rabaa_release(v);
    rabaa_raise_full(m, "رقم زي 2.6 أو -2.6", "راجع الحساب اللي طلع الرقم ده.");
  }
  rabaa_release(v);
  return v_int((long long)(x >= 0 ? floor(x + 0.5) : ceil(x - 0.5)));
}

static Value rabaa_floor(Value v) {
  num_arg_check(v, "floor", "مثال: call floor with value?");
  double x = v.num;
  rabaa_release(v);
  return v_int((long long)floor(x));
}

static Value rabaa_ceil(Value v) {
  num_arg_check(v, "ceil", "مثال: call ceil with value?");
  double x = v.num;
  rabaa_release(v);
  return v_int((long long)ceil(x));
}

static Value rabaa_abs_value(Value v) {
  num_arg_check(v, "abs", "مثال: call abs with value?");
  double x = v.num;
  int was_int = v.is_int;
  long long i = v.inum;
  rabaa_release(v);
  if (was_int) return v_int(i < 0 ? -i : i);
  return v_num(fabs(x));
}

static int cmp_same_kind(Value a, Value b) {
  if (a.type == V_NUM) {
    if (a.is_int && b.is_int) {
      if (a.inum < b.inum) return -1;
      if (a.inum > b.inum) return 1;
      return 0;
    }
    if (a.num < b.num) return -1;
    if (a.num > b.num) return 1;
    return 0;
  }
  return strcmp(a.text, b.text);
}

static Value rabaa_extreme(Value list, int biggest, const char* verb) {
  if (list.type != V_LIST) {
    char m[300];
    snprintf(m, sizeof m, "%s بتحتاج قائمة، ووجدت %s.", verb,
             rabaa_type_name(list));
    rabaa_release(list);
    rabaa_raise_full(m, "قائمة", "مثال: call min with numbers?");
  }
  if (list.list->len == 0) {
    char m[300];
    snprintf(m, sizeof m, "%s على قائمة فاضية ملهاش معنى.", verb);
    rabaa_release(list);
    rabaa_raise_full(m, "قائمة فيها عنصر واحد على الأقل",
                     "اتأكد إن call count with القائمة أكبر من 0 الأول.");
  }
  sort_check_items(list, verb, "قائمة كلها أرقام أو كلها نصوص",
                   "وحّد النوع الأول: call text with value?");
  Value best = rabaa_retain(list.list->items[0]);
  for (int i = 1; i < list.list->len; i++) {
    int c = cmp_same_kind(list.list->items[i], best);
    if ((biggest && c > 0) || (!biggest && c < 0)) {
      rabaa_release(best);
      best = rabaa_retain(list.list->items[i]);
    }
  }
  rabaa_release(list);
  return best;
}

/* ---- وقت وتاريخ (UTC زي المفسّر) ---- */

/* gmtime_r من POSIX ومش موجودة على ويندوز، فبنلفّها. على ويندوز بنستخدم
   gmtime القياسية (البرنامج خيط واحد) وبالنقل في البافر اللي بيطلبوه. */
static struct tm* rabaa_gmtime(const time_t* t, struct tm* out) {
#if defined(_WIN32)
  struct tm* got = gmtime(t);
  if (!got) return 0;
  *out = *got;
  return out;
#else
  return gmtime_r(t, out);
#endif
}

static Value rabaa_now(void) {
  return v_num((double)time(0));
}

static Value rabaa_today(void) {
  char buf[32];
  time_t t = time(0);
  struct tm tm;
  rabaa_gmtime(&t, &tm);
  strftime(buf, sizeof buf, "%Y-%m-%d", &tm);
  return v_text(buf);
}

static Value rabaa_clock(void) {
  char buf[32];
  time_t t = time(0);
  struct tm tm;
  rabaa_gmtime(&t, &tm);
  strftime(buf, sizeof buf, "%H:%M:%S", &tm);
  return v_text(buf);
}

static Value rabaa_date_text(Value v) {
  num_arg_check(v, "date_text", "هات الرقم من call now.");
  double d = v.num;
  if (isnan(d) || isinf(d) || fabs(d) > 253402300799.0) {
    char* shown = rabaa_to_text(v);
    char m[300];
    snprintf(m, sizeof m, "date_text بتحتاج ثواني معقولة من 1970، ووجدت %s.",
             shown);
    text_release(shown);
    rabaa_release(v);
    rabaa_raise_full(m, "رقم زي 1700000000", "هات الرقم من call now.");
  }
  rabaa_release(v);
  time_t t = (time_t)d;
  struct tm tm;
  char buf[64];
  if (!rabaa_gmtime(&t, &tm)) {
    rabaa_raise_full("date_text مش قادر يحوّل الرقم ده لتاريخ.",
                     "رقم زي 1700000000", "هات الرقم من call now.");
  }
  strftime(buf, sizeof buf, "%Y-%m-%d %H:%M:%S", &tm);
  return v_text(buf);
}

/* ---- JSON ---- */

typedef struct JParser { const char* s; int pos; int len; } JParser;

static void jp_error(JParser* p) {
  char m[200];
  snprintf(m, sizeof m, "النص ده مش JSON سليم عند الحرف %d.", p->pos);
  rabaa_raise_full(m, "JSON صحيح مثل {\"a\": 1} أو [1, 2]",
                   "راجع علامات التنصيص والأقواس والفاصلة قبل آخر عنصر.");
}

static void jp_ws(JParser* p) {
  while (p->pos < p->len) {
    char c = p->s[p->pos];
    if (c == ' ' || c == '\t' || c == '\n' || c == '\r') p->pos++;
    else break;
  }
}

static int hex_val(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}

/* بعد علامة التنصيص الافتتاحية، بيرجّع نصًا مملوكًا */
static char* jp_string_raw(JParser* p) {
  size_t cap = (size_t)(p->len - p->pos) + 1;
  char* out = text_alloc(cap);
  size_t n = 0;
  while (p->pos < p->len) {
    char c = p->s[p->pos++];
    if (c == '"') { out[n] = 0; return out; }
    if (c != '\\') { out[n++] = c; continue; }
    if (p->pos >= p->len) break;
    char e = p->s[p->pos++];
    if (e == '"') out[n++] = '"';
    else if (e == '\\') out[n++] = '\\';
    else if (e == '/') out[n++] = '/';
    else if (e == 'b') out[n++] = '\b';
    else if (e == 'f') out[n++] = '\f';
    else if (e == 'n') out[n++] = '\n';
    else if (e == 'r') out[n++] = '\r';
    else if (e == 't') out[n++] = '\t';
    else if (e == 'u') {
      if (p->pos + 4 > p->len) { jp_error(p); return 0; }
      unsigned int cp = 0;
      for (int i = 0; i < 4; i++) {
        int h = hex_val(p->s[p->pos++]);
        if (h < 0) { jp_error(p); return 0; }
        cp = cp * 16u + (unsigned int)h;
      }
      if (cp >= 0xD800u && cp <= 0xDBFFu && p->pos + 6 <= p->len &&
          p->s[p->pos] == '\\' && p->s[p->pos + 1] == 'u') {
        int save = p->pos;
        p->pos += 2;
        unsigned int lo = 0;
        int ok = 1;
        for (int i = 0; i < 4; i++) {
          int h = hex_val(p->s[p->pos++]);
          if (h < 0) { ok = 0; break; }
          lo = lo * 16u + (unsigned int)h;
        }
        if (ok && lo >= 0xDC00u && lo <= 0xDFFFu)
          cp = 0x10000u + ((cp - 0xD800u) << 10) + (lo - 0xDC00u);
        else
          p->pos = save;
      }
      int len = 0;
      char* piece = utf8_encode(cp, &len);
      if (n + (size_t)len + 1 > cap) { text_release(piece); jp_error(p); return 0; }
      memcpy(out + n, piece, (size_t)len);
      n += (size_t)len;
      text_release(piece);
    } else {
      jp_error(p);
      return 0;
    }
  }
  jp_error(p);
  return 0;
}

static Value jp_value(JParser* p);

static Value jp_number(JParser* p) {
  const char* start = p->s + p->pos;
  char* endp = 0;
  double d = strtod(start, &endp);
  if (endp == start) { jp_error(p); return v_nothing(); }
  int integral = 1;
  for (const char* q = start; integral && q < endp; q++)
    if (*q == '.' || *q == 'e' || *q == 'E') integral = 0;
  if (integral) {
    errno = 0;
    char* lend = 0;
    long long li = strtoll(start, &lend, 10);
    if (errno != ERANGE && lend == endp) {
      p->pos += (int)(endp - start);
      return v_int(li);
    }
  }
  p->pos += (int)(endp - start);
  return v_num(d);
}

static Value jp_array(JParser* p) {
  Value v = v_list();
  p->pos++;                       /* [ */
  jp_ws(p);
  if (p->pos < p->len && p->s[p->pos] == ']') { p->pos++; return v; }
  for (;;) {
    Value item = jp_value(p);
    list_push(v.list, item);
    jp_ws(p);
    if (p->pos < p->len && p->s[p->pos] == ',') { p->pos++; continue; }
    if (p->pos < p->len && p->s[p->pos] == ']') { p->pos++; return v; }
    jp_error(p);
    return v;
  }
}

static Value jp_object(JParser* p) {
  Value v = v_map();
  p->pos++;                       /* { */
  jp_ws(p);
  if (p->pos < p->len && p->s[p->pos] == '}') { p->pos++; return v; }
  for (;;) {
    jp_ws(p);
    if (p->pos >= p->len || p->s[p->pos] != '"') { jp_error(p); return v; }
    p->pos++;
    char* key = jp_string_raw(p);
    if (!key) return v;
    jp_ws(p);
    if (p->pos >= p->len || p->s[p->pos] != ':') { jp_error(p); return v; }
    p->pos++;
    Value item = jp_value(p);
    map_set(v.map, key, item);
    jp_ws(p);
    if (p->pos < p->len && p->s[p->pos] == ',') { p->pos++; continue; }
    if (p->pos < p->len && p->s[p->pos] == '}') { p->pos++; return v; }
    jp_error(p);
    return v;
  }
}

static Value jp_value(JParser* p) {
  jp_ws(p);
  if (p->pos >= p->len) { jp_error(p); return v_nothing(); }
  char c = p->s[p->pos];
  if (c == '{') return jp_object(p);
  if (c == '[') return jp_array(p);
  if (c == '"') {
    p->pos++;
    char* s = jp_string_raw(p);
    if (!s) return v_nothing();
    return v_text_owned(s);
  }
  if (!strncmp(p->s + p->pos, "true", 4)) { p->pos += 4; return v_truth(1); }
  if (!strncmp(p->s + p->pos, "false", 5)) { p->pos += 5; return v_truth(0); }
  if (!strncmp(p->s + p->pos, "null", 4)) { p->pos += 4; return v_nothing(); }
  return jp_number(p);
}

static Value rabaa_json_parse(Value text) {
  if (text.type != V_TEXT) {
    char m[300];
    snprintf(m, sizeof m, "json_parse بتحتاج نصًا، ووجدت %s.",
             rabaa_type_name(text));
    rabaa_release(text);
    rabaa_raise_full(m, "نص فيه JSON", "مثال: call json_parse with \"{\\\"a\\\": 1}\"");
  }
  JParser p;
  p.s = text.text;
  p.pos = 0;
  p.len = (int)strlen(text.text);
  Value v = jp_value(&p);
  jp_ws(&p);
  if (p.pos != p.len) jp_error(&p);
  rabaa_release(text);
  return v;
}

typedef struct Buf { char* data; size_t len; size_t cap; } Buf;

static void buf_need(Buf* b, size_t extra) {
  if (b->len + extra + 1 <= b->cap) return;
  size_t nc = b->cap ? b->cap : 64;
  while (nc < b->len + extra + 1) nc *= 2;
  char* nd = (char*)realloc(b->data, nc);
  if (!nd) rabaa_raise("نفدت الذاكرة");
  b->data = nd;
  b->cap = nc;
}

static void buf_add(Buf* b, const char* s, size_t n) {
  buf_need(b, n);
  memcpy(b->data + b->len, s, n);
  b->len += n;
  b->data[b->len] = 0;
}

static void buf_str(Buf* b, const char* s) { buf_add(b, s, strlen(s)); }

static void json_write_string(Buf* b, const char* s) {
  buf_add(b, "\"", 1);
  for (const unsigned char* p = (const unsigned char*)s; *p; p++) {
    unsigned char c = *p;
    if (c == '"') buf_add(b, "\\\"", 2);
    else if (c == '\\') buf_add(b, "\\\\", 2);
    else if (c == '\b') buf_add(b, "\\b", 2);
    else if (c == '\f') buf_add(b, "\\f", 2);
    else if (c == '\n') buf_add(b, "\\n", 2);
    else if (c == '\r') buf_add(b, "\\r", 2);
    else if (c == '\t') buf_add(b, "\\t", 2);
    else if (c < 0x20) {
      char tmp[8];
      snprintf(tmp, sizeof tmp, "\\u%04x", c);
      buf_add(b, tmp, 6);
    } else buf_add(b, (const char*)p, 1);
  }
  buf_add(b, "\"", 1);
}

static void json_write(Buf* b, Value v, int depth) {
  if (depth > 100) {
    rabaa_raise_full("json_text مش قادر يحوّل القيمة دي لـ JSON.",
                     "قيمة عادية: رقم أو نص أو قائمة أو قاموس",
                     "شيل القيم الغريبة زي لا شيء أو الأرقام اللانهائية.");
  }
  switch (v.type) {
    case V_NUM: {
      char tmp[64];
      if (isnan(v.num) || isinf(v.num)) {
        rabaa_raise_full("json_text مش قادر يحوّل القيمة دي لـ JSON.",
                         "قيمة عادية: رقم أو نص أو قائمة أو قاموس",
                         "شيل القيم الغريبة زي لا شيء أو الأرقام اللانهائية.");
      }
      num_text(v, tmp, sizeof tmp);
      buf_str(b, tmp);
      break;
    }
    case V_TEXT:
      json_write_string(b, v.text);
      break;
    case V_TRUTH:
      buf_str(b, v.truth ? "true" : "false");
      break;
    case V_NOTHING:
      buf_str(b, "null");
      break;
    case V_LIST:
      buf_str(b, "[");
      for (int i = 0; i < v.list->len; i++) {
        if (i) buf_str(b, ", ");
        json_write(b, v.list->items[i], depth + 1);
      }
      buf_str(b, "]");
      break;
    default: {
      int shown = 0;
      buf_str(b, "{");
      for (int i = 0; i < v.map->used; i++) {
        if (v.map->dead[i]) continue;
        if (shown) buf_str(b, ", ");
        shown++;
        json_write_string(b, v.map->keys[i]);
        buf_str(b, ": ");
        json_write(b, v.map->vals[i], depth + 1);
      }
      buf_str(b, "}");
      break;
    }
  }
}

static Value rabaa_json_text(Value v) {
  Buf b;
  b.data = 0;
  b.len = 0;
  b.cap = 0;
  buf_need(&b, 8);
  b.data[0] = 0;
  json_write(&b, v, 0);
  rabaa_release(v);
  char* out = text_alloc(b.len);
  memcpy(out, b.data, b.len);
  free(b.data);
  return v_text_owned(out);
}


/* ---- نصوص: trim وreplace وبدايات ونهايات وبحث وتكرار وسطور ---- */

static int trim_space(char c) {
  return c == ' ' || c == '\t' || c == '\n' || c == '\r' || c == '\v' || c == '\f';
}

/* ملفات بمقبض: فتح، قراءة، كتابة، إغلاق. المقبض رقم يبدأ من 1. */
#define RABAA_MAX_OPEN 64
static FILE* rabaa_open_files[RABAA_MAX_OPEN];
static char rabaa_open_mode[RABAA_MAX_OPEN];

static int rabaa_file_slot_of(Value handle, const char* verb) {
  long h = 0;
  double raw = 0;
  int is_int = 0;
  if (handle.type != V_NUM) {
    char m[300];
    snprintf(m, sizeof m, "%s بتحتاج رقم مقبض، ووجدت %s.", verb,
             rabaa_type_name(handle));
    rabaa_release(handle);
    rabaa_raise_full(m, "رقم مقبض راجع من open_file",
                     "افتح الملف الأول بـ open_file.");
  }
  if (handle.is_int) { h = (long)handle.inum; is_int = 1; }
  else { raw = handle.num; is_int = (raw == (double)(long)raw); if (is_int) h = (long)raw; }
  rabaa_release(handle);
  if (!is_int) {
    char m[300];
    snprintf(m, sizeof m, "رقم المقبض لازم يكون عددًا صحيحًا، ووجدت %g.", raw);
    rabaa_raise_full(m, "رقم مقبض صحيح",
                     "استخدم المقبض اللي رجع من open_file زي ما هو.");
  }
  if (h < 1 || h > RABAA_MAX_OPEN || !rabaa_open_files[h - 1]) {
    char m[300];
    snprintf(m, sizeof m, "المقبض %ld مش ملف مفتوح.", h);
    rabaa_raise_full(m, "مقبض ملف مفتوح",
                     "افتح الملف بـ open_file، واقفله بـ close_file لما تخلص.");
  }
  return (int)(h - 1);
}

static Value rabaa_open_file(Value path, Value mode) {
  const char* cmode = 0;
  char slot_mode = 0;
  if (path.type != V_TEXT || mode.type != V_TEXT) {
    rabaa_release(path);
    rabaa_release(mode);
    rabaa_raise_full("open_file بتحتاج مسار نصي ووضع نصي.", "نصين: مسار ووضع",
                     "مثال: call open_file with \"in.txt\" and \"read\"");
  }
  if (strcmp(mode.text, "read") == 0) { cmode = "rb"; slot_mode = 'r'; }
  else if (strcmp(mode.text, "write") == 0) { cmode = "wb"; slot_mode = 'w'; }
  else if (strcmp(mode.text, "append") == 0) { cmode = "ab"; slot_mode = 'a'; }
  if (!cmode) {
    char m[400];
    snprintf(m, sizeof m, "الوضع «%s» مش معروف.", mode.text);
    rabaa_release(path);
    rabaa_release(mode);
    rabaa_raise_full(m, "read أو write أو append",
                     "اكتب الوضع كنص: \"read\" أو \"write\" أو \"append\"");
  }
  int slot = -1;
  for (int i = 0; i < RABAA_MAX_OPEN; i++)
    if (!rabaa_open_files[i]) { slot = i; break; }
  if (slot < 0) {
    rabaa_release(path);
    rabaa_release(mode);
    rabaa_raise_full("عدد الملفات المفتوحة وصل الحد الأقصى (64).",
                     "أقل من 64 ملف مفتوح",
                     "اقفل ملف بـ close_file قبل ما تفتح واحد جديد.");
  }
  FILE* f = fopen(path.text, cmode);
  if (!f) {
    char m[600];
    snprintf(m, sizeof m, "مش قادر أفتح الملف «%s» (%s).", path.text,
             strerror(errno));
    rabaa_release(path);
    rabaa_release(mode);
    rabaa_raise_full(m, "مسار ملف موجود ومسموح",
                     "اتأكد من المسار والصلاحيات، أو استخدم file_exists الأول.");
  }
  rabaa_open_files[slot] = f;
  rabaa_open_mode[slot] = slot_mode;
  rabaa_release(path);
  rabaa_release(mode);
  return v_int((long long)(slot + 1));
}

static Value rabaa_read_from(Value handle, Value count) {
  double raw = 0;
  long want = 0;
  int is_int = 0;
  if (count.type != V_NUM) {
    char m[300];
    snprintf(m, sizeof m, "read_from بتحتاج عدد حروف، ووجدت %s.",
             rabaa_type_name(count));
    rabaa_release(handle);
    rabaa_release(count);
    rabaa_raise_full(m, "رقم", "مثال: call read_from with handle? and 100");
  }
  raw = count.is_int ? (double)count.inum : count.num;
  is_int = (raw == (double)(long)raw);
  want = (long)raw;
  rabaa_release(count);
  if (!is_int || want < 0) {
    char m[300];
    snprintf(m, sizeof m,
             "عدد الحروف لازم يكون عددًا صحيحًا غير سالب، ووجدت %g.", raw);
    rabaa_release(handle);
    rabaa_raise_full(m, "رقم صحيح صفر أو أكثر",
                     "مثال: call read_from with handle? and 100");
  }
  int slot = rabaa_file_slot_of(handle, "read_from");
  if (rabaa_open_mode[slot] != 'r') {
    char m[300];
    snprintf(m, sizeof m, "المقبض %d مفتوح للكتابة بس.", slot + 1);
    rabaa_raise_full(m, "ملف مفتوح للقراءة", "افتحه بالوضع \"read\".");
  }
  char* buf = text_alloc((size_t)want * 4 + 1);
  long got = 0;
  long chars = 0;
  int c;
  /* بنقرأ حروف كاملة: بايت البداية بيزوّد العدّاد، وبايتات الاستمرار بتتبعها
     كلها، فالقطع ما بيجيش في نص حرف عربي. */
  for (;;) {
    c = fgetc(rabaa_open_files[slot]);
    if (c == EOF) break;
    int lead = (((unsigned char)c & 0xC0) != 0x80);
    if (lead && chars == want) { ungetc(c, rabaa_open_files[slot]); break; }
    buf[got++] = (char)c;
    if (lead) chars++;
  }
  buf[got] = 0;
  return v_text_owned(buf);
}

static Value rabaa_write_to(Value handle, Value content) {
  if (content.type != V_TEXT) {
    char m[300];
    snprintf(m, sizeof m, "write_to بتحتاج نصًا، ووجدت %s.",
             rabaa_type_name(content));
    rabaa_release(handle);
    rabaa_release(content);
    rabaa_raise_full(m, "نص", "مثال: call write_to with handle? and \"سطر\"");
  }
  int slot = rabaa_file_slot_of(handle, "write_to");
  if (rabaa_open_mode[slot] == 'r') {
    char m[300];
    snprintf(m, sizeof m, "المقبض %d مفتوح للقراءة بس.", slot + 1);
    rabaa_release(content);
    rabaa_raise_full(m, "ملف مفتوح للكتابة أو الإضافة",
                     "افتحه بالوضع \"write\" أو \"append\".");
  }
  fwrite(content.text, 1, strlen(content.text), rabaa_open_files[slot]);
  fflush(rabaa_open_files[slot]);
  rabaa_release(content);
  return v_truth(1);
}

static Value rabaa_close_file(Value handle) {
  int slot = rabaa_file_slot_of(handle, "close_file");
  fclose(rabaa_open_files[slot]);
  rabaa_open_files[slot] = 0;
  rabaa_open_mode[slot] = 0;
  return v_truth(1);
}

/* شبكة: طلب GET على http:// بس (من غير TLS). نفس الطلب اللي المفسّر
   بيبعته بالحرف: HTTP/1.0 + Connection: close، فالرد بييجي كامل من غير
   تقسيم (chunked). */
#define RABAA_HTTP_MAX_BODY (10 * 1024 * 1024)
#define RABAA_HTTP_TIMEOUT_SEC 10

static int rabaa_http_parse_url(const char* url, const char* prefix,
                                int default_port, char* host,
                                size_t host_size, int* port, char* path,
                                size_t path_size) {
  size_t plen = strlen(prefix);
  if (strncmp(url, prefix, plen) != 0) return 0;
  const char* rest = url + plen;
  const char* slash = strchr(rest, '/');
  const char* host_end = slash ? slash : rest + strlen(rest);
  const char* colon = 0;
  const char* p;
  size_t host_len;
  for (p = rest; p < host_end; p++) if (*p == ':') colon = p;
  host_len = (size_t)((colon ? colon : host_end) - rest);
  if (host_len == 0 || host_len >= host_size) return 0;
  memcpy(host, rest, host_len);
  host[host_len] = 0;
  *port = default_port;
  if (colon) {
    int value = 0;
    for (p = colon + 1; p < host_end; p++) {
      if (*p < '0' || *p > '9') return 0;
      value = value * 10 + (*p - '0');
    }
    if (value <= 0 || value > 65535) return 0;
    *port = value;
  }
  p = slash ? slash : "/";
  if (strlen(p) >= path_size) return 0;
  strcpy(path, p);
  return 1;
}

static Value rabaa_http_get(Value url) {
  char host[256];
  char path[2048];
  char port_text[16];
  char request[2400];
  int port = 80;
  struct addrinfo hints;
  struct addrinfo* info = 0;
  struct timeval tv;
  rabaa_sock_t sock = RABAA_SOCK_BAD;
  char* raw = 0;
  size_t len = 0;
  size_t cap = 0;
  int status = 0;
  size_t header_end = 0;
  int found_end = 0;
  char* body = 0;
  size_t i;

  if (url.type != V_TEXT) {
    char m[300];
    snprintf(m, sizeof m, "http_get بتحتاج رابط نصي، ووجدت %s.",
             rabaa_type_name(url));
    rabaa_release(url);
    rabaa_raise_full(m, "نص فيه الرابط",
                     "مثال: call http_get with \"http://example.com/\"");
  }
  if (strncmp(url.text, "https://", 8) == 0) {
    rabaa_release(url);
    rabaa_raise_full("الروابط https مش مدعومة لسه (مفيش TLS).",
                     "رابط http://",
                     "استخدم http:// في النسخة دي؛ https جاي في خطوة لوحدها.");
  }
  if (!rabaa_http_parse_url(url.text, "http://", 80, host, sizeof host,
                            &port, path, sizeof path)) {
    char m[900];
    snprintf(m, sizeof m, "الرابط «%s» مش رابط http صحيح.", url.text);
    rabaa_release(url);
    rabaa_raise_full(m, "رابط زي http://example.com/path",
                     "ابدأ الرابط بـ http:// واكتب اسم السيرفر.");
  }
  rabaa_release(url);

  snprintf(port_text, sizeof port_text, "%d", port);
#ifdef _WIN32
  {
    static int wsa_ready = 0;
    if (!wsa_ready) {
      WSADATA data;
      WSAStartup(MAKEWORD(2, 2), &data);
      wsa_ready = 1;
    }
  }
#endif
  memset(&hints, 0, sizeof hints);
  hints.ai_family = AF_UNSPEC;
  hints.ai_socktype = SOCK_STREAM;
  if (getaddrinfo(host, port_text, &hints, &info) != 0 || !info) {
    char m[600];
    snprintf(m, sizeof m, "مش قادر أوصل للسيرفر «%s:%d» (اسم السيرفر مش معروف).",
             host, port);
    rabaa_raise_full(m, "سيرفر شغال على العنوان ده",
                     "اتأكد من اسم السيرفر والمنفذ والاتصال بالشبكة.");
  }
  {
    struct addrinfo* try;
    for (try = info; try; try = try->ai_next) {
      sock = (rabaa_sock_t)socket(try->ai_family, try->ai_socktype,
                                  try->ai_protocol);
      if (sock == RABAA_SOCK_BAD) continue;
      if (connect(sock, try->ai_addr, (int)try->ai_addrlen) == 0) break;
      rabaa_close_sock(sock);
      sock = RABAA_SOCK_BAD;
    }
  }
  freeaddrinfo(info);
  if (sock == RABAA_SOCK_BAD) {
    char m[600];
    snprintf(m, sizeof m, "مش قادر أوصل للسيرفر «%s:%d» (%s).", host, port,
             strerror(errno));
    rabaa_raise_full(m, "سيرفر شغال على العنوان ده",
                     "اتأكد من اسم السيرفر والمنفذ والاتصال بالشبكة.");
  }
  tv.tv_sec = RABAA_HTTP_TIMEOUT_SEC;
  tv.tv_usec = 0;
  setsockopt(sock, SOL_SOCKET, SO_RCVTIMEO, (const char*)&tv, sizeof tv);
  setsockopt(sock, SOL_SOCKET, SO_SNDTIMEO, (const char*)&tv, sizeof tv);
  snprintf(request, sizeof request,
           "GET %s HTTP/1.0\r\nHost: %s\r\n"
           "User-Agent: rabaa\r\nConnection: close\r\n\r\n", path, host);
  if (send(sock, request, (int)strlen(request), 0) < 0) {
    char m[600];
    snprintf(m, sizeof m, "الاتصال بالسيرفر «%s:%d» اتقطع (%s).", host, port,
             strerror(errno));
    rabaa_close_sock(sock);
    rabaa_raise_full(m, "اتصال كامل لحد آخر الرد",
                     "حاول تاني، أو اتأكد إن السيرفر بيرد بسرعة.");
  }
  cap = 65536;
  raw = (char*)malloc(cap);
  if (!raw) {
    rabaa_close_sock(sock);
    rabaa_raise("نفدت الذاكرة");
  }
  for (;;) {
    long got;
    if (len + 65536 > cap) {
      char* bigger;
      if (cap >= (size_t)RABAA_HTTP_MAX_BODY + 65536) break;
      cap *= 2;
      bigger = (char*)realloc(raw, cap);
      if (!bigger) {
        free(raw);
        rabaa_close_sock(sock);
        rabaa_raise("نفدت الذاكرة");
      }
      raw = bigger;
    }
    got = (long)recv(sock, raw + len, 65536, 0);
    if (got <= 0) break;
    len += (size_t)got;
    if (len > (size_t)RABAA_HTTP_MAX_BODY) {
      free(raw);
      rabaa_close_sock(sock);
      {
        char m[300];
        snprintf(m, sizeof m, "الرد أكبر من الحد (%d بايت).",
                 (int)RABAA_HTTP_MAX_BODY);
        rabaa_raise_full(m, "رد أصغر من 10 ميجا",
                         "اطلب مسار أصغر، أو ارفع الحد في الكود.");
      }
    }
  }
  rabaa_close_sock(sock);
  {
    char first[128];
    size_t n = 0;
    for (i = 0; i < len && n < sizeof first - 1; i++) {
      if (raw[i] == '\r' || raw[i] == '\n') break;
      first[n++] = raw[i];
    }
    first[n] = 0;
    {
      char* space = strchr(first, ' ');
      if (space) status = atoi(space + 1);
    }
  }
  for (i = 0; i + 3 < len; i++) {
    if (raw[i] == '\r' && raw[i + 1] == '\n' && raw[i + 2] == '\r' &&
        raw[i + 3] == '\n') {
      header_end = i;
      found_end = 1;
      break;
    }
  }
  if (status != 200) {
    free(raw);
    {
      char m[300];
      snprintf(m, sizeof m, "السيرفر رد بحالة %d بدل 200.", status);
      rabaa_raise_full(m, "حالة 200",
                       "اتأكد من المسار؛ 404 معناه المسار مش موجود.");
    }
  }
  if (!found_end) {
    free(raw);
    rabaa_raise_full("رد السيرفر مش مفهوم (مفيش فاصل هيدرز).",
                     "رد HTTP كامل",
                     "اتأكد إن العنوان بيرد بـ HTTP مش حاجة تانية.");
  }
  body = text_alloc(len - header_end - 4);
  memcpy(body, raw + header_end + 4, len - header_end - 4);
  body[len - header_end - 4] = 0;
  free(raw);
  return v_text_owned(body);
}

static Value rabaa_trim(Value v) {
  if (v.type != V_TEXT) {
    char m[300];
    snprintf(m, sizeof m, "trim بتحتاج نصًا، ووجدت %s.", rabaa_type_name(v));
    rabaa_release(v);
    rabaa_raise_full(m, "نص", "مثال: call trim with text?");
  }
  const char* start = v.text;
  while (*start && trim_space(*start)) start++;
  size_t n = strlen(start);
  while (n > 0 && trim_space(start[n - 1])) n--;
  char* out = text_alloc(n);
  memcpy(out, start, n);
  rabaa_release(v);
  return v_text_owned(out);
}

static Value rabaa_replace(Value text, Value old, Value new_text) {
  if (text.type != V_TEXT || old.type != V_TEXT || new_text.type != V_TEXT) {
    Value bad = text.type != V_TEXT ? text : (old.type != V_TEXT ? old : new_text);
    char m[300];
    snprintf(m, sizeof m, "replace بتحتاج ثلاث نصوص، ووجدت %s.",
             rabaa_type_name(bad));
    rabaa_release(text);
    rabaa_release(old);
    rabaa_release(new_text);
    rabaa_raise_full(m, "نصين وبديلهم",
                     "مثال: call replace with line? and \"a\" and \"b\"");
  }
  size_t ol = strlen(old.text);
  if (ol == 0) {
    rabaa_release(text);
    rabaa_release(old);
    rabaa_release(new_text);
    rabaa_raise_full("replace بكلمة فاضية ملهاش معنى.",
                     "نص قديم فيه حرف واحد على الأقل",
                     "مثال: call replace with line? and \" \" and \"-\"");
  }
  size_t nl = strlen(new_text.text);
  size_t count = 0;
  const char* p = text.text;
  while ((p = strstr(p, old.text)) != 0) { count++; p += ol; }
  size_t len = strlen(text.text);
  size_t out_len = len + count * (nl > ol ? nl - ol : 0);
  if (nl < ol) out_len = len - count * (ol - nl);
  char* out = text_alloc(out_len);
  size_t w = 0;
  p = text.text;
  for (;;) {
    const char* q = strstr(p, old.text);
    if (!q) break;
    size_t chunk = (size_t)(q - p);
    memcpy(out + w, p, chunk);
    w += chunk;
    memcpy(out + w, new_text.text, nl);
    w += nl;
    p = q + ol;
  }
  size_t rest = strlen(p);
  memcpy(out + w, p, rest);
  w += rest;
  out[w] = 0;
  rabaa_release(text);
  rabaa_release(old);
  rabaa_release(new_text);
  return v_text_owned(out);
}

static Value rabaa_starts_with(Value text, Value prefix) {
  if (text.type != V_TEXT || prefix.type != V_TEXT) {
    rabaa_release(text);
    rabaa_release(prefix);
    rabaa_raise_full("starts_with بتحتاج نصين: النص والبداية.", "نصين",
                     "مثال: call starts_with with word? and \"un\"");
  }
  size_t pl = strlen(prefix.text);
  int yes = strncmp(text.text, prefix.text, pl) == 0;
  rabaa_release(text);
  rabaa_release(prefix);
  return v_truth(yes);
}

static Value rabaa_ends_with(Value text, Value suffix) {
  if (text.type != V_TEXT || suffix.type != V_TEXT) {
    rabaa_release(text);
    rabaa_release(suffix);
    rabaa_raise_full("ends_with بتحتاج نصين: النص والنهاية.", "نصين",
                     "مثال: call ends_with with word? and \"ing\"");
  }
  size_t tl = strlen(text.text);
  size_t sl = strlen(suffix.text);
  int yes = sl <= tl && strcmp(text.text + (tl - sl), suffix.text) == 0;
  rabaa_release(text);
  rabaa_release(suffix);
  return v_truth(yes);
}

static Value rabaa_index_of(Value text, Value needle) {
  if (text.type != V_TEXT || needle.type != V_TEXT) {
    rabaa_release(text);
    rabaa_release(needle);
    rabaa_raise_full("index_of بتحتاج نصين: النص واللي بندور عليه.", "نصين",
                     "مثال: call index_of with word? and \"b\"");
  }
  const char* found = strstr(text.text, needle.text);
  double index = -1;
  if (found) {
    char* head = text_alloc((size_t)(found - text.text));
    memcpy(head, text.text, (size_t)(found - text.text));
    index = (double)utf8_len(head);
    text_release(head);
  }
  rabaa_release(text);
  rabaa_release(needle);
  return v_int((long long)index);
}

static Value rabaa_repeat(Value text, Value times) {
  if (text.type != V_TEXT) {
    char m[300];
    snprintf(m, sizeof m, "repeat بتحتاج نصًا، ووجدت %s.", rabaa_type_name(text));
    rabaa_release(text);
    rabaa_release(times);
    rabaa_raise_full(m, "نص", "مثال: call repeat with \"-\" and 3");
  }
  if (times.type != V_NUM || !is_integral(times.num)) {
    char* shown = rabaa_to_text(times);
    char m[300];
    snprintf(m, sizeof m, "repeat بتحتاج عددًا صحيحًا، ووجدت %s.", shown);
    text_release(shown);
    rabaa_release(text);
    rabaa_release(times);
    rabaa_raise_full(m, "عدد صحيح مثل 3", "مثال: call repeat with \"-\" and 3");
  }
  int count = (int)times.num;
  if (count < 0) {
    char m[200];
    snprintf(m, sizeof m, "repeat بعدد سالب (%d) ملهاش معنى.", count);
    rabaa_release(text);
    rabaa_release(times);
    rabaa_raise_full(m, "عدد من 0 وطالع", "استخدم 0 لو مش عايز حاجة.");
  }
  size_t tl = strlen(text.text);
  if ((size_t)count * (tl ? tl : 1) > 1000000u) {
    rabaa_release(text);
    rabaa_release(times);
    rabaa_raise_full("repeat كبير أوي: الناتج هيعدّي مليون حرف.",
                     "تكرار أصغر", "قلّل العدد أو النص.");
  }
  char* out = text_alloc(tl * (size_t)count);
  for (int i = 0; i < count; i++) memcpy(out + tl * (size_t)i, text.text, tl);
  out[tl * (size_t)count] = 0;
  rabaa_release(text);
  rabaa_release(times);
  return v_text_owned(out);
}

static Value rabaa_lines(Value text) {
  if (text.type != V_TEXT) {
    char m[300];
    snprintf(m, sizeof m, "lines بتحتاج نصًا، ووجدت %s.", rabaa_type_name(text));
    rabaa_release(text);
    rabaa_raise_full(m, "نص", "مثال: call lines with text?");
  }
  Value v = v_list();
  const char* p = text.text;
  if (*p) {
    for (;;) {
      const char* q = p;
      while (*q && *q != '\n' && *q != '\r') q++;
      size_t n = (size_t)(q - p);
      char* piece = text_alloc(n);
      memcpy(piece, p, n);
      list_push(v.list, v_text_owned(piece));
      if (*q == 0) break;
      if (*q == '\r' && q[1] == '\n') q += 2;
      else q += 1;
      if (*q == 0) break;
      p = q;
    }
  }
  rabaa_release(text);
  return v;
}

/* ---- الملفات والإدخال ---- */

static int rabaa_last_errno = 0;

static char* read_whole_file(const char* path) {
  FILE* f = fopen(path, "rb");
  if (!f) { rabaa_last_errno = errno; return 0; }
  if (fseek(f, 0, SEEK_END) != 0) { fclose(f); return 0; }
  long size = ftell(f);
  if (size < 0) { fclose(f); return 0; }
  if (fseek(f, 0, SEEK_SET) != 0) { fclose(f); return 0; }
  char* buf = text_alloc((size_t)size);
  size_t got = fread(buf, 1, (size_t)size, f);
  buf[got] = 0;
  fclose(f);
  return buf;
}

static Value rabaa_read_file(Value path) {
  if (path.type != V_TEXT) {
    rabaa_release(path);
    rabaa_raise_full("read_file بتحتاج مسار نصي.", "نص فيه مسار الملف",
                     "مثال: call read_file with \"in.txt\"");
  }
  char* s = read_whole_file(path.text);
  if (!s) {
    char m[600];
    snprintf(m, sizeof m, "مش قادر أقرأ الملف «%s» (%s).", path.text,
             strerror(rabaa_last_errno));
    rabaa_release(path);
    rabaa_raise_full(m, "مسار ملف موجود",
                     "اتأكد من المسار، أو استخدم file_exists الأول.");
  }
  rabaa_release(path);
  return v_text_owned(s);
}

static Value rabaa_write_file(Value path, Value content) {
  if (path.type != V_TEXT || content.type != V_TEXT) {
    rabaa_release(path); rabaa_release(content);
    rabaa_raise_full("write_file بتحتاج مسار ونص.", "نصين: مسار ونص",
                     "مثال: call write_file with \"out.txt\" and text_value?");
  }
  FILE* f = fopen(path.text, "wb");
  if (!f) {
    char m[600];
    snprintf(m, sizeof m, "مش قادر أكتب الملف «%s» (%s).", path.text,
             strerror(errno));
    rabaa_release(path); rabaa_release(content);
    rabaa_raise_full(m, "مسار ملف ممكن الكتابة فيه",
                     "اتأكد من المسار والصلاحيات.");
  }
  fwrite(content.text, 1, strlen(content.text), f);
  fclose(f);
  rabaa_release(path); rabaa_release(content);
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
  if (path.type != V_TEXT) {
    rabaa_release(path);
    rabaa_raise_full("file_exists بتحتاج مسار نصي.", "نص فيه مسار الملف",
                     "مثال: call file_exists with \"in.txt\"");
  }
  FILE* f = fopen(path.text, "rb");
  int found = f ? 1 : 0;
  if (f) fclose(f);
  rabaa_release(path);
  return v_truth(found);
}

static Value rabaa_append_file(Value path, Value content) {
  if (path.type != V_TEXT || content.type != V_TEXT) {
    rabaa_release(path);
    rabaa_release(content);
    rabaa_raise_full("append_file بتحتاج مسار ونص.", "نصين: مسار ونص",
                     "مثال: call append_file with \"log.txt\" and line?");
  }
  FILE* f = fopen(path.text, "ab");
  if (!f) {
    char m[600];
    snprintf(m, sizeof m, "مش قادر أضيف على الملف «%s» (%s).", path.text,
             strerror(errno));
    rabaa_release(path);
    rabaa_release(content);
    rabaa_raise_full(m, "مسار ملف ممكن الكتابة فيه",
                     "اتأكد من المسار والصلاحيات.");
  }
  fwrite(content.text, 1, strlen(content.text), f);
  fclose(f);
  rabaa_release(path);
  rabaa_release(content);
  return v_truth(1);
}

static Value rabaa_read_lines(Value path) {
  if (path.type != V_TEXT) {
    char m[300];
    snprintf(m, sizeof m, "read_lines بتحتاج مسار نصي، ووجدت %s.",
             rabaa_type_name(path));
    rabaa_release(path);
    rabaa_raise_full(m, "نص فيه مسار الملف",
                     "مثال: call read_lines with \"in.txt\"");
  }
  char* s = read_whole_file(path.text);
  if (!s) {
    char m[600];
    snprintf(m, sizeof m, "مش قادر أقرأ الملف «%s» (%s).", path.text,
             strerror(rabaa_last_errno));
    rabaa_release(path);
    rabaa_raise_full(m, "مسار ملف موجود",
                     "اتأكد من المسار، أو استخدم file_exists الأول.");
  }
  Value v = v_list();
  if (*s) {
    const char* p = s;
    for (;;) {
      const char* q = p;
      while (*q && *q != '\n' && *q != '\r') q++;
      size_t n = (size_t)(q - p);
      char* piece = text_alloc(n);
      memcpy(piece, p, n);
      list_push(v.list, v_text_owned(piece));
      if (*q == 0) break;
      if (*q == '\r' && q[1] == '\n') q += 2;
      else q += 1;
      if (*q == 0) break;
      p = q;
    }
  }
  text_release(s);
  rabaa_release(path);
  return v;
}

static Value rabaa_split(Value text, Value sep) {
  if (text.type != V_TEXT || sep.type != V_TEXT) {
    rabaa_release(text); rabaa_release(sep);
    rabaa_raise_full("split بتحتاج نصين: النص والفاصل.", "نصين",
                     "مثال: call split with content? and \"\\n\"");
  }
  Value v = v_list();
  size_t sl = strlen(sep.text);
  if (sl == 0) {
    rabaa_release(text);
    rabaa_release(sep);
    rabaa_raise_full("split بفاصل فاضي ملهاش معنى.",
                     "فاصل فيه حرف واحد على الأقل مثل \" \" أو \",\"",
                     "لو عايز الحروف واحد واحد: خُد كل حرف بـ take i from word?");
  }
  const char* p = text.text;
  for (;;) {
    const char* q = strstr(p, sep.text);
    if (!q) { list_push(v.list, v_text(p)); break; }
    size_t n = (size_t)(q - p);
    char* piece = text_alloc(n);
    memcpy(piece, p, n);
    list_push(v.list, v_text_owned(piece));
    p = q + sl;
  }
  rabaa_release(text); rabaa_release(sep);
  return v;
}

static Value rabaa_join(Value list, Value sep) {
  if (list.type != V_LIST || sep.type != V_TEXT) {
    rabaa_release(list); rabaa_release(sep);
    rabaa_raise_full("join بتحتاج قائمة وفاصل نصي.", "قائمة ونص",
                     "مثال: call join with lines? and \"\\n\"");
  }
  size_t total = 1;
  for (int i = 0; i < list.list->len; i++) {
    Value item = list.list->items[i];
    char* s = rabaa_to_text(item);
    total += strlen(s) + strlen(sep.text);
    text_release(s);
  }
  char* out = text_alloc(total);
  size_t len = 0;
  for (int i = 0; i < list.list->len; i++) {
    char* s = rabaa_to_text(list.list->items[i]);
    size_t n = strlen(s);
    memcpy(out + len, s, n); len += n;
    text_release(s);
    if (i + 1 < list.list->len) {
      size_t m = strlen(sep.text);
      memcpy(out + len, sep.text, m); len += m;
    }
  }
  out[len] = 0;
  rabaa_release(list); rabaa_release(sep);
  return v_text_owned(out);
}
/* ===== نداء مكتبات C مباشرة (call_c) =====
   المكتبة بتتفتح مرة واحدة بـdlopen (LoadLibrary على ويندوز)، والدالة
   بتتدوّر بـdlsym. المترجم عارف التوقيع وقت البناء، فبيولّد نداء مباشر
   بالنوع الصح بدل أي حيلة varargs. */

typedef struct RabaaCLib { char* name; void* handle; struct RabaaCLib* next; } RabaaCLib;
static RabaaCLib* rabaa_c_libs = 0;

static void* rabaa_c_open_lib(const char* name) {
  RabaaCLib* node;
  size_t len;
  void* handle;
  for (node = rabaa_c_libs; node; node = node->next) {
    if (strcmp(node->name, name) == 0) return node->handle;
  }
#ifdef _WIN32
  handle = (void*)LoadLibraryA(name);
#else
  handle = dlopen(name, RTLD_NOW | RTLD_LOCAL);
#endif
  if (!handle) {
    char m[400];
    snprintf(m, sizeof m, "المكتبة «%s» مش موجودة.", name);
    rabaa_raise_full(m, "مسار أو اسم مكتبة موجودة على الجهاز",
                     "لينكس: libm.so.6 · ماك: libm.dylib · ويندوز: msvcrt.dll");
    return 0;
  }
  node = (RabaaCLib*)malloc(sizeof(RabaaCLib));
  if (!node) rabaa_raise("نفدت الذاكرة");
  len = strlen(name);
  node->name = (char*)malloc(len + 1);
  if (!node->name) rabaa_raise("نفدت الذاكرة");
  memcpy(node->name, name, len + 1);
  node->handle = handle;
  node->next = rabaa_c_libs;
  rabaa_c_libs = node;
  return node->handle;
}

static void* rabaa_c_symbol(void* handle, const char* name, const char* lib) {
#ifdef _WIN32
  void* fn = (void*)GetProcAddress((HMODULE)handle, name);
#else
  void* fn = dlsym(handle, name);
#endif
  if (!fn) {
    char m[400];
    snprintf(m, sizeof m, "الدالة «%s» مش موجودة في المكتبة «%s».", name, lib);
    rabaa_raise_full(m, "اسم دالة موجودة في المكتبة دي",
                     "اتأكد من الاسم بالحرف — البحث بيفرّق بين الحروف الكبيرة والصغيرة.");
  }
  return fn;
}

static void rabaa_c_arity_error(int want, int got) {
  char m[200];
  snprintf(m, sizeof m, "التوقيع بيقول %d وسيط، والقائمة فيها %d.", want, got);
  rabaa_raise_full(m, "عدد وسايط مطابق للتوقيع", "عدّل القائمة أو التوقيع.");
}

static void rabaa_c_arg_error(int index, const char* want, Value v) {
  char m[300];
  snprintf(m, sizeof m, "الوسيط %d نوعه %s والتوقيع عايز %s.", index,
           rabaa_type_name(v), want);
  char e[120];
  snprintf(e, sizeof e, "وسيط نوعه %s", want);
  rabaa_raise_full(m, e, "حوّل الوسيط قبل النداء، أو عدّل التوقيع.");
}

static void rabaa_c_int_error(int index) {
  char m[200];
  snprintf(m, sizeof m, "الوسيط %d عشري، والتوقيع عايز int.", index);
  rabaa_raise_full(m, "رقم صحيح",
                   "غيّر نوع الوسيط في التوقيع لـnumber، أو ابعت رقم صحيح.");
}

/* UTF-8 صحيح؟ نفس decode("utf-8") الصارم في المفسّر. */
static int rabaa_c_utf8_ok(const unsigned char* s) {
  while (*s) {
    if (*s < 0x80) { s++; continue; }
    if ((*s & 0xE0) == 0xC0) {
      if (*s < 0xC2 || (s[1] & 0xC0) != 0x80) return 0;
      s += 2;
    } else if ((*s & 0xF0) == 0xE0) {
      if ((s[1] & 0xC0) != 0x80 || (s[2] & 0xC0) != 0x80) return 0;
      if (*s == 0xE0 && s[1] < 0xA0) return 0;
      if (*s == 0xED && s[1] >= 0xA0) return 0;
      s += 3;
    } else if ((*s & 0xF8) == 0xF0) {
      if ((s[1] & 0xC0) != 0x80 || (s[2] & 0xC0) != 0x80 ||
          (s[3] & 0xC0) != 0x80) return 0;
      if (*s == 0xF0 && s[1] < 0x90) return 0;
      if (*s > 0xF4 || (*s == 0xF4 && s[1] >= 0x90)) return 0;
      s += 4;
    } else {
      return 0;
    }
  }
  return 1;
}

static Value rabaa_c_text_result(const char* p, const char* fn) {
  char m[400];
  if (!p) {
    snprintf(m, sizeof m, "الدالة «%s» رجّعت مؤشر فاضي بدل نص.", fn);
    rabaa_raise_full(m, "نص UTF-8", "اتأكد إن الدالة بترجّع نص فعلًا.");
  }
  if (!rabaa_c_utf8_ok((const unsigned char*)p)) {
    snprintf(m, sizeof m, "الدالة «%s» رجّعت بايتات مش UTF-8.", fn);
    rabaa_raise_full(m, "نص UTF-8 صحيح",
                     "حوّل النص لـUTF-8 في C قبل ما ترجّعه.");
  }
  return v_text(p);
}

/* ===== شبكة مؤمّنة: https_get عبر libcurl =====
   libcurl بيتفتح بـdlopen (زي call_c)، فمفيش هيدرز ولا -lcurl وقت البناء.
   نفس قواعد المفسّر: مهلة 10 ثواني، حد 10 ميجا، وحالة غير 200 خطأ.
   الشهادة: RABAA_CA_FILE لو موجود يتحط CAINFO. */

#ifdef _WIN32
#define RABAA_CURL_LIB "libcurl.dll"
#elif defined(__APPLE__)
#define RABAA_CURL_LIB "libcurl.dylib"
#else
#define RABAA_CURL_LIB "libcurl.so.4"
#endif

#define RABAA_CURLOPT_URL 10002
#define RABAA_CURLOPT_WRITEDATA 10001
#define RABAA_CURLOPT_WRITEFUNCTION 20011
#define RABAA_CURLOPT_FOLLOWLOCATION 52
#define RABAA_CURLOPT_TIMEOUT 13
#define RABAA_CURLOPT_USERAGENT 10018
#define RABAA_CURLOPT_SSL_VERIFYPEER 64
#define RABAA_CURLOPT_SSL_VERIFYHOST 81
#define RABAA_CURLOPT_CAINFO 10065
#define RABAA_CURLINFO_RESPONSE_CODE 2097154

typedef void RabaaCURL;
typedef struct { char* data; size_t len; size_t cap; int too_big; } RabaaCBuf;

typedef struct RabaaCurlFns {
  int ready;
  RabaaCURL* (*easy_init)(void);
  int (*setopt)(RabaaCURL*, int, ...);
  int (*perform)(RabaaCURL*);
  int (*getinfo)(RabaaCURL*, int, ...);
  void (*cleanup)(RabaaCURL*);
} RabaaCurlFns;

static RabaaCurlFns rabaa_curl;

static RabaaCurlFns* rabaa_curl_load(void) {
  void* lib;
  if (rabaa_curl.ready) return &rabaa_curl;
  lib = rabaa_c_open_lib(RABAA_CURL_LIB);
  if (!lib) {
    rabaa_raise_full("مكتبة libcurl مش موجودة، وhttps_get محتاجها.",
                     "libcurl مثبتة على الجهاز",
                     "لينكس: sudo apt install libcurl4 · ماك: brew install curl · "
                     "ويندوز: نزّل curl لويندوز");
    return 0;
  }
  rabaa_curl.easy_init = (RabaaCURL* (*)(void))
      rabaa_c_symbol(lib, "curl_easy_init", RABAA_CURL_LIB);
  rabaa_curl.setopt = (int (*)(RabaaCURL*, int, ...))
      rabaa_c_symbol(lib, "curl_easy_setopt", RABAA_CURL_LIB);
  rabaa_curl.perform = (int (*)(RabaaCURL*))
      rabaa_c_symbol(lib, "curl_easy_perform", RABAA_CURL_LIB);
  rabaa_curl.getinfo = (int (*)(RabaaCURL*, int, ...))
      rabaa_c_symbol(lib, "curl_easy_getinfo", RABAA_CURL_LIB);
  rabaa_curl.cleanup = (void (*)(RabaaCURL*))
      rabaa_c_symbol(lib, "curl_easy_cleanup", RABAA_CURL_LIB);
  rabaa_curl.ready = 1;
  return &rabaa_curl;
}

static size_t rabaa_https_write(char* piece, size_t size, size_t count,
                                void* user) {
  RabaaCBuf* buf = (RabaaCBuf*)user;
  size_t n = size * count;
  if (buf->too_big) return 0;
  if (buf->len + n > (size_t)RABAA_HTTP_MAX_BODY) {
    buf->too_big = 1;
    return 0;
  }
  if (buf->len + n + 1 > buf->cap) {
    size_t cap = buf->cap ? buf->cap : 8192;
    char* grown;
    while (cap < buf->len + n + 1) cap *= 2;
    grown = (char*)realloc(buf->data, cap);
    if (!grown) rabaa_raise("نفدت الذاكرة");
    buf->data = grown;
    buf->cap = cap;
  }
  memcpy(buf->data + buf->len, piece, n);
  buf->len += n;
  buf->data[buf->len] = 0;
  return n;
}

static Value rabaa_https_get(Value url) {
  char host[256];
  char path[2048];
  int port = 443;
  RabaaCurlFns* curl;
  RabaaCURL* handle;
  RabaaCBuf buf;
  const char* ca_file;
  int rc;
  long status = 0;

  if (url.type != V_TEXT) {
    char m[300];
    snprintf(m, sizeof m, "https_get بتحتاج رابط نصي، ووجدت %s.",
             rabaa_type_name(url));
    rabaa_release(url);
    rabaa_raise_full(m, "نص فيه الرابط",
                     "مثال: call https_get with \"https://example.com/\"");
  }
  if (!rabaa_http_parse_url(url.text, "https://", 443, host, sizeof host,
                            &port, path, sizeof path)) {
    char m[900];
    snprintf(m, sizeof m, "الرابط «%s» مش رابط https صحيح.", url.text);
    rabaa_release(url);
    rabaa_raise_full(m, "رابط زي https://example.com/path",
                     "ابدأ الرابط بـ https:// واكتب اسم السيرفر.");
  }
  rabaa_release(url);
  curl = rabaa_curl_load();
  buf.data = 0;
  buf.len = 0;
  buf.cap = 0;
  buf.too_big = 0;
  handle = curl->easy_init();
  if (!handle) rabaa_raise_full("مش قادر أجهّز طلب https.", "طلب https جاهز",
                               "حاول تاني.");
  {
    char full[2400];
    snprintf(full, sizeof full, "https://%s:%d%s", host, port, path);
    curl->setopt(handle, RABAA_CURLOPT_URL, full);
  }
  curl->setopt(handle, RABAA_CURLOPT_WRITEFUNCTION, rabaa_https_write);
  curl->setopt(handle, RABAA_CURLOPT_WRITEDATA, &buf);
  curl->setopt(handle, RABAA_CURLOPT_FOLLOWLOCATION, 1L);
  curl->setopt(handle, RABAA_CURLOPT_TIMEOUT, (long)RABAA_HTTP_TIMEOUT_SEC);
  curl->setopt(handle, RABAA_CURLOPT_USERAGENT, "rabaa");
  curl->setopt(handle, RABAA_CURLOPT_SSL_VERIFYPEER, 1L);
  curl->setopt(handle, RABAA_CURLOPT_SSL_VERIFYHOST, 2L);
  ca_file = getenv("RABAA_CA_FILE");
  if (ca_file && ca_file[0]) curl->setopt(handle, RABAA_CURLOPT_CAINFO, ca_file);
  rc = curl->perform(handle);
  curl->getinfo(handle, RABAA_CURLINFO_RESPONSE_CODE, &status);
  curl->cleanup(handle);
  if (buf.too_big) {
    char m[300];
    free(buf.data);
    snprintf(m, sizeof m, "الرد أكبر من الحد (%d بايت).",
             (int)RABAA_HTTP_MAX_BODY);
    rabaa_raise_full(m, "رد أصغر من الحد",
                     "اطلب مسار أصغر، أو ارفع الحد في الكود.");
  }
  if (rc != 0) {
    char m[600];
    free(buf.data);
    if (rc == 6 || rc == 7) {
      snprintf(m, sizeof m, "مش قادر أوصل للسيرفر «%s:%d».", host, port);
      char e[200];
      snprintf(e, sizeof e, "سيرفر شغال على العنوان ده على بورت %d", port);
      rabaa_raise_full(m, e, "اتأكد من اسم السيرفر والمنفذ والاتصال بالشبكة.");
    }
    if (rc == 28) {
      snprintf(m, sizeof m, "السيرفر «%s:%d» ما ردّش في %d ثانية.", host,
               port, RABAA_HTTP_TIMEOUT_SEC);
      char e[120];
      snprintf(e, sizeof e, "رد في أقل من %d ثانية", RABAA_HTTP_TIMEOUT_SEC);
      rabaa_raise_full(m, e, "حاول تاني، أو اتأكد إن السيرفر شغال.");
    }
    if (rc == 60 || rc == 51 || rc == 53 || rc == 54 || rc == 58 || rc == 59 ||
        rc == 64 || rc == 66 || rc == 77 || rc == 80 || rc == 82 || rc == 83 ||
        rc == 90 || rc == 91) {
      snprintf(m, sizeof m, "شهادة السيرفر «%s» مش موثوقة.", host);
      rabaa_raise_full(m, "شهادة موثوقة من جهة معروفة",
                       "لو السيرفر بتاعك: حدّد شهادته في RABAA_CA_FILE.");
    }
    if (rc == 35) {
      snprintf(m, sizeof m, "اتصال TLS بالسيرفر «%s» فشل.", host);
      rabaa_raise_full(m, "اتصال TLS سليم",
                       "اتأكد إن السيرفر بيدعم TLS 1.2 أو أحدث.");
    }
    snprintf(m, sizeof m, "طلب https للسيرفر «%s:%d» فشل.", host, port);
    rabaa_raise_full(m, "طلب ناجح", "جرّب تاني، أو اتأكد إن الرابط صح.");
  }
  if (status != 200) {
    char m[300];
    free(buf.data);
    snprintf(m, sizeof m, "السيرفر رد بحالة %ld بدل 200.", status);
    rabaa_raise_full(m, "حالة 200",
                     "اتأكد من المسار؛ 404 معناه المسار مش موجود.");
  }
  if (!buf.data) return v_text("");
  {
    /* النص الراجع لازم يتخصّص بـtext_alloc (قبله Header لعدّ المراجع)،
       مش malloc عادي؛ غير كده text_release بيمسح ذاكرة غلط. */
    char* out = text_alloc(buf.len);
    memcpy(out, buf.data, buf.len);
    out[buf.len] = 0;
    free(buf.data);
    return v_text_owned(out);
  }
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


BINOPS = {"-": 1, "*": 2, "/": 3, "%": 4}
CMPOPS = {"==": 0, "!=": 1, "<": 2, ">": 3, "<=": 4, ">=": 5}


_CANONICAL = None


def canonical_builtin(name):
    """الاسم العربي للدالة المدمجة -> اسمها الكانوني.

    المفسّر بيعرف الأسماء العربية وقت النداء، والمترجم لازم يعمل نفس الحاجة،
    وإلا البرنامج العربي بيتترجم لنداء دالة مش موجودة (f_قرب).
    """
    global _CANONICAL
    if _CANONICAL is None:
        table = {}
        try:
            import lang as _lang
            for canonical, arabic in _lang.BUILTIN_ARABIC.items():
                table[arabic] = canonical
                table[_lang.strip_tashkeel(arabic)] = canonical
        except Exception:
            pass
        _CANONICAL = table
    return _CANONICAL.get(name, name)


class CGen(object):
    """بيولّد C بملكية واضحة للذاكرة.

    القاعدة: كل تعبير بيرجّع قيمة مملوكة، وكل دالة بتستهلك وسائطها،
    والمتغير المحلي بيتحرر في آخر البلوك، والمعلمة بتتحرر في آخر الدالة.
    """

    def __init__(self, program, src_lines):
        self.program = program
        # أنواع السجلات المعرّفة في البرنامج: الاسم → [أسماء الحقول]
        self.records = {}
        for node in program:
            if getattr(node, "kind", None) == "RecordDef":
                self.records[node.a] = [f[0] for f in node.b]
        self.src_lines = src_lines
        self.body = []
        # بلوكات try اللي بنولّد جواها دلوقتي: كل واحدة بتجمع المتغيّرات
        # اللي لازم تتحرر لو الخطأ قفز للـcatch.
        self.try_hoists = []
        self.protos = []
        self.globals = []
        self.indent = 1
        self.funcs = {}
        self.in_func = False
        self.scopes = [[]]
        self.params = []
        self.lits = {}
        self.lit_decls = []
        # نداءات C: (المكتبة، الدالة، التوقيع) → اسم الدالة المولّدة
        self.c_helpers = {}
        self.c_decls = []

    # ------------------------------------------------------------ أدوات
    def emit(self, text):
        self.body.append("  " * self.indent + text)

    def is_local(self, name):
        if name in self.params:
            return True
        for scope in self.scopes:
            if name in scope:
                return True
        return False

    def ref(self, name):
        return ("l_" if self.is_local(name) else "g_") + name

    def literal(self, text):
        if text not in self.lits:
            idx = len(self.lits)
            self.lits[text] = idx
            data = c_string(text)
            size = len(text.encode("utf-8")) + 1
            self.lit_decls.append(
                "static struct { Header h; char data[%d]; } rabaa_lit_%d = "
                "{ { RABAA_STATIC_REFS }, %s };" % (size, idx, data))
        # مُهيّئ بالاسم: لو بنية Value اتغيّرت، الترتيب مش هيبوظ.
        return ("(Value){ .type = V_TEXT, .text = rabaa_lit_%d.data }"
                % self.lits[text])

    def release_scope(self, names):
        for name in reversed(names):
            self.emit("rabaa_release(l_%s);" % name)

    def release_all(self):
        for scope in reversed(self.scopes):
            for name in reversed(scope):
                self.emit("rabaa_release(l_%s);" % name)
        for name in reversed(self.params):
            self.emit("rabaa_release(l_%s);" % name)

    # ------------------------------------------------------------ البرنامج
    def generate(self):
        self.collect_globals(self.program)
        for node in self.program:
            if node.kind == "FuncDef":
                self.funcs[node.a] = node
                params = ", ".join("Value l_%s" % p[0] for p in node.b) or "void"
                self.protos.append("static Value f_%s(%s);" % (node.a, params))
        func_texts = []
        for node in self.program:
            if node.kind == "FuncDef":
                func_texts.append(self.gen_function(node))
        main_body = []
        self.body = main_body
        self.indent = 1
        self.scopes = [[]]
        self.params = []
        self.in_func = False
        for node in self.program:
            if node.kind == "FuncDef":
                continue
            self.stmt(node)

        source_lines = ", ".join(c_string(l) for l in self.src_lines) or '""'
        parts = ["/* خريطة سطور اللغة (سطر C ← سطر اللغة) */",
                 "static const char* rabaa_source[] = { %s };" % source_lines,
                 "static const int rabaa_source_count = %d;" % len(self.src_lines),
                 RUNTIME]
        if self.lit_decls:
            parts.append("\n".join(self.lit_decls))
        if self.c_decls:
            parts.append("\n\n".join(self.c_decls))
        if self.protos:
            parts.append("\n".join(self.protos))
        parts.extend(func_texts)
        if self.globals:
            parts.append("\n".join("static Value g_%s;" % n for n in self.globals))
        parts.append("int main(int argc, char** argv) {")
        parts.append("  rabaa_argc = argc > 1 ? argc - 1 : 0;")
        parts.append("  rabaa_argv = argc > 1 ? argv + 1 : argv;")
        parts.append('  { const char* _ms = getenv("RABAA_MAX_STEPS");'
                     ' if (_ms && atol(_ms) > 0) rabaa_max_steps = atol(_ms); }')
        parts.append("  rabaa_depth_init();")
        parts.append("\n".join(main_body) if main_body else "  (void)0;")
        parts.append("  return 0;")
        parts.append("}")
        return "\n".join(parts) + "\n"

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
        saved_scopes, saved_params = self.scopes, self.params
        self.body = []
        self.indent = 1
        self.in_func = True
        self.scopes = [[]]
        self.params = [p[0] for p in node.b]
        self.emit("rabaa_enter();")
        for s in node.c:
            self.stmt(s)
        self.release_all()
        self.emit("rabaa_leave();")
        self.emit("return v_nothing();")
        text = "\n".join(self.body)
        self.body, self.indent = saved_body, saved_indent
        self.scopes, self.params = saved_scopes, saved_params
        self.in_func = False
        return "static Value f_%s(%s) {\n%s\n}" % (node.a, params, text)

    # ------------------------------------------------------------ جمل
    def stmt(self, node):
        self.emit("rabaa_line = %d;" % node.line)
        k = node.kind
        if k == "Declare":
            return self.do_declare(node)
        if k == "Set":
            self.emit("{")
            self.indent += 1
            self.emit("Value _t = %s;" % self.expr(node.b))
            self.emit("rabaa_release(%s);" % self.ref(node.a))
            self.emit("%s = _t;" % self.ref(node.a))
            self.indent -= 1
            self.emit("}")
            return None
        if k == "Print":
            self.emit("rabaa_print(%s);" % self.expr(node.a))
            return None
        if k == "Add":
            self.emit("rabaa_add_to(&%s, %s);" % (self.ref(node.a), self.expr(node.b)))
            return None
        if k == "Put":
            self.emit("rabaa_put(&%s, %s, %s);" % (self.ref(node.a), self.expr(node.b),
                                                   c_string(node.a)))
            return None
        if k == "SetAt":
            self.emit("{ Value _v = %s; Value _i = %s; "
                      "rabaa_set_at(&%s, _i, _v, %s); }"
                      % (self.expr(node.c), self.expr(node.b), self.ref(node.a),
                         c_string(node.a)))
            return None
        if k == "Delete":
            self.emit("{ Value _i = %s; rabaa_delete_at(&%s, _i, %s); }"
                      % (self.expr(node.b), self.ref(node.a), c_string(node.a)))
            return None
        if k == "Insert":
            self.emit("{ Value _v = %s; Value _i = %s; "
                      "rabaa_insert_at(&%s, _i, _v); }"
                      % (self.expr(node.c), self.expr(node.b), self.ref(node.a)))
            return None
        if k == "ExprStmt":
            self.emit("{ Value _t = %s; rabaa_release(_t); }" % self.expr(node.a))
            return None
        if k == "Return":
            self.emit("{")
            self.indent += 1
            if node.a is None:
                self.emit("Value _r = v_nothing();")
            else:
                self.emit("Value _r = %s;" % self.expr(node.a))
            self.release_all()
            self.emit("rabaa_leave();")
            self.emit("return _r;")
            self.indent -= 1
            self.emit("}")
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
            self.emit("{")
            self.indent += 1
            self.emit("int _loop_prev%d = rabaa_loop_line;" % node.line)
            self.emit("rabaa_loop_line = %d;" % node.line)
            self.emit("while (rabaa_truth(%s)) {" % self.expr(node.a))
            self.indent += 1
            self.emit("rabaa_line = %d;" % node.line)
            self.emit("rabaa_tick();")
            self.indent -= 1
            self.block(node.b)
            self.emit("}")
            self.emit("rabaa_loop_line = _loop_prev%d;" % node.line)
            self.indent -= 1
            self.emit("}")
            return None
        if k == "Each":
            return self.do_each(node)
        if k == "Try":
            return self.do_try(node)
        if k in ("FuncDef", "RecordDef"):
            return None          # تعريفات، مش جمل تنفيذية
        if k == "Export":
            return None
        raise BackendError("جملة مش مدعومة في مترجم C: %s" % k)

    def block(self, stmts):
        self.scopes.append([])
        self.indent += 1
        for s in stmts:
            self.stmt(s)
        self.release_scope(self.scopes[-1])
        self.indent -= 1
        self.scopes.pop()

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
            elif tname == "list" or (isinstance(tname, str) and
                                     tname.startswith("list of ")):
                value = "v_list()"
            elif tname == "map":
                value = "v_map()"
            else:
                value = "v_nothing()"
        if self.in_func and not self.is_local(name):
            self.scopes[-1].append(name)
            # جوه بلوك try مباشرة: التعريف بيتطلع فوق الـif بتاع setjmp
            # عشان الـcatch يقدر يحرّر القيمة لو الخطأ قفز. التعريف بيتعمل
            # بـnothing عشان لو الخطأ حصل قبل الإسناد التحرير يبقى آمن.
            if (self.try_hoists
                    and self.scopes[-1] is self.try_hoists[-1]["scope"]):
                self.try_hoists[-1]["decls"].append(name)
                self.emit("l_%s = %s;" % (name, value))
            else:
                self.emit("Value l_%s = %s;" % (name, value))
            return None
        target = self.ref(name)
        self.emit("{")
        self.indent += 1
        self.emit("Value _t = %s;" % value)
        self.emit("rabaa_release(%s);" % target)
        self.emit("%s = _t;" % target)
        self.indent -= 1
        self.emit("}")
        return None

    def do_each(self, node):
        var = node.a[0]
        n = len(self.body)
        seq = "_s%d" % n
        idx = "_i%d" % n
        ptr = "_p%d" % n
        size = "_n%d" % n
        piece = "_c%d" % n
        self.emit("{")
        self.indent += 1
        self.emit("Value %s = %s;" % (seq, self.expr(node.b)))
        self.emit("int _loop_prev%d = rabaa_loop_line;" % n)
        self.emit("rabaa_loop_line = %d;" % node.line)
        self.emit("if (%s.type == V_TEXT) {" % seq)
        self.indent += 1
        self.emit("const char* %s = %s.text;" % (ptr, seq))
        self.emit("while (*%s) {" % ptr)
        self.indent += 1
        self.emit("rabaa_line = %d;" % node.line)
        self.emit("rabaa_tick();")
        self.emit("int %s = utf8_char_len((unsigned char)*%s);" % (size, ptr))
        self.emit("char* %s = text_alloc((size_t)%s);" % (piece, size))
        self.emit("memcpy(%s, %s, (size_t)%s);" % (piece, ptr, size))
        self.emit("Value l_%s = v_text_owned(%s);" % (var, piece))
        self.scopes.append([var])
        for s in node.c:
            self.stmt(s)
        self.release_scope([var])
        self.scopes.pop()
        self.emit("%s += %s;" % (ptr, size))
        self.indent -= 1
        self.emit("}")
        self.indent -= 1
        self.emit("} else if (%s.type == V_LIST) {" % seq)
        self.indent += 1
        self.emit("for (int %s = 0; %s < %s.list->len; %s++) {"
                  % (idx, idx, seq, idx))
        self.indent += 1
        self.emit("rabaa_line = %d;" % node.line)
        self.emit("rabaa_tick();")
        self.emit("Value l_%s = rabaa_retain(%s.list->items[%s]);"
                  % (var, seq, idx))
        self.scopes.append([var])
        for s in node.c:
            self.stmt(s)
        self.release_scope([var])
        self.scopes.pop()
        self.indent -= 1
        self.emit("}")
        self.indent -= 1
        self.emit("} else {")
        self.indent += 1
        self.emit("rabaa_release(%s);" % seq)
        self.emit("rabaa_raise(\"each بتحتاج قائمة أو نص بعد in\");")
        self.indent -= 1
        self.emit("}")
        self.emit("rabaa_release(%s);" % seq)
        self.emit("rabaa_loop_line = _loop_prev%d;" % n)
        self.indent -= 1
        self.emit("}")
        return None

    def do_try(self, node):
        n = len(self.body)
        hoist = {"decls": [], "scope": None}
        self.emit("{")
        self.indent += 1
        self.emit("int _d%d = rabaa_jmp_depth;" % n)
        self.emit("int _cd%d = rabaa_call_depth;" % n)
        self.emit("if (_d%d >= RABAA_MAX_TRY) {" % n)
        self.emit("  rabaa_raise(\"try متداخل أكتر من %d مرة.\");" % 64)
        self.emit("}")
        decl_at = len(self.body)
        decl_indent = "  " * self.indent
        self.emit("/* __hoist_%d__ */" % n)
        self.emit("if (setjmp(rabaa_jmp[_d%d]) == 0) {" % n)
        self.emit("  rabaa_jmp_depth = _d%d + 1;" % n)
        saved = list(self.scopes)
        self.indent += 1
        body_scope = []
        self.scopes.append(body_scope)
        hoist["scope"] = body_scope
        self.try_hoists.append(hoist)
        for s in node.a:
            self.stmt(s)
        self.try_hoists.pop()
        self.release_scope(body_scope)
        self.scopes.pop()
        self.scopes = saved
        self.indent -= 1
        self.emit("    rabaa_jmp_depth = _d%d;" % n)
        self.emit("} else {")
        self.indent += 1
        self.emit("rabaa_jmp_depth = _d%d;" % n)
        self.emit("rabaa_call_depth = _cd%d;" % n)
        for nm in reversed(hoist["decls"]):
            self.emit("rabaa_release(l_%s);" % nm)
        self.emit("Value l_%s = rabaa_error_value();" % node.b[0])
        self.scopes.append([node.b[0]])
        for s in node.c:
            self.stmt(s)
        self.release_scope(self.scopes[-1])
        self.scopes.pop()
        self.indent -= 1
        self.emit("}")
        self.indent -= 1
        self.emit("}")
        if hoist["decls"]:
            lines = ["%sValue l_%s = v_nothing();" % (decl_indent, nm)
                     for nm in hoist["decls"]]
            self.body[decl_at] = "\n".join(lines)
        else:
            self.body[decl_at] = ""
        return None

    # ------------------------------------------------------------ نداء C
    C_C_RET = {"number": "double", "int": "long long",
               "text": "const char*", "none": "void"}
    C_C_ARG = {"number": "double", "int": "long long",
               "text": "const char*"}

    def emit_call_c(self, node):
        """نداء مكتبة C: المكتبة والدالة والتوقيع لازم مكتوبين بالحرف.

        السبب: المترجم بيولّد نداء مباشر بنوع الرجوع والوسايط، فمحتاج
        يعرفهم وقت البناء. المفسّر بيقبل متغيّرات، والمترجم لأ — ودي
        حدوده المكتوبة في الوثائق.
        """
        from lang import parse_c_signature

        if len(node.b) != 4:
            raise BackendError("call_c بتاخد 4 وسايط: المكتبة والدالة والتوقيع وقائمة.")
        lib_node, fn_node, sig_node, list_node = node.b
        for part, label in ((lib_node, "اسم المكتبة"),
                            (fn_node, "اسم الدالة"),
                            (sig_node, "التوقيع")):
            if part.kind != "Lit" or not isinstance(part.a, str):
                raise BackendError(
                    "في المترجم، %s في call_c لازم يتكتب نصًا بالحرف "
                    "(مش متغيّر)، عشان المترجم يولّد نداء C بالنوع الصح."
                    % label)
        if list_node.kind != "ListLit":
            raise BackendError(
                "في المترجم، وسايط call_c لازم تتكتب قائمة بالحرف، "
                "زي [9.0]، مش متغيّر.")
        parsed = parse_c_signature(sig_node.a)
        if parsed is None:
            raise BackendError("التوقيع «%s» مش مفهوم. مثال: number(number) "
                             "أو text(text, int)" % sig_node.a)
        ret_type, arg_types = parsed
        if len(list_node.a) != len(arg_types):
            raise BackendError("التوقيع بيقول %d وسيط، والقائمة فيها %d."
                             % (len(arg_types), len(list_node.a)))
        key = (lib_node.a, fn_node.a, sig_node.a)
        name = self.c_helpers.get(key)
        if name is None:
            name = "rabaa_c_%d" % (len(self.c_helpers) + 1)
            self.c_helpers[key] = name
            self.c_decls.append(self.gen_call_c_helper(
                name, lib_node.a, fn_node.a, ret_type, arg_types))
        if list_node.a:
            values = ", ".join(self.expr(a) for a in list_node.a)
            return "%s((Value[]){%s}, %d)" % (name, values, len(list_node.a))
        return "%s((Value*)0, 0)" % name

    def gen_call_c_helper(self, name, lib, func, ret_type, arg_types):
        """دالة C واحدة لكل (مكتبة، دالة، توقيع): فتح مرة واحدة ونداء مباشر."""
        out = []
        out.append("/* call_c: %s · %s · %s(%s) */"
                   % (lib, func, ret_type, ", ".join(arg_types)))
        out.append("static Value %s(Value* args, int count) {" % name)
        out.append("  static void* fn = 0;")
        out.append("  if (count != %d) rabaa_c_arity_error(%d, count);"
                   % (len(arg_types), len(arg_types)))
        for i, want in enumerate(arg_types):
            if want == "text":
                out.append("  if (args[%d].type != V_TEXT) "
                           "rabaa_c_arg_error(%d, \"text\", args[%d]);"
                           % (i, i + 1, i))
                continue
            out.append("  if (args[%d].type != V_NUM) "
                       "rabaa_c_arg_error(%d, \"%s\", args[%d]);"
                       % (i, i + 1, want, i))
            if want == "int":
                out.append("  if (!args[%d].is_int) rabaa_c_int_error(%d);"
                           % (i, i + 1))
        out.append("  if (!fn) fn = rabaa_c_symbol(rabaa_c_open_lib(%s), %s, %s);"
                   % (c_string(lib), c_string(func), c_string(lib)))
        proto = ", ".join(self.C_C_ARG[t] for t in arg_types) or "void"
        ret_c = self.C_C_RET[ret_type]
        call_args = []
        for i, want in enumerate(arg_types):
            if want == "int":
                call_args.append("args[%d].inum" % i)
            elif want == "text":
                call_args.append("args[%d].text" % i)
            else:
                call_args.append("args[%d].num" % i)
        out.append("  {")
        out.append("    %s (*call)(%s) = (%s (*)(%s))fn;"
                   % (ret_c, proto, ret_c, proto))
        if ret_type == "none":
            out.append("    call(%s);" % ", ".join(call_args))
            for i in range(len(arg_types)):
                out.append("    rabaa_release(args[%d]);" % i)
            out.append("    return v_nothing();")
        else:
            out.append("    %s result = call(%s);"
                       % (ret_c, ", ".join(call_args)))
            for i in range(len(arg_types)):
                out.append("    rabaa_release(args[%d]);" % i)
            if ret_type == "number":
                out.append("    return v_num(result);")
            elif ret_type == "int":
                out.append("    return v_int((long long)result);")
            else:
                out.append("    return rabaa_c_text_result(result, %s);"
                           % c_string(func))
        out.append("  }")
        out.append("}")
        return "\n".join(out)

    # ------------------------------------------------------------ تعبيرات
    def expr(self, node):
        k = node.kind
        if k == "Lit":
            t = type_of_lit(node.a)
            if t == "number":
                if isinstance(node.a, int) and not isinstance(node.a, bool):
                    return "v_int(%dLL)" % node.a
                return "v_num(%s)" % fmt_number(node.a)
            if t == "text":
                return self.literal(node.a)
            return "v_truth(%d)" % (1 if node.a else 0)
        if k == "Name":
            return "rabaa_retain(%s)" % self.ref(node.a)
        if k == "Neg":
            return "rabaa_neg(%s)" % self.expr(node.a)
        if k == "Not":
            return "v_truth(!rabaa_truth(%s))" % self.expr(node.a)
        if k == "And":
            return "({ int _b = rabaa_truth(%s); _b ? v_truth(rabaa_truth(%s)) : v_truth(0); })" % (
                self.expr(node.a), self.expr(node.b))
        if k == "Or":
            return "({ int _b = rabaa_truth(%s); _b ? v_truth(1) : v_truth(rabaa_truth(%s)); })" % (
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
            name = node.b.a if node.b.kind == "Name" else "القيمة"
            return "rabaa_take(%s, %s, %s)" % (self.expr(node.a), self.expr(node.b),
                                              c_string(name))
        if k == "Pop":
            if node.b.kind == "Name":
                return "rabaa_pop_at(&%s, %s, %s)" % (self.ref(node.b.a),
                                                     self.expr(node.a),
                                                     c_string(node.b.a))
            # pop من تعبير مش اسم: بنقيّم التعبير في متغيّر مؤقت ونعمل pop منه،
            # زي المفسّر ما بيعمل pop على القيمة اللي رجعت من التعبير.
            return ("({ Value _s = %s; Value _r = rabaa_pop_at(&_s, %s, "
                    "\"القيمة\"); rabaa_release(_s); _r; })"
                    % (self.expr(node.b), self.expr(node.a)))
        if k == "MapLit":
            if not node.a:
                return "v_map()"
            keys = ", ".join(c_string(key) for key, _value in node.a)
            vals = ", ".join(self.expr(value) for _key, value in node.a)
            return "rabaa_map_of(%d, (const char*[]){%s}, (Value[]){%s})" % (
                len(node.a), keys, vals)
        if k == "Call":
            name = node.a
            args = ", ".join(self.expr(a) for a in node.b)
            if name in self.records:
                fields = self.records[name]
                keys = ", ".join(c_string(f) for f in fields)
                return ("rabaa_record_of(%d, %s, (const char*[]){%s}, "
                        "(Value[]){%s})"
                        % (len(fields), c_string(name), keys, args))
            # دالة عرّفها البرنامج بنفس الاسم ليها الأولوية على الاسم العربي
            if name not in self.funcs:
                name = canonical_builtin(name)
            if name == "count":
                return "rabaa_count(%s)" % args
            if name == "sqrt":
                return "rabaa_sqrt(%s)" % args
            if name == "pow":
                return "rabaa_pow(%s)" % args
            if name == "sum":
                return "rabaa_sum(%s)" % args
            if name == "slice":
                return "rabaa_slice(%s)" % args
            if name == "sign":
                return "rabaa_sign(%s)" % args
            if name == "args":
                return "rabaa_args()"
            if name == "exit":
                return "rabaa_exit_prog(%s)" % args
            if name == "write_stderr":
                return "rabaa_write_stderr(%s)" % args
            if name == "check":
                return "rabaa_check(%s)" % args
            if name == "text":
                return "rabaa_text_of(%s)" % args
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
            if name == "substring":
                return "rabaa_substring(%s)" % args
            if name == "ord":
                return "rabaa_ord(%s)" % args
            if name == "chr":
                return "rabaa_chr(%s)" % args
            if name == "upper":
                return "rabaa_case(%s, 1)" % args
            if name == "lower":
                return "rabaa_case(%s, 0)" % args
            if name == "keys":
                return "rabaa_keys(%s)" % args
            if name == "sort":
                return 'rabaa_sort(%s, 0, "sort")' % args
            if name == "sort_desc":
                return 'rabaa_sort(%s, 1, "sort_desc")' % args
            if name == "reverse":
                return "rabaa_reverse(%s)" % args
            if name == "round":
                return "rabaa_round(%s)" % args
            if name == "floor":
                return "rabaa_floor(%s)" % args
            if name == "ceil":
                return "rabaa_ceil(%s)" % args
            if name == "abs":
                return "rabaa_abs_value(%s)" % args
            if name == "min":
                return 'rabaa_extreme(%s, 0, "min")' % args
            if name == "max":
                return 'rabaa_extreme(%s, 1, "max")' % args
            if name == "now":
                return "rabaa_now()"
            if name == "today":
                return "rabaa_today()"
            if name == "clock":
                return "rabaa_clock()"
            if name == "date_text":
                return "rabaa_date_text(%s)" % args
            if name == "json_parse":
                return "rabaa_json_parse(%s)" % args
            if name == "json_text":
                return "rabaa_json_text(%s)" % args
            if name == "append_file":
                return "rabaa_append_file(%s)" % args
            if name == "read_lines":
                return "rabaa_read_lines(%s)" % args
            if name == "open_file":
                return "rabaa_open_file(%s)" % args
            if name == "read_from":
                return "rabaa_read_from(%s)" % args
            if name == "write_to":
                return "rabaa_write_to(%s)" % args
            if name == "close_file":
                return "rabaa_close_file(%s)" % args
            if name == "http_get":
                return "rabaa_http_get(%s)" % args
            if name == "https_get":
                return "rabaa_https_get(%s)" % args
            if name == "call_c":
                return self.emit_call_c(node)
            if name == "trim":
                return "rabaa_trim(%s)" % args
            if name == "replace":
                return "rabaa_replace(%s)" % args
            if name == "starts_with":
                return "rabaa_starts_with(%s)" % args
            if name == "ends_with":
                return "rabaa_ends_with(%s)" % args
            if name == "index_of":
                return "rabaa_index_of(%s)" % args
            if name == "repeat":
                return "rabaa_repeat(%s)" % args
            if name == "lines":
                return "rabaa_lines(%s)" % args
            return "f_%s(%s)" % (name, args if args else "")
        raise BackendError("تعبير مش مدعوم في مترجم C: %s" % k)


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


def cc_missing_message(cc, err=None):
    """رسالة لغة لما مترجم C مش موجود أو مش قابل للتنفيذ (بدل Traceback).

    بنسأل الجهاز بنفسنا بدل ما نصدّق نوع الاستثناء: بعض الأنظمة بترجّع
    PermissionError حتى لو الاسم مش موجود خالص.
    """
    if os.sep in cc or (os.altsep and os.altsep in cc):
        found = cc if os.path.exists(cc) else None
    else:
        found = shutil.which(cc)
    if found is None:
        problem = "مفيش مترجم C اسمه «%s» على الجهاز." % cc
    else:
        problem = "«%s» موجود بس مش قادر أشغّله." % cc
    return ("المشكلة: %s\n"
            "المتوقع: مترجم C شغّال، زي cc أو gcc\n"
            "الإصلاح: نزّل مترجم C (لينكس: sudo apt install gcc، "
            "وندوز: MinGW)، أو حدّد اسمه: rabaa build --cc gcc برنامج.lang"
            % problem)


def build(program, src_lines, source_path, cc=None, out=None, keep_c=True,
          extra_flags=None):
    """يولّد C ويبني ملف تنفيذي. بيرجّع (exe_path, c_path, log, ok).

    اسم المترجم: cc، وبعده RABAA_CC، وبعده cc.
    """
    cc = cc or os.environ.get("RABAA_CC") or "cc"
    c_source = generate_c(program, src_lines)
    base = os.path.splitext(source_path)[0]
    c_path = base + ".c"
    exe_path = out or base
    if os.name == "nt" and not exe_path.lower().endswith(".exe"):
        exe_path += ".exe"
    with open(c_path, "w", encoding="utf-8") as f:
        f.write(c_source)
    cmd = [cc, "-O2", "-o", exe_path, c_path, "-lm"]
    if os.name == "nt":
        cmd.append("-lws2_32")
    if extra_flags:
        cmd[1:1] = list(extra_flags)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True)
        # glibc قبل 2.34 وAndroid: dlopen وdlsym في libdl، فالربط محتاج -ldl.
        # بنجرّب من غيره الأول عشان ما نكسرش أنظمة مفيهاش libdl منفصلة.
        first_log = (proc.stderr or "") + (proc.stdout or "")
        if proc.returncode != 0 and "-ldl" not in cmd and (
                "dlopen" in first_log or "dlsym" in first_log):
            retry = subprocess.run(cmd + ["-ldl"], capture_output=True,
                                   text=True)
            if retry.returncode == 0:
                proc = retry
    except OSError as e:
        if not keep_c:
            try:
                os.remove(c_path)
            except OSError:
                pass
        return exe_path, c_path, cc_missing_message(cc, e), False
    if not keep_c and proc.returncode == 0:
        try:
            os.remove(c_path)
        except OSError:
            pass
    return exe_path, c_path, (proc.stderr or proc.stdout or ""), proc.returncode == 0
