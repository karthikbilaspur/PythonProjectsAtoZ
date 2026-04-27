# Handling division errors

try:
    a = int(input("Enter number: "))
    b = int(input("Enter another number: "))
    
    result = a / b
    print("Result:", result)

except ZeroDivisionError:
    print("Cannot divide by zero!")

except ValueError:
    print("Invalid input! Enter numbers only.")