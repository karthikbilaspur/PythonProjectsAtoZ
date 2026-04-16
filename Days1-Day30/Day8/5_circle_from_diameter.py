"""
Day 8 Program 5: @classmethod as Alternate Constructor
Explanation: Normal __init__ takes radius. But sometimes users have diameter.
from_diameter is a classmethod that converts diameter to radius, then calls cls(radius).
This is the 'factory pattern'. Provide multiple ways to create object without messy __init__.
"""
class Circle:
    def __init__(self, radius):
        self.radius = radius # Main constructor stores radius

    @classmethod
    def from_diameter(cls, diameter):
        # Alternate constructor: user gives diameter
        radius = diameter / 2
        return cls(radius) # Calls __init__ with computed radius

    def area(self):
        return 3.14159 * self.radius ** 2

if __name__ == "__main__":
    c1 = Circle(5) # Standard way
    c2 = Circle.from_diameter(10) # Alternate way, same result
    print(f"c1 area: {c1.area():.2f}")
    print(f"c2 area: {c2.area():.2f}") # Should match