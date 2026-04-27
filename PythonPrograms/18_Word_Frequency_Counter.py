# Count frequency of words

text = input("Enter a sentence: ")
words = text.split()

freq = {}

# Loop through words
for word in words:
    if word in freq:
        freq[word] += 1
    else:
        freq[word] = 1

print("Word Frequency:", freq)