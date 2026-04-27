# Writing text to a file

file = open("sample.txt", "w")  # 'w' means write mode

file.write("Hello, this is a file.\n")
file.write("Learning Python is fun!")

file.close()  # Always close file