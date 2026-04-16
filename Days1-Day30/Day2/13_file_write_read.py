text = input("What to save to file: ")
with open("note.txt", "w") as f:
    f.write(text)

with open("note.txt", "r") as f:
    print("File contains:", f.read())