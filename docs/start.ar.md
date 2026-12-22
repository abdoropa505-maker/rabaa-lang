# ابدأ في ١٠ دقايق

رِباع لغة كلماتها إنجليزي وبنيتها من قواعد النحو العربي. الجملة الفعلية
بتبدأ بفعل، والجملة الاسمية مبتدأ وخبر، والعلامة اللي في آخر الاسم (`?` أو
`!`) هي اللي بتحدد دوره.

> كل مثال هنا بيتشغّل في الاختبارات (`tests/docs.py`)، فلو الكود اتغيّر
> والمثال بقى غلط، الاختبار بيفشل.

## ١. شغّل أول برنامج

```rabaa
print "أهلاً بلغة النحو"
```

```out
أهلاً بلغة النحو
```

## ٢. المتغيّر والثابت

`?` علامة المتغيّر (بيتغيّر)، و`!` علامة الثابت (ما بيتغيّرش).

```rabaa
name? "سارة"
count! 3
print name?
print count!
```

```out
سارة
3
```

## ٣. الشرط

```rabaa
age? 20
if age? >= 18 then
  print "بالغ"
else
  print "صغير"
end
```

```out
بالغ
```

## ٤. التكرار

```rabaa
total? 0
each n? in from 1 to 5 do
  add n? to total?
end
print total?
```

```out
15
```

## ٥. دالة

```rabaa
double: of value? number gives number
  return value? * 2
end

print call double with 21
```

```out
42
```

## ٦. القوائم والقاموس

```rabaa
names? ["علي", "سارة"]
ages? {"علي": 30, "سارة": 25}
print call count with names?
print take 0 from names?
print take "علي" from ages?
```

```out
2
علي
30
```

## ٧. معالجة الأخطاء

```rabaa
try
  print 10 / 0
catch problem?
  print "حصل خطأ (" + (take "kind" from problem?) + "): " + (take "message" from problem?)
end
```

```out
حصل خطأ (math): قسمة على صفر.
```

الخطأ اللي بيوصل لـ`catch` سجل فيه `kind` (نوع الخطأ زي `math` أو `index` أو `key` أو `io` أو `check`)، و`message` (نص الرسالة)، و`line` (رقم السطر).

## ٨. برنامج كأداة

```rabaa
print call args
call write_stderr with "تنبيه"
call exit with 0
```

```out
[]
```

## ٩. من ملف لملف تنفيذي

```
python3 lang.py prog.lang        # تشغيل
python3 lang.py build prog.lang  # ملف تنفيذي بينفّذ لوحده
./prog                            # بيشتغل من غير بايثون
```

## ١٠. إيه بعد كده

- المرجع الكامل: `docs/reference.ar.md`.
- الأمثلة: `examples/`، وكل مثال بيتشغّل في الاختبارات.
- القواعد والحدود المعروفة: `GRAMMAR.md`.
