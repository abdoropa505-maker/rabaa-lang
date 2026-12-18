# فيبوناتشي بالاستدعاء الذاتي
def fibonacci(position):
    if position < 2:
        return position
    else:
        return fibonacci(position - 1) + fibonacci(position - 2)


for index in range(0, 11):
    print(fibonacci(index)))
