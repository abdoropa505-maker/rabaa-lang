# نصوص: بناء 100000 كلمة، تقسيم، عدّ، بحث
words = []
counter = 1
while counter <= 100000:
    words.append("word" + str(counter % 100))
    counter += 1
text_all = " ".join(words)
parts = text_all.split(" ")
tally = {}
for part in parts:
    tally[part] = tally.get(part, 0) + 1
found = 0
for part in parts:
    if part == "word99":
        found += 1
print(len(parts))
print(tally["word7"])
print(found)
