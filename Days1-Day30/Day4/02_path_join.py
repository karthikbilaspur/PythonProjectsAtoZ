# This program safely joins folder and file names using os.path.join
# Works on Windows/Mac/Linux without worrying about / vs \
import os
folder = "data"
file = "notes.txt"
full_path = os.path.join(folder, file)
print("Safe path:", full_path)