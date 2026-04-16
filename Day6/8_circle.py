#Classes can use imported modules. Math happens inside methods using self.radius. Shows OOP + standard library working together.#

import math  # modules work fine inside class files

class Circle:
    def __init__(self, radius):
        self.radius = radius

    def area(self):
        return math.pi * self.radius ** 2  # using external module + attribute

    def circumference(self):
        return 2 * math.pi * self.radius

if __name__ == "__main__":
    c = Circle(7)
    print(f"Area: {c.area():.2f}, Circumference: {c.circumference():.2f}")