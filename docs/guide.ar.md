# دليل رِباع الكامل

رِباع لغة برمجة: **كلماتها إنجليزي، وبنيتها من قواعد النحو العربي**. الجملة
الفعلية بتبدأ بفعل، والجملة الاسمية مبتدأ وخبر، والعلامة اللي في آخر الاسم
(`?` أو `!` أو `:`) هي اللي بتحدد دوره.

الدليل ده بيغطي اللغة من أول سطر لحد الترجمة لـ C. كل مثال كود فيه بيتشغّل
في الاختبارات (`tests/docs.py`)، فلو الكود اتغيّر والمثال بقى غلط، الاختبار
بيفشل. الإصدار: **٠.٢٤.٠**.

## المحتويات

1. [إيه اللي شغال وإيه اللي لسه](#١-إيه-اللي-شغال-وإيه-اللي-لسه)
2. [التثبيت والتشغيل](#٢-التثبيت-والتشغيل)
3. [أول برنامج](#٣-أول-برنامج)
4. [المتغيّر والثابت والعلامة](#٤-المتغيّر-والثابت-والعلامة)
5. [الأنواع](#٥-الأنواع)
6. [الحساب والمقارنة والمنطق](#٦-الحساب-والمقارنة-والمنطق)
7. [النصوص](#٧-النصوص)
8. [القوائم](#٨-القوائم)
9. [القاموس](#٩-القاموس)
10. [الشرط](#١٠-الشرط)
11. [التكرار](#١١-التكرار)
12. [الدوال](#١٢-الدوال)
13. [الأنواع الصريحة](#١٣-الأنواع-الصريحة)
14. [السجلات](#١٤-السجلات)
15. [معالجة الأخطاء](#١٥-معالجة-الأخطاء)
16. [الملفات](#١٦-الملفات)
17. [برنامج كأداة](#١٧-برنامج-كأداة)
18. [الوحدات والحزم](#١٨-الوحدات-والحزم)
19. [JSON](#١٩-json)
20. [الشبكة](#٢٠-الشبكة)
21. [نداء مكتبات C](#٢١-نداء-مكتبات-c)
22. [الأدوات](#٢٢-الأدوات)
23. [الترجمة لـ C](#٢٣-الترجمة-لـ-c)
24. [الأمثلة العشرة العملية](#٢٤-الأمثلة-العشرة-العملية)
25. [أخطاء شائعة](#٢٥-أخطاء-شائعة)
26. [الحدود المعروفة](#٢٦-الحدود-المعروفة)

---

## ١. إيه اللي شغال وإيه اللي لسه

| الحاجة | الحالة |
|---|---|
| المفسّر (`python3 lang.py file.lang`) | شغال |
| الترجمة لـ C وملف تنفيذي (`build`) | شغال |
| الفحص قبل التشغيل (نحو + أنواع + قواعد الدالة) | شغال |
| المصحح (`debug`) والمحرر (`serve --editor`) | شغال |
| الملفات، الإدخال، الوسايط، كود الخروج | شغال |
| الشبكة (`http_get` / `https_get`) | شغال |
| نداء مكتبات C (`call_c`) | شغال |
| JSON والقاموس والقوائم | شغال |
| مدير الحزم `pkg` | شغال، محلي بس (مفيش سجل على النت) |
| ملعب في المتصفح (WASM) | شغال |

اللي مش موجود خالص: الأصناف والوراثة، والخيوط (threads)، وجامع القمامة
(فيه عدّ مراجع)، والتشغيل على أندرويد كتطبيق كامل.

## ٢. التثبيت والتشغيل

```bash
# من غير تثبيت، من جوه المجلد
python3 lang.py examples/01_hello.lang

# تثبيت من PyPI، وبعدها `rabaa` من أي مكان
pip install rabaa
rabaa --version

# REPL: سطر سطر
./rabaa
```

محتاج **Python 3.8** أو أحدث، ومفيش أي حزم خارجية. المترجم (`build`) محتاج
مترجم C على الجهاز (`gcc` أو `clang`).

| الأمر | إيه اللي بيعمله |
|---|---|
| `rabaa FILE` | يشغّل برنامج |
| `rabaa run --strict FILE` | يشغّل، ويرفض مخالفات قواعد الدالة |
| `rabaa check FILE` | فحص نحو وأنواع من غير تشغيل |
| `rabaa trace FILE` | يشغّل ويطبع كل جملة اتنفذت |
| `rabaa rules FILE` | عدّاد قواعد الدالة |
| `rabaa explain FILE` | وصف شكلي للمقصود |
| `rabaa why FILE` | برومبت جاهز لتفسير خطأ |
| `rabaa fmt FILE` | منسّق الكود |
| `rabaa debug FILE` | مصحح: خطوة خطوة |
| `rabaa serve [--editor]` | خدمة JSON محلية (والمحرر) |
| `rabaa pkg ...` | مدير الحزم |
| `rabaa build FILE` | يترجم لـ C ويبني ملف تنفيذي |

أكواد الخروج: `0` تمام، `1` خطأ في البرنامج أو مخالفة، `2` مشكلة في الاستخدام.

## ٣. أول برنامج

```rabaa
print "أهلاً بلغة النحو"
```

```out
أهلاً بلغة النحو
```

`print` فعل، واللي بعده مفعول. مفيش أقواس ولا فاصلة منقوطة.

## ٤. المتغيّر والثابت والعلامة

```rabaa
name? "سارة"
count! 3
print name?
print count!
set name? "علي"
print name?
```

```out
سارة
3
علي
```

- `?` علامة المتغيّر: معرب، بيتغيّر.
- `!` علامة الثابت: مبني، ما بيتغيّرش. `set count! 5` خطأ.
- `:` علامة التعريف، للدوال والسجلات.

العلامة جزء من الاسم: `total?` و`total!` اسمين مختلفين، ولو نسيت العلامة
الرسالة بتقولك ناقصة إيه.

## ٥. الأنواع

خمسة أنواع أساسية: `number` · `text` · `truth` (صح/غلط) · `list` · `map`،
وزيادتهم `any`.

```rabaa
print 7
print 7 / 2
print 10 / 2
print "نص"
print true
print [1, 2, 3]
print {"a": 1}
print 0 - 5
```

```out
7
3.5
5
نص
true
[1, 2, 3]
{"a": 1}
-5
```

الأرقام: صحيح ٦٤ بت أو عشري. الجمع والطرح والضرب بين صحيحين بيفضلوا صحيحين،
والقسمة دائمًا عشرية.

## ٦. الحساب والمقارنة والمنطق

```rabaa
print 2 + 3 * 4
print (2 + 3) * 4
print 10 % 3
print (0 - 7) % 3
print 3 > 2
print 3 == 3
print 3 != 4
print true and false
print true or false
print call pow with 2 and 10
```

```out
14
20
1
2
true
true
true
false
true
1024
```

`%` إشارة ناتجها زي إشارة المقام (زي بايثون): `(0 - 7) % 3` بيساوي `2`.
لاحظ الأقواس: `0 - 7 % 3` بتتحسب `0 - (7 % 3)`، فبتطلع `-1`.

## ٧. النصوص

```rabaa
greeting? "أهلاً"
who? "سارة"
line? greeting? + " يا " + who?
print line?
print call count with line?
print call upper with "rabaa"
print call trim with "  رباع  "
print call replace with "أحمد-سارة-علي" and "-" and " و "
print call split with "أحمد سارة علي" and " "
print call join with ["أحمد", "سارة"] and " و "
print call substring with "رِباع" and 0 and 3
print call index_of with "رِباع" and "ب"
print call starts_with with "رِباع" and "ر"
print call ends_with with "رِباع" and "ع"
print call repeat with "ها" and 3
```

```out
أهلاً يا سارة
13
RABAA
رباع
أحمد و سارة و علي
[أحمد, سارة, علي]
أحمد و سارة
رِبا
2
true
true
هاهاها
```

`+` بيوصل نص بنص. لو عايز تحط رقم جوه نص، حوّله الأول: `"العمر: " + (call text with age?)`.

فيه كمان `chr` و`ord` للحروف، و`lines` لتقسيم نص لسطور، و`each` بتلف على
حروف النص حرف حرف.

## ٨. القوائم

```rabaa
items? list
put "قلم" in items?
put "ورق" in items?
print items?
print call count with items?
print take 0 from items?
set "دفتر" at 0 in items?
print items?
insert "ممحاة" at 1 in items?
print items?
delete 0 from items?
print items?
print call sort with [3, 1, 2]
print call sort_desc with [3, 1, 2]
print call reverse with [1, 2, 3]
print call sum with [1, 2, 3]
print call max with [3, 9, 2]
print call slice with [1, 2, 3, 4, 5] and 1 and 3
print "قلم" in ["قلم", "ورق"]
```

```out
[قلم, ورق]
2
قلم
[دفتر, ورق]
[دفتر, ممحاة, ورق]
[ممحاة, ورق]
[1, 2, 3]
[3, 2, 1]
[3, 2, 1]
6
9
[2, 3, 4]
true
```

`put ... in` بيضيف في الآخر، `insert ... at` بيحط في مكان، `delete ... from`
بيشيل، و`pop` بيسحب ويرجّع القيمة.

## ٩. القاموس

```rabaa
ages? {"علي": 30, "سارة": 25}
print ages?
print take "علي" from ages?
set 31 at "علي" in ages?
print "سارة" in ages?
delete "سارة" from ages?
print ages?
print call keys with ages?
print call count with ages?
```

```out
{"علي": 30, "سارة": 25}
30
true
{"علي": 31}
[علي]
1
```

الترتيب بترتيب الإدخال، في المفسّر والمترجم الاتنين. المرور على المفاتيح:
`each name? in (call keys with ages?) do`.

## ١٠. الشرط

```rabaa
score? 85
if score? >= 90 then
  print "امتياز"
elif score? >= 80 then
  print "جيد جدًا"
else
  print "عادي"
end
```

```out
جيد جدًا
```

`else if` نفس معنى `elif`، والسلسلة كلها بـ`end` واحد.

## ١١. التكرار

```rabaa
total? 0
each step? in from 1 to 5 do
  add step? to total?
end
print total?

names? ["علي", "سارة"]
each name? in names? do
  print "أهلاً " + name?
end

counter? 0
while counter? < 3 do
  set counter? counter? + 1
end
print counter?
```

```out
15
أهلاً علي
أهلاً سارة
3
```

`each ... in from A to B` بيلف على الأرقام من A لـ B شاملين. `each ... in`
بيلف على قائمة أو قاموس أو نص.

## ١٢. الدوال

```rabaa
double: of value? number gives number
  return value? * 2
end

greet: of who? text gives text
  return "أهلاً " + who?
end

fact: of value? number gives number
  if value? <= 1 then
    return 1
  end
  rest? value? - 1
  return value? * (call fact with rest?)
end

print call double with 21
print call greet with "سارة"
print call fact with 5
```

```out
42
أهلاً سارة
120
```

النداء دايمًا بصيغة `call الاسم with وسيط and وسيط`. `gives` اختياري: الدالة
من غيره بترجّع `none`، وبتتنادى كجملة.

### قواعد الدالة

أربع قواعد بتتفحص لما تشغّل بـ`--strict` أو لما تطلب `rabaa rules`:

| القاعدة | معناها |
|---|---|
| R1 | دالة واحدة لحاجة واحدة (مش أكتر من مسؤولية) |
| R2 | مفيش تأثير جانبي مخفي (الدالة اللي بترجّع قيمة ما بتطبعش) |
| R3 | كل دالة بترجع حاجة واضحة |
| R4 | الأسماء بتقول الشغل (مفيش `x` و`data` و`temp`) |

## ١٣. الأنواع الصريحة

```rabaa
scores? list of number [90, 80]
put 70 in scores?
print scores?
print (take 0 from scores?) + 5

average_of: of values? list of number gives number
  if (call count with values?) == 0 then
    return 0
  end
  return (call sum with values?) / (call count with values?)
end

print call average_of with scores?
```

```out
[90, 80, 70]
95
80
```

الفحص بيحصل **وقت التحليل**، مش وقت التشغيل: لو نوع غلط، البرنامج ما بيشتغلش
خالص. الأنواع: `number`, `text`, `truth`, `list`, `map`, `any`، ونوع عناصر
القائمة كمان: `list of number`, `list of text`, `list of truth`,
`list of map`, `list of any`.

```text
خطأ في الأنواع — السطر 3:
    put "نص" in scores?
المشكلة: «scores» قائمة من نوع number، ومينفعش نحط فيها text.
المتوقع: قيمة من نوع number
اللي لقاه: text
الإصلاح: غيّر القيمة، أو حوّلها: call number with value?
                    ^
العمود: 17
```

## ١٤. السجلات

```rabaa
student: record
  name! text
  age! number
end

one? call student with "سارة" and 20
print one?
print take "name" from one?
```

```out
student{name: سارة, age: 20}
سارة
```

السجل نوع من عندك بحقول مسمّاة. العدد والنوع بيتفحصوا قبل التشغيل، والحقل
الغلط بيقول الحقول الموجودة.

## ١٥. معالجة الأخطاء

```rabaa
try
  print 10 / 0
catch problem?
  print "النوع: " + (take "kind" from problem?)
  print "الرسالة: " + (take "message" from problem?)
  print "السطر: " + (call text with (take "line" from problem?))
end
print "البرنامج كمّل"
```

```out
النوع: math
الرسالة: قسمة على صفر.
السطر: 2
البرنامج كمّل
```

الخطأ اللي بيوصل لـ`catch` سجل فيه `kind` (`math`, `index`, `key`, `io`,
`check`, `type`)، و`message`، و`line`. الخطأ بيوقف البلوك بس، والبرنامج بيكمل
بعده.

```rabaa
try
  call check with (1 > 2) and "ده مستحيل يحصل"
catch problem?
  print take "kind" from problem?
end
```

```out
check
```

## ١٦. الملفات

```rabaa
path? "examples/data/notes.txt"
call write_file with path? and "سطر أول" + (call chr with 10) + "سطر تاني"
print call file_exists with path?
print call read_file with path?
call append_file with path? and (call chr with 10) + "سطر تالت"
print call count with (call read_lines with path?)
```

```out
true
سطر أول
سطر تاني
3
```

فيه كمان `open_file` / `read_from` / `write_to` / `close_file` للقراءة
والكتابة بالتدريج.

## ١٧. برنامج كأداة

```rabaa
print call args
```

```out
[]
```

```bash
$ python3 lang.py prog.lang أحمد سارة
[أحمد, سارة]
$ ./prog أحمد سارة            # نفس السلوك من الملف التنفيذي
```

- `args` بيرجّع كل اللي بعد اسم الملف.
- `write_stderr` بيروح لـ stderr، مش للخرج العادي.
- `exit` بيوقف البرنامج بكود معيّن: `call exit with 2`.
- `input`/`read_line` بيقروا سطر من الإدخال.

## ١٨. الوحدات والحزم

```text
use text_tools for shout and split_words
use mathkit
```

- `use اسم` بيستورد الوحدة كلها، و`use اسم for أ and ب` بيستورد المصدَّر بس.
- الوحدة ملف `.rab` فيه `export` بيحدد المصدَّر؛ من غير `export` بتصدّر كل
  الدوال والمتغيرات اللي على مستواها.
- ترتيب البحث: الملف جنب البرنامج الأول، وبعدين الحزم المركّبة في
  `rabaa_modules/`.

```bash
rabaa pkg init متجر            # يعمل rabaa.json للمشروع
rabaa pkg add mathkit --from ../mathkit
rabaa pkg list
rabaa pkg install
rabaa pkg remove mathkit
```

## ١٩. JSON

```rabaa
config? {"name": "ظل القمر", "episodes": 3, "tags": ["دراما", "غموض"]}
raw? call json_text with config?
print raw?
loaded? call json_parse with raw?
print take "name" from loaded?
tags? take "tags" from loaded?
print take 1 from tags?
print "active" in loaded?
```

```out
{"name": "ظل القمر", "episodes": 3, "tags": ["دراما", "غموض"]}
ظل القمر
غموض
false
```

## ٢٠. الشبكة

```text
page? call https_get with "https://example.com/"
print page?
```

- `https_get` بيتحقق من شهادة السيرفر. لو عندك شهادة خاصة (سيرفر جوه
  الشركة مثلًا)، حدد ملف الشهادات بـ`RABAA_CA_FILE`.
- `http_get` للروابط من غير تشفير.
- الاتنين شغالين في المفسّر (مكتبة بايثون القياسية) وفي المترجم (libcurl
  بيتحمّل وقت التشغيل)، والناتج واحد بالحرف.

## ٢١. نداء مكتبات C

```text
root? call call_c with "libm.so.6" and "sqrt" and "number(number)" and [81.0]
print root?
```

- الشكل: `call call_c with اسم_المكتبة and اسم_الدالة and التوقيع and [الوسايط]`.
- التوقيع نص: `number(number)`، والأنواع `number` · `int` · `text` · `none`.
- اسم المكتبة بيختلف بالسيستم: `libm.so.6` على لينكس، `libc.dylib` على ماك،
  `msvcrt.dll` على ويندوز.
- شغال في المفسّر (ctypes) وفي المترجم (dlopen/dlsym، نداء مباشر).

## ٢٢. الأدوات

### الفحص والتتبع

```bash
rabaa check prog.lang     # نحو + أنواع + قواعد الدالة، من غير تشغيل
rabaa trace prog.lang     # كل جملة اتنفذت ورقم سطرها
rabaa rules prog.lang     # عدّاد القواعد على البرنامج كله
rabaa explain prog.lang   # وصف شكلي للمقصود، بالمصري
rabaa fmt prog.lang       # ينسّق الكود
```

رسائل الخطأ بتقول السطر والعمود، والكود، والمشكلة، والمتوقع، والإصلاح:

```text
خطأ في النحو — السطر 4:
    if count? > 5
المشكلة: البلوك اللي بدأ عند السطر 4، العمود 3 مش مقفول.
المتوقع: end يقفل البلوك
الإصلاح: زوّد end بعد آخر جملة جوه البلوك
```

### المصحح

```bash
rabaa debug examples/19_debug.lang
```

| الأمر | إيه اللي بيعمله |
|---|---|
| `s` | ينفّذ جملة واحدة |
| `c` | يكمّل لحد نقطة توقف أو آخر البرنامج |
| `b N` / `b اسم` | نقطة توقف على سطر أو عند دخول دالة |
| `d N` / `d اسم` | يشيل نقطة توقف |
| `bl` | يعرض نقاط التوقف |
| `p تعبير` | يقيّم تعبير في النطاق الحالي (`p total? + 1`) |
| `v` | المتغيرات وقيمها |
| `l` | سطور الكود حوالين السطر الحالي |
| `q` | يخرج |

### المحرر في المتصفح

```bash
rabaa serve --editor
```

بيفتح محرر على نفس الأصل اللي بيخدم الخدمة، فمفيش CORS ومفيش نسخة WASM:

- المفتاح بيتحط في الصفحة، والمحرر بيشيله من العنوان بعد التحميل
  (`history.replaceState`)، فما بيفضلش في الـhistory ولا في اللوج.
- اللي بيتقبل طلب أصله الخدمة نفسها بس. أي Origin تاني ٤٠٣، والمفتاح مطلوب
  دايمًا.
- الفحص بيحصل بعد ٥٠٠ مللي من آخر كتابة، والأخطاء بتتعلم بـ⚠ في الهوامش
  وبالسطر والعمود في شريط الحالة.
- لو الخادم قفل والمحرر مفتوح، شريط برتقالي فوق بيقول **«الفحص الكامل متوقف»**،
  والمحرر بيفضل شغال بفحص الأقواس.

## ٢٣. الترجمة لـ C

```bash
rabaa build examples/11_primes.lang
./examples/11_primes
```

- المترجم بياخد نفس شجرة البرنامج اللي المفسّر بيستخدمها، بيطلّع C، وبعدها
  `cc -O2` بيبني ملف تنفيذي.
- **كل الأمثلة الـ٣٥ بتطلع نفس الناتج بالحرف** من المفسّر ومن المترجم، وده
  اختبار في `tests/run_tests.py`.
- السرعة (نفس الجهاز، أسرع زمن من محاولتين):

| البرنامج | المفسّر | المترجم (C) | بايثون |
|---|---|---|---|
| فيبوناتشي 30 | 20.62 ث | 0.055 ث | 0.191 ث |
| أولية لحد 20000 | 4.65 ث | 0.027 ث | 0.047 ث |
| عدّ 100000 كلمة على قاموس 300 مفتاح | 1.54 ث | 0.024 ث | 0.041 ث |

- حدود معروفة للمترجم مكتوبة في `GRAMMAR.md`: الذاكرة عدّ مراجع مش جامع
  قمامة، والقوائم اللي فيها دورة ما بتتحررش، وحد العمق ٥٠٠٠ استدعاء، وحد
  اللفات ٢٠٠٠٠٠٠.

## ٢٤. الأمثلة العشرة العملية

عشرة برامج بتحل مشاكل حقيقية، مش تدريبات حساب. كلهم في `examples/`، وكلهم
بيتشغّلوا في الاختبارات من المفسّر ومن المترجم.

| الملف | بيعمل إيه | بيتعلّم منه |
|---|---|---|
| `26_sales_report.lang` | يقرا `sales.csv` ويطلّع إيراد كل منتج مرتّب تنازليًا برسم بالأعمدة | قراءة ملف، تقسيم سطور، قاموس، ترتيب يدوي، تنسيق |
| `27_invoice.lang` | فاتورة: بنود، خصم، ضريبة، إجمالي | حساب عشري وتقريب |
| `28_log_summary.lang` | يلخّص `access.log`: عدّ لكل مستوى، والأخطاء المتكررة | قاموس عدّ، تحليل نص |
| `29_text_stats.lang` | إحصاء مقال: عدد الكلمات، أكتر ٣ كلمات، وقت قراءة | نص وتكرار بلا تكرار عدّ |
| `30_budget_check.lang` | يقارن الميزانية بالمصروف ويطلّع البنود اللي زادت | مقارنة ملفين، تقرير |
| `31_quiz_score.lang` | يصحّح اختبار من ملفين (أسئلة + إجابات) ويطلّع النسبة والتقدير | قائمتين متوازيتين، نسبة |
| `32_caesar.lang` | تشفير قيصر وفكّه، والعربي بيعدّي زي ما هو | `ord`/`chr`، حدود الحروف |
| `33_json_config.lang` | يقرا إعدادات JSON، يتأكد من المفاتيح المطلوبة، ويعدّل ويحفظ | JSON وملفات |
| `34_inventory.lang` | من `inventory.csv` يطلّع أمر شراء بالكميات والتكلفة | حساب مشروط، تقرير |
| `35_password_check.lang` | يقيس قوة كلمة السر ٠–٥ ويقول الناقص | شروط متسلسلة، دوال صغيرة |

مثال من `26_sales_report.lang`:

```text
تقرير المبيعات — 8 عملية
─────────────────────────────
شاي: 1000 جنيه  ##########
بن: 960 جنيه  ##########
سكر: 630 جنيه  ######
لبن: 315 جنيه  ###
─────────────────────────────
الإجمالي: 2905 جنيه
```

مثال من `35_password_check.lang`:

```text
123456 → 1/5
Rabaa2026 → 4/5
rabAa-lang-2026 → 5/5
```

## ٢٥. أخطاء شائعة

**نسيت العلامة.** `total 5` مش تعريف. الصح `total? 5` أو `total! 5`.

**حطيت تعبير في `put ... in` من غير أقواس.** لو القيمة مش اسم بسيط، حطها
بين قوسين: `put (a? + 1) in list?`.

**عايز تركب نتيجة نداء في نص.** النداء ما بيتركبش في `+` على طول، خزّنه
الأول:

```rabaa
count? call count with items?
print "العدد: " + (call text with count?)
```

**`call text with x?` بعدها `+`.** نفس الحل: متغيّر في النص.

**باراميتر باسم كلمة محجوزة.** `of text? number` غلط، لأن `text` كلمة محجوزة.
سمّيه `value?` أو `body?`.

**`split` بفاصل فاضي.** مرفوض. لو عايز تلف على الحروف استخدم `each letter? in text?`.

**الثابت اتغيّر.** `set limit! 5` بيرفع خطأ، وده المقصود: الثابت مبني.

**الملف مش موجود.** `read_file` بيرفع خطأ `io`. اختبر بـ`file_exists` الأول
أو امسك الخطأ بـ`try`.

## ٢٦. الحدود المعروفة

مكتوبة كلها بالتفصيل في `GRAMMAR.md`، وأهمها:

- **من النحو**: بناخد بنية الجملة (ترتيب، علامات دور، حروف جر وعطف، شرط،
  تكرار)، ومش بناخد الصرف ولا حركات الإعراب. الأنواع خمسة مش جدول صرف كامل.
- **الأرقام**: صحيح ٦٤ بت أو عشري. مفيش عدد عشري عالي الدقة.
- **المترجم**: عدّ مراجع مش جامع قمامة، فالقوائم اللي فيها دورة ما بتتحررش.
  ومتغيّر بيتغيّر جوه `try` وبيتقرأ في `catch` قيمته غير معرّفة.
- **الحدود**: ٥٠٠٠ استدعاء متداخل (`RABAA_MAX_DEPTH`)، و٢٠٠٠٠٠٠ لفة
  (`RABAA_MAX_STEPS`)، و١٦ مليون حرف لنص واحد (`RABAA_MAX_TEXT_LEN`)،
  ومليون عنصر لقائمة واحدة (`RABAA_MAX_LIST_LEN`)، و١٦ ميجا للملف الواحد
  (`RABAA_MAX_FILE_BYTES`)، وكلهم بيتغيّروا من متغيّر البيئة.
- **الملفات**: بتتقرا وتتكتب جوه مجلد المشروع بس (`RABAA_FILE_ROOT`)،
  والمسارات اللي برّه بيرجع منها خطأ `io`.
- **الشبكة**: العناوين الداخلية مقفولة إلا بـ`RABAA_HTTP_ALLOW_PRIVATE=1`،
  و`RABAA_HTTP_HOSTS` بتحصر الطلبات في قائمة مضيفين.
- **`upper`/`lower` في المترجم**: بيغطوا A–Z وLatin-1 واليوناني والسيريلي.
  الحروف اللي بتتحوّل لحرفين (ß → SS) والعربي مالهمش حالة، فبيفضلوا زي ما هم.
- **مفيش**: أصناف، وراثة، خيوط، جامع قمامة.

---

## خريطة المشروع

| المسار | إيه فيه |
|---|---|
| `lang.py` | المفسّر، الفحص، الأوامر كلها |
| `cbackend.py` | الترجمة لـ C |
| `formatter.py` | `rabaa fmt` |
| `i3rab.py` | الإعراب: العلامات والدور |
| `editor.html` | المحرر اللي بيخدمه `serve --editor` |
| `keywords/` | كلمات كل لغة (`ar.json`, `en.json`) |
| `examples/` | ٣٦ برنامج + وحدتين + ملفات بيانات |
| `tests/` | ١٤٩ اختبار (`python3 tests/run_tests.py`) |
| `docs/` | البداية السريعة، المرجع المتولّد، والدليل ده |
| `GRAMMAR.md` | القواعد اللي اللغة اتبنت عليها |
