 # This program shows append, insert, pop, remove, reverse, count 
 lst = [1, 2, 3] 
lst.append(4) 
lst.insert(0, 0) 
print("After insert:", lst) 
lst.pop()
lst.remove(2) # removes first 2 
print("After remove:", lst) 
print("Count of 1:", lst.count(1))