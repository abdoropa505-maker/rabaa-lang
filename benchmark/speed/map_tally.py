# نفس برنامج map_tally.lang ببايثون
tally = {}
for counter in range(1, 100001):
    key = "w" + str(counter % 300)
    tally[key] = tally.get(key, 0) + 1
print(len(tally))
print(tally["w7"])
