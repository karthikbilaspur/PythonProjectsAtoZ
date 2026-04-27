# Function definitions for operations

def add(a, b):
    return a + b  # Returns sum

def subtract(a, b):
    return a - b  # Returns difference

def multiply(a, b):
    return a * b  # Returns product

def divide(a, b):
    if b == 0:
        return "Cannot divide by zero"
    return a / b  # Returns division

# Taking input
x = float(input("Enter first number: "))
y = float(input("Enter second number: "))

# Calling functions
print("Add:", add(x, y))
print("Subtract:", subtract(x, y))
print("Multiply:", multiply(x, y))
print("Divide:", divide(x, y))