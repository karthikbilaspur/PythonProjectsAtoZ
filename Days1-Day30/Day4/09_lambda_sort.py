# This program sorts list of dicts by a key using lambda
# lambda = small anonymous function: lambda x: x['age']
people = [{"name": "Bob", "age": 30}, {"name": "Alice", "age": 25}]
sorted_people = sorted(people, key=lambda p: p['age'])
print(sorted_people)