# This program removes duplicate elements from a list

numbers = [1, 2, 2, 3, 4, 4, 5]

# Creating empty list for unique values
unique = []

# Loop through original list
for num in numbers:
    if num not in unique:
        unique.append(num)  # Add only if not already present

# Display result
print("List without duplicates:", unique)
