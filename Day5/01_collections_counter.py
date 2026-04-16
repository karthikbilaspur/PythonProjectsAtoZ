# Counter counts frequency of items in iterable. Easier than dict loop
from collections import Counter
text = "banana"
print(Counter(text)) # {'a': 3, 'n': 2, 'b': 1}