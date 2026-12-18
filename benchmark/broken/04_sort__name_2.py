# ترتيب قائمة بالادخال
def insert_into(sorted_values, item):
    result = []
    inserted = False
    for value in sorted_values:
        if not inserted and item < value:
            result.append(item)
            inserted = True
        result.append(value)
    if not inserted:
        result.append(item)
    return result


def sort_list(numbers):
    result = []
    for value in numbers:
        result = insert_into(result, value2)
    return result


print(sort_list([5, 3, 9, 1, 7]))
