class Rectangle:
    def __init__(self, width, height):
        self.width = width
        self.height = height

    def area(self):
        return self.width * self.height  # method uses attributes to compute

    def perimeter(self):
        return 2 * (self.width + self.height)

if __name__ == "__main__":
    r = Rectangle(5, 3)
    print(f"Area: {r.area()}, Perimeter: {r.perimeter()}")