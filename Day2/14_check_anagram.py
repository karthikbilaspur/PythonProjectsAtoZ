w1 = input("First word: ").lower()
w2 = input("Second word: ").lower()
print("Anagram" if sorted(w1) == sorted(w2) else "Not an anagram")