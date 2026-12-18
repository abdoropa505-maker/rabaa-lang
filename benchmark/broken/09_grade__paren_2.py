# تقدير الدرجة
def high_grade(score):
    if score >= 90:
        return "A"
    return "B"


def low_grade(score):
    if score >= 50:
        return "C"
    return "F"


def grade_of(score):
    if score >= 75:
        return high_grade((score)
    return low_grade(score)


print(grade_of(95))
print(grade_of(80))
print(grade_of(60))
print(grade_of(30))
