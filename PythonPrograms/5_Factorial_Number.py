# This program calculates factorial of a number

# Taking input
num = int(input("Enter a number: "))

# Initializing factorial variable
fact = 1

# Loop from 1 to num
for i in range(1, num + 1):
    # Multiply each number
    fact = fact * i

# Display result
print("Factorial is:", fact)