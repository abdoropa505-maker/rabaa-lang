# رِباع (Rabaa)

لغة برمجة: **كلماتها إنجليزي، وبنيتها من قواعد النحو العربي**.
جملة فعلية (فعل + فاعل + مفعول)، جملة اسمية (مبتدأ + خبر)، وإعراب: العلامة
اللي في آخر الاسم هي اللي بتحدد دوره، مش ترتيبه.

المترجم مكتوب بايثون بس (مكتبة قياسية، من غير أي حزم)، بيقرا ملف `.lang`
وينفّذه ويطبع النتيجة. فيه كمان فحص أنواع قبل التشغيل، وقواعد للدالة،
ومعالجة أخطاء بصيغة نحوية.

صاحب الفكرة واللغة: **عبدالرحمن رباع**.

```
python3 lang.py examples/07_fibonacci.lang
```

```
0
1
1
2
3
5
8
13
21
34
55
```

## التشغيل السريع

```bash
cd rabaa-lang
python3 lang.py examples/01_hello.lang
python3 tests/run_tests.py
```

محتاج Python 3.8 أو أحدث. مفيش `pip install`.

## مثال كامل

```python
-- 13 — أنواع صريحة: نوع المتغيّر ونوع الدالة، والفحص قبل التشغيل
sum_two: of left? number and right? number gives number
  return left? + right?
end

average_of: of numbers? list gives number
  if (call count with numbers?) == 0 then
    return 0
  end
  total? 0
  each number_value? in numbers? do
    add number_value? to total?
  end
  return total? / call count with numbers?
end

print call sum_two with 3 and 4
print call average_of with [10, 20, 30, 41]
```

```
$ python3 lang.py examples/13_types.lang
0
أنواع صريحة
true
[]
7
25.25
5
```

## الأوامر

| الأمر | بيعمل إيه |
|---|---|
| `./rabaa` (من غير وسيط) | يفتح REPL: سطر سطر |
| `python3 lang.py file.lang` | يشغّل البرنامج |
| `python3 lang.py run --strict file.lang` | يشغّل، ويرفض لو فيه مخالفة لقواعد الدالة |
| `python3 lang.py check file.lang` | فحص نحوي + أنواع + قواعد الدالة، من غير تشغيل |
| `python3 lang.py trace file.lang` | يشغّل ويطبع كل جملة اتنفذت ورقم سطرها |
| `python3 lang.py rules file.lang` | عدّاد قواعد الدالة على البرنامج كله |
| `python3 lang.py explain file.lang` | وصف شكلي للمقصود، بالمصري |
| `python3 lang.py explain --prompt file.lang` | برومبت جاهز لموديل يشرح النية |
| `python3 lang.py why file.lang` | برومبت جاهز لموديل يفسّر الخطأ |
| `python3 lang.py debug file.rab` | مصحح: خطوة خطوة ونقاط توقف |
| `python3 lang.py pkg ...` | مدير الحزم: init / add / install / list / remove |
| `python3 lang.py build file.rab` | يترجم لـ C ويبني ملف تنفيذي |
| `python3 lang.py serve` | خدمة JSON محلية (مكتبة بايثون القياسية بس) |

أكواد الخروج: `0` تمام، `1` خطأ أو مخالفة، `2` مشكلة في الاستخدام.

## الترجمة لـ C — نفس البرنامج، ملف تنفيذي

```bash
./rabaa build examples/11_primes.lang        # أو: python3 lang.py build ...
./examples/11_primes                          # الملف التنفيذي بيشتغل لوحده
```

```
$ ./rabaa build examples/11_primes.lang
اتبنى الملف التنفيذي: examples/11_primes
كود C: examples/11_primes.c
$ ./examples/11_primes
2
3
5
...
```

- المترجم (`cbackend.py`) بياخد نفس شجرة البرنامج اللي المفسّر بيستخدمها،
  وبيطلّع C، وبعدها `cc -O2` بيبني ملف تنفيذي على لينكس.
- **كل الأمثلة الـ٢٣ بتطلع نفس الناتج بالحرف** من المفسّر ومن المترجم
  (ده اختبار في `tests/run_tests.py`).
- **القاموس (`map`) بيتترجم**: جدول عناصر بترتيب الإدخال + فهرس تجزئة
  (مقارنة نصوص، سلسلة تصادم، وضغط عند الحذف)، وناتجه مطابق للمفسّر
  بالحرف — ده اختبار في `tests/features.py` على ٢٦ برنامج.
- الأرقام `double` في C، والطباعة بتطلع نفس شكل المفسّر (الصحيح كعدد صحيح،
  والعشري بـ `%.15g`).
- `try`/`catch` اتعمل بـ `setjmp`/`longjmp`: كل `try` بيسجّل معالج على مكدس،
  و`rabaa_raise` بتعمل `longjmp` لأقرب معالج. التفاصيل في `GRAMMAR.md`.
- المترجم بيرفض البرنامج لو فيه أخطاء أنواع، زي المفسّر بالظبط.

### السرعة (نفس الجهاز، أسرع زمن من محاولتين)

| البرنامج | المفسّر | المترجم (C) | بايثون | المترجم أسرع من المفسّر |
|---|---|---|---|---|
| فيبوناتشي 30 | 20.62 ث | 0.055 ث | 0.191 ث | ×376 |
| أولية لحد 20000 | 4.65 ث | 0.027 ث | 0.047 ث | ×175 |
| عدّ 100000 كلمة على قاموس فيه 300 مفتاح | 1.54 ث | 0.024 ث | 0.041 ث | ×65 |

المترجم أسرع من بايثون كمان (×3.5 في فيبوناتشي، ×1.8 في الأولية، ×1.7 في
القاموس)، لأن C بتشتغل على `struct` ثابتة بدون كائنات بايثون. التفاصيل في
`benchmark/SPEED.md`.

## REPL — جرّب من غير ملف

```bash
./rabaa
```

```
رِباع — اكتب سطر وشف النتيجة. .help بيقول الأوامر، .quit بيخرج.
>>> count? number 5
count = 5
>>> set count? 10
count = 10
>>> print count? + 1
11
>>> 2 + 3
5
>>> if count? > 5 then print "كبير" end
كبير
>>> .vars
  count = 10
>>> .quit
```

| الأمر | بيعمل إيه |
|---|---|
| `.help` | الأوامر والأمثلة |
| `.load ملف` | يحمّل ملف ويشغّله في نفس الجلسة |
| `.vars` | يعرض المتغيرات وقيمها |
| `.quit` | يخرج (أو Ctrl-D) |

- الحالة بتفضل بين السطور: اللي تعرّفه في سطر بيفضل موجود.
- البلوكات (`if` / `each` / دالة) بتكمّل على أسطر، والـprompt بيبقى `... `.
- أي تعبير لوحده بيتحسب ويطلع ناتجه (`2 + 3` → `5`).
- الأخطاء بتطلع بنفس الرسائل المفصلة: السطر، الكود، المشكلة، المتوقع، الإصلاح.

## الحزم — `rabaa pkg`

الحزمة مجلد فيه ملف `.rab` بنفس اسم الحزمة (أو عدة ملفات، كل ملف وحدة)،
وممكن يكون فيه `rabaa.json` بإصدارها.

```bash
rabaa pkg init متجر            # يعمل rabaa.json للمشروع
rabaa pkg add mathkit --from ../mathkit   # ينسخها لـ rabaa_modules/mathkit-1.2.0
rabaa pkg list                 # يعرض الحزم وإصداراتها
rabaa pkg install              # يعيد تركيب كل الحزم من rabaa.json
rabaa pkg remove mathkit       # يشيلها
```

وبعدها في الكود:

```
use mathkit

print call square with 7
```

ترتيب البحث عن الوحدة: **(١)** ملف `اسم.rab` أو `اسم.lang` جنب البرنامج،
**(٢)** أي حزمة مركّبة في `rabaa_modules/`. لو مش موجودة في الاتنين، رسالة
خطأ بتقول المسارين اللي دوّر فيهم.

## المصحح — خطوة خطوة

```bash
./rabaa debug examples/19_debug.lang
```

```
مصحح رِباع — h للأوامر، s خطوة، c كمّل، q خروج.
→ السطر 2: total? 0
(مصحح) s
→ السطر 3: each index? in from 1 to 3 do
(مصحح) v
  total = 0  (عام)
(مصحح) s
→ السطر 4: add index? to total?
(مصحح) v
  index = 1  (محلي)
  total = 0  (عام)
(مصحح) b 5
  نقطة توقف على السطر 5.
(مصحح) c
→ السطر 5: print total?
(مصحح) q
خرجت من المصحح.
```

| الأمر | بيعمل إيه |
|---|---|
| `s` / `step` | ينفّذ جملة واحدة |
| `c` / `continue` | يكمّل لحد نقطة توقف أو آخر البرنامج |
| `b N` | نقطة توقف على السطر N |
| `d N` | يشيل نقطة التوقف |
| `bl` | يعرض نقاط التوقف |
| `v` / `vars` | المتغيرات وقيمها |
| `l` / `list` | سطور الكود حوالين السطر الحالي |
| `q` / `quit` | يخرج |

## اللغة في خمس دقايق

### الجملة الاسمية: التعريف

```python
counter? number        -- متغيّر من نوع number
limit? number 100      -- نوع + قيمة ابتدائية
greeting? "أهلاً"      -- متغيّر بقيمة نص
pi_value! 3.14159      -- ثابت: ما بيتغيّرش بعد كده
items? list            -- قائمة
ages? map              -- قاموس (مفاتيح نصية)
```

### الجملة الفعلية: الفعل الأول

```python
print greeting?
set counter? 10
add 5 to counter?      -- نفس معنى add to counter? 5
put "قلم" in items?
print take 0 from items?
print call count with items?
set 5 at 0 in items?   -- إسناد لعنصر
delete 0 from items?   -- حذف عنصر
```

### العلامات (الإعراب)

| العلامة | معناها | مثال |
|---|---|---|
| `?` | متغيّر (معرب: بيتغيّر) | `total?` |
| `!` | ثابت (مبني: ما بيتغيّرش) | `limit!` |
| `:` | تعريف: دالة | `sum_two:` |

```python
limit! 100
set limit! 50     -- خطأ: الثابت (المبني) ما بيتغيّرش
set 42 total?     -- شغال، لأن العلامة قالت إن total? هو الاسم
```

### الشرط والتكرار

```python
if temperature? > 37 then
  print "حرارة عالية"
elif temperature? > 30 then
  print "دافي"
else
  print "حرارة عادية"
end

-- نفس المعنى بـ else if، وسلسلة واحدة بـ end واحد
if score? >= 90 then
  print "امتياز"
else if score? >= 80 then
  print "جيد جدًا"
else
  print "عادي"
end

each index? in from 1 to 5 do
  print index?
end

while counter? < 3 do
  set counter? counter? + 1
end
```

### الدوال

```python
sum_two: of left_value? and right_value!
  return left_value? + right_value!
end

print call sum_two with 3 and 4
```

### الأنواع الصريحة

```python
counter? number 0
sum_two: of left? number and right? number gives number
  return left? + right?
end
```

الفحص بيحصل **وقت التحليل**، مش وقت التشغيل: لو نوع غلط، البرنامج ما بيشتغلش
خالص. الأنواع: `number`, `text`, `truth`, `list`, `map`, `any` — ونوع عناصر
القائمة كمان: `list of number`, `list of text`, `list of truth`,
`list of map`, `list of any`.

```python
scores? list of number [90, 80]
put 70 in scores?                  -- تمام
print (take 0 from scores?) + 5    -- 95: take من list of number بترجّع number
put "نص" in scores?                -- خطأ أنواع، البرنامج ما بيشتغلش
```

```
خطأ في الأنواع — السطر 4:
    put "نص" in scores?
المشكلة: «scores» قائمة من نوع number، ومينفعش نحط فيها text.
المتوقع: قيمة من نوع number
اللي لقاه: text
الإصلاح: غيّر القيمة، أو حوّلها: call number with value?
```

ونوع العناصر بيتفحص في: التعريف بقيمة ابتدائية، `put`، `set ... at`، `insert`،
`add`، ووسيط الاستدعاء لو كان قائمة مكتوبة حرفيًا.

```
$ python3 lang.py tests/errors/e07_type_mismatch.lang
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 3:
    set counter? "مش رقم"
المشكلة: «counter» نوعه number، والقيمة دي نوعها text.
المتوقع: قيمة من نوع number
اللي لقاه: text
الإصلاح: غيّر القيمة أو حوّلها.
```

### معالجة الأخطاء

```python
try
  print call divide with 10 and 0
catch failure?
  print "حصل خطأ: " + failure?
end
```

```
$ python3 lang.py examples/14_error_handling.lang
5
حصل خطأ: قسمة على صفر.
حصل خطأ: الموضع 7 بره القائمة اللي طولها 3.
البرنامج كمّل لآخره
```

`catch` بيستقبل رسالة الخطأ كنص، وبيمسك أخطاء وقت التنفيذ بس. أخطاء النحو
والأنواع بتمنع التشغيل قبل كده.

### القوائم والقاموس والنصوص

```python
-- تعديل القوائم: إسناد، حذف، إدراج، سحب. الموضع من 0، و -1 آخر عنصر
items? [3, 1, 2]
set 99 at 0 in items?     -- [99, 1, 2]
delete 1 from items?      -- [99, 2]
insert 5 at 1 in items?   -- [99, 5, 2]
last? pop -1 from items?  -- last? = 2، والقائمة [99, 5]

-- قاموس: مفتاح نصي وقيمة أي حاجة
ages? {"ali": 30, "sara": 25}
set 31 at "ali" in ages?          -- تغيير قيمة
set 40 at "omar" in ages?         -- مفتاح جديد
print take "ali" from ages?       -- 30
print "omar" in ages?             -- true
print call keys with ages?        -- [ali, sara, omar]
print call count with ages?       -- 3
delete "sara" from ages?

-- نصوص: حرف، مقطع، تحويل حروف، ord/chr
word? "Rabaa"
print take 0 from word?                              -- R
print call substring with word? and 1 and 3          -- aba
print call upper with word?                          -- RABAA
print call ord with "R"                              -- 82
print call chr with 82                               -- R
```

المواضع في النص بالحرف مش بالبايت (`take 1 from "مرحبا"` → `ر`)، والنص نفسه
ما بيتعدّلش في مكانه: ابنِ نصًا جديدًا بالجمع مع `substring`.

### دوال النصوص

| الدالة | بترجّع |
|---|---|
| `call trim with text?` | النص من غير المسافات اللي في الأول والآخر |
| `call replace with text? and old? and new?` | نص جديد، وكل `old` بقت `new` |
| `call starts_with with text? and prefix?` | هل النص بيبدأ بكذا؟ |
| `call ends_with with text? and suffix?` | هل النص بينتهي بكذا؟ |
| `call index_of with text? and piece?` | موضع أول ظهور (بالحرف)، أو `-1` لو مش موجود |
| `call repeat with text? and count?` | النص مكرر عدد مرات (بحد أقصى مليون حرف) |
| `call lines with text?` | قائمة سطور النص |

و`each` على النص بتمشي حرف حرف:

```python
each letter? in "رباع" do
  print letter?
end
```

```
ر
ب
ا
ع
```

### حروف الجر والعطف

`in` (في)، `from` (من)، `to` (إلى)، `with` (مع)، `of` (لِ)، `at` (عند)،
`and` (و)، `or` (أو)، `not` (لا).

## الذاكرة — عدّ المراجع

البرامج المترجمة بتحرر ذاكرتها: كل قيمة مملوكة، والمتغير المحلي بيتحرر في
آخر البلوك، والمعلمة في آخر الدالة، والقوائم بتحرر عناصرها. النتيجة على
برنامج ٥٠ ألف لفة في `examples/17_memory.lang`:

| عدد اللفات | مع التحرير | بلا تحرير (`-DRABAA_NO_FREE`) |
|---|---|---|
| 100000 | **9.4 ميجا** | 86.2 ميجا |
| 500000 | **20.5 ميجا** | 424.9 ميجا |

الناتج متطابق في الحالتين (الفرق في الذاكرة بس). الأرقام من
`benchmark/MEMORY.md`، والقياس بيتكرر بـ `python3 benchmark/speed/memory.py`.

ومقارنة القوائم بقت **بالمحتوى** في المفسّر والمترجم:
`[1, 2, 3] == [1, 2, 3]` بترجّع `true` في الاتنين.

## الملفات، الإدخال، والاستيراد

### `use` — استيراد وحدة

```python
use summarize          -- بيستورد summarize.rab من نفس المجلد
```

الوحدة ملف `.rab` (أو `.lang`) فيه دوال ومتغيرات، وبتتدمج في البرنامج وقت
التحميل.

- **الوحدة اللي فيها `export`** بتصدّر الأسماء المذكورة بس:
  `export add_two and base!`. أي اسم تاني جوه الوحدة بيفضل مستخبي.
- **الوحدة اللي ملهاش `export`** بتصدّر كل الدوال والمتغيرات اللي على مستواها
  (زي 0.13.0).
- **`use helpers for add_two and base!`** بيستورد الأسماء دي بس، مش الوحدة كلها.
- **المسارات المتداخلة** شغالة: `use lib/math2` بيقرا `lib/math2.rab`.
- **`use` بتتكرر** على نفس الوحدة لو كل مرة بتطلب أسماء ناقصة؛ لو طلبت اسم
  زيادة، الرسالة بتقترح الاستيراد الصح كله في سطر واحد.

الأخطاء كلها رسائل لغة بالسطر والإصلاح:

| الحالة | الرسالة |
|---|---|
| وحدة مش موجودة | «مش لاقي الوحدة «x».» + المسار المتوقع |
| استيراد دائري | «استيراد دائري: «x» بيرجع لملف فوقه.» |
| `export` لاسم مش معرّف | «الوحدة «x» بتصدّر «y» وهو مش معرّف فيها.» |
| استيراد اسم مش مصدَّر | «الوحدة «x» مش بتصدّر «y».» + قائمة المصدَّرين |
| نفس الاسم في وحدتين | «الاسم «z» موجود في «x» و«y» كمان.» |
| استيراد ناقص مكرر | «الوحدة «x» اتستوردت قبل كده، والأسماء دي ما جتش معاها» |

في الـ REPL الاستيراد مش متاح (مفيش ملف)، والرسالة بتقول كده وتقترح تشغيل
البرنامج من ملف.

```python
-- examples/text_tools.rab
export shout and split_words

shout: of phrase? text gives text
  return (call trim with phrase?) + "!"
end
```

```python
-- examples/24_modules.lang
use text_tools for shout and split_words
print call shout with "  رباع  "     -- رباع!
```

```python
-- examples/summarize.rab
number_total_of: of lines? list gives number
  total? 0
  each line? in lines? do
    if (call count with line?) > 0 then
      add (call number with line?) to total?
    end
  end
  return total?
end
```

### الملفات والإدخال — دوال مدمجة

| الدالة | بتعمل إيه |
|---|---|
| `call read_file with path?` | تقرا ملف نصي كله وترجّعه نص |
| `call write_file with path? and content?` | تكتب نص في ملف |
| `call file_exists with path?` | هل الملف موجود؟ |
| `call read_line` | تقرا سطر من الإدخال (الطرفية) |
| `call split with text? and sep?` | تقسّم نص لقائمة نصوص |
| `call join with list? and sep?` | تجمع قائمة نصوص في نص |
| `call substring with text? and start? and end?` | مقطع من نص (شامل الطرفين) |
| `call ord with letter?` | رقم الحرف في يونيكود |
| `call chr with code?` | الحرف اللي رقمه كذا |
| `call upper with text?` / `call lower with text?` | حروف كبيرة / صغيرة |
| `call keys with map?` | مفاتيح القاموس بترتيبها |

### المكتبة القياسية — ترتيب وتقريب ووقت وJSON

| الدالة | بترجّع | مثال |
|---|---|---|
| `call sort with list?` | قائمة جديدة مرتبة تصاعديًا (أرقام أو نصوص) | `call sort with [3, 1, 2]` → `[1, 2, 3]` |
| `call sort_desc with list?` | نفسها تنازليًا | `[3, 2, 1]` |
| `call reverse with list?` | قائمة جديدة بالعكس | `[2, 1, 3]` |
| `call min with list?` / `call max with list?` | أصغر / أكبر عنصر | `call max with [3, 9, 1]` → `9` |
| `call round with number?` | أقرب رقم صحيح، والنص من الصفر | `2.5` → `3`، `-2.5` → `-3` |
| `call floor with number?` / `call ceil with number?` | تحت / فوق | `floor 2.9` → `2` |
| `call abs with number?` | القيمة المطلقة | `abs -7` → `7` |
| `call now` | ثواني من 1970 (UTC) | `1766...` |
| `call today` | تاريخ النهارده `YYYY-MM-DD` (UTC) | `2026-12-19` |
| `call clock` | الساعة `HH:MM:SS` (UTC) | `14:05:00` |
| `call date_text with seconds?` | تاريخ ووقت مقروءين من الثواني | `call date_text with 0` → `1970-01-01 00:00:00` |
| `call json_parse with text?` | قيمة اللغة من نص JSON | `call json_parse with "[1, 2]"` |
| `call json_text with value?` | نص JSON من قيمة | `{"a": 1}` |
| `call append_file with path? and text?` | تضيف نص لآخر ملف | ترجّع `true` |
| `call read_lines with path?` | قائمة سطور الملف | `["أول", "ثاني"]` |

`sort` و`sort_desc` ما بيغيّروش القائمة الأصلية، وبيرفضوا قائمة فيها أنواع
مختلفة برسالة واضحة. الوقت كله UTC عشان البرامج تطلع نفس الناتج في أي مكان.
`json_text` بيطلع المفاتيح بترتيب إدخالها، والأرقام زي ما اللغة بتطبعها.

### برنامج حقيقي: يقرا، يعالج، ويكتب

```python
-- examples/15_files.lang
use summarize

input_path? "examples/data/numbers.txt"
output_path? "examples/data/report.txt"

content? call read_file with input_path?
lines? call split with content? and "\n"

count_value? call non_empty_count with lines?
total? call number_total_of with lines?
average? total? / count_value?

report? "عدد الأرقام: " + (call text with count_value?) + "\n"
report? report? + "المجموع: " + (call text with total?) + "\n"
report? report? + "المتوسط: " + (call text with average?) + "\n"

call write_file with output_path? and report?
print report?
```

```
$ python3 lang.py examples/15_files.lang
عدد الأرقام: 4
المجموع: 101
المتوسط: 25.25

اتكتب في: examples/data/report.txt
true
عدد الأرقام: 4
المجموع: 101
المتوسط: 25.25
```

نفس المخرج بالحرف من المترجم:

```
$ ./rabaa build examples/15_files.lang && ./examples/15_files
... نفس السطور ...
```

### الإدخال من المستخدم

```python
-- examples/16_input.lang
print "اكتب اسمك:"
person_name? call read_line
print "أهلاً يا " + person_name?
```

```
$ printf 'أحمد\n7\n8\n' | python3 lang.py examples/16_input.lang
اكتب اسمك:
أهلاً يا أحمد
اكتب رقمين، كل واحد في سطر:
المجموع: 15
```

## الإعراب — `i3rab`

أداة إعراب كاملة: بتاخد جملة عربية، وبتطلع لكل كلمة نوعها وموقعها وحالتها
وعلامة إعرابها والسبب.

```bash
python3 lang.py i3rab "كتبَ الطالبُ الدرسَ."
python3 lang.py i3rab --json "الطالبُ مجتهدٌ."
python3 lang.py i3rab --file sentences.txt
```

```
الإعراب: جملة فعلية

الكلمة   النوع  الموقع    الحالة  العلامة  السبب
-------  -----  --------  ------  -------  --------------------------------
كتبَ     فعل    فعل       مبني    الفتح    فعل ماض مبني على الفتح
الطالبُ  اسم    فاعل      مرفوع   الضمة    مرفوع وعلامة رفعه الضمة الظاهرة
الدرسَ   اسم    مفعول به  منصوب   الفتحة   منصوب وعلامة نصبه الفتحة الظاهرة
```

JSON لكل كلمة: `word`, `bare`, `kind`, `position`, `case`, `marker`,
`reason` — ومعاهم `type` (نوع الجملة) و`unsupported` (أي حاجة مش مدعومة).

### اللي مدعوم

- **الجمل الاسمية**: مبتدأ وخبر، خبر شبه جملة (جار ومجرور أو ظرف) ومبتدأ
  مؤخر، نعت، حال، تمييز، مضاف إليه.
- **الجمل الفعلية**: فعل وفاعل ومفعول به، جار ومجرور متعلق بالفعل، حال،
  ظرف زمان، مضاف إليه، والفاعل ضمير متصل (كتبتُ، ذهبوا).
- **النواسخ**: إنّ وأخواتها (اسمها منصوب وخبرها مرفوع)، وكان وأخواتها
  (اسمها مرفوع وخبرها منصوب).
- **الفعل المضارع**: مرفوع بالضمة أو بثبوت النون، منصوب بالفتحة أو بحذف
  النون، مجزوم بالسكون أو بحذف النون أو بحذف حرف العلة.
- **الأسماء**: المفرد والمثنى (الألف/الياء) وجمع المذكر السالم (الواو/الياء)
  وجمع المؤنث السالم (الضمة/الكسرة)، والأسماء الخمسة (الواو/الألف/الياء)،
  والممنوع من الصرف (الفتحة في الجر)، والضمائر وأسماء الإشارة (مبنية في محل).
- **حروف الجر المتصلة**: بالبيت، للمدرسة، كالأسد — بتتفصل وتتعرب.

### اللي مش مدعوم

لما التحليل ما يقدرش يحدد حاجة بثقة، بيقول **«مش مدعومة»** ومعاها السبب في
`unsupported` — ما بيخمّنش. أمثلة: كلمة مش في المعجم وملهاش علامة، تركيب
مش مغطى (مثل الجملة اللي تبدأ باسم ثم فعل بتركيب غير معتاد)، أو علامة إعراب
مش معروفة للحالة المطلوبة.

## الأخطاء

كل رسالة خطأ فيها: رقم السطر، والكود، وإيه المشكلة، وإيه المتوقع، وإزاي تتصلح.
مفيش «syntax error» وبس.

```
$ python3 lang.py tests/errors/e02_const_reassign.lang
خطأ وقت التنفيذ — السطر 3:
    set limit_value! 50
المشكلة: «limit_value!» ثابت (مبني على السكون)، والثابت ما بيتغيّرش.
المتوقع: متغيّر بعلامة ?
الإصلاح: عرّفه بعلامة ? بدل !، أو غيّر اسمه.
```

ولو الاسم مكتوب غلط، الرسالة تقترح أقرب اسم موجود:

```
$ python3 lang.py tests/errors/e09_name_typo.lang
خطأ في الأنواع — السطر 3:
    print totl?
المشكلة: «totl?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «total»، صحّح الاسم.
```

ونفس الرسالة بالحرف من المترجم (وقت التشغيل كمان):

```
$ ./rabaa build examples/11_primes.lang && ./examples/11_primes   # تمام
$ ./rabaa build tests/errors/e12_div_zero.lang && ./tests/errors/e12_div_zero
خطأ وقت التنفيذ — السطر 3:
      return top? / bottom!
المشكلة: قسمة على صفر.
المتوقع: مقام مش صفر
الإصلاح: اتأكد إن المقام مش 0 قبل القسمة.
```

الكود المولّد بيشيل خريطة سطور (سطر C ← سطر اللغة) وسطور الكود نفسه، فأي خطأ
وقت التشغيل بيطلع بنفس شكل المفسّر: السطر، الكود، المشكلة، المتوقع، الإصلاح.

```
$ python3 lang.py tests/errors/e01_missing_marker.lang
خطأ نحوي — السطر 2:
    print x
          ^
المشكلة: «x» اسم من غير علامة إعراب.
المتوقع: علامة في آخر الاسم: ? للمتغيّر، ! للثابت، : للتعريف
الإصلاح: اكتب x? أو x! حسب نوعه.
```

## قياس رسائل الأخطاء — مقابل بايثون

في `benchmark/` مقارنة مباشرة: ١٠ برامج بنفس المنطق باللغتين، وفي كل برنامج
٣ أخطاء متعمّدة من نوع واحد (اسم غلط، نوع غلط، قوس ناقص)، بمعيار من ٠ لـ ٣
(مكان + تشخيص + الصح). النتيجة:

| اللغة | الجولة الأولى | بعد إصلاح اقتراح الأسماء |
|---|---|---|
| رِباع | 2.60 | **3.00** |
| بايثون 3.10.12 | 2.33 | 2.33 |

التفصيل الكامل والرسائل الخام في `benchmark/RESULTS.md`. باختصار: رِباع أوضح
في أخطاء الأنواع والأقواس، وبايثون كانت أوضح في أخطاء الأسماء لحد ما
اتضاف اقتراح أقرب اسم.

## قواعد الدالة — اللغة بتراجع الدالة بنفسها

| القاعدة | الاسم | الفحص |
|---|---|---|
| R1 | دالة واحدة لحاجة واحدة | تكرار واحد، شرطين، ١٢ جملة كحد أقصى |
| R2 | مفيش تأثير جانبي مخفي | مفيش `print` جوه دالة، مفيش تعديل على اسم خارجي |
| R3 | كل دالة بترجع حاجة واضحة | `return` بقيمة على كل المسارات |
| R4 | الأسماء بتقول الشغل | ٣ حروف على الأقل ومش من الأسماء المبهمة |

```
$ python3 lang.py check tests/errors/e06_rule_violation.lang
فحص الملف: tests/errors/e06_rule_violation.lang (من غير تشغيل)
النحو: سليم — 3 جملة، 1 دالة
فحص الأنواع: سليم
قواعد الدالة: 2 مخالفة

  R2 — مفيش تأثير جانبي مخفي (السطر 3)
      print value?
      المشكلة: الدالة بتطبع بـ print جواها، والطباعة تأثير جانبي مخفي.
      ...
النتيجة: البرنامج فيه مخالفات لقواعد الدالة.
```

## التتبع

```
$ python3 lang.py trace examples/07_fibonacci.lang
[تتبع] بداية التنفيذ: examples/07_fibonacci.lang
[تتبع] السطر 2 · تعريف دالة · fibonacci: of position?
[تتبع] السطر 10 · تكرار: each · each index? in from 0 to 10 do
  [تتبع] السطر 11 · جملة فعلية: print · print call fibonacci with index?
    [تتبع] السطر 3 · جملة شرطية: if · if position? < 2 then
...
[تتبع] نهاية التنفيذ: 930 خطوة
```

التتبع بيروح على stderr، ومخرج البرنامج نفسه بيفضل نضيف على stdout.

## طبقة فهم النية — الكلام الصريح

اللغة بتفهم **الشكل**: النحو، الأنواع، قواعد الدالة، مكان الخطأ. **مش بتفهم
النية.** مفيش ادعاء إن المترجم بيفهم المبرمج بيحاول يعمل إيه.

- `explain file.lang` بيطلّع وصف **شكلي** بالمصري، مبني على شجرة الجملة:
  البرنامج فيه إيه، كل جملة بتعمل إيه، وأنهي أجزاء شكلها مش موضّحة النية
  (أسماء مبهمة، معلمة مش مستخدمة، دالة مش مستخدمة، رقم غامض في مقارنة،
  برنامج مش بيطبع حاجة). ده مش فهم نية، ده قراءة للشكل.
- `explain --prompt file.lang` و`why file.lang` بيجمعوا **نص منظم**: الكود،
  والخطأ، وحوالين السطر، وقواعد اللغة، والسؤال. النص ده بيتحط لموديل،
  والموديل هو اللي يقول «انت كنت بتحاول تعمل كذا، والخطأ حصل لأن كذا،
  والصح كذا».

يعني الطبقة الذكية بتشتغل لما حد يشتغل من خلال مساعد ذكي، مش جوه اللغة.

## المكتبة (API)

`lang.py` مكتبة قبل ما يكون سكريبت: كل التحليل والتنفيذ في دوال بترجّع `dict`
جاهز لـ JSON، من غير طباعة ومن غير `sys.exit`.

```python
import lang

r = lang.run_source("total? 5\nprint total? + 1\n")
# {"ok": True, "output": "6\n", "error": None, "violations": [],
#  "type_errors": [], "steps": 2, "trace": [], "path": "<code>"}

a = lang.analyze_source("counter? number\nset counter? \"نص\"\n")
# {"ok": False, "type_errors": [{"line": 2, "expected": "number", "found": "text", ...}]}

e = lang.explain_source("print 5\n")            # {"text": "وصف شكلي ..."}
p = lang.explain_source("print 5\n", prompt=True)   # {"prompt": "..."}
w = lang.why_source("print x\n")                # {"prompt": "... [الخطأ] ..."}
lang.api_info()                                  # وصف الواجهة
```

| الدالة | المخرجات |
|---|---|
| `analyze_source(source, path)` | `ok`, `error`, `type_errors[]`, `violations[]`, `functions`, `statements` |
| `run_source(source, path, trace=False)` | `ok`, `output`, `error`, `type_errors[]`, `violations[]`, `steps`, `trace[]` |
| `explain_source(source, path, prompt=False)` | `text` أو `prompt` + `notes[]` |
| `why_source(source, path, error_text=None)` | `prompt` |
| `api_info()` | وصف الواجهة والقواعد |

## خدمة محلية (serve)

```bash
python3 lang.py serve --port 8000
```

```
GET  /health          وصف الخدمة والواجهة
POST /run             {"code": "...", "path": "prog.lang", "trace": false}
POST /check           {"code": "..."}
POST /explain         {"code": "...", "prompt": false}
POST /why             {"code": "...", "error": "رسالة خطأ محفوظة (اختياري)"}
```

`200` تمام، `422` لو البرنامج فيه خطأ أو مخالفة، `400` لو الطلب غلط.
حد حجم الكود ٢٠٠ كيلوبايت. مفيش موديل جوه الخدمة: بترجّع التحليل الشكلي.

## الطريق للسيرفر

اللي **جاهز** دلوقتي:

- مترجم كامل في مكتبة واحدة (`lang.py`) بواجهة `dict`/JSON واضحة.
- خدمة محلية (`serve`) بترد على أربع مسارات، بلا أي تبعية خارجية.
- فحص نحوي وأنواع وقواعد دالة من غير تشغيل، وتتبع تنفيذ، وعدّاد قواعد.
- طبقة نية **شكلية** بتجهّز برومبت منظم (كود + خطأ + قواعد + سؤال).

اللي **محتاج موديل**:

- الفهم الحقيقي للنية: «المبرمج كان بيحاول يعمل إيه» و«إيه الصح».
- الخدمة بترجّع نص منظم، والموديل هو اللي بيجاوب. مفيش موديل جوه اللغة.
- الموديل بيتحط طبقة فوق الـ API: تستقبل `prompt` من `/explain` أو `/why`
  وترجّع النص للمستخدم.

اللي **محتاج سيرفر حقيقي** (تصميم، مش تنفيذ):

- **عزل التنفيذ**: الخدمة الحالية بتشغّل كود المستخدم في نفس العملية. على
  سيرفر مفتوح ده خطر. محتاج حاوية لكل طلب (Docker/Firecracker/nsjail) مع
  حدود وقت وذاكرة.
- **حماية**: تسجيل دخول، مفاتيح API، حدود طلبات، سجل تدقيق.
- **مفاتيح الموديل** تفضل على السيرفر، مش في العميل.
- **تخزين**: SQLite أو Redis للحدود والكاش.
- **HTTPS** واسم دومين، ومراقبة.

**التكلفة المتوقعة** (أرقام تقريبية للتصميم، مش عرض سعر، وبتتغير):

| البند | تقدير |
|---|---|
| سيرفر صغير (1 vCPU / 1GB) | ٥–١٠ دولار في الشهر، وفيه طبقات مجانية محدودة |
| عزل التنفيذ | نفس السيرفر في البداية، أو خدمة حاويات بسيطة |
| موديل: طلب `explain` واحد | ٢–٤ آلاف توكن إدخال و٣٠٠–٨٠٠ إخراج ≈ أقل من سنت |
| ١٠٠٠ طلب شرح | ١–٥ دولار تقريبًا، حسب الموديل |
| التخزين والحدود | صفر تقريبًا في البداية (SQLite) |

## الاختبارات

```bash
python3 tests/run_tests.py
```

```
المجموع: 98 اختبار، 98 ناجح، 0 فاشل
```

واختبارات الميزات لوحدها (٨٦ حالة: نجاح وحدود وأخطاء):

```bash
python3 tests/features.py
```

واختبارات المرحلة ٣ لوحدها (٣٢ حالة في ٤ مجموعات):

```bash
python3 tests/phase3.py
```

واختبارات المرحلة ٢ لوحدها (٤٥ حالة في ٤ مجموعات):

```bash
python3 tests/phase2.py
```

التغطية: ٢٥ برنامج تجريبي (الناتج مقارن بملف مسجّل في `tests/expected/`)،
فحص الأنواع وقواعد الدالة على كل برنامج، عدّاد القواعد، التتبع، ٩ برامج
أخطاء (نحوي، ثابت، `end` ناقص، نوع وقت التشغيل، عدد وسائط، مخالفة قواعد،
نوع وقت التحليل، وسيط نوعه غلط، غلطة كتابة في اسم)، رفض `--strict`، `explain`/`why`، استيراد
المكتبة، وخدمة `serve`.

## الملفات

| الملف | إيه فيه |
|---|---|
| `lang.py` | المفسّر كله: محلّل صرفي، محلّل نحوي، فاحص أنواع، مفسّر، قواعد الدالة، الأدوات، الخدمة |
| `cbackend.py` | مترجم رِباع إلى C |
| `rabaa` | غلاف سطر الأوامر (`./rabaa build ...`) |
| `GRAMMAR.md` | كل قاعدة نحوية، مصدرها في النحو، وإزاي بقت قاعدة في اللغة |
| `README.en.md` / `GRAMMAR.en.md` | نفس المحتوى بالإنجليزي |
| `examples/` | ٢٥ برنامج تجريبي + وحدتين (`summarize.rab` و`text_tools.rab`) + ملفات بيانات |
| `tests/run_tests.py` | الاختبارات |
| `tests/features.py` | اختبارات الميزات: القوائم والقاموس والنصوص (١١٣ حالة، منها ٢٦ برنامج قاموس بيتقارن بالمفسّر بالحرف) |
| `tests/phase1.py` | المرحلة ١: `else if`، المكتبة القياسية، معالجة الأخطاء (٥٤ حالة) |
| `tests/phase2.py` | المرحلة ٢: الوحدات، النصوص الكاملة، الأنواع الصريحة (٤٥ حالة) |
| `tests/phase3.py` | المرحلة ٣: الإعراب الكامل (٣٢ حالة) |
| `i3rab.py` | محلّل الإعراب: نوع كل كلمة وموقعها وحالتها وعلامتها |
| `tests/expected/` | الناتج المسجّل لكل برنامج |
| `tests/errors/` | برامج فيها أخطاء مقصودة |
| `benchmark/` | مقارنة رسائل الأخطاء مع بايثون + قياس السرعة والذاكرة |
| `CHANGELOG.md` | تاريخ الإصدارات |
| `VERSION` | رقم الإصدار الحالي |
| `LICENSE` / `NOTICE` | حقوق الملكية وصاحب الفكرة واللغة |

## الإصدار والترخيص

- الإصدار الحالي: انظر ملف `VERSION` (حاليًا 0.15.0).
- الترخيص: كل الحقوق محفوظة لصاحب اللغة عبدالرحمن رباع — التفاصيل في `LICENSE`.
- المستودع خاص (Private) لحد ما صاحبه يقرر غير كده.

## حدود معروفة (حاجات مش شغالة)

- **الاستدعاء بيمتد لآخر التعبير**: `call count with numbers? == 0` بتحسب
  المقارنة كأنها وسيط. لازم أقواس: `(call count with numbers?) == 0`.
- **الاستدعاء المتداخل محتاج أقواس**.
- **المواضع من 0** (`take 0 from list?`)، مش من 1، والسالب بيتحسب من الآخر
  (`-1` آخر عنصر).
- **النص مش بيتعدّل في مكانه**: `replace` بترجّع نص جديد.
- **مفيش closures ولا دوال جوه دوال**.
- **مفيش `break` ولا `continue`**، والاستيراد من ملفات `.rab` بس (`use`)،
  مفيش مكتبات خارجية.
- **التعشيش في أنواع القوائم ممنوع**: `list of list` مش مدعومة (استخدم
  `list of any`).
- **حدود التنفيذ**: عمق استدعاء 200، خطوات 2,000,000، مدى أقصى 100,000.
- **`catch` بيمسك رسالة الخطأ كنص بس**، مفيش نوع خطأ منفصل.
- **R1 مقياس تقريبي** (عدّ التكرارات والشروط والجمل)، مش إثبات.
- **الطباعة**: `3.0` بتطلع `3`، والأرقام العشرية بـ `repr` بتاع بايثون.
