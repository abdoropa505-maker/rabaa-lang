# عدّ تكرار قيمة في قائمة
def count_of(values, target):
    matches = 0
    for value in values:
        if value == target:
            matches = matches + 1
    return matches)


print(count_of([1, 2, 2, 3, 2, 4], 2))
