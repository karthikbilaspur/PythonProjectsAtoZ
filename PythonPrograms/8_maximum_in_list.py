# This program finds the largest number in a list

numbers = [5, 8, 2, 10, 3]

# Assume first element is maximum
max_num = numbers[0]

# Loop through list
for num in numbers:
    if num > max_num:
        max_num = num  # Update maximum

# Display result
print("Maximum value:", max_num)