# This program demonstrates try/except to handle ZeroDivisionError
# It asks for two numbers and divides them, but catches divide-by-zero safely
try:
    a = float(input("Numerator: "))
    b = float(input("Denominator: "))
    print("Result:", a / b)
except ZeroDivisionError:
    print("Error: Can't divide by zero")
except ValueError:
    print("Error: Please enter valid numbers")