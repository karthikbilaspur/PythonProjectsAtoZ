# Dictionary storing student marks

students = {
    "Alice": 85,
    "Bob": 90,
    "Charlie": 78
}

# Accessing values
name = input("Enter student name: ")

if name in students:
    print("Marks:", students[name])
else:
    print("Student not found")