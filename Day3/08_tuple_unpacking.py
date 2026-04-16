# This program shows tuple unpacking and functions returning multiple values
def get_name_age():
    return "Alice", 25 # returns a tuple

name, age = get_name_age() # unpacking
print(f"Name: {name}, Age: {age}")

a, b = 5, 10
a, b = b, a # swap using tuples
print("After swap:", a, b)