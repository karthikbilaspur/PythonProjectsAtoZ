# This program sorts a list of tuples by the second element using key=
# Also shows sorted() vs.sort()
students = [("Alice", 85), ("Bob", 92), ("Eve", 78)]
sorted_by_score = sorted(students, key=lambda x: x[1], reverse=True)
print("Sorted by score:", sorted_by_score)