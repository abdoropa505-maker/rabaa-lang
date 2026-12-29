#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبارات ميزات 0.11.0 و 0.12.0: القوائم والقاموس والنصوص، والمترجم.

كل حالة: برنامج صغير، والناتج المتوقع بالحرف، وكود الخروج.
حالات الأخطاء بتتأكد إن الرسالة فيها السطر والسبب والإصلاح،
وإن مفيش traceback بايثون خام.

    python3 tests/features.py            (كل المجموعات)
    python3 tests/features.py lists      (مجموعة واحدة)
"""
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import functools
import ssl
from http.server import SimpleHTTPRequestHandler
from socketserver import TCPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANG = os.path.join(ROOT, "lang.py")

from harness import built_exe  # noqa: E402

CASES = []


def ok(group, name, source, out, env=None):
    """حالة نجاح: الناتج لازم يطابق بالحرف، وكود الخروج 0."""
    CASES.append({"group": group, "name": name, "source": source,
                  "out": out, "code": 0, "need": (),
                  "forbid": ("Traceback",), "env": env})


def bad(group, name, source, need, code=1, env=None):
    """حالة خطأ: كود الخروج المتوقع، وكلمات لازم تكون في الرسالة."""
    CASES.append({"group": group, "name": name, "source": source,
                  "out": None, "code": code, "need": need,
                  "forbid": ("Traceback",), "env": env})


# ---------------------------------------------------------------- القوائم
ok("lists", "إسناد لأول عنصر", """items? [1, 2, 3]
set 9 at 0 in items?
print items?
""", "[9, 2, 3]\n")

ok("lists", "إسناد لآخر عنصر بالسالب", """items? [1, 2, 3]
set 9 at -1 in items?
print items?
""", "[1, 2, 9]\n")

ok("lists", "إسناد بموضع محسوب", """items? [1, 2, 3]
spot? (call count with items?) - 2
set 7 at spot? in items?
print items?
""", "[1, 7, 3]\n")

ok("lists", "حذف من النص", """items? ["a", "b", "c", "d"]
delete 1 from items?
print items?
""", "[a, c, d]\n")

ok("lists", "حذف آخر عنصر", """items? ["a", "b", "c"]
delete -1 from items?
print items?
""", "[a, b]\n")

ok("lists", "حذف أول عنصر", """items? ["a", "b", "c"]
delete 0 from items?
print items?
""", "[b, c]\n")

ok("lists", "إدراج في النص", """items? [1, 3]
insert 2 at 1 in items?
print items?
""", "[1, 2, 3]\n")

ok("lists", "إدراج في الأول", """items? [2, 3]
insert 1 at 0 in items?
print items?
""", "[1, 2, 3]\n")

ok("lists", "إدراج في الآخر بموضع الطول", """items? [1, 2]
insert 3 at 2 in items?
print items?
""", "[1, 2, 3]\n")

ok("lists", "إدراج قبل الآخر بالسالب", """items? [1, 2, 3]
insert 9 at -1 in items?
print items?
""", "[1, 2, 9, 3]\n")

ok("lists", "pop بيرجّع ويشيل", """items? [1, 2, 3]
last? pop 2 from items?
print last?
print items?
""", "3\n[1, 2]\n")

ok("lists", "pop من الآخر بالسالب", """items? [1, 2, 3]
last? pop -1 from items?
print last?
print items?
""", "3\n[1, 2]\n")

ok("lists", "pop كجملة من غير تخزين", """items? [1, 2]
pop 0 from items?
print items?
""", "[2]\n")

ok("lists", "قائمة واحدة: إسناد وحذف", """one? [5]
set 7 at 0 in one?
print one?
delete 0 from one?
print one?
print call count with one?
""", "[7]\n[]\n0\n")

ok("lists", "إدراج في قائمة فاضية", """items? list
insert 5 at 0 in items?
print items?
""", "[5]\n")

ok("lists", "ستاك: إضافة وسحب من الآخر", """stack? list
put 1 in stack?
put 2 in stack?
top? pop -1 from stack?
print top?
print stack?
""", "2\n[1]\n")

ok("lists", "طابور: إضافة وسحب من الأول", """queue? list
put "أحمد" in queue?
put "سارة" in queue?
first? pop 0 from queue?
print first?
print queue?
""", "أحمد\n[سارة]\n")

ok("lists", "تعديل صف جوه مصفوفة", """matrix? [[1, 2], [3, 4]]
row? take 0 from matrix?
set 9 at 1 in row?
print matrix?
""", "[[1, 9], [3, 4]]\n")

ok("lists", "ترتيب في مكانه", """numbers? [5, 3, 9, 1]
size? call count with numbers?
outer? 0
while outer? < size? do
  inner? 0
  while inner? < (size? - outer?) - 1 do
    left? take inner? from numbers?
    right? take (inner? + 1) from numbers?
    if left? > right? then
      set right? at inner? in numbers?
      set left? at (inner? + 1) in numbers?
    end
    add 1 to inner?
  end
  add 1 to outer?
end
print numbers?
""", "[1, 3, 5, 9]\n")

ok("lists", "take بالسالب على قائمة", """items? [10, 20, 30]
print take -1 from items?
print take -3 from items?
""", "30\n10\n")

bad("lists", "إسناد بره القائمة", """items? [1, 2, 3]
set 5 at 9 in items?
""", ["خطأ وقت التنفيذ", "السطر 2", "الموضع 9 بره القائمة اللي طولها 3",
      "المتوقع: موضع من -3 إلى 2", "الإصلاح:"])

bad("lists", "إسناد في قائمة فاضية", """empty? list
set 5 at 0 in empty?
""", ["فاضية", "قائمة فيها عنصر واحد على الأقل", "الإصلاح:"])

bad("lists", "حذف بره القائمة", """items? [1, 2]
delete 5 from items?
""", ["الموضع 5 بره القائمة اللي طولها 2", "الإصلاح:"])

bad("lists", "pop من قائمة فاضية", """empty? list
print pop 0 from empty?
""", ["فاضية", "الإصلاح:"])

bad("lists", "إدراج بره القائمة", """items? [1]
insert 9 at 9 in items?
""", ["الموضع 9 بره القائمة اللي طولها 1", "بيضيف في آخر القائمة"])

bad("lists", "إسناد بموضع نصي", """items? [1, 2]
set 5 at "صفر" in items?
""", ["خطأ في الأنواع", "موضع القائمة لازم يكون رقمًا", "اللي لقاه: text"])

bad("lists", "إسناد لثابت", """items! [1, 2]
set 5 at 0 in items!
""", ["ثابت", "غيّر العلامة إلى ?"])

bad("lists", "إسناد لاسم نوعه رقم", """total? 5
set 9 at 0 in total?
""", ["set على عنصر بتحتاج قائمة", "نوعه number"])

bad("lists", "إسناد جوه نص", """word? "abc"
set "X" at 0 in word?
""", ["النص مش بيتعدّل", "substring"])

bad("lists", "إسناد لاسم مش معرّف", """set 5 at 0 in missing?
""", ["مش معرّف قبل set", "الإصلاح:"])

bad("lists", "take من قائمة فاضية", """empty? list
print take 0 from empty?
""", ["فاضية", "قائمة فيها عنصر واحد على الأقل"])

bad("lists", "take بموضع نصي", """items? [1]
print take "صفر" from items?
""", ["خطأ في الأنواع", "موضع take لازم يكون رقم"])

# ---------------------------------------------------------------- القاموس
ok("maps", "قاموس حرفي وطباعته", """ages? {"ali": 30, "sara": 25}
print ages?
""", '{"ali": 30, "sara": 25}\n')

ok("maps", "قاموس فاضي", """ages? map
print ages?
print call count with ages?
""", "{}\n0\n")

ok("maps", "كتابة مفتاح جديد", """ages? {"ali": 30}
set 40 at "omar" in ages?
print ages?
""", '{"ali": 30, "omar": 40}\n')

ok("maps", "تغيير مفتاح موجود", """ages? {"ali": 30}
set 31 at "ali" in ages?
print ages?
""", '{"ali": 31}\n')

ok("maps", "قراءة مفتاح", """ages? {"ali": 30}
print take "ali" from ages?
""", "30\n")

ok("maps", "التأكد من وجود مفتاح", """ages? {"ali": 30}
print "ali" in ages?
print "nour" in ages?
""", "true\nfalse\n")

ok("maps", "حذف مفتاح", """ages? {"ali": 30, "sara": 25}
delete "ali" from ages?
print ages?
""", '{"sara": 25}\n')

ok("maps", "pop مفتاح بيرجّع قيمته", """ages? {"ali": 30, "sara": 25}
value? pop "sara" from ages?
print value?
print ages?
""", '25\n{"ali": 30}\n')

ok("maps", "ترتيب المفاتيح", """ages? {"ali": 30, "sara": 25}
set 40 at "omar" in ages?
print call keys with ages?
""", "[ali, sara, omar]\n")

ok("maps", "قيم من أنواع مختلفة", """mixed? {"n": 1, "s": "x", "b": true}
print mixed?
""", '{"n": 1, "s": x, "b": true}\n')

ok("maps", "مفاتيح عربية", """names? {"اسم": "عبدالرحمن"}
print take "اسم" from names?
print "اسم" in names?
""", "عبدالرحمن\ntrue\n")

ok("maps", "قيمة القاموس قائمة", """groups? {"a": [1, 2]}
print groups?
print call count with (take "a" from groups?)
""", '{"a": [1, 2]}\n2\n')

ok("maps", "عدّ الكلمات", """tally? map
words? ["the", "cat", "the"]
each word? in words? do
  if word? in tally? then
    set (take word? from tally?) + 1 at word? in tally?
  else
    set 1 at word? in tally?
  end
end
print tally?
print take "the" from tally?
print take "cat" from tally?
""", '{"the": 2, "cat": 1}\n2\n1\n')

ok("lists", "إسناد متغيّر خارجي جوه each", """total? 0
each item? in [1, 2, 3] do
  total? total? + item?
end
print total?
""", "6\n")

ok("lists", "إسناد متغيّر خارجي جوه while", """steps? 0
while steps? < 3 do
  steps? steps? + 1
end
print steps?
""", "3\n")


# ---------------------------------------------------------------- ملفات بمقبض

FILES_TMP = tempfile.mkdtemp(prefix="rabaa_files_")


def files_path(name):
    """مسار ملف اختبار جوه مجلد مؤقت، بصيغة تصلح في نص رِباع."""
    return os.path.join(FILES_TMP, name).replace("\\", "/")


ok("files", "فتح وكتابة وقراءة وإغلاق", """file_path? "%s"
writer? call open_file with file_path? and "write"
print call write_to with writer? and "سطر أول"
print call write_to with writer? and "-تاني"
print call close_file with writer?
reader? call open_file with file_path? and "read"
print call read_from with reader? and 5
print call read_from with reader? and 1000
print call read_from with reader? and 10
print call close_file with reader?
""" % files_path("basic.txt"),
   "true\ntrue\ntrue\nسطر أ\nول-تاني\n\ntrue\n")

ok("files", "الإضافة على ملف موجود", """file_path? "%s"
writer? call open_file with file_path? and "write"
call write_to with writer? and "abc"
call close_file with writer?
adder? call open_file with file_path? and "append"
call write_to with adder? and "de"
call close_file with adder?
reader? call open_file with file_path? and "read"
print call read_from with reader? and 100
print call read_from with reader? and 1
call close_file with reader?
""" % files_path("append.txt"), "abcde\n\n")

ok("files", "قراءة ملف فاضي", """file_path? "%s"
writer? call open_file with file_path? and "write"
call close_file with writer?
reader? call open_file with file_path? and "read"
print call read_from with reader? and 10
call close_file with reader?
""" % files_path("empty.txt"), "\n")

ok("files", "المقبض بيرجع لأول خانة فاضية", """slot_one? "%s"
slot_two? "%s"
slot_three? "%s"
made? call open_file with slot_one? and "write"
call close_file with made?
made? call open_file with slot_two? and "write"
call close_file with made?
made? call open_file with slot_three? and "write"
call close_file with made?
first? call open_file with slot_one? and "read"
second? call open_file with slot_two? and "read"
print first?
print second?
call close_file with first?
third? call open_file with slot_three? and "read"
print third?
call close_file with second?
call close_file with third?
""" % (files_path("slot1.txt"), files_path("slot2.txt"),
       files_path("slot3.txt")), "1\n2\n1\n")

bad("files", "كتابة في ملف مفتوح للقراءة", """handle? call open_file with "%s" and "read"
print call write_to with handle? and "x"
""" % files_path("basic.txt"), ["مفتوح للقراءة بس", "الإصلاح:"])

bad("files", "قراءة من ملف مفتوح للكتابة", """handle? call open_file with "%s" and "write"
print call read_from with handle? and 5
""" % files_path("writeonly.txt"), ["مفتوح للكتابة بس", "الإصلاح:"])

bad("files", "مقبض مش مفتوح", """print call read_from with 99 and 5
""", ["المقبض 99 مش ملف مفتوح", "close_file"])

bad("files", "إغلاق مقبض مقفول", """handle? call open_file with "%s" and "write"
call close_file with handle?
call close_file with handle?
""" % files_path("twice.txt"), ["المقبض 1 مش ملف مفتوح", "الإصلاح:"])

bad("files", "وضع مش معروف", """handle? call open_file with "%s" and "readall"
""" % files_path("bad_mode.txt"), ["الوضع «readall» مش معروف", "read أو write أو append"])

bad("files", "فتح ملف مش موجود", """handle? call open_file with "%s" and "read"
""" % files_path("missing_xyz.txt"), ["مش قادر أفتح الملف", "file_exists"])

bad("files", "عدد حروف سالب", """handle? call open_file with "%s" and "read"
print call read_from with handle? and -1
""" % files_path("basic.txt"), ["عددًا صحيحًا غير سالب", "الإصلاح:"])



# ---------------------------------------------------------------- الشبكة

NET_DIR = tempfile.mkdtemp(prefix="rabaa_net_")
# newline="" مهم: من غيره ويندوز بيحوّل \n لـ\r\n في الملف، فالرد بيبقى
# أطول بايت والاختبار بيفشل على ويندوز بس (كان فاشل في السير).
with open(os.path.join(NET_DIR, "hello.txt"), "w", encoding="utf-8",
          newline="") as _f:
    _f.write("مرحبا من السيرفر\n")


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


TCPServer.allow_reuse_address = True
_NET_HTTPD = TCPServer(("127.0.0.1", 0),
                       functools.partial(_QuietHandler, directory=NET_DIR))
NET_PORT = _NET_HTTPD.server_address[1]
threading.Thread(target=_NET_HTTPD.serve_forever, daemon=True).start()

ok("net", "طلب GET محلي", """body? call http_get with "http://127.0.0.1:%d/hello.txt"
print body?
print call count with body?
""" % NET_PORT, "مرحبا من السيرفر\n\n17\n")

bad("net", "مسار مش موجود", """print call http_get with "http://127.0.0.1:%d/missing.txt"
""" % NET_PORT, ["السيرفر رد بحالة 404", "حالة 200"])

bad("net", "https في http_get", """print call http_get with "https://example.com/"
""", ["https محتاجة https_get", "https_get"])

# ---------------------------------------------------------------- https

# شهادة اختبار ثابتة لـ127.0.0.1 (صالح لسنة ٢١٢٦) في tests/https/.
# الشهادة والمفتاح للاختبار بس، مش لأي استخدام حقيقي.
HTTPS_CERT = os.path.join(HERE, "https", "cert.pem")
HTTPS_KEY = os.path.join(HERE, "https", "key.pem")
HTTPS_DIR = tempfile.mkdtemp(prefix="rabaa_https_")
with open(os.path.join(HTTPS_DIR, "hello.txt"), "w", encoding="utf-8",
          newline="") as _f:
    _f.write("مرحبا من سيرفر https\n")
_HTTPS_CTX = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
_HTTPS_CTX.load_cert_chain(HTTPS_CERT, HTTPS_KEY)
_HTTPS_HTTPD = TCPServer(("127.0.0.1", 0), functools.partial(
    _QuietHandler, directory=HTTPS_DIR))
_HTTPS_HTTPD.socket = _HTTPS_CTX.wrap_socket(_HTTPS_HTTPD.socket,
                                            server_side=True)
HTTPS_PORT = _HTTPS_HTTPD.server_address[1]
threading.Thread(target=_HTTPS_HTTPD.serve_forever, daemon=True).start()
# الشهادة دي هي اللي الاختبارات بتثق فيها؛ الحالة اللي بتشيلها بتمرر "" في env.
os.environ["RABAA_CA_FILE"] = HTTPS_CERT

ok("https", "طلب GET على https محلي", """body? call https_get with "https://127.0.0.1:%d/hello.txt"
print body?
""" % HTTPS_PORT, "مرحبا من سيرفر https\n\n", env={"RABAA_CA_FILE": HTTPS_CERT})

bad("https", "شهادة مش موثوقة", """print call https_get with "https://127.0.0.1:%d/hello.txt"
""" % HTTPS_PORT, ["شهادة السيرفر «127.0.0.1» مش موثوقة", "RABAA_CA_FILE"],
    env={"RABAA_CA_FILE": ""})

bad("https", "مسار مش موجود على https", """print call https_get with "https://127.0.0.1:%d/missing.txt"
""" % HTTPS_PORT, ["السيرفر رد بحالة 404", "حالة 200"],
    env={"RABAA_CA_FILE": HTTPS_CERT})

bad("https", "منفذ https مقفول", """print call https_get with "https://127.0.0.1:1/"
""", ["مش قادر أوصل للسيرفر «127.0.0.1:1»"],
    env={"RABAA_CA_FILE": HTTPS_CERT})

bad("https", "رابط http في https_get", """print call https_get with "http://example.com/"
""", ["مش رابط https صحيح", "https://"])

bad("net", "رابط مش http", """print call http_get with "ftp://example.com/x"
""", ["مش رابط http صحيح"])

bad("net", "منفذ مقفول", """print call http_get with "http://127.0.0.1:1/"
""", ["مش قادر أوصل للسيرفر"])


# ---------------------------------------------------------------- حدود وحماية
# الثغرات اللي اتصلحت: قراءة وكتابة ملفات برّه مجلد المشروع، وقنبلة ذاكرة
# من تكبير نص أو قائمة، وطلبات شبكة على عناوين داخلية.

try:
    OUTSIDE_LINK = os.path.join(FILES_TMP, "outside_link")
    if not os.path.islink(OUTSIDE_LINK):
        os.symlink(os.path.dirname(FILES_TMP), OUTSIDE_LINK)
except (OSError, NotImplementedError):
    OUTSIDE_LINK = None

ok("limits", "قراءة وكتابة جوه مجلد المشروع", """call write_file with "notes.txt" and "سطر"
print call read_file with "notes.txt"
""", "سطر\n")

bad("limits", "قراءة ملف برّه مجلد المشروع", """print call read_file with "/etc/hostname"
""", ["برّه مجلد المشروع", "RABAA_FILE_ROOT"])

bad("limits", "خروج بـ.. من مجلد المشروع", """print call write_file with "../escape.txt" and "x"
""", ["برّه مجلد المشروع"])

bad("limits", "read_lines برّه مجلد المشروع", """print call read_lines with "/etc/hostname"
""", ["برّه مجلد المشروع"])

bad("limits", "open_file برّه مجلد المشروع", """print call open_file with "/etc/hostname" and "read"
""", ["برّه مجلد المشروع"])

bad("limits", "file_exists برّه مجلد المشروع", """print call file_exists with "/etc/hostname"
""", ["برّه مجلد المشروع"])

if OUTSIDE_LINK:
    bad("limits", "الخروج بلينك رمزي", """print call read_file with "%s/hostname"
""" % OUTSIDE_LINK.replace("\\", "/"), ["برّه مجلد المشروع"])

bad("limits", "قنبلة ذاكرة: تكبير نص", """blob? "x"
round? 0
while round? < 40 do
  set blob? blob? + blob?
  add 1 to round?
end
print call count with blob?
""", ["نص أطول من الحد", "RABAA_MAX_TEXT_LEN"])

ok("limits", "تكبير نص تحت الحد شغال", """blob? "x"
round? 0
while round? < 10 do
  set blob? blob? + blob?
  add 1 to round?
end
print call count with blob?
""", "1024\n")

bad("limits", "قنبلة ذاكرة: تكبير قائمة", """items? [1]
round? 0
while round? < 20 do
  set items? items? + items?
  add 1 to round?
end
print call count with items?
""", ["قائمة أطول من الحد", "RABAA_MAX_LIST_LEN"],
    env={"RABAA_MAX_LIST_LEN": "1000"})

bad("limits", "حد حجم الملف", """call write_file with "big.txt" and "0123456789012345678901234567890"
""", ["أكبر من الحد", "RABAA_MAX_FILE_BYTES"],
    env={"RABAA_MAX_FILE_BYTES": "10"})

bad("limits", "شبكة: عنوان داخلي مقفول افتراضيًا", """print call http_get with "http://127.0.0.1:%d/hello.txt"
""" % NET_PORT, ["عنوان داخلي", "RABAA_HTTP_ALLOW_PRIVATE"],
    env={"RABAA_HTTP_ALLOW_PRIVATE": ""})

bad("limits", "شبكة: قائمة المضيفين", """print call http_get with "http://127.0.0.1:%d/hello.txt"
""" % NET_PORT, ["مش في قائمة", "RABAA_HTTP_HOSTS"],
    env={"RABAA_HTTP_ALLOW_PRIVATE": "1", "RABAA_HTTP_HOSTS": "example.com"})

bad("limits", "https: عنوان داخلي مقفول افتراضيًا", """print call https_get with "https://127.0.0.1:%d/hello.txt"
""" % HTTPS_PORT, ["عنوان داخلي", "RABAA_HTTP_ALLOW_PRIVATE"],
    env={"RABAA_CA_FILE": HTTPS_CERT, "RABAA_HTTP_ALLOW_PRIVATE": ""})


# ---------------------------------------------------------------- نداء مكتبات C

# اسم مكتبة النظام بيتغيّر بالمنصة، والاختبار بيستخدم الاسم الصح للجهاز.
if sys.platform.startswith("win"):
    C_LIBC = "msvcrt.dll"
    C_LIBM = "msvcrt.dll"
elif sys.platform == "darwin":
    C_LIBC = "libc.dylib"
    C_LIBM = "libm.dylib"
else:
    C_LIBC = "libc.so.6"
    C_LIBM = "libm.so.6"

ok("c_call", "sqrt من مكتبة الرياضيات", """print call call_c with "%s" and "sqrt" and "number(number)" and [9.0]
""" % C_LIBM, "3\n")

ok("c_call", "pow بوسيطين", """print call call_c with "%s" and "pow" and "number(number, number)" and [2.0, 10.0]
""" % C_LIBM, "1024\n")

ok("c_call", "strlen على نص عربي", """print call call_c with "%s" and "strlen" and "int(text)" and ["مرحبا"]
print call call_c with "%s" and "strlen" and "int(text)" and [""]
""" % (C_LIBC, C_LIBC), "10\n0\n")

ok("c_call", "نص راجع من getenv", """path? call call_c with "%s" and "getenv" and "text(text)" and ["PATH"]
size? call count with path?
call check with (size? > 0) and "PATH مش فاضي"
print "تمام"
""" % C_LIBC, "تمام\n")

ok("c_call", "دالة بترجع none", """call call_c with "%s" and "srand" and "none(int)" and [7]
print "تمام"
""" % C_LIBC, "تمام\n")

bad("c_call", "توقيع مش مفهوم", """print call call_c with "%s" and "sqrt" and "number" and [9.0]
""" % C_LIBM, ["التوقيع «number» مش مفهوم", "number(number)"])

bad("c_call", "مكتبة مش موجودة", """print call call_c with "libnope.so" and "sqrt" and "number(number)" and [9.0]
""", ["المكتبة «libnope.so» مش موجودة", "libm.so.6"])

bad("c_call", "دالة مش موجودة في المكتبة", """print call call_c with "%s" and "nope_fn" and "number(number)" and [9.0]
""" % C_LIBM, ["الدالة «nope_fn» مش موجودة في المكتبة",
             "الحروف الكبيرة والصغيرة"])

bad("c_call", "نوع وسيط مخالف للتوقيع", """print call call_c with "%s" and "strlen" and "int(text)" and [1]
""" % C_LIBC, ["الوسيط 1 نوعه number والتوقيع عايز text", "حوّل الوسيط"])

bad("c_call", "int بعشري", """call call_c with "%s" and "srand" and "none(int)" and [1.5]
""" % C_LIBC, ["الوسيط 1 عشري، والتوقيع عايز int", "رقم صحيح"])

bad("c_call", "عدد وسايط مخالف للتوقيع", """print call call_c with "%s" and "sqrt" and "number(number, number)" and [9.0]
""" % C_LIBM, ["التوقيع بيقول 2 وسيط، والقائمة فيها 1", "عدّل القائمة"])

ok("maps", "قاموس فاضي: keys و count", """empty? map
print call keys with empty?
print call count with empty?
""", "[]\n0\n")

bad("maps", "قراءة مفتاح مش موجود", """ages? {"ali": 30}
print take "nour" from ages?
""", ["المفتاح «nour» مش موجود", "قاموس «ages»", 'اتأكد الأول: "nour" in ages?'])

bad("maps", "حذف مفتاح مش موجود", """ages? {"ali": 30}
delete "nour" from ages?
""", ["المفتاح «nour» مش موجود", "الإصلاح:"])

bad("maps", "pop مفتاح مش موجود", """ages? {"ali": 30}
print pop "nour" from ages?
""", ["المفتاح «nour» مش موجود", "الإصلاح:"])

bad("maps", "كتابة بمفتاح رقم", """ages? {"ali": 30}
set 5 at 1 in ages?
""", ["خطأ في الأنواع", "مفتاح القاموس لازم يكون نصًا", "اللي لقاه: number"])

bad("maps", "insert على قاموس", """ages? {"ali": 30}
insert 5 at "x" in ages?
""", ["insert بتحط في قائمة", "قاموس", 'set <قيمة> at "key" in ages?'])

bad("maps", "put على قاموس", """ages? {"ali": 30}
put 5 in ages?
""", ["put بتضيف في آخر قائمة", "قاموس"])

bad("maps", "keys على قائمة", """items? [1]
print call keys with items?
""", ["وسيط «keys» بياخد map", "اللي لقاه: list"])

bad("maps", "مفتاح مكرر في القاموس الحرفي", """ages? {"ali": 30, "ali": 40}
""", ["المفتاح «ali» مكرر", "مفتاح واحد لكل قيمة"])

bad("maps", "مفتاح مش نص في القاموس الحرفي", """ages? {ali: 30}
""", ["مفتاح القاموس لازم يكون نصًا بين علامتي تنصيص"])

bad("maps", "in بمفتاح رقم", """ages? {"ali": 30}
print 1 in ages?
""", ["خطأ في الأنواع", "مفتاح القاموس لازم يكون نصًا"])

bad("maps", "قراءة مفتاح من قائمة", """items? [1]
print take "a" from items?
""", ["خطأ في الأنواع", "موضع take لازم يكون رقم"])

bad("maps", "each على قاموس", """ages? {"ali": 30}
each key? in ages? do
  print key?
end
""", ["each بتلف على قائمة", "call keys with"])

# ---------------------------------------------------------------- النصوص
ok("texts", "حرف بالأول", """word? "Rabaa"
print take 0 from word?
""", "R\n")

ok("texts", "حرف بالآخر بالسالب", """word? "Rabaa"
print take -1 from word?
""", "a\n")

ok("texts", "حرف في نص عربي", """word? "مرحبا"
print take 1 from word?
print take -1 from word?
print call count with word?
""", "ر\nا\n5\n")

ok("texts", "substring من النص للنص", """word? "Rabaa"
print call substring with word? and 1 and 3
""", "aba\n")

ok("texts", "substring للنص كله", """word? "Rabaa"
print call substring with word? and 0 and 4
""", "Rabaa\n")

ok("texts", "substring بالسالب", """word? "Rabaa"
print call substring with word? and -3 and -1
""", "baa\n")

ok("texts", "substring حرف واحد", """word? "Rabaa"
print call substring with word? and 2 and 2
""", "b\n")

ok("texts", "substring على نص عربي", """word? "مرحبا"
print call substring with word? and 1 and 3
""", "رحب\n")

ok("texts", "upper و lower", """word? "Rabaa"
print call upper with word?
print call lower with word?
""", "RABAA\nrabaa\n")

ok("texts", "upper و lower على العربي", """word? "مرحبا"
print call upper with word?
print call lower with word?
""", "مرحبا\nمرحبا\n")

ok("texts", "ord و chr", """print call ord with "R"
print call chr with 82
print call chr with 1605
""", "82\nR\nم\n")

ok("texts", "ord و chr على العربي", """letter? "م"
print call ord with letter?
print call chr with (call ord with letter?)
""", "1605\nم\n")

ok("texts", "first حرف = substring", """word? "Rabaa"
print (take 0 from word?) == (call substring with word? and 0 and 0)
""", "true\n")

ok("texts", "نص فاضي: count صفر", """empty? ""
print call count with empty?
""", "0\n")

ok("texts", "تجميع نص من حروف", """word? "abc"
first? take 0 from word?
last? take -1 from word?
print last? + (call substring with word? and 1 and 1) + first?
""", "cba\n")

bad("texts", "حرف من نص فاضي", """empty? ""
print take 0 from empty?
""", ["النص «empty» فاضي", "نص فيه حرف واحد على الأقل"])

bad("texts", "حرف بره النص", """word? "abc"
print take 5 from word?
""", ["الموضع 5 بره النص اللي طوله 3 حرف", "موضع من -3 إلى 2"])

bad("texts", "substring بره النص", """word? "abc"
print call substring with word? and 1 and 5
""", ["الموضع 5 بره النص اللي طوله 3 حرف", "الإصلاح:"])

bad("texts", "substring مقلوب", """word? "abc"
print call substring with word? and 2 and 1
""", ["بداية المقطع (2) بعد نهايته (1)", "بداية أصغر من النهاية"])

bad("texts", "ord على أكتر من حرف", """print call ord with "ab"
""", ["ord بتحتاج حرف واحد بالظبط", "نص طوله حرف واحد"])

bad("texts", "ord على نص فاضي", """print call ord with ""
""", ["ord بتحتاج حرف واحد بالظبط", "طوله 0 حرف"])

bad("texts", "chr بره النطاق", """print call chr with 1114112
""", ["مش حرف في يونيكود", "الإصلاح:"])

bad("texts", "chr برقم عشري", """print call chr with 65.5
""", ["chr بتحتاج رقمًا صحيحًا", "رقم صحيح مثل 65"])

bad("texts", "upper على رقم", """print call upper with 5
""", ["خطأ في الأنواع", "وسيط «upper» بياخد text"])

bad("texts", "substring ببداية نصية", """word? "abc"
print call substring with word? and "صفر" and 1
""", ["خطأ في الأنواع", "وسيط «substring» بياخد number"])

bad("texts", "take من رقم", """print take 0 from 5
""", ["خطأ في الأنواع", "take بتحتاج قائمة أو نصًا أو قاموسًا"])


# ---------------------------------------------------------------- المترجم
def run_source(source, path, env=None):
    with open(path, "w", encoding="utf-8") as f:
        f.write(source)
    return subprocess.run([sys.executable, LANG, path], capture_output=True,
                          text=True, env=env)


def compare_with_interpreter(name, source, tmp):
    """بيشغّل البرنامج بالمفسّر وبالمترجم ويقارن الناتج بالحرف.

    المقارنة على: المخرَج (stdout)، كود الخروج، ورسالة الخطأ لو البرنامج
    وقف بخطأ. أي اختلاف = الحالة فاشلة.
    """
    src_path = os.path.join(tmp, name + ".lang")
    with open(src_path, "w", encoding="utf-8") as f:
        f.write(source)
    env = dict(os.environ, RABAA_FILE_ROOT=tmp, RABAA_HTTP_ALLOW_PRIVATE="1")
    interp = subprocess.run([sys.executable, LANG, src_path],
                            capture_output=True, text=True, env=env)
    exe = os.path.join(tmp, name + "_bin")
    build = subprocess.run([sys.executable, LANG, "build", "--no-c",
                            "--out", exe, src_path],
                           capture_output=True, text=True)
    if build.returncode != 0:
        tail = (build.stderr.strip().splitlines() or [""])[-1]
        return (name, False, "البناء فشل: " + tail[:140])
    run = subprocess.run([built_exe(exe)], capture_output=True, text=True,
                         env=env)
    if run.stdout != interp.stdout:
        return (name, False,
                "المخرَج مختلف: مفسّر %r / مترجم %r (خروج %d، stderr %r)"
                % (interp.stdout[:100], run.stdout[:100], run.returncode,
                   run.stderr.strip()[-100:]))
    if run.returncode != interp.returncode:
        return (name, False, "كود الخروج: مفسّر %d / مترجم %d"
                % (interp.returncode, run.returncode))
    if interp.returncode != 0 and run.stderr != interp.stderr:
        return (name, False, "رسالة الخطأ مختلفة:\nمفسّر: %s\nمترجم: %s"
                % (interp.stderr[:200], run.stderr[:200]))
    return (name, True, "")


# حالات كانت بتفرّق بين المفسّر والمترجم: عمق المقارنة، ونص أطول من 64KB،
# والحالة في حروف مش لاتينية.
EDGE_PROGRAMS = [
    ("deep_list_equality", """x? [1]
y? [1]
i? 0
while i? < 300 do
  x? [x?]
  y? [y?]
  i? i? + 1
end
print x? == y?
"""),
    ("long_text", """big? call repeat with "abcde" and 30000
as_text? call text with big?
print call count with as_text?
print call count with (call text with [big?, big?])
"""),
    ("error_record", """try
  print 10 / 0
catch bad?
  print take "kind" from bad?
  print take "line" from bad?
end
try
  print take 9 from [1, 2]
catch bad?
  print take "kind" from bad?
end
try
  print take "nope" from {"a": 1}
catch bad?
  print take "kind" from bad?
end
try
  call check with (1 == 2) and "مقصود"
catch bad?
  print take "kind" from bad?
  print take "message" from bad?
end
"""),
    ("case_non_latin", """print call upper with "café crème"
print call lower with "ÜBER STRASSE"
print call upper with "αθηνα"
print call lower with "ПРИВЕТ"
print call upper with "مرحبا"
print call lower with "ΑΘΗΝΑ"
"""),
]

# برامج القاموس: كل واحد بيتشغّل بالمفسّر وبالمترجم، والناتج لازم يطابق.
MAP_PROGRAMS = [
    ("map_literal", """ages? {"ali": 30, "sara": 25}
print ages?
print call count with ages?
"""),
    ("map_empty", """empty? map
print empty?
print call count with empty?
print call keys with empty?
"""),
    ("map_set", """ages? {"ali": 30}
set 40 at "omar" in ages?
set 31 at "ali" in ages?
print ages?
print take "ali" from ages?
"""),
    ("map_in", """ages? {"ali": 30, "sara": 25}
print "ali" in ages?
print "nour" in ages?
"""),
    ("map_delete", """ages? {"ali": 30, "sara": 25}
delete "ali" from ages?
print ages?
set 40 at "omar" in ages?
print ages?
"""),
    ("map_pop", """ages? {"ali": 30, "sara": 25}
value? pop "sara" from ages?
print value?
print ages?
"""),
    ("map_keys_order", """ages? {"ali": 30, "sara": 25}
set 40 at "omar" in ages?
print call keys with ages?
delete "ali" from ages?
set 50 at "ali" in ages?
print call keys with ages?
"""),
    ("map_nested", """inner? {"a": 1, "b": [1, 2]}
outer? {"x": inner?, "y": {"z": true}}
print outer?
row? take "b" from (take "x" from outer?)
set 9 at 0 in row?
print outer?
"""),
    ("map_equality", """first? {"x": 1, "y": 2}
second? {"y": 2, "x": 1}
third? {"x": 1, "y": 3}
print first? == second?
print first? == third?
print first? != third?
deep_a? {"x": [1, 2]}
deep_b? {"x": [1, 2]}
print deep_a? == deep_b?
"""),
    ("map_aliasing", """orig? {"n": 1}
copy? orig?
set 2 at "m" in copy?
print orig?
print copy?
"""),
    ("map_tally", """tally? map
words? ["the", "cat", "the", "dog", "the"]
each word? in words? do
  if word? in tally? then
    set (take word? from tally?) + 1 at word? in tally?
  else
    set 1 at word? in tally?
  end
end
print tally?
print take "the" from tally?
print call keys with tally?
"""),
    ("map_in_function", """add_one: of counts? map and key? text gives map
  if key? in counts? then
    set (take key? from counts?) + 1 at key? in counts?
  else
    set 1 at key? in counts?
  end
  return counts?
end

counts? map
call add_one with counts? and "a"
call add_one with counts? and "a"
call add_one with counts? and "b"
print counts?
print call count with counts?
"""),
    ("map_arabic_keys", """names? {"اسم": "عبدالرحمن", "مدينة": "القاهرة"}
print names?
print take "مدينة" from names?
print "اسم" in names?
"""),
    ("map_quoted_key", """weird? {"a\\"b": 1}
print weird?
print call keys with weird?
"""),
    ("map_pop_loop", """queue? {"a": 1, "b": 2, "c": 3}
while (call count with queue?) > 0 do
  key? take 0 from (call keys with queue?)
  print key?
  print pop key? from queue?
end
print queue?
"""),
    ("map_in_list", """rows? [{"a": 1}, {"a": 2}]
print rows?
first_row? take 0 from rows?
set 5 at "a" in first_row?
print rows?
"""),
    ("map_as_text", """ages? {"a": 1}
print "x" + (call text with ages?)
"""),
    ("map_truth_value", """record? {"ok": true, "n": 2}
if take "ok" from record? then
  print "yes"
end
print (take "n" from record?) > 1
"""),
    ("map_each_keys", """ages? {"a": 1, "b": 2}
each key? in (call keys with ages?) do
  print key? + "=" + (call text with (take key? from ages?))
end
"""),
    ("map_return_from_function", """builder: of seed? number gives map
  out? map
  set 1 at "x" in out?
  set [1, 2] at "y" in out?
  return out?
end
print call builder with 0
"""),
    ("map_missing_key", """ages? {"ali": 30}
print take "nour" from ages?
"""),
    ("map_missing_delete", """ages? {"ali": 30}
delete "nour" from ages?
"""),
    ("map_missing_pop", """ages? {"ali": 30}
print pop "nour" from ages?
"""),
    ("map_bad_key_runtime", """pick: of box? map and spot? any gives any
  return take spot? from box?
end
ages? {"a": 1}
print call pick with ages? and 5
"""),
    ("map_pop_from_expression", """outer? {"rows": {"a": 1, "b": 2}}
dropped? pop "a" from (take "rows" from outer?)
print dropped?
print outer?
"""),
    ("map_error_in_try", """ages? {"a": 1}
try
  print take "zz" from ages?
catch problem?
  print problem?
end
print ages?
"""),
]


def compiled_cases():
    skip = compiler_skip()
    if skip:
        return [("المترجم (اتخطى)", True, skip)]
    """المترجم لـC: نفس الناتج بالحرف في القوائم والنصوص والقاموس."""
    results = []
    tmp = tempfile.mkdtemp(prefix="rabaa_features_")

    list_src = """items? [5, 3, 9, 1]
set 7 at 1 in items?
insert 2 at 0 in items?
delete -1 from items?
print items?
print pop 1 from items?
print items?
"""
    text_src = """word? "Rabaa"
print take 0 from word?
print take -1 from word?
print call substring with word? and 1 and 3
print call upper with word?
print call lower with word?
print call ord with "R"
print call chr with 82
"""
    outer_src = """total? 0
each item? in [1, 2, 3] do
  total? total? + item?
end
print total?
steps? 0
while steps? < 4 do
  steps? steps? + 1
end
print steps?
"""
    files_src = """file_path? "%s"
writer? call open_file with file_path? and "write"
print call write_to with writer? and "سطر أول-"
print call close_file with writer?
adder? call open_file with file_path? and "append"
print call write_to with adder? and "تاني"
print call close_file with adder?
reader? call open_file with file_path? and "read"
print call read_from with reader? and 4
print call read_from with reader? and 1000
print call close_file with reader?
""" % os.path.join(tmp, "cmp_files.txt").replace("\\", "/")
    net_src = """body? call http_get with "http://127.0.0.1:%d/hello.txt"
print body?
print call count with body?
""" % NET_PORT
    c_src = """print call call_c with "%s" and "sqrt" and "number(number)" and [2.0]
print call call_c with "%s" and "strlen" and "int(text)" and ["مرحبا"]
path? call call_c with "%s" and "getenv" and "text(text)" and ["PATH"]
size? call count with path?
print size? > 0
""" % (C_LIBM, C_LIBC, C_LIBC)
    c_err_src = """print call call_c with "%s" and "nope_fn" and "number(number)" and [9.0]
""" % C_LIBM
    https_src = """body? call https_get with "https://127.0.0.1:%d/hello.txt"
print body?
""" % HTTPS_PORT
    https_err_src = """print call https_get with "https://127.0.0.1:%d/missing.txt"
""" % HTTPS_PORT
    # لفة على https: بتكشف تلف الذاكرة في المترجم (كان بيظهر على glibc أحدث).
    https_loop_src = """total? 0
round? 0
while round? < 50 do
  body? call https_get with "https://127.0.0.1:%d/hello.txt"
  total? total? + (call count with body?)
  round? round? + 1
end
print total?
""" % HTTPS_PORT
    for name, src in (("lists", list_src), ("texts", text_src),
                      ("outer_assign", outer_src), ("files", files_src),
                      ("net", net_src), ("c_call", c_src),
                      ("c_call_error", c_err_src),
                      ("https", https_src),
                      ("https_error", https_err_src),
                      ("https_loop", https_loop_src)):
        cname, ok, detail = compare_with_interpreter(name, src, tmp)
        results.append((cname + ": مفسّر = مترجم", ok, detail))

    # نداء C باسم مكتبة في متغيّر: المترجم بيوقف البناء برسالة مفهومة.
    bad_c = os.path.join(tmp, "c_var.lang")
    with open(bad_c, "w", encoding="utf-8") as f:
        f.write('lib? "%s"\nprint call call_c with lib? and "sqrt" '
                'and "number(number)" and [4.0]\n' % C_LIBM)
    build = subprocess.run([sys.executable, LANG, "build", "--no-c", "--out",
                            os.path.join(tmp, "c_var_bin"), bad_c],
                           capture_output=True, text=True)
    stopped = (build.returncode == 1 and "البناء اتوقف" in build.stderr
               and "نصًا بالحرف" in build.stderr)
    results.append(("call_c بمتغيّر: البناء بيوقف برسالة", stopped,
                    build.stderr.strip()[:140]))
    return results


def compiled_map_cases():
    skip = compiler_skip()
    if skip:
        return [("المترجم (اتخطى)", True, skip)]
    """القاموس في المترجم: كل برنامج بيتقارن بالمفسّر بالحرف."""
    results = []
    tmp = tempfile.mkdtemp(prefix="rabaa_maps_")
    for name, src in MAP_PROGRAMS + EDGE_PROGRAMS:
        results.append(compare_with_interpreter(name, src, tmp))

    # مفتاح مش نص: فحص الأنواع بيوقف البناء قبل الترجمة.
    bad = os.path.join(tmp, "map_bad_key.lang")
    with open(bad, "w", encoding="utf-8") as f:
        f.write('ages? {"a": 1}\nset 5 at 1 in ages?\n')
    build = subprocess.run([sys.executable, LANG, "build", "--no-c",
                            "--out", os.path.join(tmp, "map_bad_key_bin"), bad],
                           capture_output=True, text=True)
    ok = (build.returncode == 1 and "البناء اتوقف" in build.stderr
          and "مفتاح القاموس لازم يكون نصًا" in build.stderr)
    results.append(("map_bad_key_build", ok, build.stderr.strip()[:140]))
    return results



def compiler_skip():
    """سبب التخطي لو مفيش مترجم C، وإلا None.

    الاختبار اللي محتاج مترجم بيتخطى بسبب مطبوع، مش بيفشل بصمت.
    """
    cc = os.environ.get("RABAA_CC") or "cc"
    if shutil.which(cc) is None:
        return "مفيش مترجم C اسمه «%s» على الجهاز — الاختبار اتخطى" % cc
    return None

def run_group(group):
    tmp = tempfile.mkdtemp(prefix="rabaa_feat_")
    results = []
    for case in CASES:
        if case["group"] != group:
            continue
        path = os.path.join(tmp, "case.lang")
        # مجلد المشروع في الاختبارات هو مجلد ملفات الاختبار، والاختبارات اللي
        # بتحتاج سيرفر محلي بتفتح العناوين الداخلية بنفسها.
        env = dict(os.environ, RABAA_FILE_ROOT=FILES_TMP,
                   RABAA_HTTP_ALLOW_PRIVATE="1")
        if case.get("env") is not None:
            env.update(case["env"])
        proc = run_source(case["source"], path, env)
        text = proc.stdout + proc.stderr
        if case["out"] is not None:
            good = proc.returncode == case["code"] and proc.stdout == case["out"]
            detail = ""
            if not good:
                detail = "المتوقع %r والفعل %r" % (case["out"], proc.stdout)
        else:
            missing = [p for p in case["need"] if p not in text]
            good = proc.returncode == case["code"] and not missing
            detail = ("ناقص: " + " / ".join(missing)) if missing else (
                "كود الخروج %d" % proc.returncode)
        for word in case["forbid"]:
            if word in text:
                good = False
                detail = "فيه %s خام في الرسالة" % word
        results.append((case["name"], good, detail))
    if group == "compiled_maps":
        results.extend(compiled_map_cases())
    if group == "compiled":
        results.extend(compiled_cases())
    return results


def main(argv):
    groups = ["lists", "maps", "texts", "files", "net", "https", "limits",
              "c_call", "compiled", "compiled_maps"]
    if argv:
        groups = [argv[0]]
    failed = 0
    total = 0
    for group in groups:
        results = run_group(group)
        for name, good, detail in results:
            total += 1
            if not good:
                failed += 1
                print("FAIL  %s — %s" % (name, detail))
    print("المجموع: %d حالة، %d ناجح، %d فاشل" % (total, total - failed, failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
