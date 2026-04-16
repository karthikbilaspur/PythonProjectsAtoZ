# This program calculates factorial using recursion not loops
# Recursion = function calls itself. Needs base case to stop
def factorial(n):
    if n == 0 or n == 1: # base case
        return 1
    return n * factorial(n-1) # recursive case

print("5! =", factorial(5))