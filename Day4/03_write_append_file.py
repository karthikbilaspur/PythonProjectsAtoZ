with open("log.txt", "w") as f:
    f.write("First line\n") # overwrites file

with open("log.txt", "a") as f:
    f.write("Second line\n") # adds to end
print("Check log.txt")