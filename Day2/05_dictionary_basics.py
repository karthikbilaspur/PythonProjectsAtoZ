phonebook = {"Alice": "9876543210", "Bob": "8765432109", "Eve": "7654321098"}
name = input("Name to search: ")
print(phonebook.get(name, "Not found"))