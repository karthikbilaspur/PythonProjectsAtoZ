"""
Day 7 Program 5: Polymorphism with Abstract Base Idea
Explanation: All shapes have area(), but formula differs. Base Shape defines the interface.
Each subclass must implement area(). total_area() doesn't care what shape it gets,
it just calls.area(). This is polymorphism: one interface, many implementations.
"""

class Shape:
    def area(self):
        # Base class can raise error to force children to implement
        raise NotImplementedError("Subclass must implement area()")

class Square(Shape):
    def __init__(self, side):
        self.side = side
    def area(self): # Implements Shape's interface
        return self.side ** 2

class Circle(Shape):
    def __init__(self, radius):
        self.radius = radius
    def area(self): # Different formula, same method name
        return 3.14159 * self.radius ** 2

def total_area(shapes):
    # This function works with any object that has.area()
    return sum(s.area() for s in shapes)

if __name__ == "__main__":
    shapes = [Square(4), Circle(3), Square(2)]
    print(f"Total area: {total_area(shapes):.2f}")