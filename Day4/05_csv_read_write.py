# This program writes and reads CSV using the csv module # CSV = Comma Separated Values,
#  common for spreadsheets 
import csv
data = [["Name", "Age"], ["Alice", 25], ["Bob", 30]]

with open("people.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerows(data)

with open("people.csv", "r") as f:
    reader = csv.reader(f)
    for row in reader:
        print(row)