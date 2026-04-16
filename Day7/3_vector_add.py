"""
Day 7 Program 3: __add__ Dunder Method = Operator Overloading
Explanation: __add__ lets us define what happens when we use + on our objects.
Without it, v1 + v2 would crash. With __add__, Python calls v1.__add__(v2) when we write v1 + v2.
We return a new Vector2D with x and y added. This makes custom objects work with built-in operators.
"""

class Vector2D:
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def __add__(self, other):
        # self is left side of +, other is right side
        # Must return a new Vector2D, not modify self
        return Vector2D(self.x + other.x, self.y + other.y)

    def __str__(self):
        # __str__ makes print() look nice
        return f"Vector2D({self.x}, {self.y})"

if __name__ == "__main__":
    v1 = Vector2D(2, 3)
    v2 = Vector2D(5, 1)
    v3 = v1 + v2 # Python secretly calls v1.__add__(v2)
    print(v3) # Uses __str__ to display