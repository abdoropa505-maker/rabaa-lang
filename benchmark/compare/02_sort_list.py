# ترتيب قائمة: 100000 رقم مولّد بمعادلة ثابتة، وبعدين ترتيب
numbers = []
seed = 12345
counter = 1
while counter <= 100000:
    seed = (seed * 48271) % 2147483647
    numbers.append(seed)
    counter += 1
ordered = sorted(numbers)
print(len(ordered))
print(ordered[0])
print(ordered[-1])
