# Demonstrates multiple exception handling

try:
    num = int(input("Enter a number: "))
    result = 10 / num
    print(result)

except ValueError:
    print("Please enter a valid integer")

except ZeroDivisionError:
    print("Number cannot be zero")

finally:
    # This block always runs
    print("Program finished")