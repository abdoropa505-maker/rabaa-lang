# قواميس: 100000 إدخال و100000 قراءة
ages = {}
counter = 1
while counter <= 100000:
    ages["k" + str(counter)] = counter
    counter += 1
total = 0
probe = 1
while probe <= 100000:
    total += ages["k" + str(probe)]
    probe += 1
print(total)
print(len(ages))
