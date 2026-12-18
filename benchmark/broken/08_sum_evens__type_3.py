# مجموع الأرقام الزوجية
def sum_of_evens(numbers):
    total = 0
    for value in numbers:
        if value % 2 == 0:
            total = total + value
    return total + "مجموع"


print(sum_of_evens([1, 2, 3, 4, 5, 6]))
