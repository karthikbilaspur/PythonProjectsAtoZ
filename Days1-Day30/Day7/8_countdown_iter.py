"""
Day 7 Program 8: __iter__ and __next__ = Making Objects Iterable
Explanation: __iter__ returns the iterator object, usually self. __next__ returns the next value
and raises StopIteration when done. This lets us use the object in for loops. Here CountDown
counts down from start to 0. Each loop iteration calls __next__ behind the scenes.
"""

class CountDown:
    def __init__(self, start):
        self.current = start # Track where we are

    def __iter__(self):
        return self # The object itself is the iterator

    def __next__(self):
        if self.current <= 0:
            raise StopIteration # Signal loop to stop
        self.current -= 1
        return self.current + 1 # Return value before decrement

if __name__ == "__main__":
    for num in CountDown(5):
        print(num) # Prints 5, 4, 3, 2, 1