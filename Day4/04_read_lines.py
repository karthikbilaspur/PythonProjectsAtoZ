# This program reads a file line by line and strips newline characters
# Also shows readlines() vs readline() vs for-loop
with open("log.txt", "r") as f:
    for line in f:
        print("Line:", line.strip())