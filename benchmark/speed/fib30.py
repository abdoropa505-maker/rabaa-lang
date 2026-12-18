def fibonacci(position):
    if position < 2:
        return position
    else:
        return fibonacci(position - 1) + fibonacci(position - 2)


print(fibonacci(30))
