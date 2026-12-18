def is_divisible(number_value, divisor):
    return number_value % divisor == 0


def is_prime(number_value):
    if number_value < 2:
        return False
    divisor = 2
    factor_found = False
    while divisor * divisor <= number_value and not factor_found:
        if is_divisible(number_value, divisor):
            factor_found = True
        divisor = divisor + 1
    return not factor_found


prime_count = 0
for number_value in range(1, 20001):
    if is_prime(number_value):
        prime_count = prime_count + 1
print(prime_count)
