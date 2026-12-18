#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بيولّد نسخ مكسورة من برامج المقارنة: ٣ أخطاء متعمّدة لكل برنامج، من نوع واحد.

الأنواع: name (اسم غلط) · type (نوع غلط) · paren (قوس/قائمة ناقصة)
كل برنامج بياخد نوع واحد، والأنواع بتتوزع على البرامج العشرة.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROGRAMS = os.path.join(HERE, "programs")
BROKEN = os.path.join(HERE, "broken")

# (البرنامج، النوع، رقم الحالة، (نص أصلي في .lang → البديل)، (نص أصلي في .py → البديل))
CASES = [
    # 01 — اسم غلط
    ("01_average", "name", 1,
     ("add number_value? to total?", "add number_value? to totl?"),
     ("total = total + number_value", "totl = totl + number_value")),
    ("01_average", "name", 2,
     ("print call average_of with scores?", "print call average_of with scroes?"),
     ("print(average_of(scores))", "print(average_of(scroes))")),
    ("01_average", "name", 3,
     ("return total? / call count with numbers?", "return total? / call cuont with numbers?"),
     ("return total / len(numbers)", "return total / lenn(numbers)")),

    # 02 — نوع غلط
    ("02_primes", "type", 1,
     ("if number_value? < 2 then", 'if number_value? < "2" then'),
     ("if number_value < 2:", 'if number_value < "2":')),
    ("02_primes", "type", 2,
     ("set divisor? divisor? + 1", 'set divisor? "اثنين"'),
     ("divisor = divisor + 1", 'divisor = "اثنين"')),
    ("02_primes", "type", 3,
     ("return number_value? % divisor! == 0", 'return number_value? % "نص" == 0'),
     ("return number_value % divisor == 0", 'return number_value % "نص" == 0')),

    # 03 — قوس ناقص
    ("03_fibonacci", "paren", 1,
     ("return (call fibonacci with position? - 1) + (call fibonacci with position? - 2)",
      "return (call fibonacci with position? - 1 + (call fibonacci with position? - 2)"),
     ("return fibonacci(position - 1) + fibonacci(position - 2)",
      "return (fibonacci(position - 1) + fibonacci(position - 2)")),
    ("03_fibonacci", "paren", 2,
     ("each index? in from 0 to 10 do", "each index? in from (0 to 10 do"),
     ("for index in range(0, 11):", "for index in range(0, 11:")),
    ("03_fibonacci", "paren", 3,
     ("print call fibonacci with index?", "print call fibonacci with index?)"),
     ("print(fibonacci(index))", "print(fibonacci(index)))")),

    # 04 — اسم غلط
    ("04_sort", "name", 1,
     ("put item? in result?\n      set inserted? true", "put itme? in result?\n      set inserted? true"),
     ("result.append(item)\n            inserted = True", "result.append(itme)\n            inserted = True")),
    ("04_sort", "name", 2,
     ("set result? call insert_into with result? and value?",
      "set result? call insert_into with result? and value2?"),
     ("result = insert_into(result, value)", "result = insert_into(result, value2)")),
    ("04_sort", "name", 3,
     ("print call sort_list with [5, 3, 9, 1, 7]", "print call sortlist with [5, 3, 9, 1, 7]"),
     ("print(sort_list([5, 3, 9, 1, 7]))", "print(sortlist([5, 3, 9, 1, 7]))")),

    # 05 — نوع غلط
    ("05_search", "type", 1,
     ("if value? == target? then", 'if value? < "نص" then'),
     ("if value == target:", 'if value < "نص":')),
    ("05_search", "type", 2,
     ("return position?", 'return position? + "موضع"'),
     ("return position", 'return position + "موضع"')),
    ("05_search", "type", 3,
     ("set position? position? + 1", 'set position? position? + "1"'),
     ("position = position + 1", 'position = position + "1"')),

    # 06 — قوس ناقص
    ("06_count", "paren", 1,
     ("if value? == target? then", "if (value? == target? then"),
     ("if value == target:", "if (value == target:")),
    ("06_count", "paren", 2,
     ("print call count_of with [1, 2, 2, 3, 2, 4] and 2",
      "print call count_of with [1, 2, 2, 3, 2, 4 and 2"),
     ("print(count_of([1, 2, 2, 3, 2, 4], 2))", "print(count_of([1, 2, 2, 3, 2, 4, 2))")),
    ("06_count", "paren", 3,
     ("return matches?", "return matches?)"),
     ("return matches", "return matches)")),

    # 07 — اسم غلط
    ("07_max", "name", 1,
     ("largest? take 0 from numbers?", "largest? take 0 from numbres?"),
     ("largest = numbers[0]", "largest = numbres[0]")),
    ("07_max", "name", 2,
     ("if value? > largest? then", "if value? > lagrest? then"),
     ("if value > largest:", "if value > lagrest:")),
    ("07_max", "name", 3,
     ("print call largest_of with [3, 9, 2, 9, 1]", "print call largest_off with [3, 9, 2, 9, 1]"),
     ("print(largest_of([3, 9, 2, 9, 1]))", "print(largest_off([3, 9, 2, 9, 1]))")),

    # 08 — نوع غلط
    ("08_sum_evens", "type", 1,
     ("add value? to total?", 'add "نص" to total?'),
     ("total = total + value", 'total = total + "نص"')),
    ("08_sum_evens", "type", 2,
     ("if value? % 2 == 0 then", 'if value? % "2" == 0 then'),
     ("if value % 2 == 0:", 'if value % "2" == 0:')),
    ("08_sum_evens", "type", 3,
     ("return total?", 'return total? + "مجموع"'),
     ("return total", 'return total + "مجموع"')),

    # 09 — قوس ناقص
    ("09_grade", "paren", 1,
     ("if score? >= 90 then", "if (score? >= 90 then"),
     ("if score >= 90:", "if (score >= 90:")),
    ("09_grade", "paren", 2,
     ("return call high_grade with score?", "return call high_grade with (score?"),
     ("return high_grade(score)", "return high_grade((score)")),
    ("09_grade", "paren", 3,
     ("print call grade_of with 95", "print call grade_of with 95)"),
     ("print(grade_of(95))", "print(grade_of(95)))")),

    # 10 — اسم غلط
    ("10_reverse", "name", 1,
     ("result? list", "reslut? list"),
     ("result = []", "reslut = []")),
    ("10_reverse", "name", 2,
     ("length? call count with values?", "lenght? call count with values?"),
     ("length = len(values)", "lenght = len(values)")),
    ("10_reverse", "name", 3,
     ("print call reverse_of with [1, 2, 3, 4, 5]", "print call reverse_off with [1, 2, 3, 4, 5]"),
     ("print(reverse_of([1, 2, 3, 4, 5]))", "print(reverse_off([1, 2, 3, 4, 5]))")),
]


def build():
    os.makedirs(BROKEN, exist_ok=True)
    made = []
    for program, kind, number, lang_pair, py_pair in CASES:
        for ext, (old, new) in (("lang", lang_pair), ("py", py_pair)):
            src_path = os.path.join(PROGRAMS, "%s.%s" % (program, ext))
            with open(src_path, encoding="utf-8") as f:
                src = f.read()
            if old not in src:
                raise SystemExit("مش لاقي النص الأصلي في %s: %r" % (src_path, old))
            broken = src.replace(old, new, 1)
            name = "%s__%s_%d.%s" % (program, kind, number, ext)
            with open(os.path.join(BROKEN, name), "w", encoding="utf-8") as f:
                f.write(broken)
            made.append(name)
    return made


if __name__ == "__main__":
    files = build()
    print("اتعمل %d ملف مكسور في %s" % (len(files), BROKEN))
