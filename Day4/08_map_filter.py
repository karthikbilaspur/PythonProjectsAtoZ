# This program uses map() to apply function to all items, filter() to keep some 
# # Both return iterators, so we convert to list to 
print("Nums:", [1, 2, 3, 4, 5, 6])
squares = list(map(lambda x: x**2, [1, 2, 3, 4, 5, 6]))
evens = list(filter(lambda x: x % 2 == 0, [1, 2, 3, 4, 5, 6]))
print("Squares:", squares)
print("Evens:", evens)