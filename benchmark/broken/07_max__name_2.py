# أكبر قيمة في قائمة
def largest_of(numbers):
    if len(numbers) == 0:
        return 0
    largest = numbers[0]
    for value in numbers:
        if value > lagrest:
            largest = value
    return largest


print(largest_of([3, 9, 2, 9, 1]))
