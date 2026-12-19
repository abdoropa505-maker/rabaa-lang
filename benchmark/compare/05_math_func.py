# حسابات رياضية في دالة: جذر تربيعي بطريقة نيوتن، 25000 مرة
def root_of(value):
    guess = value / 2
    step = 0
    while step < 20:
        guess = (guess + value / guess) / 2
        step += 1
    return guess

total = 0
counter = 1
while counter <= 25000:
    total += root_of(counter * 1.0)
    counter += 1
print(int(total + 0.5))
