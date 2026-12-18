# بحث خطي في قائمة
def index_of(numbers, target):
    position = 0
    for value in numbers:
        if value == target:
            return position + "موضع"
        position = position + 1
    return -1


print(index_of([4, 8, 15, 16, 23, 42], 15))
print(index_of([4, 8, 15], 99))
