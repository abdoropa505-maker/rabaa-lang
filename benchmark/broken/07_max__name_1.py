# أكبر قيمة في قائمة
def largest_of(numbers):
    if len(numbers) == 0:
        return 0
    largest = numbres[0]
    for value in numbers:
        if value > largest:
            largest = value
    return largest


print(largest_of([3, 9, 2, 9, 1]))
