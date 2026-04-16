# defaultdict gives default value if key missing, no KeyError
from collections import defaultdict
dd = defaultdict(list)
dd['fruits'].append('apple') # no need to check if 'fruits' exists
dd['fruits'].append('banana')
print(dd)