# عكس قائمة
def reverse_of(values):
    result = []
    length = len(values)
    for index in range(0, length):
        result.append(values[length - 1 - index])
    return result


print(reverse_off([1, 2, 3, 4, 5]))
