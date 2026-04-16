# Set comprehension makes unique set in one line
nums = [1, 2, 2, 3, 3, 3]
unique_squares = {x**2 for x in nums}
print(unique_squares) # {1, 4, 9}