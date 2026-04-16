class Dog:
    def __init__(self, name):
        self.name = name

    # Method with parameters besides self
    def bark(self, times):
        for _ in range(times):  # loop controlled by argument
            print(f"{self.name} says: Woof!")

if __name__ == "__main__":
    tommy = Dog("Tommy")
    tommy.bark(3)  # pass argument to method