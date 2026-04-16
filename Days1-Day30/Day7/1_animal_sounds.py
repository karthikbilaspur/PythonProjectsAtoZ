"""
Day 7 Program 1: Inheritance + Polymorphism
Explanation: Base class Animal has a generic speak() method. Dog and Cat inherit from Animal
and override speak(). When we loop over a list of different animals and call speak(),
each object runs its own version. This is polymorphism: same method name, different behavior.
"""

class Animal:
    def __init__(self, name):
        self.name = name # Base class stores common attribute

    def speak(self):
        # Base method. Child classes will override this.
        return "Some generic animal sound"

class Dog(Animal): # Dog inherits from Animal
    def speak(self): # Method overriding: same name, new behavior
        return f"{self.name} says: Woof!"

class Cat(Animal): # Cat also inherits from Animal
    def speak(self): # Overrides base speak() with cat-specific version
        return f"{self.name} says: Meow!"

if __name__ == "__main__":
    animals = [Dog("Bruno"), Cat("Whiskers"), Animal("Thing")]
    for a in animals:
        # Python figures out which speak() to call at runtime based on object type
        print(a.speak())