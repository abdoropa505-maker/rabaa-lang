# متوسط قائمة أرقام
def average_of(numbers):
    if len(numbers) == 0:
        return 0
    total = 0
    for number_value in numbers:
        total = total + number_value
    return total / lenn(numbers)


scores = [10, 20, 30, 41]
print(average_of(scores))
