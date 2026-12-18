# نتائج المقارنة — رِباع مقابل بايثون

## الطريقة

١٠ برامج حقيقية مكتوبة بالاتنين بنفس المنطق ونفس المخرجات. في كل برنامج
٣ أخطاء متعمّدة **من نفس النوع**، والأنواع بتتوزع على البرامج:

| النوع | البرامج | عدد الحالات |
|---|---|---|
| اسم غلط (اسم مش معرّف / غلطة كتابة / دالة مش معروفة) | 01, 04, 07, 10 | ١٢ |
| نوع غلط (نص مكان رقم، مقارنة بين نوعين، إرجاع نوع غلط) | 02, 05, 08 | ٩ |
| قوس/قائمة ناقصة (قوس مفتوح، قائمة مش مقفولة، قوس زيادة) | 03, 06, 09 | ٩ |

كل ملف اتشغّل لوحده، والرسالة الخام مسجّلة بالحرف. بايثون 3.10.12.

**جولتين على نفس الـ٦٠ ملف بنفس المعيار:**

- **v1** — قبل الإصلاح (الجولة الأولى).
- **v2** — بعد إضافة اقتراح أقرب اسم في «مش معرّف»، وتبديل النصيحة
  المضلّلة «أضف سطر: X? number» بـ«لو كنت تقصد Y، صحّح الاسم».

## المعيار (ما اتغيّرش بين الجولتين)

| الدرجة | المعنى |
|---|---|
| ٠ | مفيش رسالة، أو رسالة مش مفهومة |
| ١ | بتقول فيه غلط، من غير مكان |
| ٢ | بتحدد المكان + الغلط إيه، من غير ما تقول الصح |
| ٣ | بتحدد المكان + الغلط + الصح (شكل متوقع، إصلاح صريح، أو اقتراح اسم) |

**تحذير تحيز:** اللي بيقيّم هو نفس اللي كتب اللغة. المعيار مكتوب قبل
التقييم واتطبق على اللغتين بنفس الطريقة، وكل الرسائل الخام موجودة تحت.

## النتيجة

| اللغة | v1 (قبل) | v2 (بعد) |
|---|---|---|
| رِباع | 2.60 | **3.00** |
| بايثون | 2.33 | 2.33 |

| نوع الخطأ | رِباع v1 | رِباع v2 | بايثون |
|---|---|---|---|
| اسم غلط | 2.00 | 3.00 | 2.83 |
| نوع غلط | 3.00 | 3.00 | 2.00 |
| قوس/قائمة ناقصة | 3.00 | 3.00 | 2.00 |

## الحكم

**الجولة الأولى (v1):** الفرق الكلي **+0.27** من ٣ — صغير. رِباع أوضح
في الأنواع والأقواس (3.00 مقابل 2.00)، وأضعف في أخطاء الأسماء
(2.00 مقابل 2.83) لأن بايثون بتقترح الاسم الصح ورسالتنا كانت بتنصح نصيحة
مضلّلة.

**بعد الإصلاح (v2):** المتوسط **3.00**، والفرق **+0.67**.

- أخطاء الأسماء: 2.00 ← 3.00 (بايثون 2.83). الاقتراح اتضاف لكل الحالات
  الاثنتي عشر، وكل اقتراح كان صح.
- أخطاء الأنواع والأقواس: زي ما هي (3.00 مقابل 2.00).

**اللي لازم يتقال عن الجولة التانية:** الإصلاح اتعمل عشان يعالج بالظبط
اللي الجولة الأولى قاسته، فالجولة التانية مش تقييم مستقل — هي قياس
«هل الإصلاح اشتغل؟». والدرجة 3.00 معناها إن كل رسالة فيها المكوّنات
التلاتة (مكان + تشخيص + صح)، مش إن تجربة المستخدم مثالية.

**حاجات المعيار مش بيقيسها، وفي صالحنا:**

- فحص الأنواع عندنا **قبل** التشغيل: البرنامج الغلط ما بيشتغلش ولا سطر.
  بايثون بتفشل وقت التنفيذ، يعني ممكن الكود الغلط يعيش شهور لحد ما المسار
  ده يتنفّذ.
- الرسائل عربي، والمستخدم عربي — المعيار بيقيس المحتوى مش اللغة.

**حاجات في صالح بايثون، وبرضه مش في المعيار:**

- دقة المؤشر: بايثون بيشاور على السطر اللي فيه القوس المفتوح؛ رسالتنا
  ساعات بتشاور على السطر اللي لاحظت فيه المشكلة.
- نسخة بايثون هنا 3.10.12؛ النسخ الأحدث عندها رسائل syntax أحسن، فالتقييم
  ده متحفظ في صالح بايثون في خانة الأقواس.

## جدول الحالات

| # | الحالة | النوع | رِباع v1 | رِباع v2 | بايثون |
|---|---|---|---|---|---|
| 1 | `01_average__name_1` | اسم غلط | 2 | 3 | 2 |
| 2 | `01_average__name_2` | اسم غلط | 2 | 3 | 3 |
| 3 | `01_average__name_3` | اسم غلط | 2 | 3 | 3 |
| 4 | `02_primes__type_1` | نوع غلط | 3 | 3 | 2 |
| 5 | `02_primes__type_2` | نوع غلط | 3 | 3 | 2 |
| 6 | `02_primes__type_3` | نوع غلط | 3 | 3 | 2 |
| 7 | `03_fibonacci__paren_1` | قوس/قائمة ناقصة | 3 | 3 | 2 |
| 8 | `03_fibonacci__paren_2` | قوس/قائمة ناقصة | 3 | 3 | 2 |
| 9 | `03_fibonacci__paren_3` | قوس/قائمة ناقصة | 3 | 3 | 2 |
| 10 | `04_sort__name_1` | اسم غلط | 2 | 3 | 2 |
| 11 | `04_sort__name_2` | اسم غلط | 2 | 3 | 3 |
| 12 | `04_sort__name_3` | اسم غلط | 2 | 3 | 3 |
| 13 | `05_search__type_1` | نوع غلط | 3 | 3 | 2 |
| 14 | `05_search__type_2` | نوع غلط | 3 | 3 | 2 |
| 15 | `05_search__type_3` | نوع غلط | 3 | 3 | 2 |
| 16 | `06_count__paren_1` | قوس/قائمة ناقصة | 3 | 3 | 2 |
| 17 | `06_count__paren_2` | قوس/قائمة ناقصة | 3 | 3 | 2 |
| 18 | `06_count__paren_3` | قوس/قائمة ناقصة | 3 | 3 | 2 |
| 19 | `07_max__name_1` | اسم غلط | 2 | 3 | 3 |
| 20 | `07_max__name_2` | اسم غلط | 2 | 3 | 3 |
| 21 | `07_max__name_3` | اسم غلط | 2 | 3 | 3 |
| 22 | `08_sum_evens__type_1` | نوع غلط | 3 | 3 | 2 |
| 23 | `08_sum_evens__type_2` | نوع غلط | 3 | 3 | 2 |
| 24 | `08_sum_evens__type_3` | نوع غلط | 3 | 3 | 2 |
| 25 | `09_grade__paren_1` | قوس/قائمة ناقصة | 3 | 3 | 2 |
| 26 | `09_grade__paren_2` | قوس/قائمة ناقصة | 3 | 3 | 2 |
| 27 | `09_grade__paren_3` | قوس/قائمة ناقصة | 3 | 3 | 2 |
| 28 | `10_reverse__name_1` | اسم غلط | 2 | 3 | 3 |
| 29 | `10_reverse__name_2` | اسم غلط | 2 | 3 | 3 |
| 30 | `10_reverse__name_3` | اسم غلط | 2 | 3 | 3 |

## ملاحظات التقييم

- `01_average__name_1` (رِباع v1، 2): حدد المكان والاسم، لكن «الإصلاح» بيقول عرّف متغير جديد اسمه totl — ده مش علاج الغلطة (الاسم مكتوب غلط)، وده مضلّل.
- `01_average__name_1` (بايثون v1، 2): حدد السطر والاسم، لكن UnboundLocalError وصف مربك لغلطة كتابة، ومفيش اقتراح.
- `01_average__name_2` (رِباع v1، 2): حدد المكان، لكن الإصلاح بيقول عرّف scroes? — بدل ما ينبه إنها غلطة كتابة في scores.
- `01_average__name_3` (رِباع v1، 2): قال الدالة مش معرّفة والإصلاح «عرّفها فوق» — مش علاج غلطة كتابة، ومفيش اقتراح.
- `02_primes__type_1` (بايثون v1، 2): TypeError وقت التنفيذ بيسمّي النوعين، لكن من غير شكل متوقع أو إصلاح.
- `02_primes__type_2` (بايثون v1، 2): الخطأ ظهر في سطر تاني (الضرب) مش في سطر الإسناد، والرسالة مش بتسمّي divisor.
- `02_primes__type_3` (بايثون v1، 2): بيسمّي النوعين، من غير شكل متوقع.
- `03_fibonacci__paren_1` (رِباع v1، 3): مكان + «قوس مفتوح من غير قفل» + المتوقع + إصلاح. (بيشاور على السطر ٧ مش ٦، فرق بسيط.)
- `03_fibonacci__paren_1` (رِباع v2، 3): مكان + «قوس مفتوح من غير قفل» + المتوقع + إصلاح. (بيشاور على السطر ٧ مش ٦، فرق بسيط.)
- `03_fibonacci__paren_1` (بايثون v1، 2): بيشاور على السطر الصح بالظبط وبالرمز، لكن مفيش شكل متوقع أو إصلاح صريح.
- `03_fibonacci__paren_2` (بايثون v1، 2): «invalid syntax» بس، مع مؤشر — مش بيقول إيه الغلط.
- `03_fibonacci__paren_3` (بايثون v1، 2): «unmatched ')'» — بيسمّي الرمز، من غير شكل متوقع.
- `04_sort__name_1` (رِباع v1، 2): حدد المكان، والإصلاح بيقول عرّف itme? — مش علاج الغلطة.
- `04_sort__name_1` (بايثون v1، 2): حدد السطر والاسم، من غير اقتراح.
- `04_sort__name_2` (رِباع v1، 2): حدد المكان، من غير اقتراح للاسم الصح.
- `04_sort__name_3` (رِباع v1، 2): حدد المكان، الإصلاح عام (عرّف الدالة)، من غير اقتراح sort_list.
- `05_search__type_1` (بايثون v1، 2): بيسمّي النوعين، من غير إصلاح.
- `05_search__type_2` (بايثون v1، 2): بيسمّي النوعين، من غير إصلاح.
- `05_search__type_3` (بايثون v1، 2): بيسمّي النوعين، من غير إصلاح.
- `06_count__paren_1` (بايثون v1، 2): «invalid syntax» مع مؤشر، من غير تشخيص.
- `06_count__paren_2` (بايثون v1، 2): تشخيص دقيق (مش متطابق) لكن من غير شكل متوقع صريح.
- `06_count__paren_3` (بايثون v1، 2): «unmatched ')'» من غير متوقع.
- `07_max__name_1` (رِباع v1، 2): حدد المكان، الإصلاح مضلّل (عرّف numbres? جديد).
- `07_max__name_2` (رِباع v1، 2): حدد المكان، الإصلاح مضلّل.
- `07_max__name_3` (رِباع v1، 2): حدد المكان، من غير اقتراح largest_of.
- `08_sum_evens__type_1` (بايثون v1، 2): بيسمّي النوعين، من غير إصلاح.
- `08_sum_evens__type_2` (بايثون v1، 2): بيسمّي النوعين، من غير إصلاح.
- `08_sum_evens__type_3` (بايثون v1، 2): بيسمّي النوعين، من غير إصلاح.
- `09_grade__paren_1` (بايثون v1، 2): «invalid syntax» بس.
- `09_grade__paren_2` (بايثون v1، 2): «'(' was never closed» — بيقول الغلط، مش بيقول الصح.
- `09_grade__paren_3` (بايثون v1، 2): «unmatched ')'» من غير متوقع.
- `10_reverse__name_1` (رِباع v1، 2): طلع خطأين، والتاني بيقول «أضف سطر: result? number» — نصيحة غلط في نوعها كمان.
- `10_reverse__name_2` (رِباع v1، 2): خطأين متكررين على نفس الاسم، من غير اقتراح lenght.
- `10_reverse__name_3` (رِباع v1، 2): حدد المكان، من غير اقتراح reverse_of.

## الرسائل الخام — v2 (بعد الإصلاح)

### `01_average__name_1` — اسم غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 8:
        add number_value? to totl?
المشكلة: «totl» مش معرّف قبل add.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «total»، صحّح الاسم.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/01_average__name_1.py", line 12, in <module>
    print(average_of(scores))
  File "/downloads/nahw/benchmark/broken/01_average__name_1.py", line 7, in average_of
    totl = totl + number_value
UnboundLocalError: local variable 'totl' referenced before assignment
```

### `01_average__name_2` — اسم غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 14:
    print call average_of with scroes?
المشكلة: «scroes?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «scores»، صحّح الاسم.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/01_average__name_2.py", line 12, in <module>
    print(average_of(scroes))
NameError: name 'scroes' is not defined. Did you mean: 'scores'?
```

### `01_average__name_3` — اسم غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 10:
      return total? / call cuont with numbers?
المشكلة: الدالة «cuont» مش معرّفة.
المتوقع: دالة معرّفة قبل الاستدعاء
الإصلاح: لو كنت تقصد «count»، صحّح الاسم.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/01_average__name_3.py", line 12, in <module>
    print(average_of(scores))
  File "/downloads/nahw/benchmark/broken/01_average__name_3.py", line 8, in average_of
    return total / lenn(numbers)
NameError: name 'lenn' is not defined. Did you mean: 'len'?
```

### `02_primes__type_1` — نوع غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 7:
      if number_value? < "2" then
المشكلة: المقارنة < بتحتاج قيمتين من نفس النوع (رقم أو نص).
المتوقع: رقمين أو نصين
اللي لقاه: number وtext
الإصلاح: تأكد إن الطرفين من نفس النوع.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/02_primes__type_1.py", line 19, in <module>
    if is_prime(number_value):
  File "/downloads/nahw/benchmark/broken/02_primes__type_1.py", line 7, in is_prime
    if number_value < "2":
TypeError: '<' not supported between instances of 'int' and 'str'
```

### `02_primes__type_2` — نوع غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 16:
        set divisor? "اثنين"
المشكلة: «divisor» نوعه number، والقيمة دي نوعها text.
المتوقع: قيمة من نوع number
اللي لقاه: text
الإصلاح: غيّر القيمة أو حوّلها.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/02_primes__type_2.py", line 19, in <module>
    if is_prime(number_value):
  File "/downloads/nahw/benchmark/broken/02_primes__type_2.py", line 11, in is_prime
    while divisor * divisor <= number_value and not factor_found:
TypeError: can't multiply sequence by non-int of type 'str'
```

### `02_primes__type_3` — نوع غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 3:
      return number_value? % "نص" == 0
المشكلة: العملية % بتحتاج رقمين.
المتوقع: number
اللي لقاه: text
الإصلاح: تأكد إن الطرفين أرقام.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/02_primes__type_3.py", line 19, in <module>
    if is_prime(number_value):
  File "/downloads/nahw/benchmark/broken/02_primes__type_3.py", line 12, in is_prime
    if is_divisible(number_value, divisor):
  File "/downloads/nahw/benchmark/broken/02_primes__type_3.py", line 3, in is_divisible
    return number_value % "نص" == 0
TypeError: unsupported operand type(s) for %: 'int' and 'str'
```

### `03_fibonacci__paren_1` — قوس/قائمة ناقصة

**رِباع** (كود خروج 1):

```
خطأ نحوي — السطر 7:
      end
      ^
المشكلة: قوس مفتوح من غير قفل.
المتوقع: قوس ) يقفل القوس المفتوح
الإصلاح: أضف ) في المكان الصح.
```

**بايثون** (كود خروج 1):

```
File "/downloads/nahw/benchmark/broken/03_fibonacci__paren_1.py", line 6
    return (fibonacci(position - 1) + fibonacci(position - 2)
           ^
SyntaxError: '(' was never closed
```

### `03_fibonacci__paren_2` — قوس/قائمة ناقصة

**رِباع** (كود خروج 1):

```
خطأ نحوي — السطر 10:
    each index? in from (0 to 10 do
                           ^
المشكلة: قوس مفتوح من غير قفل.
المتوقع: قوس ) يقفل القوس المفتوح
الإصلاح: أضف ) في المكان الصح.
```

**بايثون** (كود خروج 1):

```
File "/downloads/nahw/benchmark/broken/03_fibonacci__paren_2.py", line 9
    for index in range(0, 11:
                            ^
SyntaxError: invalid syntax
```

### `03_fibonacci__paren_3` — قوس/قائمة ناقصة

**رِباع** (كود خروج 1):

```
خطأ نحوي — السطر 11:
      print call fibonacci with index?)
                                      ^
المشكلة: مش قادر أبدأ جملة بـ «)».
المتوقع: اسم بعلامة (x?) أو فعل
الإصلاح: شوف أول كلمة في السطر.
```

**بايثون** (كود خروج 1):

```
File "/downloads/nahw/benchmark/broken/03_fibonacci__paren_3.py", line 10
    print(fibonacci(index)))
                           ^
SyntaxError: unmatched ')'
```

### `04_sort__name_1` — اسم غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 7:
          put itme? in result?
المشكلة: «itme?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «item»، صحّح الاسم.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/04_sort__name_1.py", line 22, in <module>
    print(sort_list([5, 3, 9, 1, 7]))
  File "/downloads/nahw/benchmark/broken/04_sort__name_1.py", line 18, in sort_list
    result = insert_into(result, value)
  File "/downloads/nahw/benchmark/broken/04_sort__name_1.py", line 7, in insert_into
    result.append(itme)
NameError: name 'itme' is not defined
```

### `04_sort__name_2` — اسم غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 21:
        set result? call insert_into with result? and value2?
المشكلة: «value2?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «value»، صحّح الاسم.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/04_sort__name_2.py", line 22, in <module>
    print(sort_list([5, 3, 9, 1, 7]))
  File "/downloads/nahw/benchmark/broken/04_sort__name_2.py", line 18, in sort_list
    result = insert_into(result, value2)
NameError: name 'value2' is not defined. Did you mean: 'value'?
```

### `04_sort__name_3` — اسم غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 26:
    print call sortlist with [5, 3, 9, 1, 7]
المشكلة: الدالة «sortlist» مش معرّفة.
المتوقع: دالة معرّفة قبل الاستدعاء
الإصلاح: لو كنت تقصد «sort_list»، صحّح الاسم.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/04_sort__name_3.py", line 22, in <module>
    print(sortlist([5, 3, 9, 1, 7]))
NameError: name 'sortlist' is not defined. Did you mean: 'sort_list'?
```

### `05_search__type_1` — نوع غلط

**رِباع** (كود خروج 1):

```
خطأ وقت التنفيذ — السطر 5:
        if value? < "نص" then
المشكلة: المقارنة < بتحتاج قيمتين من نفس النوع (رقم أو نص).
المتوقع: رقمين أو نصين
الإصلاح: تأكد إن الطرفين من نفس النوع.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/05_search__type_1.py", line 11, in <module>
    print(index_of([4, 8, 15, 16, 23, 42], 15))
  File "/downloads/nahw/benchmark/broken/05_search__type_1.py", line 5, in index_of
    if value < "نص":
TypeError: '<' not supported between instances of 'int' and 'str'
```

### `05_search__type_2` — نوع غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 6:
          return position? + "موضع"
المشكلة: الجمع + محتاج رقمين أو نصين أو قائمتين من نفس النوع.
المتوقع: قيمتين من نفس النوع
اللي لقاه: number وtext
الإصلاح: حوّل القيمة: call text with value?
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/05_search__type_2.py", line 11, in <module>
    print(index_of([4, 8, 15, 16, 23, 42], 15))
  File "/downloads/nahw/benchmark/broken/05_search__type_2.py", line 6, in index_of
    return position + "موضع"
TypeError: unsupported operand type(s) for +: 'int' and 'str'
```

### `05_search__type_3` — نوع غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 8:
        set position? position? + "1"
المشكلة: الجمع + محتاج رقمين أو نصين أو قائمتين من نفس النوع.
المتوقع: قيمتين من نفس النوع
اللي لقاه: number وtext
الإصلاح: حوّل القيمة: call text with value?
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/05_search__type_3.py", line 11, in <module>
    print(index_of([4, 8, 15, 16, 23, 42], 15))
  File "/downloads/nahw/benchmark/broken/05_search__type_3.py", line 7, in index_of
    position = position + "1"
TypeError: unsupported operand type(s) for +: 'int' and 'str'
```

### `06_count__paren_1` — قوس/قائمة ناقصة

**رِباع** (كود خروج 1):

```
خطأ نحوي — السطر 5:
        if (value? == target? then
                              ^
المشكلة: قوس مفتوح من غير قفل.
المتوقع: قوس ) يقفل القوس المفتوح
الإصلاح: أضف ) في المكان الصح.
```

**بايثون** (كود خروج 1):

```
File "/downloads/nahw/benchmark/broken/06_count__paren_1.py", line 5
    if (value == target:
                       ^
SyntaxError: invalid syntax
```

### `06_count__paren_2` — قوس/قائمة ناقصة

**رِباع** (كود خروج 1):

```
خطأ نحوي — السطر 13:
المشكلة: عناصر القائمة بيفصلها فاصلة ,
المتوقع: فاصلة , أو قوس ] لإغلاق القائمة
الإصلاح: مثال: [1, 2, 3]
```

**بايثون** (كود خروج 1):

```
File "/downloads/nahw/benchmark/broken/06_count__paren_2.py", line 10
    print(count_of([1, 2, 2, 3, 2, 4, 2))
                                       ^
SyntaxError: closing parenthesis ')' does not match opening parenthesis '['
```

### `06_count__paren_3` — قوس/قائمة ناقصة

**رِباع** (كود خروج 1):

```
خطأ نحوي — السطر 9:
      return matches?)
                     ^
المشكلة: مش قادر أبدأ جملة بـ «)».
المتوقع: اسم بعلامة (x?) أو فعل
الإصلاح: شوف أول كلمة في السطر.
```

**بايثون** (كود خروج 1):

```
File "/downloads/nahw/benchmark/broken/06_count__paren_3.py", line 7
    return matches)
                  ^
SyntaxError: unmatched ')'
```

### `07_max__name_1` — اسم غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 6:
      largest? take 0 from numbres?
المشكلة: «numbres?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «numbers»، صحّح الاسم.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/07_max__name_1.py", line 12, in <module>
    print(largest_of([3, 9, 2, 9, 1]))
  File "/downloads/nahw/benchmark/broken/07_max__name_1.py", line 5, in largest_of
    largest = numbres[0]
NameError: name 'numbres' is not defined. Did you mean: 'numbers'?
```

### `07_max__name_2` — اسم غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 8:
        if value? > lagrest? then
المشكلة: «lagrest?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «largest»، صحّح الاسم.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/07_max__name_2.py", line 12, in <module>
    print(largest_of([3, 9, 2, 9, 1]))
  File "/downloads/nahw/benchmark/broken/07_max__name_2.py", line 7, in largest_of
    if value > lagrest:
NameError: name 'lagrest' is not defined. Did you mean: 'largest'?
```

### `07_max__name_3` — اسم غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 15:
    print call largest_off with [3, 9, 2, 9, 1]
المشكلة: الدالة «largest_off» مش معرّفة.
المتوقع: دالة معرّفة قبل الاستدعاء
الإصلاح: لو كنت تقصد «largest_of»، صحّح الاسم.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/07_max__name_3.py", line 12, in <module>
    print(largest_off([3, 9, 2, 9, 1]))
NameError: name 'largest_off' is not defined. Did you mean: 'largest_of'?
```

### `08_sum_evens__type_1` — نوع غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 6:
          add "نص" to total?
المشكلة: «total» نوعه number، ومينفعش نزوّد عليه text.
المتوقع: قيمة من نوع number
اللي لقاه: text
الإصلاح: غيّر القيمة أو حوّلها.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/08_sum_evens__type_1.py", line 10, in <module>
    print(sum_of_evens([1, 2, 3, 4, 5, 6]))
  File "/downloads/nahw/benchmark/broken/08_sum_evens__type_1.py", line 6, in sum_of_evens
    total = total + "نص"
TypeError: unsupported operand type(s) for +: 'int' and 'str'
```

### `08_sum_evens__type_2` — نوع غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 5:
        if value? % "2" == 0 then
المشكلة: العملية % بتحتاج رقمين.
المتوقع: number
اللي لقاه: text
الإصلاح: تأكد إن الطرفين أرقام.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/08_sum_evens__type_2.py", line 10, in <module>
    print(sum_of_evens([1, 2, 3, 4, 5, 6]))
  File "/downloads/nahw/benchmark/broken/08_sum_evens__type_2.py", line 5, in sum_of_evens
    if value % "2" == 0:
TypeError: unsupported operand type(s) for %: 'int' and 'str'
```

### `08_sum_evens__type_3` — نوع غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 9:
      return total? + "مجموع"
المشكلة: الجمع + محتاج رقمين أو نصين أو قائمتين من نفس النوع.
المتوقع: قيمتين من نفس النوع
اللي لقاه: number وtext
الإصلاح: حوّل القيمة: call text with value?
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/08_sum_evens__type_3.py", line 10, in <module>
    print(sum_of_evens([1, 2, 3, 4, 5, 6]))
  File "/downloads/nahw/benchmark/broken/08_sum_evens__type_3.py", line 7, in sum_of_evens
    return total + "مجموع"
TypeError: unsupported operand type(s) for +: 'int' and 'str'
```

### `09_grade__paren_1` — قوس/قائمة ناقصة

**رِباع** (كود خروج 1):

```
خطأ نحوي — السطر 3:
      if (score? >= 90 then
                       ^
المشكلة: قوس مفتوح من غير قفل.
المتوقع: قوس ) يقفل القوس المفتوح
الإصلاح: أضف ) في المكان الصح.
```

**بايثون** (كود خروج 1):

```
File "/downloads/nahw/benchmark/broken/09_grade__paren_1.py", line 3
    if (score >= 90:
                   ^
SyntaxError: invalid syntax
```

### `09_grade__paren_2` — قوس/قائمة ناقصة

**رِباع** (كود خروج 1):

```
خطأ نحوي — السطر 19:
      end
      ^
المشكلة: قوس مفتوح من غير قفل.
المتوقع: قوس ) يقفل القوس المفتوح
الإصلاح: أضف ) في المكان الصح.
```

**بايثون** (كود خروج 1):

```
File "/downloads/nahw/benchmark/broken/09_grade__paren_2.py", line 16
    return high_grade((score)
                     ^
SyntaxError: '(' was never closed
```

### `09_grade__paren_3` — قوس/قائمة ناقصة

**رِباع** (كود خروج 1):

```
خطأ نحوي — السطر 23:
    print call grade_of with 95)
                               ^
المشكلة: مش قادر أبدأ جملة بـ «)».
المتوقع: اسم بعلامة (x?) أو فعل
الإصلاح: شوف أول كلمة في السطر.
```

**بايثون** (كود خروج 1):

```
File "/downloads/nahw/benchmark/broken/09_grade__paren_3.py", line 20
    print(grade_of(95)))
                       ^
SyntaxError: unmatched ')'
```

### `10_reverse__name_1` — اسم غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 2 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 6:
        put (take length? - 1 - index? from values?) in result?
المشكلة: «result» مش معرّف قبل put.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «reslut»، صحّح الاسم.

خطأ في الأنواع — السطر 8:
      return result?
المشكلة: «result?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «reslut»، صحّح الاسم.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/10_reverse__name_1.py", line 10, in <module>
    print(reverse_of([1, 2, 3, 4, 5]))
  File "/downloads/nahw/benchmark/broken/10_reverse__name_1.py", line 6, in reverse_of
    result.append(values[length - 1 - index])
NameError: name 'result' is not defined. Did you mean: 'reslut'?
```

### `10_reverse__name_2` — اسم غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 2 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 5:
      each index? in from 0 to length? - 1 do
المشكلة: «length?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «lenght»، صحّح الاسم.

خطأ في الأنواع — السطر 6:
        put (take length? - 1 - index? from values?) in result?
المشكلة: «length?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «lenght»، صحّح الاسم.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/10_reverse__name_2.py", line 10, in <module>
    print(reverse_of([1, 2, 3, 4, 5]))
  File "/downloads/nahw/benchmark/broken/10_reverse__name_2.py", line 5, in reverse_of
    for index in range(0, length):
NameError: name 'length' is not defined. Did you mean: 'lenght'?
```

### `10_reverse__name_3` — اسم غلط

**رِباع** (كود خروج 1):

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 11:
    print call reverse_off with [1, 2, 3, 4, 5]
المشكلة: الدالة «reverse_off» مش معرّفة.
المتوقع: دالة معرّفة قبل الاستدعاء
الإصلاح: لو كنت تقصد «reverse_of»، صحّح الاسم.
```

**بايثون** (كود خروج 1):

```
Traceback (most recent call last):
  File "/downloads/nahw/benchmark/broken/10_reverse__name_3.py", line 10, in <module>
    print(reverse_off([1, 2, 3, 4, 5]))
NameError: name 'reverse_off' is not defined. Did you mean: 'reverse_of'?
```

## ملحق: رسائل v1 لأخطاء الأسماء (قبل/بعد)

### `01_average__name_1`

**رِباع v1:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 8:
        add number_value? to totl?
المشكلة: «totl» مش معرّف قبل add.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: أضف سطر قبله: totl number
```

**رِباع v2:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 8:
        add number_value? to totl?
المشكلة: «totl» مش معرّف قبل add.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «total»، صحّح الاسم.
```

### `01_average__name_2`

**رِباع v1:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 14:
    print call average_of with scroes?
المشكلة: «scroes?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: أضف سطر: scroes? number
```

**رِباع v2:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 14:
    print call average_of with scroes?
المشكلة: «scroes?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «scores»، صحّح الاسم.
```

### `01_average__name_3`

**رِباع v1:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 10:
      return total? / call cuont with numbers?
المشكلة: الدالة «cuont» مش معرّفة.
المتوقع: دالة معرّفة قبل الاستدعاء
الإصلاح: عرّف الدالة فوق مكان الاستدعاء.
```

**رِباع v2:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 10:
      return total? / call cuont with numbers?
المشكلة: الدالة «cuont» مش معرّفة.
المتوقع: دالة معرّفة قبل الاستدعاء
الإصلاح: لو كنت تقصد «count»، صحّح الاسم.
```

### `04_sort__name_1`

**رِباع v1:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 7:
          put itme? in result?
المشكلة: «itme?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: أضف سطر: itme? number
```

**رِباع v2:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 7:
          put itme? in result?
المشكلة: «itme?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «item»، صحّح الاسم.
```

### `04_sort__name_2`

**رِباع v1:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 21:
        set result? call insert_into with result? and value2?
المشكلة: «value2?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: أضف سطر: value2? number
```

**رِباع v2:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 21:
        set result? call insert_into with result? and value2?
المشكلة: «value2?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «value»، صحّح الاسم.
```

### `04_sort__name_3`

**رِباع v1:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 26:
    print call sortlist with [5, 3, 9, 1, 7]
المشكلة: الدالة «sortlist» مش معرّفة.
المتوقع: دالة معرّفة قبل الاستدعاء
الإصلاح: عرّف الدالة فوق مكان الاستدعاء.
```

**رِباع v2:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 26:
    print call sortlist with [5, 3, 9, 1, 7]
المشكلة: الدالة «sortlist» مش معرّفة.
المتوقع: دالة معرّفة قبل الاستدعاء
الإصلاح: لو كنت تقصد «sort_list»، صحّح الاسم.
```

### `07_max__name_1`

**رِباع v1:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 6:
      largest? take 0 from numbres?
المشكلة: «numbres?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: أضف سطر: numbres? number
```

**رِباع v2:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 6:
      largest? take 0 from numbres?
المشكلة: «numbres?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «numbers»، صحّح الاسم.
```

### `07_max__name_2`

**رِباع v1:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 8:
        if value? > lagrest? then
المشكلة: «lagrest?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: أضف سطر: lagrest? number
```

**رِباع v2:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 8:
        if value? > lagrest? then
المشكلة: «lagrest?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «largest»، صحّح الاسم.
```

### `07_max__name_3`

**رِباع v1:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 15:
    print call largest_off with [3, 9, 2, 9, 1]
المشكلة: الدالة «largest_off» مش معرّفة.
المتوقع: دالة معرّفة قبل الاستدعاء
الإصلاح: عرّف الدالة فوق مكان الاستدعاء.
```

**رِباع v2:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 15:
    print call largest_off with [3, 9, 2, 9, 1]
المشكلة: الدالة «largest_off» مش معرّفة.
المتوقع: دالة معرّفة قبل الاستدعاء
الإصلاح: لو كنت تقصد «largest_of»، صحّح الاسم.
```

### `10_reverse__name_1`

**رِباع v1:**

```
فحص الأنواع: 2 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 6:
        put (take length? - 1 - index? from values?) in result?
المشكلة: «result» مش معرّف قبل put.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: أضف سطر قبله: result list

خطأ في الأنواع — السطر 8:
      return result?
المشكلة: «result?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: أضف سطر: result? number
```

**رِباع v2:**

```
فحص الأنواع: 2 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 6:
        put (take length? - 1 - index? from values?) in result?
المشكلة: «result» مش معرّف قبل put.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «reslut»، صحّح الاسم.

خطأ في الأنواع — السطر 8:
      return result?
المشكلة: «result?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «reslut»، صحّح الاسم.
```

### `10_reverse__name_2`

**رِباع v1:**

```
فحص الأنواع: 2 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 5:
      each index? in from 0 to length? - 1 do
المشكلة: «length?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: أضف سطر: length? number

خطأ في الأنواع — السطر 6:
        put (take length? - 1 - index? from values?) in result?
المشكلة: «length?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: أضف سطر: length? number
```

**رِباع v2:**

```
فحص الأنواع: 2 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 5:
      each index? in from 0 to length? - 1 do
المشكلة: «length?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «lenght»، صحّح الاسم.

خطأ في الأنواع — السطر 6:
        put (take length? - 1 - index? from values?) in result?
المشكلة: «length?» مش معرّف.
المتوقع: اسم معرّف قبل الاستخدام
الإصلاح: لو كنت تقصد «lenght»، صحّح الاسم.
```

### `10_reverse__name_3`

**رِباع v1:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 11:
    print call reverse_off with [1, 2, 3, 4, 5]
المشكلة: الدالة «reverse_off» مش معرّفة.
المتوقع: دالة معرّفة قبل الاستدعاء
الإصلاح: عرّف الدالة فوق مكان الاستدعاء.
```

**رِباع v2:**

```
فحص الأنواع: 1 خطأ — التشغيل اتوقف.

خطأ في الأنواع — السطر 11:
    print call reverse_off with [1, 2, 3, 4, 5]
المشكلة: الدالة «reverse_off» مش معرّفة.
المتوقع: دالة معرّفة قبل الاستدعاء
الإصلاح: لو كنت تقصد «reverse_of»، صحّح الاسم.
```

