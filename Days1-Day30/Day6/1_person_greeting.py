class Person:
    # __init__ is the constructor. Runs automatically when we create a Person object
    def __init__(self, name, age):
        self.name = name  # instance attribute: unique to each object
        self.age = age    # instance attribute: unique to each object

    # Instance method: uses self to access that object's data
    def greet(self):
        return f"Hi, I'm {self.name} and I'm {self.age} years old."

# Demo code: only runs if this file is executed directly
if __name__ == "__main__":
    p1 = Person("Ananya", 22)  # Create object = instantiation
    print(p1.greet())          # Call method on that object