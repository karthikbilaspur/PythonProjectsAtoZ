# Adding data without deleting old content

file = open("sample.txt", "a")  # 'a' means append

file.write("\nThis line is added later.")

file.close()