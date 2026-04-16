# This program shows handling multiple exception types in one block
# It tries to access a list index from user input
nums = [10, 20, 30]
try:
    idx = int(input("Enter index 0-2: "))
    print("Value:", nums[idx])
except (IndexError, ValueError) as e:
    print(f"Invalid input: {e}")