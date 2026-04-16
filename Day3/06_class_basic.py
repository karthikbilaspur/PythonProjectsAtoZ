# This program introduces classes, __init__, and methods
# We create a Dog class with name and bark method
class Dog:
    def __init__(self, name):
        self.name = name # instance attribute

    def bark(self):
        print(f"{self.name} says woof!")

my_dog = Dog("Buddy")
my_dog.bark()