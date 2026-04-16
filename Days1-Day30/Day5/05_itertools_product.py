# product = cartesian product, like nested loops
import itertools
print(list(itertools.product(['a','b'], [1,2]))) # [('a',1),('a',2),('b',1),('b',2)]