# all() = True if all items truthy. any() = True if any item truthy
nums = [2, 4, 6, 8]
print("All even?", all(x % 2 == 0 for x in nums))
print("Any > 5?", any(x > 5 for x in nums))