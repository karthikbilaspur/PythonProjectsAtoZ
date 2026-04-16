"""
Day 9 Program 6: Comprehensions + reduce for Nested Data
Explanation: Nested list of lists. List comprehension with two for-clauses flattens it.
Then we use set comprehension to get unique values. reduce finds product of uniques.
Shows comprehensions for transforming structure, reduce for aggregation. No loops.
"""
from functools import reduce

nested = [[1, 2, 3], [2, 3, 4], [3, 4, 5], [1, 5, 6]]

def process_nested(data):
    # Nested comprehension: flatten 2D to 1D
    flat = [num for sublist in data for num in sublist]
    # Set comprehension: unique values only
    unique = {x for x in flat}
    # reduce: multiply all uniques
    product = reduce(lambda a, b: a * b, unique, 1)
    # Dict comprehension: square each unique
    squares = {x: x**2 for x in unique}
    return flat, sorted(unique), product, squares

if __name__ == "__main__":
    flat, uniq, prod, sq = process_nested(nested)
    print(f"Flattened: {flat}")
    print(f"Unique: {uniq}")
    print(f"Product of uniques: {prod}")
    print(f"Squares dict: {sq}")
    