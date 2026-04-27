# Check if a string reads same forward and backward

text = input("Enter a string: ")

# Remove spaces and convert to lowercase
cleaned = text.replace(" ", "").lower()

# Reverse string using slicing
if cleaned == cleaned[::-1]:
    print("Palindrome")
else:
    print("Not a palindrome")