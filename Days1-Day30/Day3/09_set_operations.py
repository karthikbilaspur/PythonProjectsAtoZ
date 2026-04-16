# This program demonstrates set operations useful for unique collections
a = set(input("Enter set A elements: ").split())
b = set(input("Enter set B elements: ").split())
print("Union:", a | b)
print("Intersection:", a & b)
print("Difference A-B:", a - b)