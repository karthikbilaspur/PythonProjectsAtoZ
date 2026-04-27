# Reading file content

file = open("sample.txt", "r")  # 'r' means read mode

content = file.read()  # Reads entire file

print(content)

file.close()