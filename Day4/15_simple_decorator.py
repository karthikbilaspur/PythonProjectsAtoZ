# This program shows a decorator that wraps a function to print before/after
# Decorator = function that takes function, returns enhanced function
def my_decorator(func):
    def wrapper():
        print("Before function")
        func()
        print("After function")
    return wrapper

@my_decorator
def say_hi():
    print("Hi!")

say_hi()