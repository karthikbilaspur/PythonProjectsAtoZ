# Analyze a string

text = input("Enter text: ")

# Counting words
words = text.split()  # Splits by space

# Counting digits
digits = 0
for char in text:
    if char.isdigit():
        digits += 1

print("Words:", len(words))
print("Characters:", len(text))
print("Digits:", digits)